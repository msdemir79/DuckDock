import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import duckdock_config as config


class ConfigTests(unittest.TestCase):
    def test_migrates_legacy_settings_and_clamps_numeric_values(self):
        migrated = config.migrate_config({
            "show_settings": False,
            "icon_size": 500,
            "unknown_setting": "ignored",
        })

        self.assertEqual(migrated["cfg_version"], config.CFG_VERSION)
        self.assertEqual(migrated["gear_mode"], "never")
        self.assertEqual(migrated["icon_size"], 96)
        self.assertNotIn("unknown_setting", migrated)

    def test_load_migrates_file_and_keeps_a_backup(self):
        with tempfile.TemporaryDirectory() as folder:
            config_dir = Path(folder)
            settings_file = config_dir / "settings.json"
            backup_file = config_dir / "settings.json.bak"
            settings_file.write_text(json.dumps({"show_settings": False}), encoding="utf-8")
            with patch.object(config, "CFG_DIR", config_dir), \
                    patch.object(config, "CFG_FILE", settings_file), \
                    patch.object(config, "CFG_BACKUP", backup_file):
                loaded = config.load_cfg()

            self.assertEqual(loaded["gear_mode"], "never")
            self.assertEqual(json.loads(settings_file.read_text(encoding="utf-8"))["cfg_version"],
                             config.CFG_VERSION)
            self.assertTrue(backup_file.exists())

    def test_import_export_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            config_dir = Path(folder) / "app"
            settings_file = config_dir / "settings.json"
            backup_file = config_dir / "settings.json.bak"
            export_file = Path(folder) / "export.json"
            with patch.object(config, "CFG_DIR", config_dir), \
                    patch.object(config, "CFG_FILE", settings_file), \
                    patch.object(config, "CFG_BACKUP", backup_file), \
                    patch.object(config, "_read_only", False):
                config.save_cfg(dict(config.DEFAULTS))
                config.export_config(export_file, {**config.DEFAULTS, "opacity": 61})
                imported = config.import_config(export_file)
                config.save_cfg(imported)

            self.assertEqual(imported["opacity"], 61)
            self.assertTrue(backup_file.exists())
            self.assertEqual(json.loads(settings_file.read_text(encoding="utf-8"))["opacity"], 61)

    def test_future_version_is_preserved_and_read_only(self):
        with tempfile.TemporaryDirectory() as folder:
            config_dir = Path(folder)
            settings_file = config_dir / "settings.json"
            backup_file = config_dir / "settings.json.bak"
            original = '{"cfg_version": 99, "custom": true}'
            settings_file.write_text(original, encoding="utf-8")
            with patch.object(config, "CFG_DIR", config_dir), \
                    patch.object(config, "CFG_FILE", settings_file), \
                    patch.object(config, "CFG_BACKUP", backup_file), \
                    patch.object(config, "_read_only", False), \
                    patch.object(config, "_load_warning", None):
                config.load_cfg()
                warning = config.config_warning()
                read_only = config.config_read_only()
                with self.assertRaises(config.UnsupportedConfigVersion):
                    config.save_cfg(dict(config.DEFAULTS))

            self.assertEqual(settings_file.read_text(encoding="utf-8"), original)
            self.assertTrue(read_only)
            self.assertIn("newer", warning)
            self.assertEqual(len(list(config_dir.glob("settings.unsupported-*.json"))), 1)


if __name__ == "__main__":
    unittest.main()
