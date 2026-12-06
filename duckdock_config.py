"""Versioned configuration loading, migration, backup, import, and export."""
import json
import math
import os
import shutil
import tempfile
import time
from pathlib import Path

APP = "DuckDock"
APP_VERSION = "1.3.0"
CFG_VERSION = 1
CFG_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / APP
CFG_FILE = CFG_DIR / "settings.json"
CFG_BACKUP = CFG_FILE.with_suffix(CFG_FILE.suffix + ".bak")

DEFAULTS = {
    "cfg_version": CFG_VERSION,
    "icon_size": 48,
    "max_scale": 1.6,
    "opacity": 75,
    "color": "#1e1e1e",
    "radius": 18,
    "theme": "auto",
    "dock_style": "tiles",
    "autohide": False,
    "taskbar_autohide": False,
    "autostart": False,
    "gear_mode": "always",
    "show_labels": True,
    "show_quick": True,
    "show_windows": True,
    "reserve_space": False,
    "show_media": True,
    "show_cpu": True,
    "show_ram": True,
    "show_temp": True,
    "show_fan": True,
    "show_volume": True,
    "show_battery": True,
    "show_clock": True,
    "sensor_url": "http://localhost:8085/data.json",
    "update_check": True,
    "update_auto": True,
    "items": [],
}

_BOOL_KEYS = {key for key, value in DEFAULTS.items() if isinstance(value, bool)}
_STRING_KEYS = {key for key, value in DEFAULTS.items() if isinstance(value, str)}
_NUMBER_RANGES = {
    "icon_size": (24, 96),
    "max_scale": (1.0, 4.0),
    "opacity": (30, 100),
    "radius": (0, 32),
}
_ENUMS = {
    "theme": {"auto", "light", "dark", "custom"},
    "dock_style": {"tiles", "classic"},
    "gear_mode": {"always", "hover", "never"},
}

_load_warning = None
_read_only = False


class UnsupportedConfigVersion(ValueError):
    """The settings file was written by a newer application version."""


def migrate_config(data):
    if not isinstance(data, dict):
        raise ValueError("Settings must be a JSON object.")
    data = dict(data)
    version = data.get("cfg_version", 0)
    if type(version) is not int or version < 0:
        raise ValueError("Invalid cfg_version.")
    if version > CFG_VERSION:
        raise UnsupportedConfigVersion(
            f"Settings version {version} is newer than supported version {CFG_VERSION}.")

    while version < CFG_VERSION:
        if version == 0:
            if data.pop("show_settings", None) is False:
                data["gear_mode"] = "never"
            version = 1
            data["cfg_version"] = version
        else:
            raise ValueError(f"No migration is available from settings version {version}.")

    cfg = dict(DEFAULTS)
    cfg.update({key: value for key, value in data.items() if key in DEFAULTS})
    for key in _BOOL_KEYS:
        if type(cfg[key]) is not bool:
            raise ValueError(f"Setting {key} must be a boolean.")
    for key in _STRING_KEYS:
        if not isinstance(cfg[key], str):
            raise ValueError(f"Setting {key} must be text.")
    for key, (low, high) in _NUMBER_RANGES.items():
        value = cfg[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"Setting {key} must be a finite number.")
        cfg[key] = max(low, min(high, value))
        if key != "max_scale":
            cfg[key] = int(cfg[key])
    for key, options in _ENUMS.items():
        if cfg[key] not in options:
            raise ValueError(f"Invalid value for setting {key}.")
    items = cfg["items"]
    if not isinstance(items, list):
        raise ValueError("Setting items must be a list.")
    for item in items:
        if (not isinstance(item, dict) or not isinstance(item.get("path"), str)
                or not item["path"] or not isinstance(item.get("name"), str)):
            raise ValueError("Each item must contain a path and name.")
    cfg["items"] = [{"path": item["path"], "name": item["name"]} for item in items]
    return cfg


def _backup(path, label):
    path = Path(path)
    if not path.exists():
        return None
    if label == "bak":
        target = CFG_BACKUP
    else:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        target = CFG_FILE.with_name(f"settings.{label}-{stamp}.json")
    shutil.copy2(path, target)
    return target


def save_cfg(cfg, backup=True):
    if _read_only:
        raise UnsupportedConfigVersion(_load_warning or "Settings are read-only.")
    normalized = migrate_config(cfg)
    CFG_DIR.mkdir(parents=True, exist_ok=True)
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", newline="\n", dir=CFG_DIR,
                prefix=".settings-", suffix=".tmp", delete=False) as temp:
            temp_path = Path(temp.name)
            json.dump(normalized, temp, ensure_ascii=False, indent=2)
            temp.write("\n")
            temp.flush()
            os.fsync(temp.fileno())
        if backup and CFG_FILE.exists():
            _backup(CFG_FILE, "bak")
        os.replace(temp_path, CFG_FILE)
    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()


def load_cfg():
    global _load_warning, _read_only
    _load_warning, _read_only = None, False
    if not CFG_FILE.exists():
        return dict(DEFAULTS)
    try:
        data = json.loads(CFG_FILE.read_text(encoding="utf-8"))
        cfg = migrate_config(data)
    except UnsupportedConfigVersion as ex:
        _read_only = True
        _load_warning = f"{ex} Settings are unchanged and will not be overwritten."
        try:
            backup = _backup(CFG_FILE, "unsupported")
        except OSError as backup_ex:
            _load_warning += f" A backup could not be created: {backup_ex}."
        else:
            if backup:
                _load_warning += f" A copy is saved at {backup}."
        return dict(DEFAULTS)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as ex:
        _load_warning = f"Settings could not be loaded: {ex}."
        try:
            backup = _backup(CFG_FILE, "corrupt")
        except OSError as backup_ex:
            _load_warning += f" A backup could not be created: {backup_ex}."
        else:
            if backup:
                _load_warning += f" The original is saved at {backup}."
        return dict(DEFAULTS)

    try:
        if data.get("cfg_version", 0) != CFG_VERSION or "show_settings" in data:
            _backup(CFG_FILE, "bak")
            save_cfg(cfg, backup=False)
    except OSError as ex:
        _load_warning = f"Settings were migrated in memory but could not be saved: {ex}."
    return cfg


def config_warning():
    return _load_warning


def config_read_only():
    return _read_only


def export_config(path, cfg):
    path = Path(path)
    if path.resolve() == CFG_FILE.resolve():
        raise ValueError("Choose a different file than the active settings file.")
    normalized = migrate_config(cfg)
    path.write_text(json.dumps(normalized, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def import_config(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return migrate_config(data)


def reset_config():
    CFG_FILE.unlink(missing_ok=True)
