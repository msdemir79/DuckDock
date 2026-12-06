"""GitHub release checks and installer downloads."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import urllib.parse
import urllib.request
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from duckdock_config import APP, APP_VERSION

UPDATE_REPO = "msdemir79/DuckDock"
_NO_WINDOW = 0x08000000
_DETACHED = 0x00000008


def gh_token():
    """GitHub token'ı Git Credential Manager'dan sessizce alınır; saklanmaz, loglanmaz."""
    try:
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
        p = subprocess.run(["git", "credential", "fill"],
                           input="protocol=https\nhost=github.com\n\n",
                           capture_output=True, text=True, timeout=20,
                           creationflags=_NO_WINDOW, env=env)
        for line in p.stdout.splitlines():
            if line.startswith("password="):
                return line[len("password="):].strip()
    except Exception:
        pass
    return None


def ver_tuple(s):
    return tuple(int(x) for x in re.findall(r"\d+", s or "")[:4])


def fetch_latest_release(token):
    req = urllib.request.Request(
        f"https://api.github.com/repos/{UPDATE_REPO}/releases/latest",
        headers={"Authorization": f"Bearer {token}",
                 "Accept": "application/vnd.github+json",
                 "User-Agent": f"{APP}-{APP_VERSION}"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


class _DropAuthOnRedirect(urllib.request.HTTPRedirectHandler):
    """Remove credentials when an asset download redirects to another host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and (urllib.parse.urlparse(newurl).netloc
                                != urllib.parse.urlparse(req.full_url).netloc):
            new.headers.pop("Authorization", None)
            new.unredirected_hdrs.pop("Authorization", None)
        return new


def download_update(asset, token, dest, progress=None):
    req = urllib.request.Request(
        asset["url"],
        headers={"Authorization": f"Bearer {token}",
                 "Accept": "application/octet-stream",
                 "User-Agent": f"{APP}-{APP_VERSION}"})
    digest = hashlib.sha256()
    done, total = 0, int(asset.get("size") or 0)
    opener = urllib.request.build_opener(_DropAuthOnRedirect)
    with opener.open(req, timeout=180) as response, open(dest, "wb") as output:
        while True:
            chunk = response.read(262144)
            if not chunk:
                break
            output.write(chunk)
            digest.update(chunk)
            done += len(chunk)
            if progress:
                progress(done, total)
    expected = asset.get("digest") or ""
    if expected.startswith("sha256:") and digest.hexdigest() != expected[7:]:
        raise ValueError("İndirilen dosya doğrulanamadı (SHA-256 uyuşmuyor).")
    if total and done != total:
        raise ValueError("İndirme eksik tamamlandı.")
    return dest


def launch_installer(path):
    """Install after the app exits, then restart it."""
    exe = sys.executable if getattr(sys, "frozen", False) else ""
    bat = os.path.join(tempfile.gettempdir(), "duckdock_update.bat")
    lines = ["@echo off", "chcp 65001 >nul", "timeout /t 2 /nobreak >nul",
             f'"{path}" /SILENT /NORESTART']
    if exe:
        lines.append(f'start "" "{exe}"')
    Path(bat).write_bytes(("\r\n".join(lines) + "\r\n").encode("utf-8"))
    subprocess.Popen(["cmd", "/c", bat], creationflags=_NO_WINDOW | _DETACHED)


class UpdateChecker(QObject):
    result = Signal(dict)
    failed = Signal(str)
    progress = Signal(int, int)
    ready = Signal(str)

    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self.busy = False
        self.pending = None
        self._tok = None

    def check(self):
        if self.busy:
            return
        self.busy = True
        threading.Thread(target=self._check, daemon=True).start()

    def _check(self):
        try:
            self._tok = gh_token()
            if not self._tok:
                self.failed.emit("noauth")
                return
            release = fetch_latest_release(self._tok)
            tag = release.get("tag_name") or ""
            asset = next((item for item in release.get("assets", [])
                          if (item.get("name") or "").endswith(".exe")), None)
            self.result.emit({"tag": tag, "newer": ver_tuple(tag) > ver_tuple(APP_VERSION),
                              "asset": asset, "notes": release.get("body") or ""})
        except Exception as ex:
            self.failed.emit(str(ex))
        finally:
            self.busy = False

    def download(self, release):
        if self.busy or not release.get("asset"):
            return
        self.busy = True
        self.pending = release
        threading.Thread(target=self._download, args=(release,), daemon=True).start()

    def _download(self, release):
        try:
            safe_tag = re.sub(r"[^0-9A-Za-z._-]", "_", str(release["tag"]))[:40]
            dest = os.path.join(tempfile.gettempdir(), f"DuckDock-Setup-{safe_tag}.exe")
            download_update(release["asset"], self._tok, dest,
                            lambda done, total: self.progress.emit(done, total))
            self.ready.emit(dest)
        except Exception as ex:
            self.failed.emit(str(ex))
        finally:
            self.busy = False
