"""DuckDock - Windows için çentik, üst orta dock + görev çubuğu. Hafif, boşta CPU ~%0."""
import sys, os, json, math, random, tempfile, time, subprocess, re, threading, urllib.request, hashlib
import ctypes
from pathlib import Path

import ducklog
import duckweather
import ducksys
import duckfx

from PySide6.QtCore import (Qt, QTimer, QRectF, QPointF, QPropertyAnimation, QEasingCurve,
                            QFileInfo, QLockFile, QSize, QPoint, QStandardPaths, Property,
                            QDateTime, QDate, QLocale, QUrl, QObject, Signal,
                            QAbstractNativeEventFilter)
from PySide6.QtGui import (QPainter, QColor, QPixmap, QIcon, QPen, QFont, QFontMetrics,
                           QPolygonF, QPainterPath, QFontDatabase, QImage, qGray,
                           QLinearGradient, QConicalGradient, QBrush, QDesktopServices, QCursor)
from PySide6.QtWidgets import (QApplication, QWidget, QMenu, QFileDialog, QDialog,
                               QVBoxLayout, QHBoxLayout, QGridLayout, QListWidget, QPushButton,
                               QSlider, QLabel, QColorDialog, QComboBox, QAbstractButton,
                               QStackedWidget, QScrollArea, QFrame, QLineEdit, QPlainTextEdit,
                               QFileIconProvider, QMessageBox, QSystemTrayIcon, QListWidgetItem,
                               QGraphicsDropShadowEffect, QCheckBox, QSpinBox)

APP = "DuckDock"
APP_VERSION = "1.8.1"
LEGACY_APP = "TopDock"
CFG_DIR = Path(os.environ.get("APPDATA", str(Path.home()))) / APP
CFG_FILE = CFG_DIR / "settings.json"

TOP = 4            # ekran üstünden boşluk (px)
LABEL_ZONE = 30    # barın altında ad etiketi için ayrılan alan
TAB_H = 6          # otomatik gizlemede ekran kenarında kalan "peek" sekmesi

# Kabuk (shell) öğeleri: ayrıştırma adları (parsing name)
RECYCLE = "::{645FF040-5081-101B-9F08-00AA002F954E}"
THISPC = "::{20D04FE0-3AEA-1069-A2D8-00AA002B3C57}"
NETWORK = "::{F02C1A0D-BE21-4350-88B0-7367FC96EF3C}"
CONTROL = "::{21EC2020-3AEA-1069-A2DD-08002B30309D}"
WINSETTINGS = "ms-settings:"
# Her kabuk öğesini açmanın en güvenilir yolu (Explorer'ın tanıdığı kısa adlar)
LAUNCH = {
    THISPC: "shell:MyComputerFolder",
    RECYCLE: "shell:RecycleBinFolder",
    NETWORK: "shell:NetworkPlacesFolder",
    CONTROL: "shell:ControlPanelFolder",
    WINSETTINGS: "ms-settings:",
}
SHELL_ICONS = {
    RECYCLE: QFileIconProvider.IconType.Trashcan,
    THISPC: QFileIconProvider.IconType.Computer,
    NETWORK: QFileIconProvider.IconType.Network,
}

DEFAULTS = {
    "icon_size": 48,
    "max_scale": 1.6,
    "opacity": 75,          # yüzde
    "color": "#1e1e1e",     # sadece theme == "custom" iken kullanılır
    "radius": 18,
    "theme": "auto",        # auto | light | dark | custom
    "dock_style": "tiles",  # tiles | classic
    "autohide": False,
    "autostart": False,
    "gear_mode": "always",  # always | hover | never
    "show_labels": True,
    "show_quick": True,     # Başlat / Ara / Görev Görünümü / Bildirimler
    "show_windows": True,   # sabitlenmemiş açık pencereler
    "reserve_space": False, # üstte ekran alanı ayır (appbar)
    "show_media": True,     # çalan medya
    "show_cpu": True,
    "show_ram": True,
    "show_temp": True,      # LibreHardwareMonitor gerekir; veri yoksa görünmez
    "show_fan": True,
    "show_volume": True,
    "show_battery": True,   # pil yoksa görünmez
    "show_clock": True,
    "sensor_url": "http://localhost:8085/data.json",
    "update_check": True,   # açılışta + 24 saatte bir GitHub release denetimi
    "update_auto": True,    # yeni sürümü indirip sessizce kur (uygulama yeniden başlar)
    "items": [],            # [{"path": ..., "name": ...}]
    "ui_mode": "notch",      # dock | notch (üst çentik)
    "notch_eyes": True,     # boşta hapın içinde göz animasyonu
    "notch_hover_open": True,   # üzerine gelince açılsın (kapalıysa tıklayınca açılır)
    "shelf": [],
    "prayer_city": "Istanbul",
    "notch_dock": True,         # çentik modunda alttaki dock
    "desktop_widget": True,     # masaüstü widget'ı
    "hidden_tabs": [],          # gizlenen çentik sekmeleri (pid listesi)
    "hide_fullscreen": True,    # tam ekran uygulamada gizlen
    "water_goal": 8,            # günlük su hedefi (bardak)
    "remind_water": 60,         # su hatırlatma aralığı dakika; 0 = kapalı
    "remind_prayer": 10,        # namaz vaktinden kaç dk önce uyarılsın; 0 = kapalı
    "note": "",
    "water": {},                # {"day": "yyyy-aa-gg", "n": sayı}
    "prayer_cache": {},         # {"key": [tarih, şehir], "times": {...}}
    "widget_pos": None,         # masaüstü widget konumu [x, y]
    "module_bar": True,         # alt dock üstündeki modül şeridi
    "module_layout": 0,         # modül sırası (0-2; + düğmesi döndürür)
    "taskbar_replace": True,    # Windows görev çubuğunu gizle; DuckDock görev çubuğu olsun
}


# ======================================================================
#  Yapılandırma
# ======================================================================
CFG_BACKUP = CFG_FILE.with_suffix(".json.bak")


def _cfg_read(path):
    """Ayar dosyasını okur; yoksa ya da bozuksa None döner (hatayı loglar)."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except FileNotFoundError:
        return None
    except Exception:
        ducklog.log_exc("load_cfg: " + str(path))
        return None


def load_cfg():
    cfg = dict(DEFAULTS)
    data = _cfg_read(CFG_FILE)
    if data is None and CFG_BACKUP.exists():        # bozuk ayarda son iyi yedekten dön
        data = _cfg_read(CFG_BACKUP)
        if data is not None:
            ducklog.get_logger().warning("Ayarlar yedekten yüklendi: %s", CFG_BACKUP)
    if data:
        cfg.update(data)
    if "show_settings" in cfg:                      # eski sürümden geçiş
        if cfg.pop("show_settings") is False:
            cfg["gear_mode"] = "never"
    for key in ("ai_api_key", "focus", "cfg_version", "tasks"):   # kaldırılan/ölü ayar anahtarları
        cfg.pop(key, None)
    hid = cfg.get("hidden_tabs")
    if isinstance(hid, list):                       # kaldırılan sekmelerin ayar izini düş
        cfg["hidden_tabs"] = [t for t in hid if t not in ("timer", "ask")]
    return cfg


_CFG_LOCK = threading.Lock()


def save_cfg(cfg):
    """Ayarları atomik yazar (tmp → yedek → os.replace); yarım dosya oluşmaz."""
    try:
        with _CFG_LOCK:
            CFG_DIR.mkdir(parents=True, exist_ok=True)
            data = json.dumps(cfg, ensure_ascii=False, indent=2)
            tmp = CFG_FILE.with_suffix(".json.tmp")
            tmp.write_text(data, encoding="utf-8")
            if CFG_FILE.exists():
                try:
                    old = json.loads(CFG_FILE.read_text(encoding="utf-8"))
                    if isinstance(old, dict):              # bozuk dosyayı iyi yedeğin üstüne yazma
                        CFG_BACKUP.write_bytes(CFG_FILE.read_bytes())
                except Exception:
                    pass
            os.replace(tmp, CFG_FILE)
    except Exception:
        ducklog.log_exc("save_cfg")


def set_autostart(enable):
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                             r"Software\Microsoft\Windows\CurrentVersion\Run",
                             0, winreg.KEY_SET_VALUE)
        if enable:
            if getattr(sys, "frozen", False):
                cmd = f'"{sys.executable}"'
            else:
                pyw = Path(sys.executable).with_name("pythonw.exe")
                exe = pyw if pyw.exists() else Path(sys.executable)
                cmd = f'"{exe}" "{Path(__file__).resolve()}"'
            winreg.SetValueEx(key, APP, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(key, APP)
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)
    except Exception:
        pass


def migrate_legacy():
    """TopDock ayarlarını yeni klasöre kopyalar, eski autostart girdisini siler; eski autostart açıktıysa True döner."""
    old_cfg = Path(os.environ.get("APPDATA", str(Path.home()))) / LEGACY_APP / "settings.json"
    if old_cfg.exists() and not CFG_FILE.exists():
        try:
            CFG_DIR.mkdir(parents=True, exist_ok=True)
            CFG_FILE.write_bytes(old_cfg.read_bytes())
        except Exception:
            pass
    had = False
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                             r"Software\Microsoft\Windows\CurrentVersion\Run",
                             0, winreg.KEY_SET_VALUE)
        try:
            winreg.DeleteValue(key, LEGACY_APP)
            had = True
        except FileNotFoundError:
            pass
        winreg.CloseKey(key)
    except Exception:
        pass
    return had


def system_is_dark():
    """Windows uygulama teması koyu mu? (kayıt defteri; çok ucuz)"""
    try:
        import winreg
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                           r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        v, _ = winreg.QueryValueEx(k, "AppsUseLightTheme")
        winreg.CloseKey(k)
        return v == 0
    except Exception:
        return True

# ======================================================================
#  Öğe yardımcıları
# ======================================================================
def is_shell(path):
    return path.startswith("::{") or path.startswith("ms-settings:")


def specials():
    """Dock'a eklenebilecek hazır öğeler: (ad, yol)."""
    sl = QStandardPaths.StandardLocation
    out = [("Bu Bilgisayar", THISPC), ("Geri Dönüşüm Kutusu", RECYCLE), ("Ağ", NETWORK),
           ("Windows Ayarları", WINSETTINGS), ("Denetim Masası", CONTROL)]
    for name, loc in (("Masaüstü", sl.DesktopLocation), ("İndirilenler", sl.DownloadLocation),
                      ("Belgeler", sl.DocumentsLocation), ("Resimler", sl.PicturesLocation)):
        p = QStandardPaths.writableLocation(loc)
        if p:
            out.append((name, os.path.normpath(p)))
    return out


def make_item(path, name=None):
    if not is_shell(path):
        path = os.path.normpath(path)
    if not name:
        for n, p in specials():
            if p.lower() == path.lower():
                name = n
                break
    if not name:
        name = (Path(path).name or path) if os.path.isdir(path) else (Path(path).stem or path)
    return {"path": path, "name": name}


def exe_of(path):
    """Çalışıyor mu kontrolü için hedef exe yolu (küçük harf); uygun değilse ''."""
    if is_shell(path) or os.path.isdir(path):
        return ""
    fi = QFileInfo(path)
    if fi.isSymLink() and fi.symLinkTarget():
        path = fi.symLinkTarget()
    return os.path.normpath(path).lower()


_GENERIC_DIRS = {"", "bin", "app", "apps", "program files", "program files (x86)",
                 "windows", "system32", "users", "local", "roaming", "programdata",
                 "appdata", "root", "common files"}


def same_app(a, b):
    """Launcher'lı kurulumlarda kısayol launcher.exe'yi, pencere sürüm klasöründeki gerçek
    exe'yi gösterir (ör. ...\\Qoder\\Qoder Launcher\\... vs ...\\Programs\\Qoder\\.qoder-versions\\...\\qoder.exe);
    bir yolun ürün klasörü adı diğerinin exe adıyla eşleşiyorsa aynı uygulama say."""
    if not a or not b:
        return False
    if a == b or os.path.basename(a) == os.path.basename(b):
        return True
    return _product_hit(a, b) or _product_hit(b, a)


def _product_hit(x, y):
    stem = Path(y).stem
    if len(stem) < 3 or stem in _GENERIC_DIRS:
        return False
    dirs = [p.lower() for p in Path(x).parts[3:-1]]   # sürücü + ilk iki seviye (vendor/kullanıcı) atlanır
    return stem in dirs


def open_shell(path):
    """Bu Bilgisayar, Geri Dönüşüm Kutusu gibi kabuk öğelerini açar (ShellExecute)."""
    import ctypes
    sh = ctypes.windll.shell32
    sh.ShellExecuteW.restype = ctypes.c_void_p
    cmd = LAUNCH.get(path)
    attempts = []
    if cmd:
        attempts.append((cmd, None))                      # shell:MyComputerFolder gibi
        if cmd.startswith("shell:"):
            attempts.append(("explorer.exe", cmd))
    if path == CONTROL:
        attempts.append(("control.exe", None))
    if path.startswith("::{"):
        attempts.append(("explorer.exe", "shell:" + path))
    for file, params in attempts:
        ret = sh.ShellExecuteW(None, "open", file, params, None, 1)
        if (ret or 0) > 32:
            return
    raise OSError("Kabuk öğesi açılamadı")


def open_path(p):
    try:
        os.startfile(p)
    except Exception as ex:
        QMessageBox.warning(None, APP, f"Açılamadı:\n{p}\n\n{ex}")


_provider = None


def provider():
    global _provider
    if _provider is None:
        _provider = QFileIconProvider()
    return _provider


def load_pix(path):
    """Dosya / klasör / kabuk öğesinin ikonunu 128px pixmap olarak döndürür."""
    prov = provider()
    if path == WINSETTINGS:
        return make_gear_pix("#0a64c8", "#ffffff")
    if path == CONTROL:
        ctl = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "control.exe")
        icon = prov.icon(QFileInfo(ctl))
    elif path in SHELL_ICONS:
        icon = prov.icon(SHELL_ICONS[path])
    else:
        fi = QFileInfo(path)
        if fi.isSymLink():
            tgt = fi.symLinkTarget()
            if tgt and os.path.exists(tgt):
                fi = QFileInfo(tgt)
        icon = prov.icon(fi)
    pm = icon.pixmap(QSize(128, 128))
    if pm.isNull():
        pm = QPixmap(128, 128)
        pm.fill(QColor("#888888"))
    return pm


def make_gear_pix(bg="#4a4f57", fg="#e8eaed"):
    pm = QPixmap(128, 128)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(bg))
    p.drawRoundedRect(4, 4, 120, 120, 28, 28)
    p.translate(64, 64)
    p.setBrush(QColor(fg))
    for i in range(8):
        p.save()
        p.rotate(i * 45)
        p.drawRoundedRect(-8, -46, 16, 24, 3, 3)
        p.restore()
    p.drawEllipse(-34, -34, 68, 68)
    p.setBrush(QColor(bg))
    p.drawEllipse(-14, -14, 28, 28)
    p.end()
    return pm

# ======================================================================
#  Windows API (ctypes) - çalışan işlemler, dosya işlemleri, kabuk menüsü
# ======================================================================
FO_MOVE, FO_COPY, FO_DELETE = 1, 2, 3


def shfileop(func, srcs, dest=None, flags=0):
    """Explorer'ın kendi dosya işlemi (ilerleme penceresi, geri alma, Geri Dönüşüm)."""
    import ctypes
    from ctypes import wintypes
    PTR = ctypes.c_void_p

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _pack_ = 1 if ctypes.sizeof(PTR) == 4 else 8
        _fields_ = [("hwnd", PTR), ("wFunc", wintypes.UINT), ("pFrom", PTR), ("pTo", PTR),
                    ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL),
                    ("hNameMappings", PTR), ("lpszProgressTitle", PTR)]

    src_buf = ctypes.create_unicode_buffer("\0".join(srcs) + "\0\0")
    dst_buf = ctypes.create_unicode_buffer(dest + "\0\0") if dest else None
    op = SHFILEOPSTRUCTW()
    op.wFunc = func
    op.pFrom = ctypes.cast(src_buf, PTR).value
    op.pTo = ctypes.cast(dst_buf, PTR).value if dst_buf else None
    op.fFlags = flags
    shell32 = ctypes.windll.shell32
    shell32.SHFileOperationW.argtypes = [PTR]
    shell32.SHFileOperationW.restype = ctypes.c_int
    return shell32.SHFileOperationW(ctypes.byref(op))


def run_with_files(app_path, files):
    """Dosyaları bir uygulamanın üstüne bırakınca: uygulamayı o dosyalarla başlat."""
    import ctypes
    fi = QFileInfo(app_path)
    if fi.isSymLink() and fi.symLinkTarget():
        app_path = fi.symLinkTarget()
    params = " ".join(f'"{f}"' for f in files)
    ctypes.windll.shell32.ShellExecuteW(None, "open", app_path, params, None, 1)


def shell_context_menu(hwnd, path, extras):
    """Gerçek Windows kabuk (Explorer) sağ tık menüsünü gösterir.
    extras: [(id, metin)] menünün sonuna eklenecek kendi komutlarımız (id >= 0x7001).
    Dönüş: seçilen extra id'si ya da None. Hata olursa istisna fırlatır."""
    import ctypes
    from ctypes import wintypes
    PTR = ctypes.c_void_p
    shell32, ole32, user32 = ctypes.windll.shell32, ctypes.windll.ole32, ctypes.windll.user32

    class GUID(ctypes.Structure):
        _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD),
                    ("d", ctypes.c_ubyte * 8)]

    class CMINVOKECOMMANDINFO(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("fMask", wintypes.DWORD), ("hwnd", PTR),
                    ("lpVerb", PTR), ("lpParameters", PTR), ("lpDirectory", PTR),
                    ("nShow", ctypes.c_int), ("dwHotKey", wintypes.DWORD), ("hIcon", PTR)]

    ole32.CLSIDFromString.argtypes = [wintypes.LPCWSTR, PTR]
    shell32.SHParseDisplayName.argtypes = [wintypes.LPCWSTR, PTR, PTR, wintypes.ULONG, PTR]
    shell32.SHParseDisplayName.restype = ctypes.c_long
    shell32.SHBindToParent.argtypes = [PTR, PTR, PTR, PTR]
    shell32.SHBindToParent.restype = ctypes.c_long
    ole32.CoTaskMemFree.argtypes = [PTR]
    user32.CreatePopupMenu.restype = PTR
    user32.AppendMenuW.argtypes = [PTR, wintypes.UINT, PTR, wintypes.LPCWSTR]
    user32.TrackPopupMenuEx.argtypes = [PTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, PTR, PTR]
    user32.TrackPopupMenuEx.restype = ctypes.c_int
    user32.DestroyMenu.argtypes = [PTR]
    user32.SetForegroundWindow.argtypes = [PTR]
    user32.GetCursorPos.argtypes = [PTR]

    def guid(s):
        g = GUID()
        ole32.CLSIDFromString(s, ctypes.byref(g))
        return g

    def vcall(obj, idx, argtypes, *args):
        vt = PTR.from_address(obj).value
        fn = PTR.from_address(vt + idx * ctypes.sizeof(PTR)).value
        return ctypes.WINFUNCTYPE(ctypes.c_long, PTR, *argtypes)(fn)(obj, *args)

    iid_sf = guid("{000214E6-0000-0000-C000-000000000046}")   # IShellFolder
    iid_cm = guid("{000214E4-0000-0000-C000-000000000046}")   # IContextMenu

    if not is_shell(path):
        path = os.path.normpath(path)
    pidl, attrs = PTR(), wintypes.ULONG()
    if shell32.SHParseDisplayName(path, None, ctypes.byref(pidl), 0, ctypes.byref(attrs)) < 0:
        raise OSError("SHParseDisplayName")
    psf, child, pcm, hmenu = PTR(), PTR(), PTR(), None
    try:
        if shell32.SHBindToParent(pidl, ctypes.byref(iid_sf), ctypes.byref(psf),
                                  ctypes.byref(child)) < 0:
            raise OSError("SHBindToParent")
        # IShellFolder::GetUIObjectOf (vtable idx 10)
        hr = vcall(psf.value, 10, [PTR, wintypes.UINT, PTR, PTR, PTR, PTR],
                   hwnd, 1, ctypes.byref(child), ctypes.byref(iid_cm), None, ctypes.byref(pcm))
        if hr < 0 or not pcm.value:
            raise OSError("GetUIObjectOf")
        hmenu = user32.CreatePopupMenu()
        # IContextMenu::QueryContextMenu (idx 3)
        if vcall(pcm.value, 3, [PTR, wintypes.UINT, wintypes.UINT, wintypes.UINT, wintypes.UINT],
                 hmenu, 0, 1, 0x6FFF, 0) < 0:
            raise OSError("QueryContextMenu")
        if extras:
            user32.AppendMenuW(hmenu, 0x800, 0, None)       # MF_SEPARATOR
            for cid, text in extras:
                user32.AppendMenuW(hmenu, 0, cid, text)      # MF_STRING
        pt = wintypes.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        user32.SetForegroundWindow(hwnd)
        cmd = user32.TrackPopupMenuEx(hmenu, 0x0102, pt.x, pt.y, hwnd, None)  # RETURNCMD|RIGHTBUTTON
        if cmd >= 0x7001:
            return cmd
        if cmd > 0:
            info = CMINVOKECOMMANDINFO()
            info.cbSize = ctypes.sizeof(info)
            info.hwnd = hwnd
            info.lpVerb = cmd - 1
            info.nShow = 1
            vcall(pcm.value, 4, [PTR], ctypes.byref(info))   # InvokeCommand (idx 4)
        return None
    finally:
        if hmenu:
            user32.DestroyMenu(hmenu)
        if pcm.value:
            vcall(pcm.value, 2, [])                          # Release
        if psf.value:
            vcall(psf.value, 2, [])
        ole32.CoTaskMemFree(pidl)


# ======================================================================
#  Klasör içeriği menüsü
# ======================================================================
def fill_folder_menu(menu, path):
    menu.addAction("Klasörü aç", lambda checked=False, p=path: open_path(p))
    menu.addSeparator()
    try:
        entries = [e for e in os.scandir(path)
                   if not e.name.startswith(".") and e.name.lower() != "desktop.ini"]
    except Exception:
        menu.addAction("(klasör okunamadı)").setEnabled(False)
        return
    entries.sort(key=lambda e: (not e.is_dir(), e.name.lower()))
    prov = provider()
    for e in entries[:40]:
        icon = prov.icon(QFileInfo(e.path))
        title = e.name.replace("&", "&&")
        if len(title) > 50:
            title = title[:47] + "…"
        if e.is_dir():
            sub = menu.addMenu(icon, title)
            sub.aboutToShow.connect(
                lambda s=sub, p=e.path: (not s.actions()) and fill_folder_menu(s, p))
        else:
            act = menu.addAction(icon, title)
            act.triggered.connect(lambda checked=False, p=e.path: open_path(p))
    if len(entries) > 40:
        menu.addSeparator()
        menu.addAction(f"… {len(entries) - 40} öğe daha").setEnabled(False)
    if not entries:
        menu.addAction("(boş)").setEnabled(False)

# ======================================================================
#  Sistem bilgisi: CPU / RAM (ctypes), sıcaklık / fan (LibreHardwareMonitor), medya (SMTC)
# ======================================================================
class SysStats:
    """CPU ve RAM kullanımı. Ek paket yok, çok hafif (GetSystemTimes / GlobalMemoryStatusEx)."""

    def __init__(self):
        self._prev = None

    def cpu(self):
        try:
            import ctypes
            idle, kern, user = ctypes.c_ulonglong(), ctypes.c_ulonglong(), ctypes.c_ulonglong()
            k32 = ctypes.windll.kernel32
            k32.GetSystemTimes.argtypes = [ctypes.c_void_p] * 3
            if not k32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kern), ctypes.byref(user)):
                return None
            cur = (idle.value, kern.value + user.value)   # kernel süresi boşta süresini de içerir
            prev, self._prev = self._prev, cur
            if prev is None:
                return None
            d_idle, d_total = cur[0] - prev[0], cur[1] - prev[1]
            if d_total <= 0:
                return None
            return max(0, min(100, round(100 * (1 - d_idle / d_total))))
        except Exception:
            return None

    @staticmethod
    def ram():
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong),
                            ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong),
                            ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MEMORYSTATUSEX()
            m.dwLength = ctypes.sizeof(m)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
                return None
            return int(m.dwMemoryLoad)
        except Exception:
            return None


def parse_lhm(data):
    """LibreHardwareMonitor / OpenHardwareMonitor data.json ağacından (sıcaklık, fan rpm)."""
    temps, fans = [], []

    def walk(node, path):
        text = str(node.get("Text", ""))
        val = str(node.get("Value", "") or "")
        kids = node.get("Children") or []
        p = path + [text]
        if not kids and val:
            m = re.match(r"\s*(-?\d+(?:[.,]\d+)?)\s*(.*)", val)
            if m:
                num = float(m.group(1).replace(",", "."))
                unit = m.group(2).upper()
                if "°C" in unit or unit.strip() == "C":
                    temps.append((" ".join(p).lower(), num))
                elif "RPM" in unit:
                    fans.append((" ".join(p).lower(), num))
        for k in kids:
            walk(k, p)

    walk(data, [])

    temp = None
    cpu_like = [t for t in temps if any(k in t[0] for k in ("cpu", "ryzen", "intel", "amd", "core"))]
    pool = cpu_like or temps
    for key in ("package", "tctl", "tdie", "average", "max"):
        hit = [t for t in pool if key in t[0]]
        if hit:
            temp = hit[0][1]
            break
    if temp is None and pool:
        temp = pool[0][1]
    spin = [f[1] for f in fans if f[1] > 0]
    return temp, (max(spin) if spin else None)


def acpi_temp():
    """Yedek: ACPI termal bölgesi (çoğu bilgisayarda yönetici izni gerekir / desteklenmez)."""
    try:
        cmd = ("(Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature "
               "-ErrorAction Stop | Select-Object -First 1).CurrentTemperature")
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
                           capture_output=True, text=True, timeout=6, creationflags=0x08000000)
        return round(float(r.stdout.strip()) / 10 - 273.15)
    except Exception:
        return None


class SensorReader:
    """Sıcaklık ve fan hızını arka planda okur (arayüzü bloklamaz)."""

    def __init__(self):
        self.temp = None
        self.fan = None
        self._busy = False
        self._acpi_next = 0.0

    def refresh(self, url):
        if self._busy:
            return
        self._busy = True
        threading.Thread(target=self._work, args=(url,), daemon=True).start()

    def _work(self, url):
        try:
            try:
                with urllib.request.urlopen(url, timeout=0.8) as r:
                    data = json.loads(r.read().decode("utf-8", "ignore"))
                self.temp, self.fan = parse_lhm(data)
                return
            except Exception:
                pass
            self.fan = None
            if time.monotonic() >= self._acpi_next:      # dakikada bir yedek yöntemi dene
                self._acpi_next = time.monotonic() + 60
                self.temp = acpi_temp()
        finally:
            self._busy = False


class MediaWatcher:
    """Windows'ta o an çalan medya (Spotify, tarayıcı, VLC...) - SMTC. 'winrt' paketi gerekir."""

    def __init__(self):
        self.info = {"has": False}
        self.sessions = []      # tüm oynatıcı oturumları (panel kartları)
        self.ok = None          # None: bilinmiyor, False: winrt paketi yok
        self.paused = False
        self._stop = False
        self._thread = None
        self._loop = None
        self._mgr = None
        self._ver = 0
        self._thumb_cache = {}

    def start(self):
        self._stop = False
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop = True
        self.info = {"has": False}
        self.sessions = []

    def _run(self):
        try:
            import asyncio
            from winrt.windows.media.control import (
                GlobalSystemMediaTransportControlsSessionManager as Mgr)
        except Exception:
            self.ok = False
            return
        self.ok = True
        loop = asyncio.new_event_loop()
        self._loop = loop
        try:
            loop.run_until_complete(self._main(asyncio, Mgr))
        except Exception:
            pass
        finally:
            self._loop = None
            loop.close()

    async def _main(self, asyncio, Mgr):
        self._mgr = await Mgr.request_async()
        last_key = None
        while not self._stop:
            if not self.paused:
                try:
                    sessions = []
                    for c in self._ordered_sessions()[:6]:
                        try:
                            props = await c.try_get_media_properties_async()
                        except Exception:
                            continue
                        sid = getattr(c, "session_id", "") or ""
                        try:
                            playing = int(c.get_playback_info().playback_status) == 4
                        except Exception:
                            playing = False
                        pos_sec, dur_sec = 0.0, 0.0
                        try:
                            tl = c.get_timeline_properties()
                            pos_sec = tl.position.total_seconds()
                            dur_sec = tl.end_time.total_seconds()
                        except Exception:
                            pass
                        tkey = (sid, props.title, props.artist)
                        thumb = self._thumb_cache.get(tkey)
                        if thumb is None:
                            thumb = await self._thumb(props)
                            if thumb is not None:
                                self._thumb_cache[tkey] = thumb
                        sessions.append({"sid": sid, "title": props.title or "",
                                         "artist": props.artist or "", "playing": playing, "pos": pos_sec, "dur": dur_sec,
                                         "thumb": thumb,
                                         "app": getattr(c, "source_app_user_model_id", "") or ""})
                    keep = {(s["sid"], s["title"], s["artist"]) for s in sessions}
                    self._thumb_cache = {k: v for k, v in self._thumb_cache.items() if k in keep}
                    key = tuple((s["sid"], s["title"], s["artist"], s["playing"],
                                 bool(s["thumb"])) for s in sessions)
                    if key != last_key:
                        last_key = key
                        self._ver += 1
                    self.sessions = sessions
                    if sessions:
                        s0 = sessions[0]
                        self.info = {"has": True, "title": s0["title"], "artist": s0["artist"],
                                     "playing": s0["playing"], "pos": s0.get("pos", 0.0), "thumb": s0["thumb"],
                                     "sid": s0["sid"], "app": s0["app"], "ver": self._ver}
                    else:
                        self.info = {"has": False}
                except Exception:
                    pass
            await asyncio.sleep(1.5)

    def _ordered_sessions(self):
        """Çalan oturumlar önce, kendi içinde en son güncellenen önce (bayat PLAYING oturumları alta düşer)."""
        out = []
        for s in self._mgr.get_sessions():
            try:
                st = int(s.get_playback_info().playback_status)
            except Exception:
                continue
            if st not in (4, 5):                     # PLAYING / PAUSED
                continue
            try:
                ts = int(s.get_timeline_properties().last_updated_time.universal_time)
            except Exception:
                ts = 0
            out.append((0 if st == 4 else 1, -ts, s))
        out.sort(key=lambda t: (t[0], t[1]))
        return [t[2] for t in out]

    async def _thumb(self, props):
        try:
            ref = props.thumbnail
            if ref is None:
                return None
            from winrt.windows.storage.streams import DataReader
            stream = await ref.open_read_async()
            size = int(stream.size)
            if size <= 0 or size > 4_000_000:
                return None
            reader = DataReader(stream)
            await reader.load_async(size)
            buf = bytearray(size)
            reader.read_bytes(buf)
            return bytes(buf)
        except Exception:
            return None

    def command(self, name, sid=None):
        loop, mgr = self._loop, self._mgr
        if not loop or not mgr:
            return
        import asyncio

        async def go():
            lst = self._ordered_sessions()
            s = None
            if sid:
                for c in lst:
                    if (getattr(c, "session_id", "") or "") == sid:
                        s = c
                        break
            if s is None:
                s = lst[0] if lst else None
            if s is None:
                return
            if name == "prev":
                await s.try_skip_previous_async()
            elif name == "next":
                await s.try_skip_next_async()
            else:
                await s.try_toggle_play_pause_async()

        try:
            asyncio.run_coroutine_threadsafe(go(), loop)
        except Exception:
            pass

# ======================================================================
#  Pencere / ses / pil / klavye / alan-ayırma yardımcıları (Windows API)
# ======================================================================
QUICK = [("start", "Başlat"), ("search", "Ara"), ("taskview", "Görev Görünümü"),
         ("notif", "Bildirimler")]
QUICK_KEYS = {"start": [0x5B], "search": [0x5B, 0x53], "taskview": [0x5B, 0x09],
              "notif": [0x5B, 0x4E]}   # Win, Win+S, Win+Tab, Win+N


def send_keys(vks):
    try:
        import ctypes
        u = ctypes.windll.user32
        for vk in vks:
            u.keybd_event(vk, 0, 0, 0)
        for vk in reversed(vks):
            u.keybd_event(vk, 0, 2, 0)
    except Exception:
        pass


def _tray_windows():
    """Windows görev çubuğu pencereleri (ana + ikincil ekranlar)."""
    import ctypes
    u = ctypes.windll.user32
    u.FindWindowW.restype = ctypes.c_void_p
    u.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
    u.FindWindowExW.restype = ctypes.c_void_p
    u.FindWindowExW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p]
    out = []
    h = u.FindWindowW("Shell_TrayWnd", None)
    if h:
        out.append(h)
    h2 = None
    while True:
        h2 = u.FindWindowExW(None, h2, "Shell_SecondaryTrayWnd", None)
        if not h2:
            break
        out.append(h2)
    return out


def win_tray_visible():
    """Windows görev çubuğu şu an görünür mü?"""
    try:
        import ctypes
        u = ctypes.windll.user32
        hs = _tray_windows()
        if not hs:
            return True
        return any(bool(u.IsWindowVisible(h)) for h in hs)
    except Exception:
        return True


def win_tray_set(show):
    """Windows görev çubuğunu göster (show=True) ya da gizle."""
    try:
        import ctypes
        u = ctypes.windll.user32
        u.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
        u.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                   ctypes.c_int, ctypes.c_int, ctypes.c_uint]
        flags = 0x0001 | 0x0002 | (0x0040 if show else 0x0080)   # NOSIZE|NOMOVE|SHOWWINDOW/HIDEWINDOW
        for h in _tray_windows():
            u.ShowWindow(h, 5 if show else 0)                   # SW_SHOW / SW_HIDE
            u.SetWindowPos(h, None, 0, 0, 0, 0, flags)
        return True
    except Exception:
        return False


def win_work_area():
    """Geçerli çalışma alanı (sol, üst, sağ, alt)."""
    try:
        import ctypes
        from ctypes import wintypes
        r = wintypes.RECT()
        ok = ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0)  # SPI_GETWORKAREA
        if ok:
            return (r.left, r.top, r.right, r.bottom)
    except Exception:
        pass
    return None


def win_set_work_area(rect):
    """Çalışma alanını ayarlar (SPI_SETWORKAREA, kalıcı değil)."""
    try:
        import ctypes
        from ctypes import wintypes
        r = wintypes.RECT(int(rect[0]), int(rect[1]), int(rect[2]), int(rect[3]))
        return bool(ctypes.windll.user32.SystemParametersInfoW(0x002F, 0, ctypes.byref(r), 2))
    except Exception:
        return False


def stat_word(pct):
    """CPU/RAM doluluk sözcüğü (görseldeki 'Orta' gibi)."""
    if pct is None:
        return "—"
    if pct < 35:
        return "Rahat"
    if pct < 65:
        return "Orta"
    if pct < 85:
        return "Meşgul"
    return "Yüksek"


def draw_stat_block(p, r, label, pct, color, fg, sfont, bigfont):
    """CPU/RAM blok çizimi: renkli nokta + etiket, büyük yüzde, durum sözcüğü, çubuk, 8 kare."""
    c = QColor(color)
    dim = QColor(fg)
    dim.setAlpha(140)
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawEllipse(QPointF(r.x() + 3, r.y() + 6), 2.2, 2.2)
    p.setFont(sfont)
    p.setPen(dim)
    p.drawText(QRectF(r.x() + 8, r.y(), r.width() - 8, 12), Qt.AlignLeft | Qt.AlignVCenter, label)
    p.setFont(bigfont)
    p.setPen(fg)
    p.drawText(QRectF(r.x(), r.y() + 10, r.width(), 20), Qt.AlignLeft | Qt.AlignVCenter,
               "–" if pct is None else f"%{pct}")
    p.setFont(sfont)
    p.setPen(dim)
    p.drawText(QRectF(r.x(), r.y() + 27, r.width(), 12), Qt.AlignLeft | Qt.AlignVCenter,
               stat_word(pct))
    bar = QRectF(r.x(), r.y() + 41, r.width(), 4)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(fg.red(), fg.green(), fg.blue(), 40))
    p.drawRoundedRect(bar, 2, 2)
    v = 0.0 if pct is None else max(0.0, min(100.0, pct)) / 100.0
    p.setBrush(c)
    p.drawRoundedRect(QRectF(bar.x(), bar.y(), max(2.0, bar.width() * v), bar.height()), 2, 2)
    n = 8
    sw = 5.5
    gap = (r.width() - n * sw) / (n - 1) if n > 1 else 0
    fill = int(round(v * n))
    for i in range(n):
        p.setPen(Qt.NoPen)
        p.setBrush(c if i < fill else QColor(fg.red(), fg.green(), fg.blue(), 40))
        p.drawRoundedRect(QRectF(r.x() + i * (sw + gap), r.y() + 48, sw, 5.5), 1.4, 1.4)


class _Win:
    def __init__(self):
        import ctypes
        from ctypes import wintypes
        self.ct, self.wt = ctypes, wintypes
        P = ctypes.c_void_p
        u, k, d = ctypes.windll.user32, ctypes.windll.kernel32, ctypes.windll.dwmapi
        self.u, self.k, self.d = u, k, d
        u.IsWindowVisible.argtypes = [P]
        u.IsIconic.argtypes = [P]
        u.GetWindow.argtypes = [P, wintypes.UINT]
        u.GetWindow.restype = P
        u.GetWindowLongW.argtypes = [P, ctypes.c_int]
        u.GetWindowLongW.restype = ctypes.c_long
        u.GetWindowTextW.argtypes = [P, wintypes.LPWSTR, ctypes.c_int]
        u.GetWindowThreadProcessId.argtypes = [P, P]
        u.GetForegroundWindow.restype = P
        u.SetForegroundWindow.argtypes = [P]
        u.ShowWindow.argtypes = [P, ctypes.c_int]
        u.PostMessageW.argtypes = [P, wintypes.UINT, P, P]
        self.PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, P, P)
        u.EnumWindows.argtypes = [self.PROC, P]
        d.DwmGetWindowAttribute.argtypes = [P, wintypes.DWORD, P, wintypes.DWORD]
        k.OpenProcess.restype = wintypes.HANDLE
        k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        k.QueryFullProcessImageNameW.argtypes = [
            wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        self.cache = {}

    def exe_of_pid(self, pid):
        if pid in self.cache:
            return self.cache[pid]
        exe = ""
        h = self.k.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
        if h:
            buf = self.ct.create_unicode_buffer(1024)
            size = self.wt.DWORD(1024)
            if self.k.QueryFullProcessImageNameW(h, 0, buf, self.ct.byref(size)):
                exe = os.path.normpath(buf.value).lower()
            self.k.CloseHandle(h)
        if len(self.cache) > 800:
            self.cache.clear()
        self.cache[pid] = exe
        return exe


_win = None


def winapi():
    global _win
    if _win is None:
        _win = _Win()
    return _win


def enum_windows():
    """Alt+Tab listesine benzer pencere listesi ve ön plandaki pencere.
    Dönüş: ([{'hwnd','title','exe'}], foreground_hwnd)"""
    w = winapi()
    ct = w.ct
    out, buf, cloaked = [], ct.create_unicode_buffer(512), w.wt.DWORD()
    me = os.getpid()

    def cb(hwnd, lparam):
        try:
            u = w.u
            if not u.IsWindowVisible(hwnd):
                return True
            ex = u.GetWindowLongW(hwnd, -20)             # GWL_EXSTYLE
            if (ex & 0x80) and not (ex & 0x40000):       # TOOLWINDOW (APPWINDOW değilse)
                return True
            if u.GetWindow(hwnd, 4) and not (ex & 0x40000):   # sahibi olan pencere
                return True
            if u.GetWindowTextW(hwnd, buf, 512) <= 0:
                return True
            if w.d.DwmGetWindowAttribute(hwnd, 14, ct.byref(cloaked), 4) == 0 and cloaked.value:
                return True                              # gizli (askıdaki UWP) pencere
            pid = w.wt.DWORD()
            u.GetWindowThreadProcessId(hwnd, ct.byref(pid))
            if pid.value == me:
                return True
            exe = w.exe_of_pid(pid.value)
            title = buf.value
            if exe.endswith("\\explorer.exe") and title == "Program Manager":
                return True
            out.append({"hwnd": hwnd, "title": title, "exe": exe})
        except Exception:
            pass
        return True

    w.u.EnumWindows(w.PROC(cb), 0)
    return out, (w.u.GetForegroundWindow() or 0)


def show_window(hwnd, cmd):
    """ShowWindow yönetici (yüksek integrity) pencerede UIPI'ye takılır; WM_SYSCOMMAND geçiyor."""
    u = winapi().u
    if not u.ShowWindow(hwnd, cmd):
        u.PostMessageW(hwnd, 0x0112, {6: 0xF020, 9: 0xF120, 3: 0xF030}.get(cmd, 0), 0)


def activate_window(hwnd):
    """Ön plandaysa küçült, değilse geri yükleyip öne getir (görev çubuğu davranışı)."""
    try:
        w = winapi()
        u = w.u
        if hwnd == u.GetForegroundWindow() and not u.IsIconic(hwnd):
            show_window(hwnd, 6)                     # SW_MINIMIZE
            return
        if u.IsIconic(hwnd):
            show_window(hwnd, 9)                     # SW_RESTORE
        if not u.SetForegroundWindow(hwnd):              # engellenirse Alt hilesi
            u.keybd_event(0x12, 0, 0, 0)
            u.keybd_event(0x12, 0, 2, 0)
            u.SetForegroundWindow(hwnd)
    except Exception:
        pass


def close_window(hwnd):
    try:
        u = winapi().u
        if not u.PostMessageW(hwnd, 0x10, 0, 0):     # WM_CLOSE
            u.PostMessageW(hwnd, 0x0112, 0xF060, 0)  # SC_CLOSE (UIPI fallback)
    except Exception:
        pass


def _screen_dpr():
    return QApplication.primaryScreen().devicePixelRatio()


def window_rect(hwnd):
    try:
        import ctypes

        class R(ctypes.Structure):
            _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long),
                        ("r", ctypes.c_long), ("b", ctypes.c_long)]
        r = R()
        u = ctypes.windll.user32
        u.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        if not u.GetWindowRect(hwnd, ctypes.byref(r)):
            return None
        d = _screen_dpr()
        return QRectF(r.l / d, r.t / d, (r.r - r.l) / d, (r.b - r.t) / d)
    except Exception:
        return None


def normal_rect(hwnd):
    """Küçültülmüş pencerenin geri yükleme hedefi (GetWindowPlacement)."""
    try:
        import ctypes

        class WP(ctypes.Structure):
            _fields_ = [("length", ctypes.c_uint), ("flags", ctypes.c_uint),
                        ("showCmd", ctypes.c_uint),
                        ("minx", ctypes.c_long), ("miny", ctypes.c_long),
                        ("maxx", ctypes.c_long), ("maxy", ctypes.c_long),
                        ("l", ctypes.c_long), ("t", ctypes.c_long),
                        ("r", ctypes.c_long), ("b", ctypes.c_long)]
        wp = WP()
        wp.length = ctypes.sizeof(WP)
        ctypes.windll.user32.GetWindowPlacement.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        if not ctypes.windll.user32.GetWindowPlacement(hwnd, ctypes.byref(wp)):
            return None
        d = _screen_dpr()
        return QRectF(wp.l / d, wp.t / d, (wp.r - wp.l) / d, (wp.b - wp.t) / d)
    except Exception:
        return None


def grab_window(hwnd):
    """PrintWindow(PW_RENDERFULLCONTENT) ile pencere yakalama; başarısız/siyahsa None."""
    try:
        import ctypes
        u, g = ctypes.windll.user32, ctypes.windll.gdi32

        class R(ctypes.Structure):
            _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long),
                        ("r", ctypes.c_long), ("b", ctypes.c_long)]

        class BMI(ctypes.Structure):
            _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_long),
                        ("biHeight", ctypes.c_long), ("biPlanes", ctypes.c_uint16),
                        ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                        ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_long),
                        ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", ctypes.c_uint32),
                        ("biClrImportant", ctypes.c_uint32)]
        r = R()
        u.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        if not u.GetWindowRect(hwnd, ctypes.byref(r)):
            return None
        wd, ht = r.r - r.l, r.b - r.t
        if not (0 < wd <= 6000 and 0 < ht <= 6000):
            return None
        # 64-bit handle'lar c_int ile kesilirse DC/Bitmap geçersiz olur
        u.GetWindowDC.argtypes = [ctypes.c_void_p]
        u.GetWindowDC.restype = ctypes.c_void_p
        u.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        u.PrintWindow.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
        g.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
        g.CreateCompatibleDC.restype = ctypes.c_void_p
        g.CreateCompatibleBitmap.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        g.CreateCompatibleBitmap.restype = ctypes.c_void_p
        g.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        g.SelectObject.restype = ctypes.c_void_p
        g.DeleteObject.argtypes = [ctypes.c_void_p]
        g.DeleteDC.argtypes = [ctypes.c_void_p]
        g.GetDIBits.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint,
                                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
        hdc = u.GetWindowDC(hwnd)
        if not hdc:
            return None
        mdc = g.CreateCompatibleDC(hdc)
        bmp = g.CreateCompatibleBitmap(hdc, wd, ht)
        old = g.SelectObject(mdc, bmp)
        ok = u.PrintWindow(hwnd, mdc, 2)
        bmi = BMI()
        bmi.biSize = ctypes.sizeof(BMI)
        bmi.biWidth, bmi.biHeight = wd, -ht
        bmi.biPlanes, bmi.biBitCount, bmi.biCompression = 1, 32, 0
        buf = ctypes.create_string_buffer(wd * ht * 4)
        lines = g.GetDIBits(mdc, bmp, 0, ht, buf, ctypes.byref(bmi), 0)
        g.SelectObject(mdc, old)
        g.DeleteObject(bmp)
        g.DeleteDC(mdc)
        u.ReleaseDC(hwnd, hdc)
        if not ok or lines != ht:
            return None
        img = QImage(buf.raw, wd, ht, wd * 4, QImage.Format_ARGB32).convertToFormat(QImage.Format_RGB32)
        pts = [(wd // 2, ht // 2), (wd // 4, ht // 4), (wd * 3 // 4, ht * 3 // 4)]
        if all(qGray(img.pixel(x, y)) < 10 for x, y in pts):
            return None
        return img
    except Exception:
        return None


def _ca():
    """Core Audio COM yardımcıları: (ctypes, wintypes, PTR, ole32, guid, vcall)."""
    import ctypes
    from ctypes import wintypes
    PTR = ctypes.c_void_p
    ole32 = ctypes.windll.ole32

    class GUID(ctypes.Structure):
        _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD),
                    ("d", ctypes.c_ubyte * 8)]

    ole32.CLSIDFromString.argtypes = [wintypes.LPCWSTR, PTR]
    ole32.CoCreateInstance.argtypes = [PTR, PTR, wintypes.DWORD, PTR, PTR]
    ole32.CoCreateInstance.restype = ctypes.c_long
    ole32.CoTaskMemFree.argtypes = [PTR]
    if not getattr(_ca, "_coinited", False):
        ole32.CoInitializeEx(None, 2)
        _ca._coinited = True

    def guid(s):
        g = GUID()
        ole32.CLSIDFromString(s, ctypes.byref(g))
        return g

    def vcall(obj, idx, argtypes, *args):
        vt = PTR.from_address(obj).value
        fn = PTR.from_address(vt + idx * ctypes.sizeof(PTR)).value
        return ctypes.WINFUNCTYPE(ctypes.c_long, PTR, *argtypes)(fn)(obj, *args)

    return ctypes, wintypes, PTR, ole32, guid, vcall


def _ca_enum(guid, vcall, ole32, ctypes, PTR):
    enum = PTR()
    clsid = guid("{BCDE0395-E52F-467C-8E3D-C4579291692E}")    # MMDeviceEnumerator
    iid = guid("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
    if ole32.CoCreateInstance(ctypes.byref(clsid), None, 23, ctypes.byref(iid),
                              ctypes.byref(enum)) < 0:
        return None
    return enum


def _ca_release(vcall, *objs):
    for obj in objs:
        try:
            if obj.value:
                vcall(obj.value, 2, [])
        except Exception:
            pass


def audio_endpoints(flow=0):
    """Aktif ses aygıtları: [{'id','name','default'}]; flow 0=çıkış 1=giriş."""
    ctypes, wt, PTR, ole32, guid, vcall = _ca()
    enum = coll = dev = store = defdev = None
    out = []
    try:
        enum = _ca_enum(guid, vcall, ole32, ctypes, PTR)
        if enum is None:
            return out
        defdev, defid = PTR(), PTR()
        default_id = ""
        if vcall(enum.value, 4, [wt.UINT, wt.UINT, PTR], flow, 1, ctypes.byref(defdev)) >= 0:
            if vcall(defdev.value, 5, [PTR], ctypes.byref(defid)) >= 0 and defid.value:
                default_id = wt.LPCWSTR(defid.value).value or ""
                ctypes.windll.ole32.CoTaskMemFree(defid)
        coll = PTR()
        if vcall(enum.value, 3, [wt.UINT, wt.DWORD, PTR], flow, 1, ctypes.byref(coll)) < 0:
            return out
        n = wt.UINT()
        vcall(coll.value, 3, [PTR], ctypes.byref(n))
        pkey = guid("{a45c254e-df1c-4efd-8020-67d146a850e0}")   # PKEY_Device_FriendlyName
        import struct
        pk = ctypes.create_string_buffer(struct.pack("<IHH8sI", pkey.a, pkey.b, pkey.c,
                                                     bytes(pkey.d), 14))
        for i in range(n.value):
            dev, store = PTR(), PTR()
            if vcall(coll.value, 4, [wt.UINT, PTR], i, ctypes.byref(dev)) < 0:
                continue
            did, name = PTR(), ""
            if vcall(dev.value, 5, [PTR], ctypes.byref(did)) >= 0 and did.value:
                idstr = wt.LPCWSTR(did.value).value or ""
                ctypes.windll.ole32.CoTaskMemFree(did)
            else:
                idstr = ""
            if vcall(dev.value, 4, [wt.DWORD, PTR], 0, ctypes.byref(store)) >= 0:
                var = ctypes.create_string_buffer(24)
                if vcall(store.value, 5, [PTR, PTR], pk, var) >= 0:
                    vt = struct.unpack_from("<H", var.raw, 0)[0]
                    if vt == 31:                                   # VT_LPWSTR
                        p = struct.unpack_from("<Q", var.raw, 8)[0]
                        if p:
                            name = wt.LPCWSTR(p).value or ""
                            ctypes.windll.ole32.CoTaskMemFree(p)
            out.append({"id": idstr, "name": name or idstr, "default": idstr == default_id})
            _ca_release(vcall, store, dev)
            store = dev = None
        return out
    except Exception:
        return out
    finally:
        _ca_release(vcall, store, dev, coll, defdev, enum)


def set_default_endpoint(dev_id, flow=0):
    """Varsayılan ses aygıtını değiştirir (IPolicyConfig, tüm roller)."""
    ctypes, wt, PTR, ole32, guid, vcall = _ca()
    pol = PTR()
    try:
        clsid = guid("{870af99c-171d-4f9e-af0d-e63df40c2BC9}")    # CPolicyConfigClient
        iid = guid("{f8679f50-850a-41cf-9c72-430f290290c8}")      # IPolicyConfig
        if ole32.CoCreateInstance(ctypes.byref(clsid), None, 23, ctypes.byref(iid),
                                  ctypes.byref(pol)) < 0:
            return False
        ok = True
        for role in (0, 1, 2):
            if vcall(pol.value, 13, [wt.LPCWSTR, wt.UINT], dev_id, role) < 0:
                ok = False
        return ok
    except Exception:
        return False
    finally:
        _ca_release(vcall, pol)


def endpoint_volume(flow=0, set_pct=None, set_mute=None):
    """Varsayılan aygıtın sesi: (yüzde, sessiz mi); set_pct/set_mute ile yazılır."""
    ctypes, wt, PTR, ole32, guid, vcall = _ca()
    enum = dev = vol = None
    try:
        enum = _ca_enum(guid, vcall, ole32, ctypes, PTR)
        if enum is None:
            return None
        dev, vol = PTR(), PTR()
        if vcall(enum.value, 4, [wt.UINT, wt.UINT, PTR], flow, 1, ctypes.byref(dev)) < 0:
            return None
        iid_vol = guid("{5CDF2C82-841E-4546-9722-0CF74078229A}")  # IAudioEndpointVolume
        if vcall(dev.value, 3, [PTR, wt.DWORD, PTR, PTR],
                 ctypes.byref(iid_vol), 23, None, ctypes.byref(vol)) < 0:
            return None
        if set_pct is not None:
            vcall(vol.value, 7, [ctypes.c_float, PTR], max(0.0, min(1.0, set_pct / 100.0)), None)
        if set_mute is not None:
            vcall(vol.value, 14, [wt.BOOL, PTR], 1 if set_mute else 0, None)
        level, mute = ctypes.c_float(), wt.BOOL()
        vcall(vol.value, 9, [PTR], ctypes.byref(level))            # GetMasterVolumeLevelScalar
        vcall(vol.value, 15, [PTR], ctypes.byref(mute))            # GetMute
        return round(level.value * 100), bool(mute.value)
    except Exception:
        return None
    finally:
        _ca_release(vcall, vol, dev, enum)


def audio_state():
    """Varsayılan çıkış aygıtı: (ses yüzdesi, sessiz mi) ya da None."""
    return endpoint_volume(0)


def battery_status():
    """(yüzde, şarjda mı) ya da None (pil yoksa)."""
    try:
        import ctypes

        class SPS(ctypes.Structure):
            _fields_ = [("ac", ctypes.c_ubyte), ("flag", ctypes.c_ubyte), ("pct", ctypes.c_ubyte),
                        ("sys", ctypes.c_ubyte), ("life", ctypes.c_ulong), ("full", ctypes.c_ulong)]
        s = SPS()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s)):
            return None
        if s.flag & 128 or s.pct == 255:
            return None
        return int(s.pct), s.ac == 1
    except Exception:
        return None


def appbar_apply(hwnd, rect, enable):
    """Ekranın üstünde yer ayırır (AppBar): büyütülmüş pencereler dock'un altından başlar.
    rect = (sol, üst, sağ, alt) piksel; enable=False ise ayrılan alanı serbest bırakır."""
    try:
        import ctypes
        from ctypes import wintypes
        PTR = ctypes.c_void_p

        class APPBARDATA(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", PTR), ("uCallbackMessage", wintypes.UINT),
                        ("uEdge", wintypes.UINT), ("rc", wintypes.RECT), ("lParam", PTR)]
        sh = ctypes.windll.shell32
        sh.SHAppBarMessage.argtypes = [wintypes.DWORD, PTR]
        sh.SHAppBarMessage.restype = PTR
        abd = APPBARDATA()
        abd.cbSize = ctypes.sizeof(abd)
        abd.hWnd = hwnd
        if not enable:
            sh.SHAppBarMessage(1, ctypes.byref(abd))          # ABM_REMOVE
            return
        abd.uCallbackMessage = 0x8000 + 77
        sh.SHAppBarMessage(0, ctypes.byref(abd))              # ABM_NEW (zaten kayıtlıysa zararsız)
        abd.uEdge = 1                                         # ABE_TOP
        abd.rc.left, abd.rc.top, abd.rc.right, abd.rc.bottom = rect
        sh.SHAppBarMessage(2, ctypes.byref(abd))              # ABM_QUERYPOS
        abd.rc.bottom = abd.rc.top + (rect[3] - rect[1])
        sh.SHAppBarMessage(3, ctypes.byref(abd))              # ABM_SETPOS
    except Exception:
        pass


def art_colors(pm):
    """Kapak görselinden gradyan için iki doygun renk (beyaz metin okunur kalsın diye koyu)."""
    if pm is None or pm.isNull():
        return QColor(64, 68, 88), QColor(30, 32, 44)
    img = pm.toImage().scaled(8, 8, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)

    def avg(x0, x1):
        r = g = b = n = 0
        for y in range(8):
            for x in range(x0, x1):
                c = img.pixelColor(x, y)
                r += c.red()
                g += c.green()
                b += c.blue()
                n += 1
        return QColor(r // n, g // n, b // n)

    def rich(c):
        h, s, l, _ = c.getHsl()
        return QColor.fromHsl(h, max(110, s), max(34, min(92, l)))
    return rich(avg(0, 4)), rich(avg(4, 8))


def draw_media_btn(p, kind, r, fg):
    cx, cy, s = r.center().x(), r.center().y(), r.width() * 0.22
    p.setPen(Qt.NoPen)
    p.setBrush(fg)
    if kind == "play":
        p.drawPolygon(QPolygonF([QPointF(cx - s * 0.8, cy - s * 1.2), QPointF(cx - s * 0.8, cy + s * 1.2),
                                 QPointF(cx + s * 1.2, cy)]))
    elif kind == "pause":
        p.drawRoundedRect(QRectF(cx - s * 0.95, cy - s * 1.1, s * 0.7, s * 2.2), 1, 1)
        p.drawRoundedRect(QRectF(cx + s * 0.25, cy - s * 1.1, s * 0.7, s * 2.2), 1, 1)
    elif kind == "prev":
        p.drawRect(QRectF(cx - s * 1.1, cy - s, s * 0.3, s * 2))
        p.drawPolygon(QPolygonF([QPointF(cx + s * 1.1, cy - s), QPointF(cx + s * 1.1, cy + s),
                                 QPointF(cx - s * 0.6, cy)]))
    else:
        p.drawRect(QRectF(cx + s * 0.8, cy - s, s * 0.3, s * 2))
        p.drawPolygon(QPolygonF([QPointF(cx - s * 1.1, cy - s), QPointF(cx - s * 1.1, cy + s),
                                 QPointF(cx + s * 0.6, cy)]))

# ======================================================================
#  Dock
# ======================================================================
class Dock(QWidget):
    def __init__(self, cfg):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus)
        self.cfg = cfg
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.lyrics = []
        self.lyrics_key = None
        self.setAcceptDrops(True)

        self.gear_pix = make_gear_pix()
        self.sysstats = SysStats()
        self.sens = SensorReader()
        self.watcher = MediaWatcher()
        self.ipix, self.iexe, self.item_hw = [], [], []
        self.cells, self.scales, self.targets = [], [], []
        self.item_off = 0
        self.win_groups, self.win_order, self.win_titles = [], [], {}
        self.pix_cache = {}
        self.fg_hwnd = 0
        self._win_sig = None
        self._win_keys = None
        self.cpu_pct = self.ram_pct = None
        self.vol = self.bat = None
        self.clock_time = self.clock_date = ""
        self.media_info = {"has": False}
        self.media_pix = None
        self._media_key = None
        self._sens_sig = None
        self._avail_sig = None
        self._appbar_h = None
        self.btn_press = None
        self.tick = 0
        self.gear_on = False
        self.sys_dark = system_is_dark()
        self.mouse_x = self.mouse_y = None
        self.hover = -1
        self.drop_idx = -1
        self.pressed = -1
        self.press_x = self.press_y = 0.0
        self.dragged = False
        self.drag_out = False
        self.bounce_idx = -1
        self.bounce_start = 0.0
        self.shown = True
        self.tab_mode = False
        self.menu_open = False
        self.settings_dlg = None
        self.info_x = self.div_x = 0.0
        self.info_w = 0
        self.base = 28
        self.maxs = 1.3
        self.W = self.H = 100
        self.sfont = self.tfont = self.font()

        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.step)

        self.hide_timer = QTimer(self)
        self.hide_timer.setSingleShot(True)
        self.hide_timer.setInterval(500)
        self.hide_timer.timeout.connect(lambda: self.slide(False))

        self.anim = QPropertyAnimation(self, b"pos", self)
        self.anim.setDuration(170)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.finished.connect(self._anim_done)

        # pencereler, bilgi alanı, saat, tema: 1 sn'de bir (sadece dock görünürken)
        self.poll_timer = QTimer(self)
        self.poll_timer.setInterval(1000)
        self.poll_timer.timeout.connect(self.poll)
        self.poll_timer.start()

        self.balloon = None
        self.fx_cache = {}
        self.balloon_show = QTimer(self)
        self.balloon_show.setSingleShot(True)
        self.balloon_show.setInterval(120)
        self.balloon_show.timeout.connect(self.show_balloon)
        self.balloon_hide = QTimer(self)
        self.balloon_hide.setSingleShot(True)
        self.balloon_hide.setInterval(300)
        self.balloon_hide.timeout.connect(self.hide_balloon)

        self.panel = None
        self.notch = None
        self.module_bar = None
        self._tray_hidden = False
        self._tray_warned = False
        self._wa_saved = None
        self._wa_custom = False
        self.tb_blocks = []
        self.tb_bigfont = QFont(self.font())
        self.tb_bigfont.setPointSizeF(11.5)
        self.panel_hide = QTimer(self)
        self.panel_hide.setSingleShot(True)
        self.panel_hide.setInterval(350)
        self.panel_hide.timeout.connect(self.hide_panel)

        self.reload()

    # ---------- veri ----------
    @property
    def items(self):
        return self.cfg["items"]

    def item_idx(self, ci):
        ip = ci - self.item_off
        if 0 <= ci < len(self.cells) and self.cells[ci]["t"] == "item" and 0 <= ip < len(self.items):
            return ip
        return -1

    def reload(self):
        """Sabitlenmiş öğeleri ve tüm yerleşimi baştan kurar."""
        self.hide_balloon()
        self.hide_panel()
        c = self.cfg
        self.ipix = [load_pix(it["path"]) for it in self.items]
        self.iexe = [exe_of(it["path"]) for it in self.items]
        self.item_hw = [[] for _ in self.items]
        self.gear_on = c["gear_mode"] == "always"
        self._win_sig = None
        self._win_keys = None
        self._ready = False
        self.build_cells()
        self.poll_sys(force=True)
        self.relayout()
        self._ready = True
        self.poll_windows(force=True)
        self.sync_services()
        self.update_appbar(force=True)
        self.update()

    def build_cells(self):
        c = self.cfg
        groups = []
        if c["show_quick"]:
            groups.append([{"t": "quick", "id": k, "name": n} for k, n in QUICK])
        item_gi = len(groups)
        groups.append([{"t": "item", "name": it["name"], "pix": self.ipix[i],
                        "hw": self.item_hw[i] if i < len(self.item_hw) else []}
                       for i, it in enumerate(self.items)])
        wins = []
        if c["show_windows"]:
            for g in self.win_groups:
                pm = self.pix_cache.get(g["exe"])
                if pm is None:
                    pm = self.pix_cache[g["exe"]] = load_pix(g["exe"])
                wins.append({"t": "win", "key": g["key"], "name": g["name"], "pix": pm,
                             "hw": g["hw"], "exe": g["exe"]})
        groups.append(wins)
        if self.gear_on:
            groups.append([{"t": "gear", "name": "Ayarlar", "pix": self.gear_pix}])
        cells, self.item_off = [], 0
        for gi, g in enumerate(groups):
            if not g:
                continue
            if cells:
                cells.append({"t": "sep"})
            if gi == item_gi:
                self.item_off = len(cells)
            cells.extend(g)
        self.cells = cells
        self.scales = [1.0] * len(cells)
        self.targets = [1.0] * len(cells)

    def set_gear(self, on):
        """gear_mode == 'hover': çark sadece fare dock'un üstündeyken görünür."""
        if on == self.gear_on:
            return
        self.gear_on = on
        self.build_cells()
        self.update()

    # ---------- yerleşim ----------
    def _apply_base(self, b):
        self.base = b
        self.pad = max(4, b // 7)
        self.gap = max(3, b // 9)
        self.px = self.pad + 6
        self.sepw = 9
        self.div = 14
        self.iblock_gap = 14
        self.amp = b * 0.3
        self.compute_info_metrics()

    def compute_info_metrics(self):
        c = self.cfg
        self.sfont = QFont(self.font())
        self.sfont.setPointSizeF(8.5)
        self.tfont = QFont(self.sfont)
        self.tfont.setBold(True)
        fm, fmb = QFontMetrics(self.sfont), QFontMetrics(self.tfont)
        self.art_s = int(self.base * 0.78)
        self.tb_bigfont = QFont(self.tfont)
        self.tb_bigfont.setPointSizeF(11.5)
        if self.taskbar_mode():
            self.media_w = 0
            self.stats_w = 0
            self.vol_w = 0
            self.bat_w = 0
            self.clock_w = (max(fmb.horizontalAdvance("00:00"), fm.horizontalAdvance("00 Mmm Mmm")) + 6) \
                if c["show_clock"] else 0
            self.info_w = self.clock_w
            return
        has_media = c["show_media"] and self.media_info.get("has")
        if has_media and c.get("dock_style", "tiles") == "tiles":
            tw = max(96, min(150, fmb.horizontalAdvance(self.media_info.get("title") or "") + 6))
            self.media_w = int(self.art_s + 8 + tw + 10)
        else:
            self.media_w = self.art_s if has_media else 0
        segs = []
        if c["show_cpu"]:
            segs.append("CPU 100%")
        if c["show_ram"]:
            segs.append("RAM 100%")
        if c["show_temp"] and self.sens.temp is not None:
            segs.append("100 °C")
        if c["show_fan"] and self.sens.fan is not None:
            segs.append("9999 rpm")
        self.stats_w = (fm.horizontalAdvance("   ".join(segs)) + 4) if segs else 0
        self.vol_w = (fm.horizontalAdvance("Ses kapalı") + 4) if (c["show_volume"] and self.vol is not None) else 0
        self.bat_w = (fm.horizontalAdvance("Pil 100% ⚡") + 4) if (c["show_battery"] and self.bat is not None) else 0
        self.clock_w = (max(fmb.horizontalAdvance("00:00"), fm.horizontalAdvance("00 Mmm Mmm")) + 6) \
            if c["show_clock"] else 0
        ws = [w for _, w in self.info_blocks()]
        self.info_w = (sum(ws) + self.iblock_gap * (len(ws) - 1)) if ws else 0

    def info_blocks(self):
        return [(k, w) for k, w in (("media", self.media_w), ("stats", self.stats_w),
                                    ("vol", self.vol_w), ("bat", self.bat_w),
                                    ("clock", self.clock_w)) if w]

    def relayout(self):
        """Pencere boyutunu ve ikon boyutunu hesaplar; ekrana sığmazsa ikonları küçültür."""
        cfgb = int(self.cfg["icon_size"])
        self.maxs = float(self.cfg["max_scale"])
        if self.taskbar_mode():
            self.maxs = 1.0                     # görev çubuğunda büyütme yok (pencere tam bar boyu)
        g = QApplication.primaryScreen().geometry()
        extra_gear = 1 if (self.cfg["gear_mode"] == "hover" and not self.gear_on) else 0
        n_ic = sum(1 for k in self.cells if k["t"] != "sep") + extra_gear
        n_sep = sum(1 for k in self.cells if k["t"] == "sep")
        self._apply_base(cfgb)
        if n_ic:
            fixed = (self.div + self.info_w if self.info_w else 0) + 2 * self.px + n_sep * (self.sepw + self.gap)
            if self.taskbar_mode():
                avail = g.width() - 300 - self.info_w
            else:
                avail = g.width() * 0.88 - fixed
            per = int(avail / n_ic - self.gap)
            if per < cfgb:
                self._apply_base(max(18, per))
        n = len(self.cells) + extra_gear
        n_sep_total = n_sep
        n_icons = n - n_sep_total
        icons_w = (n_icons * self.base + n_sep_total * self.sepw + max(0, n - 1) * self.gap) if n else 0
        if n and self.info_w:
            self.rest_bar_w = icons_w + self.div + self.info_w + 2 * self.px
        elif n:
            self.rest_bar_w = icons_w + 2 * self.px
        elif self.info_w:
            self.rest_bar_w = self.info_w + 2 * self.px
        else:
            self.rest_bar_w = 200
        extra = int(self.base * (self.maxs - 1) * 2.2) + self.pad + 4
        if self.taskbar_mode():
            self.W = int(g.width())
            self.H = int(2 * self.pad + self.base)
        else:
            self.W = int(self.rest_bar_w + 2 * extra)
            self.H = int(TOP + 2 * self.pad + self.base * self.maxs + LABEL_ZONE)
        self.rest_bar_h = 2 * self.pad + self.base
        self.resize(self.W, self.H)
        self.reposition()
        self.update_appbar()


    def at_bottom(self):
        return bool(self.cfg.get("ui_mode", "notch") == "notch" and self.cfg.get("notch_dock", True))

    def taskbar_mode(self):
        """Windows görev çubuğunun yerine geçen tam genişlik görev çubuğu modu."""
        return bool(self.at_bottom() and self.cfg.get("taskbar_replace", True))

    def bar_top(self):
        if self.at_bottom():
            if self.taskbar_mode():
                return self.height() - (2 * self.pad + self.base)
            return self.height() - TOP - (2 * self.pad + self.base)
        return TOP

    def popup_pos(self, x, bar, h):
        y = bar.top() - h - 6 if self.at_bottom() else bar.bottom() + 6
        return self.mapToGlobal(QPoint(int(x), int(y)))

    def layout_rects(self):
        n = len(self.cells)
        sizes = [self.sepw if self.cells[i]["t"] == "sep" else self.base * self.scales[i]
                 for i in range(n)]
        icon_w = (sum(sizes) + self.gap * (n - 1)) if n else 0
        if self.taskbar_mode():
            bar = QRectF(0, self.bar_top(), self.W, 2 * self.pad + self.base)
            x = bar.left() + 14
            rects = []
            for i in range(n):
                s = sizes[i]
                h_ic = self.base if self.cells[i]["t"] == "sep" else s
                y_ic = self.bar_top() + self.pad + (self.base - h_ic)
                rects.append(QRectF(x, y_ic, s, h_ic))
                x += s + self.gap
            self.info_x = bar.right() - 14 - self.info_w
            self.div_x = self.info_x - 10
            self.tb_blocks = self._tb_blocks()
            return bar, rects
        info = self.info_w
        if n and info:
            bar_w = icon_w + self.div + info + 2 * self.px
        elif n:
            bar_w = icon_w + 2 * self.px
        elif info:
            bar_w = info + 2 * self.px
        else:
            bar_w = 200.0
        # zemin sabit yükseklik; büyüyen ikonlar barın altına taşar (macOS'un üst dock aynası)
        bar = QRectF((self.W - bar_w) / 2, self.bar_top(), bar_w, 2 * self.pad + self.base)
        x, rects = bar.left() + self.px, []
        for i in range(n):
            s = sizes[i]
            h_ic = self.base if self.cells[i]["t"] == "sep" else s
            y_ic = self.bar_top() + self.pad + (self.base - h_ic if self.at_bottom() else 0)
            rects.append(QRectF(x, y_ic, s, h_ic))
            x += s + self.gap
        self.info_x = (bar.left() + self.px + icon_w + self.div) if n else bar.left() + self.px
        self.div_x = bar.left() + self.px + icon_w + self.div / 2
        return bar, rects

    def _tb_blocks(self):
        """Görev çubuğu modundaki CPU/RAM blokları: (anahtar, etiket, yüzde, renk, dikdörtgen)."""
        keys = []
        if self.cfg.get("show_cpu", True):
            keys.append(("cpu", "CPU", self.cpu_pct, "#38bdf8"))
        if self.cfg.get("show_ram", True):
            keys.append(("ram", "RAM", self.ram_pct, "#a78bfa"))
        bw, gap = 92.0, 10.0
        total = len(keys) * bw + max(0, len(keys) - 1) * gap
        x0 = self.info_x - 22 - total
        y0 = self.bar_top() + 1
        return [k + (QRectF(x0 + i * (bw + gap), y0, bw, 2 * self.pad + self.base - 2),)
                for i, k in enumerate(keys)]

    def draw_tb_stats(self, p, fg):
        """Görev çubuğu modunda CPU/RAM bloklarını çizer (görseldeki gibi)."""
        for _key, label, pct, color, r in getattr(self, "tb_blocks", []):
            draw_stat_block(p, r, label, pct, color, fg, self.sfont, self.tb_bigfont)

    def rest_centers(self):
        n = len(self.cells)
        cy = self.bar_top() + self.pad + self.base / 2
        if self.taskbar_mode():
            x = 14.0
            out = []
            for k in self.cells:
                w = self.sepw if k["t"] == "sep" else self.base
                out.append((x + w / 2, cy))
                x += w + self.gap
            return out
        icons_w = sum(self.sepw if k["t"] == "sep" else self.base for k in self.cells) \
            + self.gap * max(0, n - 1)
        total = icons_w + ((self.div + self.info_w) if (n and self.info_w) else self.info_w) + 2 * self.px
        if not n and not self.info_w:
            total = 200
        x = (self.W - total) / 2 + self.px
        cy = self.bar_top() + self.pad + self.base / 2
        out = []
        for k in self.cells:
            w = self.sepw if k["t"] == "sep" else self.base
            out.append((x + w / 2, cy))
            x += w + self.gap
        return out

    def index_at(self, pos):
        _, rects = self.layout_rects()
        for i, r in enumerate(rects):
            if self.cells[i]["t"] == "sep":
                continue
            if r.adjusted(-self.gap / 2, -self.pad, self.gap / 2, self.pad).contains(pos):
                return i
        return -1

    def info_parts(self):
        self.layout_rects()
        parts, x = {}, self.info_x
        y, h = self.bar_top() + self.pad, self.base
        for key, w in self.info_blocks():
            parts[key] = QRectF(x, y, w, h)
            x += w + self.iblock_gap
        if "media" in parts:
            m = parts["media"]
            if self.cfg.get("dock_style", "tiles") == "tiles":
                a = self.art_s
                parts["art"] = QRectF(m.left() + 4, m.top() + (h - a) / 2, a, a)
                tx = m.left() + 4 + a + 7
                tw = m.right() - 6 - tx
                btn = min(18.0, h * 0.5)
                bw = btn + 6
                x0 = tx + max(0.0, (tw - 3 * bw) / 2)
                for k, nm in enumerate(("prev", "play", "next")):
                    parts["btn_" + nm] = QRectF(x0 + k * bw, m.bottom() - btn - 1, btn, btn)
                parts["mtext"] = QRectF(tx, m.top() + 1, tw, h - btn - 3)
            else:
                parts["art"] = QRectF(m.left(), m.top() + (h - self.art_s) / 2, self.art_s, self.art_s)
        return parts

    def info_button_at(self, pos):
        parts = self.info_parts()
        if self.cfg.get("dock_style", "tiles") == "tiles":
            for nm in ("prev", "play", "next"):
                r = parts.get("btn_" + nm)
                if r and r.adjusted(-2, -2, 2, 2).contains(pos):
                    return nm
            if "media" in parts and parts["media"].contains(pos):
                return "media"
        if "vol" in parts and parts["vol"].contains(pos):
            return "vol"
        return None

    def media_rect(self):
        return self.info_parts().get("media")

    def update_balloon_hover(self, pos):
        if self.cfg.get("dock_style", "tiles") != "classic":
            return
        r = self.media_rect()
        if r and r.contains(pos):
            self.balloon_hide.stop()
            if not (self.balloon and self.balloon.isVisible()):
                self.balloon_show.start()
        else:
            self.balloon_show.stop()
            if self.balloon and self.balloon.isVisible() and not self.balloon.underMouse():
                self.balloon_hide.start()

    def show_balloon(self):
        if self.cfg.get("dock_style", "tiles") != "classic":
            return
        if not self.media_info.get("has") or not self.isVisible():
            return
        r = self.media_rect()
        if r is None:
            return
        if self.balloon is None:
            self.balloon = MediaBalloon(self)
        self.balloon.set_media(self.media_info, self.media_pix)
        bar, _ = self.layout_rects()
        self.balloon.place(self.popup_pos(r.center().x(), bar, self.balloon.height()))
        self.balloon.show()
        self.balloon.raise_()

    def hide_balloon(self):
        if self.balloon is not None:
            self.balloon.hide()

    def open_panel(self, anchor="vol"):
        if not self.isVisible():
            return
        if self.panel is None:
            self.panel = MediaPanel(self)
        parts = self.info_parts()
        r = parts.get("media") if anchor == "media" else parts.get("vol")
        bar, _ = self.layout_rects()
        ax = int(r.center().x()) if r else int(bar.center().x())
        self.panel.open_at(self.popup_pos(ax, bar, self.panel.height()))
        self.balloon_show.stop()
        self.hide_balloon()

    def hide_panel(self):
        if self.panel is not None:
            self.panel.hide()

    # ---------- periyodik kontrol ----------
    def poll(self):
        self.tick += 1
        if self.tick % 3 == 0:
            d = system_is_dark()
            if d != self.sys_dark:
                self.sys_dark = d
                self.update()
        notch_on = self.notch is not None and self.notch.isVisible()
        active = notch_on or (self.shown and self.isVisible())
        self.watcher.paused = not (active and self.cfg["show_media"])
        if not active:
            return
        self.poll_windows()
        self.poll_sys()
        self.sync_module_bar()
        self.sync_taskbar()

    def sync_module_bar(self):
        """2. görev çubuğunu (modül şeridi) göster/gizle ve konumlandır.

        Birinci bar (alt dock / görev çubuğu) kapalıyken de tek başına görünür;
        o durumda ekranın altına, Windows görev çubuğunun üstüne ortalanır."""
        try:
            want = bool(self.cfg.get("module_bar", True))
            if not want:
                if self.module_bar is not None and self.module_bar.isVisible():
                    self.module_bar.hide()
                return
            if self.module_bar is None:
                self.module_bar = ModuleBar(self)
            mb = self.module_bar
            g = QApplication.primaryScreen().geometry()
            x = g.x() + (g.width() - mb.width()) // 2
            if self.at_bottom() and self.isVisible():
                y = self.y() + int(self.bar_top()) - mb.height() - 10
            else:
                a = QApplication.primaryScreen().availableGeometry()
                y = a.y() + a.height() - mb.height() - 10
            mb.move(x, y)
            if not mb.isVisible():
                mb.show()
            mb.raise_()
            mb.update()
        except Exception:
            ducklog.log_exc("sync_module_bar")

    def sync_taskbar(self):
        """Görev çubuğu modu: Windows görev çubuğunu gizle, çalışma alanını ayarla."""
        try:
            want = self.taskbar_mode()
            if want:
                if win_tray_visible():
                    win_tray_set(False)
                if win_tray_visible() and not self._tray_warned:
                    ducklog.get_logger().warning(
                        "Windows görev çubuğu gizlenemedi; DuckDock'u yönetici olarak çalıştırmayı deneyin.")
                    self._tray_warned = True
                self._tray_hidden = True
                g = QApplication.primaryScreen().geometry()
                barh = 2 * self.pad + self.base
                want_wa = (g.x(), g.y(), g.x() + g.width(), g.y() + g.height() - barh)
                wa = win_work_area()
                if wa and tuple(wa) != tuple(want_wa):
                    if self._wa_saved is None and not self._wa_custom:
                        self._wa_saved = wa
                    win_set_work_area(want_wa)
                    self._wa_custom = True
            else:
                if self._tray_hidden:
                    win_tray_set(True)
                    self._tray_hidden = False
                if self._wa_custom:
                    wa = self._wa_saved or win_work_area()
                    if wa:
                        win_set_work_area(wa)
                    self._wa_custom = False
                    self._wa_saved = None
        except Exception:
            ducklog.log_exc("sync_taskbar")

    def restore_taskbar(self):
        """Çıkışta Windows görev çubuğunu ve çalışma alanını geri getir."""
        try:
            if self._tray_hidden:
                win_tray_set(True)
                self._tray_hidden = False
            if self._wa_custom:
                wa = self._wa_saved or win_work_area()
                if wa:
                    win_set_work_area(wa)
                self._wa_custom = False
                self._wa_saved = None
        except Exception:
            pass

    def sync_services(self):
        if self.cfg["show_media"]:
            self.watcher.start()
        else:
            self.watcher.stop()
        self._media_key = None
        self._sens_sig = None

    def poll_sys(self, force=False):
        c = self.cfg
        changed = False
        if c["show_clock"]:
            now, loc = QDateTime.currentDateTime(), QLocale.system()
            t, d = loc.toString(now, "HH:mm"), loc.toString(now, "d MMM ddd")
            if (t, d) != (self.clock_time, self.clock_date):
                self.clock_time, self.clock_date, changed = t, d, True
        if c["show_cpu"]:
            v = self.sysstats.cpu()
            if v is not None and v != self.cpu_pct:
                self.cpu_pct, changed = v, True
        if c["show_ram"]:
            v = self.sysstats.ram()
            if v is not None and v != self.ram_pct:
                self.ram_pct, changed = v, True
        if c["show_volume"] and (force or self.tick % 2 == 0):
            v = audio_state()
            if v != self.vol:
                self.vol, changed = v, True
        if c["show_battery"] and (force or self.tick % 10 == 0):
            b = battery_status()
            if b != self.bat:
                self.bat, changed = b, True
        if c["show_temp"] or c["show_fan"]:
            if force or self.tick % 3 == 0:
                self.sens.refresh(c["sensor_url"])
            sig = (self.sens.temp, self.sens.fan)
            if sig != self._sens_sig:
                self._sens_sig, changed = sig, True
        if c["show_media"]:
            info = self.watcher.info
            key = (info.get("has"), info.get("title"), info.get("artist"),
                   info.get("playing"), info.get("ver"), self.watcher.ok)
            if key != self._media_key:
                self._media_key = key
                self.media_info = info
                self.media_pix = None
                data = info.get("thumb")
                if data:
                    pm = QPixmap()
                    if pm.loadFromData(data) and not pm.isNull():
                        side = min(pm.width(), pm.height())
                        pm = pm.copy((pm.width() - side) // 2, (pm.height() - side) // 2, side, side)
                        self.media_pix = pm.scaled(96, 96, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
                if self.balloon and self.balloon.isVisible():
                    if info.get("has"):
                        self.balloon.set_media(info, self.media_pix)
                    else:
                        self.hide_balloon()
                if self.panel and self.panel.isVisible():
                    self.panel.set_sessions(self.watcher.sessions)
                changed = True
            elif info.get("has") and info.get("pos") != self.media_info.get("pos"):
                self.media_info = info
        avail = (self.sens.temp is not None, self.sens.fan is not None,
                 self.vol is not None, self.bat is not None,
                 bool(self.media_info.get("has")))
        if avail != self._avail_sig:
            self._avail_sig = avail
            if self._ready and not force:
                self.relayout()
                return
        if changed:
            self.update()

    def poll_windows(self, force=False):
        """Açık pencereleri okur: sabitlenmiş uygulamaların 'çalışıyor' durumu + sabitlenmemiş pencereler."""
        try:
            wins, fg = enum_windows()
        except Exception:
            return
        item_hw = [[] for _ in self.items]
        others, titles = {}, {}
        for w in wins:
            h, exe = w["hwnd"], w["exe"]
            titles[h] = w["title"]
            matched = False
            for i, ex in enumerate(self.iexe):
                if same_app(ex, exe):
                    item_hw[i].append(h)
                    matched = True
                    break
            if matched or not self.cfg["show_windows"] or not exe:
                continue
            uwp = exe.endswith("applicationframehost.exe")
            key = f"uwp:{h}" if uwp else exe
            g = others.setdefault(key, {"key": key, "exe": exe, "hw": [],
                                        "name": w["title"] if uwp else (Path(exe).stem or exe)})
            g["hw"].append(h)
        for k in list(others):                    # kararlı sıra: ilk görülme sırası
            if k not in self.win_order:
                self.win_order.append(k)
        self.win_order = [k for k in self.win_order if k in others]
        groups = [others[k] for k in self.win_order]
        keys = [g["key"] for g in groups]
        sig = (tuple(tuple(h) for h in item_hw), tuple((g["key"], tuple(g["hw"])) for g in groups), fg)
        if sig == self._win_sig and not force:
            return
        self._win_sig = sig
        self.fg_hwnd = fg
        self.win_titles = titles
        self.item_hw = item_hw
        self.win_groups = groups
        if keys != self._win_keys:
            self._win_keys = keys
            self.build_cells()
            self.relayout()
            if self.mouse_x is not None:
                self.update_targets(self.mouse_x, self.mouse_y or 0)
        else:
            for ci, c in enumerate(self.cells):
                if c["t"] == "item":
                    ip = ci - self.item_off
                    if 0 <= ip < len(item_hw):
                        c["hw"] = item_hw[ip]
                elif c["t"] == "win":
                    for g in groups:
                        if g["key"] == c["key"]:
                            c["hw"] = g["hw"]
        self.update()

    # ---------- tema ----------
    def colors(self):
        t = self.cfg["theme"]
        if t == "custom":
            base = QColor(self.cfg["color"])
        elif t == "light" or (t == "auto" and not self.sys_dark):
            base = QColor("#f3f3f3")
        else:
            base = QColor("#1e1e1e")
        return base, base.lightness() < 128

    # ---------- konum / gizleme / alan ayırma ----------
    def peek_h(self):
        return 16 if self.cfg.get("dock_style", "tiles") == "tiles" else TAB_H

    def target_pos(self, show):
        g = QApplication.primaryScreen().geometry()
        x = g.x() + (g.width() - self.width()) // 2
        if self.at_bottom():
            if self.taskbar_mode():
                return QPoint(g.x(), g.y() + g.height() - self.height())
            a = QApplication.primaryScreen().availableGeometry()
            return QPoint(x, a.y() + a.height() - self.height())
        y = g.y() if show else g.y() - (self.height() - self.peek_h())
        return QPoint(x, y)

    def reposition(self):
        self.move(self.target_pos(self.shown))
        self.sync_module_bar()

    def update_appbar(self, force=False):
        """'Ekranda yer ayır' açıksa üstte yer ayırır (otomatik gizleme açıkken ayrılmaz)."""
        want = bool(self.cfg["reserve_space"] and not self.cfg["autohide"]
                    and not (self.notch is not None and self.notch.isVisible()))
        try:
            hwnd = int(self.winId())
        except Exception:
            return
        if not want:
            if self._appbar_h is not None:
                appbar_apply(hwnd, (0, 0, 0, 0), False)
                self._appbar_h = None
            return
        scr = QApplication.primaryScreen()
        dpr = scr.devicePixelRatio()
        g = scr.geometry()
        h = int((TOP + self.rest_bar_h + 4) * dpr)
        if not force and h == self._appbar_h:
            return
        self._appbar_h = h
        left, top = int(g.x() * dpr), int(g.y() * dpr)
        appbar_apply(hwnd, (left, top, left + int(g.width() * dpr), top + h), True)

    def remove_appbar(self):
        try:
            if self._appbar_h is not None:
                appbar_apply(int(self.winId()), (0, 0, 0, 0), False)
                self._appbar_h = None
        except Exception:
            pass

    def slide(self, show):
        if not show and self.at_bottom():
            return
        if not show and (self.menu_open or self.settings_dlg is not None
                         or (self.balloon is not None and self.balloon.isVisible())
                         or (self.panel is not None and self.panel.isVisible())):
            return
        self.shown = show
        if show:
            self.tab_mode = False
        self.anim.stop()
        self.anim.setStartValue(self.pos())
        self.anim.setEndValue(self.target_pos(show))
        self.anim.start()
        self.update()

    def _anim_done(self):
        self.tab_mode = not self.shown
        self.update()

    def after_menu(self):
        if not self.underMouse():
            self.hover = -1
            if self.cfg["gear_mode"] == "hover":
                self.set_gear(False)
            if self.cfg["autohide"]:
                self.hide_timer.start()

    def enterEvent(self, e):
        self.hide_timer.stop()
        self.panel_hide.stop()
        if self.cfg["autohide"] and not self.shown:
            self.slide(True)
        if self.cfg["gear_mode"] == "hover":
            self.set_gear(True)

    def leaveEvent(self, e):
        self.balloon_show.stop()
        if self.balloon and self.balloon.isVisible():
            self.balloon_hide.start()
        if self.panel and self.panel.isVisible() and not self.panel.underMouse():
            self.panel_hide.start()
        self.mouse_x = self.mouse_y = None
        self.hover = -1
        self.targets = [1.0] * len(self.scales)
        self.timer.start()
        if self.menu_open:
            return
        if self.cfg["gear_mode"] == "hover":
            self.set_gear(False)
        if self.cfg["autohide"]:
            self.hide_timer.start()

    # ---------- animasyon ----------
    def update_targets(self, mx, my):
        sx = self.base * 1.5
        self.targets = [
            1.0 if k["t"] == "sep" else 1 + (self.maxs - 1) * math.exp(-((mx - cx) / sx) ** 2)
            for (cx, _), k in zip(self.rest_centers(), self.cells)]
        if not self.timer.isActive():
            self.timer.start()

    def step(self):
        done = True
        for i, t in enumerate(self.targets):
            d = t - self.scales[i]
            if abs(d) > 0.004:
                self.scales[i] += d * 0.35
                done = False
            else:
                self.scales[i] = t
        if self.bounce_idx >= 0:
            if time.monotonic() - self.bounce_start >= 0.7:
                self.bounce_idx = -1
            else:
                done = False
        self.update()
        if done:
            self.timer.stop()

    def bounce(self, ci):
        self.bounce_idx = ci
        self.bounce_start = time.monotonic()
        self.timer.start()

    def bounce_off(self, i):
        if i != self.bounce_idx:
            return 0.0
        t = (time.monotonic() - self.bounce_start) / 0.7
        if t >= 1:
            return 0.0
        return self.amp * abs(math.sin(math.pi * 2 * t)) * (1 - t)

    # ---------- çizim ----------
    def draw_quick(self, p, kind, r, fg):
        w = r.width()
        cx, cy = r.center().x(), r.center().y()
        pen = QPen(fg, max(1.4, w * 0.055))
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        if kind == "start":                                   # Windows logosu
            g, s = w * 0.05, w * 0.2
            x0, y0 = cx - s - g / 2, cy - s - g / 2
            p.setPen(Qt.NoPen)
            p.setBrush(fg)
            for dx in (0, s + g):
                for dy in (0, s + g):
                    p.drawRoundedRect(QRectF(x0 + dx, y0 + dy, s, s), 1.5, 1.5)
            return
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        if kind == "search":
            p.drawEllipse(QPointF(cx - w * 0.05, cy - w * 0.05), w * 0.2, w * 0.2)
            p.drawLine(QPointF(cx + w * 0.09, cy + w * 0.09), QPointF(cx + w * 0.27, cy + w * 0.27))
        elif kind == "taskview":
            p.drawRoundedRect(QRectF(cx - w * 0.3, cy - w * 0.25, w * 0.5, w * 0.36), 3, 3)
            p.drawRoundedRect(QRectF(cx - w * 0.2, cy - w * 0.1, w * 0.5, w * 0.36), 3, 3)
        else:                                                 # bildirim merkezi
            p.drawRoundedRect(QRectF(cx - w * 0.3, cy - w * 0.27, w * 0.6, w * 0.42), 4, 4)
            p.drawPolyline(QPolygonF([QPointF(cx - w * 0.12, cy + w * 0.15),
                                      QPointF(cx - w * 0.12, cy + w * 0.28),
                                      QPointF(cx + w * 0.02, cy + w * 0.15)]))

    def stats_segments(self):
        c, segs = self.cfg, []
        if c["show_cpu"] and self.cpu_pct is not None:
            segs.append(f"CPU {self.cpu_pct}%")
        if c["show_ram"] and self.ram_pct is not None:
            segs.append(f"RAM {self.ram_pct}%")
        if c["show_temp"] and self.sens.temp is not None:
            segs.append(f"{self.sens.temp:.0f} °C")
        if c["show_fan"] and self.sens.fan is not None:
            segs.append(f"{self.sens.fan:.0f} rpm")
        return segs

    def draw_info(self, p, fg):
        if not self.info_w:
            return
        parts = self.info_parts()
        dim = QColor(fg)
        dim.setAlpha(150)
        line = QColor(fg)
        line.setAlpha(28)
        txt = QColor(fg.red(), fg.green(), fg.blue(), 215)

        if "media" in parts:
            art = parts["art"]
            if self.cfg.get("dock_style", "tiles") == "tiles":
                m = parts["media"]
                c1, c2 = art_colors(self.media_pix)
                grad = QLinearGradient(m.topLeft(), m.topRight())
                grad.setColorAt(0, c1)
                grad.setColorAt(1, c2)
                p.setPen(QPen(QColor(255, 255, 255, 42), 1))
                p.setBrush(grad)
                p.drawRoundedRect(m, 7, 7)
                if self.media_pix:
                    ap = QPainterPath()
                    ap.addRoundedRect(art, 4, 4)
                    p.save()
                    p.setClipPath(ap)
                    p.drawPixmap(art, self.media_pix, QRectF(self.media_pix.rect()))
                    p.restore()
                else:
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor(255, 255, 255, 36))
                    p.drawRoundedRect(art, 4, 4)
                    p.setPen(QColor(255, 255, 255, 200))
                    p.setFont(self.tfont)
                    p.drawText(art, Qt.AlignCenter, "♪")
                mt = parts["mtext"]
                fmb = QFontMetrics(self.tfont)
                title = fmb.elidedText(self.media_info.get("title") or "", Qt.ElideRight, int(mt.width()))
                p.setFont(self.tfont)
                p.setPen(QColor(255, 255, 255))
                if mt.height() >= 24:
                    p.drawText(QRectF(mt.left(), mt.top(), mt.width(), mt.height() / 2 + 1),
                               Qt.AlignLeft | Qt.AlignVCenter, title)
                    fms = QFontMetrics(self.sfont)
                    artist = fms.elidedText(self.media_info.get("artist") or "", Qt.ElideRight, int(mt.width()))
                    p.setFont(self.sfont)
                    p.setPen(QColor(255, 255, 255, 175))
                    p.drawText(QRectF(mt.left(), mt.top() + mt.height() / 2 - 1, mt.width(), mt.height() / 2 + 1),
                               Qt.AlignLeft | Qt.AlignVCenter, artist)
                else:
                    p.drawText(mt, Qt.AlignLeft | Qt.AlignVCenter, title)
                for nm in ("prev", "play", "next"):
                    kind = ("pause" if self.media_info.get("playing") else "play") if nm == "play" else nm
                    draw_media_btn(p, kind, parts["btn_" + nm],
                                   QColor(255, 255, 255, 255 if self.btn_press == nm else 225))
            elif self.media_pix:
                path = QPainterPath()
                path.addRoundedRect(art, 4, 4)
                p.save()
                p.setClipPath(path)
                p.drawPixmap(art, self.media_pix, QRectF(self.media_pix.rect()))
                p.restore()
            else:
                p.setPen(Qt.NoPen)
                p.setBrush(line)
                p.drawRoundedRect(art, 4, 4)
                p.setPen(dim)
                p.setFont(self.tfont)
                p.drawText(art, Qt.AlignCenter, "♪")

        p.setFont(self.sfont)
        if "stats" in parts:
            p.setPen(txt)
            p.drawText(parts["stats"], Qt.AlignLeft | Qt.AlignVCenter, "   ".join(self.stats_segments()))
        if "vol" in parts and self.vol is not None:
            lvl, muted = self.vol
            p.setPen(dim if muted else txt)
            p.drawText(parts["vol"], Qt.AlignLeft | Qt.AlignVCenter, "Ses kapalı" if muted else f"Ses {lvl}%")
        if "bat" in parts and self.bat is not None:
            pct, charging = self.bat
            p.setPen(QColor(230, 70, 70) if (pct <= 15 and not charging) else txt)
            p.drawText(parts["bat"], Qt.AlignLeft | Qt.AlignVCenter,
                       f"Pil {pct}%" + (" ⚡" if charging else ""))
        if "clock" in parts:
            r = parts["clock"]
            half = r.height() / 2
            p.setFont(self.tfont)
            p.setPen(fg)
            p.drawText(QRectF(r.left(), r.top(), r.width(), half + 1), Qt.AlignRight | Qt.AlignVCenter,
                       self.clock_time)
            p.setFont(self.sfont)
            p.setPen(dim)
            p.drawText(QRectF(r.left(), r.top() + half - 1, r.width(), half + 1),
                       Qt.AlignRight | Qt.AlignVCenter, self.clock_date)
        p.setFont(self.font())

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        base, dark = self.colors()
        fg = QColor(255, 255, 255) if dark else QColor(32, 32, 32)

        if self.tab_mode:   # otomatik gizleme: ekran kenarında çalışan uygulama noktaları
            ph = self.peek_h()
            strip = QColor(base)
            strip.setAlpha(150)
            p.setPen(Qt.NoPen)
            p.setBrush(strip)
            p.drawRoundedRect(QRectF(self.W / 2 - 70, self.H - ph, 140, ph + 4), 4, 4)
            runs = [self.fg_hwnd in (c.get("hw") or [])
                    for c in self.cells if c["t"] in ("item", "win") and c.get("hw")][:8]
            pill_w = max(46.0, 16 + len(runs) * 11)
            pill = QRectF(self.W / 2 - pill_w / 2, self.H - ph + 2, pill_w, ph - 4)
            p.setBrush(QColor(18, 20, 26, 235))
            p.drawRoundedRect(pill, pill.height() / 2, pill.height() / 2)
            x = pill.center().x() - (len(runs) * 11 - 4) / 2
            for act in runs:
                if act:
                    p.setBrush(QColor(34, 211, 238))
                    p.drawRoundedRect(QRectF(x - 1, pill.center().y() - 1.8, 10, 3.6), 1.8, 1.8)
                else:
                    p.setBrush(QColor(255, 255, 255, 215))
                    p.drawEllipse(QPointF(x + 2.5, pill.center().y()), 1.8, 1.8)
                x += 11
            if not runs:
                p.setBrush(QColor(255, 255, 255, 130))
                p.drawEllipse(QPointF(pill.center().x(), pill.center().y()), 1.8, 1.8)
            return

        bar, rects = self.layout_rects()
        col = QColor(base)
        alpha = int(max(30, self.cfg["opacity"]) * 2.55)
        if self.taskbar_mode():
            alpha = max(alpha, 235)
        col.setAlpha(alpha)
        p.setPen(QPen(QColor(255, 255, 255, 45) if dark else QColor(0, 0, 0, 40), 1))
        p.setBrush(col)
        rad = 0 if self.taskbar_mode() else self.cfg["radius"]
        p.drawRoundedRect(bar, rad, rad)
        if self.taskbar_mode():
            p.setPen(QPen(QColor(255, 255, 255, 30) if dark else QColor(0, 0, 0, 24), 1))
            p.drawLine(QPointF(bar.left(), bar.top() + 0.5), QPointF(bar.right(), bar.top() + 0.5))

        sep_col = QColor(fg)
        sep_col.setAlpha(45)
        if self.cells and self.info_w and not self.taskbar_mode():   # ikon alanı | bilgi alanı ayırıcısı
            p.setPen(QPen(sep_col, 1))
            p.drawLine(QPointF(self.div_x, self.bar_top() + self.pad + 2), QPointF(self.div_x, self.bar_top() + self.pad + self.base - 2))
        if not self.cells and not self.info_w:
            p.setPen(QColor(fg.red(), fg.green(), fg.blue(), 170))
            p.drawText(bar, Qt.AlignCenter, "Uygulama sürükle-bırak veya sağ tık ▸ ekle")

        if 0 <= self.drop_idx < len(rects):          # bırakma hedefi vurgusu
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(fg.red(), fg.green(), fg.blue(), 60))
            p.drawRoundedRect(rects[self.drop_idx].adjusted(-3, -3, 3, 3), 8, 8)

        dot = QColor(fg)
        dot.setAlpha(220)
        tiles = self.cfg.get("dock_style", "tiles") == "tiles"
        for i, (c, r) in enumerate(zip(self.cells, rects)):
            t = c["t"]
            if t == "sep":
                p.setPen(QPen(sep_col, 1))
                p.drawLine(QPointF(r.center().x(), r.top() + 3), QPointF(r.center().x(), r.bottom() - 3))
                continue
            rr = r.translated(0, self.bounce_off(i))
            hw = c.get("hw") or []
            active = bool(hw) and self.fg_hwnd in hw
            if tiles:                                   # beyaz/koyu yuvarlak karo zemini
                tile = QColor(255, 255, 255, 240) if not dark else base.lighter(185)
                if dark:
                    tile.setAlpha(235)
                edge = QColor(14, 165, 183, 210) if active else (
                    QColor(0, 0, 0, 28) if not dark else QColor(255, 255, 255, 34))
                p.setPen(QPen(edge, 1.3 if active else 1))
                p.setBrush(tile)
                trad = max(5.0, rr.width() * 0.22)
                p.drawRoundedRect(rr, trad, trad)
            elif active:                                # ön plandaki pencerenin ikonu
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(fg.red(), fg.green(), fg.blue(), 34))
                p.drawRoundedRect(r.adjusted(-3, -2, 3, 2), 7, 7)
            if self.drag_out and i == self.pressed:
                p.setOpacity(0.35)
            ins = rr.width() * (0.12 if tiles else 0.0)
            if t == "quick":
                self.draw_quick(p, c["id"], rr.adjusted(2 + ins, 2 + ins, -2 - ins, -2 - ins), fg)
            else:
                pm = c["pix"]
                ir = rr.adjusted(ins, ins, -ins, -ins)
                p.drawPixmap(ir, pm, QRectF(pm.rect()))
            p.setOpacity(1.0)
            if hw:                                    # çalışıyor göstergesi
                p.setPen(Qt.NoPen)
                if tiles:
                    cx, cy = r.center().x(), self.bar_top() + 2 * self.pad + self.base - 2.6
                    if active:
                        p.setBrush(QColor(14, 165, 183))
                        p.drawRoundedRect(QRectF(cx - 5, cy - 1.2, 10, 2.4), 1.2, 1.2)
                    else:
                        p.setBrush(QColor(fg.red(), fg.green(), fg.blue(), 150))
                        p.drawEllipse(QPointF(cx, cy), 1.4, 1.4)
                else:
                    p.setBrush(dot)
                    cx, cy = r.center().x(), self.bar_top() + self.pad - 3.2
                    if active:
                        p.drawRoundedRect(QRectF(cx - 5, cy - 1.2, 10, 2.4), 1.2, 1.2)
                    else:
                        p.drawEllipse(QPointF(cx, cy), 1.5, 1.5)

        self.draw_info(p, fg)
        if self.taskbar_mode():
            self.draw_tb_stats(p, fg)

        # alttaki etiket (ad / kaldırma uyarısı)
        text, red = None, False
        if self.dragged and self.drag_out:
            text, red = "Kaldırmak için bırak", True
        elif (self.cfg["show_labels"] and not self.dragged and not self.taskbar_mode()
              and 0 <= self.hover < len(self.cells)):
            text = self.cells[self.hover].get("name")
        if text:
            w, h = p.fontMetrics().horizontalAdvance(text) + 18, 22
            if red or not (0 <= self.hover < len(rects)):
                cx = bar.center().x()
            else:
                cx = rects[self.hover].center().x()
            x = min(max(cx - w / 2, 2), self.W - w - 2)
            below = rects[self.hover].bottom() if (0 <= self.hover < len(rects)) else bar.bottom()
            if self.at_bottom():
                top = rects[self.hover].top() if 0 <= self.hover < len(rects) else bar.top()
                box = QRectF(x, max(0, top - h - 5), w, h)
            else:
                box = QRectF(x, below + 5, w, h)
            p.setPen(QPen(QColor(0, 0, 0, 50), 1) if not dark else Qt.NoPen)
            if red:
                p.setBrush(QColor(200, 50, 50, 235))
                tcol = QColor("white")
            elif dark:
                p.setBrush(QColor(25, 25, 25, 230))
                tcol = QColor("white")
            else:
                p.setBrush(QColor(250, 250, 250, 238))
                tcol = QColor(32, 32, 32)
            p.drawRoundedRect(box, 8, 8)
            p.setPen(tcol)
            p.drawText(box, Qt.AlignCenter, text)

    # ---------- fare ----------
    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            b = self.info_button_at(e.position())
            if b:
                self.btn_press = b
                self.pressed = -1
                return
            self.pressed = self.index_at(e.position())
            self.press_x, self.press_y = e.position().x(), e.position().y()
            self.dragged = False
            self.drag_out = False

    def mouseMoveEvent(self, e):
        mx, my = e.position().x(), e.position().y()
        self.mouse_x, self.mouse_y = mx, my

        # sürükleyerek sıralama / dışarı sürükleyerek kaldırma (sadece sabitlenmiş öğeler)
        if self.item_idx(self.pressed) >= 0 and (e.buttons() & Qt.LeftButton):
            if not self.dragged and max(abs(mx - self.press_x), abs(my - self.press_y)) > 6:
                self.dragged = True
            if self.dragged:
                bar, _ = self.layout_rects()
                if self.taskbar_mode():
                    self.drag_out = my < bar.top() - 40
                else:
                    self.drag_out = my > bar.bottom() + 40
                if not self.drag_out:
                    cs = self.rest_centers()
                    cand = [i for i in range(len(self.items))]
                    tgt = min(cand, key=lambda i: abs(mx - cs[self.item_off + i][0]))
                    cur = self.pressed - self.item_off
                    if tgt != cur:
                        self.move_item(cur, tgt)
                        self.pressed = self.item_off + tgt

        self.update_targets(mx, my)
        idx = self.index_at(e.position())
        if idx != self.hover:
            self.hover = idx
        self.update_balloon_hover(e.position())
        self.update()

    def move_item(self, a, b):
        for lst in (self.items, self.ipix, self.iexe, self.item_hw):
            lst.insert(b, lst.pop(a))
        o = self.item_off
        for lst in (self.cells, self.scales, self.targets):
            lst.insert(o + b, lst.pop(o + a))

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MiddleButton:               # orta tık: yeni örnek başlat
            ip = self.item_idx(self.index_at(e.position()))
            if ip >= 0:
                self.launch_item(ip)
            return
        if e.button() != Qt.LeftButton:
            return
        if self.btn_press:
            b, self.btn_press = self.btn_press, None
            if self.info_button_at(e.position()) == b:
                self.info_click(b)
            return
        ci, dragged, out = self.pressed, self.dragged, self.drag_out
        self.pressed, self.dragged, self.drag_out = -1, False, False
        if dragged:
            ip = self.item_idx(ci)
            if out and ip >= 0:
                self.remove(ip)
            else:
                save_cfg(self.cfg)
                self.update()
        elif ci >= 0 and ci == self.index_at(e.position()):
            self.activate(ci)

    def info_click(self, name):
        if name == "vol":
            self.open_panel("vol")
            return
        if name == "media":
            self.open_panel("media")
            return
        self.watcher.command(name, self.media_info.get("sid"))
        if name == "play":                              # anında geri bildirim
            info = dict(self.media_info)
            info["playing"] = not info.get("playing")
            self.media_info = info
            self.watcher.info = info
            self.update()

    # ---------- açma / pencere geçişi ----------
    def activate(self, ci):
        if not 0 <= ci < len(self.cells):
            return
        c = self.cells[ci]
        t = c["t"]
        if t == "quick":
            send_keys(QUICK_KEYS[c["id"]])
            self.bounce(ci)
        elif t == "gear":
            QTimer.singleShot(0, self.open_settings)
        elif t == "win":
            self.focus_windows(c["hw"], ci)
        elif t == "item":
            ip = ci - self.item_off
            path = self.items[ip]["path"]
            if c["hw"] and not is_shell(path) and not os.path.isdir(path):
                self.focus_windows(c["hw"], ci)         # zaten açıksa ona geç
            else:
                self.launch_item(ip)

    def launch_item(self, ip):
        path = self.items[ip]["path"]
        ci = self.item_off + ip
        try:
            if is_shell(path):
                open_shell(path)
            elif os.path.isdir(path):
                self.show_folder_menu(ci)
                return
            else:
                os.startfile(path)
        except Exception as ex:
            QMessageBox.warning(None, APP, f"Açılamadı:\n{path}\n\n{ex}")
            return
        self.bounce(ci)

    def cell_menu_pos(self, ci):
        bar, rects = self.layout_rects()
        below = max(bar.bottom(), rects[ci].bottom())
        return self.mapToGlobal(QPoint(int(rects[ci].left()), int(below) + 2))

    def focus_windows(self, hwnds, ci):
        hwnds = [h for h in hwnds]
        if not hwnds:
            return
        if len(hwnds) == 1:
            self.dispatch_window(hwnds[0], ci)
            return
        m = QMenu()
        fm = QFontMetrics(m.font())
        for h in hwnds:
            title = fm.elidedText(self.win_titles.get(h, "Pencere"), Qt.ElideRight, 360).replace("&", "&&")
            m.addAction(title, lambda checked=False, hh=h: self.dispatch_window(hh, ci))
        self.menu_open = True
        m.exec(self.cell_menu_pos(ci))
        self.menu_open = False
        self.after_menu()

    def dispatch_window(self, hwnd, ci):
        u = winapi().u
        if hwnd == u.GetForegroundWindow() and not u.IsIconic(hwnd):
            self.fx_minimize(hwnd, ci)
        elif u.IsIconic(hwnd):
            self.fx_restore(hwnd, ci)
        else:
            activate_window(hwnd)

    def _icon_grect(self, ci):
        _, rects = self.layout_rects()
        r = rects[ci]
        tl = self.mapToGlobal(QPoint(int(r.left()), int(r.top())))
        return QRectF(tl.x(), tl.y(), r.width(), r.height())

    def fx_minimize(self, hwnd, ci):
        pm, wr = grab_window(hwnd), window_rect(hwnd)
        if pm is not None and wr is not None:
            self.fx_cache[hwnd] = pm
            duckfx.GenieGhost(pm, wr, self._icon_grect(ci), False)
        self.bounce(ci)
        show_window(hwnd, 6)

    def fx_close(self, hwnds, ci):
        hwnds = list(hwnds)
        if not hwnds:
            return
        pm, wr = grab_window(hwnds[0]), window_rect(hwnds[0])
        if pm is not None and wr is not None:
            duckfx.GenieGhost(pm, wr, self._icon_grect(ci), False)
        for h in hwnds:
            self.fx_cache.pop(h, None)
            close_window(h)

    def fx_restore(self, hwnd, ci):
        pm, wr = self.fx_cache.get(hwnd), normal_rect(hwnd)
        if pm is not None and wr is not None:
            duckfx.GenieGhost(pm, self._icon_grect(ci), wr, True,
                              mid=lambda: activate_window(hwnd),
                              done=lambda: self.fx_cache.pop(hwnd, None))
        else:
            activate_window(hwnd)
            self.bounce(ci)

    def show_folder_menu(self, ci):
        ip = self.item_idx(ci)
        if ip < 0:
            return
        m = QMenu()
        fill_folder_menu(m, self.items[ip]["path"])
        self.menu_open = True
        m.exec(self.cell_menu_pos(ci))
        self.menu_open = False
        self.after_menu()

    # ---------- sağ tık ----------
    def contextMenuEvent(self, e):
        ci = self.index_at(e.pos())
        self.menu_open = True
        try:
            t = self.cells[ci]["t"] if ci >= 0 else None
            if t == "item":
                self.item_menu(ci - self.item_off, e.globalPos())
            elif t == "win":
                self.win_menu(ci, e.globalPos())
            else:
                self.bar_menu(e.globalPos())
        finally:
            self.menu_open = False
            self.after_menu()

    def item_menu(self, ip, gpos):
        path = self.items[ip]["path"]
        try:   # gerçek Windows kabuk menüsü (Özellikler, Gönder, Aç vb.)
            res = shell_context_menu(int(self.winId()), path,
                                     [(0x7001, "Dock'tan kaldır"), (0x7002, "Dock ayarları…")])
        except Exception:
            res = "fallback"
        if res == 0x7001:
            self.remove(ip)
        elif res == 0x7002:
            QTimer.singleShot(0, self.open_settings)
        elif res == "fallback":   # kabuk menüsü açılamazsa basit menü
            m = QMenu()
            m.addAction("Aç", lambda: self.launch_item(ip))
            m.addAction("Özellikler", lambda: self._properties(path))
            m.addSeparator()
            m.addAction("Dock'tan kaldır", lambda: self.remove(ip))
            m.addAction("Dock ayarları…", self.open_settings)
            m.exec(gpos)

    def win_menu(self, ci, gpos):
        c = self.cells[ci]
        hw = list(c["hw"])
        m = QMenu()
        m.addAction("Küçült / geri yükle", lambda: [self.dispatch_window(h, ci) for h in hw[:1]])
        m.addAction("Pencereyi kapat" if len(hw) == 1 else "Tüm pencereleri kapat",
                    lambda: self.fx_close(hw, ci))
        if not c["key"].startswith("uwp:"):
            m.addSeparator()
            m.addAction("Dock'a sabitle",
                        lambda: self.add_path(c["exe"], Path(c["exe"]).stem.capitalize()))
        m.exec(gpos)

    def _properties(self, path):
        try:
            os.startfile(path, "properties")
        except Exception:
            pass

    def bar_menu(self, gpos):
        m = QMenu()
        m.addAction("Uygulama ekle…", self.pick_app)
        m.addAction("Klasör ekle…", self.pick_folder)
        sub = m.addMenu("Özel öğe ekle")
        for name, path in specials():
            sub.addAction(name, lambda checked=False, n=name, p=path: self.add_path(p, n))
        m.addSeparator()
        m.addAction("Ayarlar…", self.open_settings)
        m.addAction("Çıkış", QApplication.quit)
        m.exec(gpos)

    # ---------- ekle / kaldır ----------
    def add_path(self, path, name=None):
        it = make_item(path, name)
        if any(i["path"].lower() == it["path"].lower() for i in self.items):
            return
        self.items.append(it)
        save_cfg(self.cfg)
        self.reload()

    def remove(self, ip):
        del self.items[ip]
        save_cfg(self.cfg)
        self.reload()

    def pick_app(self):
        files, _ = QFileDialog.getOpenFileNames(
            None, "Uygulama seç", "",
            "Uygulamalar (*.exe *.lnk *.bat *.cmd);;Tüm dosyalar (*)")
        for f in files:
            self.add_path(f)

    def pick_folder(self):
        d = QFileDialog.getExistingDirectory(None, "Klasör seç")
        if d:
            self.add_path(d)

    # ---------- sürükle-bırak (dışarıdan) ----------
    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            self.hide_timer.stop()
            if self.cfg["autohide"] and not self.shown:
                self.slide(True)
            e.acceptProposedAction()

    def dragMoveEvent(self, e):
        pos = e.position()
        self.update_targets(pos.x(), pos.y())
        ci = self.index_at(pos)
        self.drop_idx = ci if self.item_idx(ci) >= 0 else -1
        self.hover = ci
        e.acceptProposedAction()
        self.update()

    def dragLeaveEvent(self, e):
        self.drop_idx = -1
        self.hover = -1
        self.targets = [1.0] * len(self.scales)
        self.timer.start()
        if self.cfg["autohide"] and not self.underMouse():
            self.hide_timer.start()

    def dropEvent(self, e):
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        ip = self.item_idx(self.index_at(e.position()))
        self.drop_idx = -1
        self.targets = [1.0] * len(self.scales)
        self.timer.start()
        e.acceptProposedAction()
        if paths:   # sürükleyen programı bekletmemek için işlemi olay döngüsüne ertele
            QTimer.singleShot(0, lambda: self.handle_drop(paths, ip))

    def handle_drop(self, paths, ip):
        try:
            if ip >= 0:
                target = self.items[ip]["path"]
                if target == RECYCLE:                       # Geri Dönüşüm Kutusu'na at
                    shfileop(FO_DELETE, paths, flags=0x40)  # FOF_ALLOWUNDO
                elif is_shell(target):
                    return
                elif os.path.isdir(target):                 # klasöre taşı / kopyala
                    self.drop_into_folder(paths, target)
                else:                                       # uygulamayı bu dosyalarla aç
                    run_with_files(target, paths)
            else:                                           # boş alan: dock'a sabitle
                for p in paths:
                    self.add_path(p)
        except Exception as ex:
            QMessageBox.warning(None, APP, f"İşlem yapılamadı:\n{ex}")

    def drop_into_folder(self, paths, dest):
        nd = os.path.normcase(os.path.normpath(dest))
        paths = [p for p in paths
                 if os.path.normcase(os.path.normpath(os.path.dirname(os.path.normpath(p)))) != nd
                 and os.path.normcase(os.path.normpath(p)) != nd]
        if not paths:
            return
        drive = os.path.splitdrive(dest)[0].lower()
        same_drive = all(os.path.splitdrive(p)[0].lower() == drive for p in paths)
        shfileop(FO_MOVE if same_drive else FO_COPY, paths, dest)   # Explorer ile aynı davranış

    # ---------- ayarlar ----------
    def open_settings(self):
        if self.settings_dlg is not None:
            self.settings_dlg.raise_()
            return
        self.settings_dlg = SettingsDialog(self)
        self.slide(True)
        self.settings_dlg.exec()
        self.settings_dlg = None
        if self.cfg["autohide"] and not self.underMouse():
            self.hide_timer.start()

    def apply_settings(self):
        save_cfg(self.cfg)
        set_autostart(self.cfg["autostart"])
        self.shown = True
        self.tab_mode = False
        self.reload()
        self.set_mode(self.cfg.get("ui_mode", "dock") == "notch")
        self.sync_module_bar()
        self.sync_taskbar()

    # ---------- notch (üst çentik) ----------
    def notch_on(self):
        return self.notch is not None and self.notch.isVisible()

    def set_mode(self, notch):
        if notch and self.cfg.get("notch_dock", True):
            self.shown, self.tab_mode = True, False
            self.show()
            self.reposition()
            self.update()
        """'dock' (tam üst çubuk) ile 'notch' (ekran tepesinde kulakçık) arasında geçer."""
        cur = self.notch_on()
        if notch and cur and not self.cfg.get("notch_dock", True):
            self.hide()
        act = getattr(self, "_tray_notch_act", None)
        if act is not None and act.isChecked() != notch:
            act.blockSignals(True)
            act.setChecked(notch)
            act.blockSignals(False)
        if notch and not cur:
            if self.notch is None:
                self.notch = Notch(self)
            self.hide_balloon()
            self.hide_panel()
            self.remove_appbar()
            if self.at_bottom():
                self.shown, self.tab_mode = True, False
                self.show()
                self.reposition()
            else:
                self.hide()
            self.notch.pinned = False
            self.notch.set_open(False)
            self.notch.show()
        elif not notch and cur:
            self.notch.hide()
            self.shown = True
            self.tab_mode = False
            self.show()
            self.reposition()
            self.update_appbar(force=True)
            self.update()
        self.sync_module_bar()
        self.sync_taskbar()

    def open_notch(self):
        """Notch modundayken paneli sabitlenmiş olarak açar."""
        if self.notch is not None and self.notch.isVisible():
            self.notch.pinned = True
            self.notch.set_open(True)

    def hotkey_pin(self):
        if self.notch is not None and self.notch.isVisible():
            self.notch.toggle_pin()

class ModuleBar(QWidget):
    """Alt dock üstündeki modül şeridi: noktalı saat, mini çalar, pil halkası, CPU/RAM."""
    W, H = 620, 82
    LAYOUTS = (("music", "bat", "stats"), ("stats", "music", "bat"),
               ("bat", "stats", "music"))
    SLOT_X0 = 170
    WIDTHS = {"music": 216, "bat": 52, "stats": 146}
    DIGITS = {
        "0": ("111", "101", "101", "101", "111"),
        "1": ("010", "110", "010", "010", "111"),
        "2": ("111", "001", "111", "100", "111"),
        "3": ("111", "001", "111", "001", "111"),
        "4": ("101", "101", "111", "001", "001"),
        "5": ("111", "100", "111", "001", "111"),
        "6": ("111", "100", "111", "101", "111"),
        "7": ("111", "001", "001", "001", "001"),
        "8": ("111", "101", "111", "101", "111"),
        "9": ("111", "101", "111", "001", "111"),
    }

    def __init__(self, dock):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus)
        self.dock = dock
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        self.setFixedSize(self.W, self.H)
        self.hover = None
        self.press = None
        self.sfont = QFont(dock.sfont)
        self.mfont = QFont(dock.sfont)
        self.mfont.setBold(True)
        self.mfont.setPointSizeF(9.0)
        self.clock = QTimer(self)
        self.clock.setInterval(1000)
        self.clock.timeout.connect(self.update)
        self.clock.start()

    def _layout(self):
        idx = int(self.dock.cfg.get("module_layout", 0)) % len(self.LAYOUTS)
        R = {}
        x = float(self.SLOT_X0)
        for name in self.LAYOUTS[idx]:
            R[name] = QRectF(x, 12, self.WIDTHS[name], 58)
            x += self.WIDTHS[name] + 12
        R["grid"] = QRectF(14, 14, 16, 16)
        R["plus"] = QRectF(9, 46, 26, 26)
        R["clock"] = QRectF(40, 12, 122, 58)
        m = R["music"]
        R["m_cover"] = QRectF(m.x(), m.y() + 2, 46, 46)
        R["m_title"] = QRectF(m.x() + 54, m.y() - 1, m.width() - 54, 16)
        R["m_artist"] = QRectF(m.x() + 54, m.y() + 14, m.width() - 54, 13)
        R["m_prev"] = QRectF(m.x() + 54, m.y() + 30, 22, 22)
        R["m_play"] = QRectF(m.x() + 78, m.y() + 27, 26, 26)
        R["m_next"] = QRectF(m.x() + 106, m.y() + 30, 22, 22)
        st = R["stats"]
        R["cpu"] = QRectF(st.x(), st.y(), 74, st.height())
        R["ram"] = QRectF(st.x() + 80, st.y(), 66, st.height())
        return R

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        base, dark = self.dock.colors()
        fg = QColor(255, 255, 255) if dark else QColor(30, 30, 30)
        dim = QColor(fg)
        dim.setAlpha(140)
        bg = QColor(base)
        bg.setAlpha(240)
        p.setPen(QPen(QColor(255, 255, 255, 48) if dark else QColor(0, 0, 0, 36), 1))
        p.setBrush(bg)
        p.drawRoundedRect(QRectF(0, 0, self.W, self.H), 24, 24)
        R = self._layout()
        p.setPen(Qt.NoPen)
        p.setBrush(dim)
        for gy in range(3):
            for gx in range(3):
                p.drawEllipse(QPointF(R["grid"].x() + 4 + gx * 5, R["grid"].y() + 4 + gy * 5), 1.5, 1.5)
        pr = R["plus"]
        hot_plus = self.hover == ("plus", None)
        p.setPen(QPen(QColor(fg.red(), fg.green(), fg.blue(), 160), 1.4))
        p.setBrush(QColor(fg.red(), fg.green(), fg.blue(), 44 if hot_plus else 18))
        p.drawEllipse(pr)
        pen = QPen(fg, 1.6)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.drawLine(QPointF(pr.center().x() - 4, pr.center().y()), QPointF(pr.center().x() + 4, pr.center().y()))
        p.drawLine(QPointF(pr.center().x(), pr.center().y() - 4), QPointF(pr.center().x(), pr.center().y() + 4))
        self._paint_clock(p, R["clock"], fg)
        self._paint_music_module(p, R, fg, dim)
        self._paint_bat_module(p, R["bat"], fg)
        self._paint_stats(p, R, fg, dim)

    def _paint_clock(self, p, r, fg):
        text = QDateTime.currentDateTime().toString("HH:mm")
        cell = 7.5
        y0 = r.center().y() - (5 * cell) / 2.0
        x = r.x() + 2
        p.setPen(Qt.NoPen)
        p.setBrush(fg)
        for ch in text:
            if ch == ":":
                for rr in (1.5, 3.5):
                    p.drawEllipse(QPointF(x + 3, y0 + rr * cell), 2.0, 2.0)
                x += 7
            else:
                pat = self.DIGITS.get(ch)
                if pat:
                    for rr in range(5):
                        for cc in range(3):
                            if pat[rr][cc] == "1":
                                p.drawEllipse(QPointF(x + cc * cell + cell / 2,
                                                      y0 + rr * cell + cell / 2), 2.2, 2.2)
                x += 3 * cell + 5

    def _paint_music_module(self, p, R, fg, dim):
        info = self.dock.media_info
        pix = self.dock.media_pix
        m = R["music"]
        p.setPen(QPen(QColor(fg.red(), fg.green(), fg.blue(), 40), 1))
        p.setBrush(QColor(fg.red(), fg.green(), fg.blue(), 16))
        p.drawRoundedRect(m, 12, 12)
        cov = R["m_cover"]
        if info.get("has") and pix is not None:
            path = QPainterPath()
            path.addRoundedRect(cov, 8, 8)
            p.save()
            p.setClipPath(path)
            p.drawPixmap(cov, pix, QRectF(pix.rect()))
            p.restore()
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(fg.red(), fg.green(), fg.blue(), 34))
            p.drawRoundedRect(cov, 8, 8)
            p.setFont(self.dock.tfont)
            p.setPen(dim)
            p.drawText(cov, Qt.AlignCenter, "♪")
        p.setFont(self.mfont)
        p.setPen(fg)
        tt = QFontMetrics(self.mfont).elidedText(info.get("title") or "Çalan yok",
                                                     Qt.ElideRight, int(R["m_title"].width()))
        p.drawText(R["m_title"], Qt.AlignLeft | Qt.AlignVCenter, tt)
        p.setFont(self.sfont)
        p.setPen(dim)
        aa = QFontMetrics(self.sfont).elidedText(info.get("artist") or "",
                                                     Qt.ElideRight, int(R["m_artist"].width()))
        p.drawText(R["m_artist"], Qt.AlignLeft | Qt.AlignVCenter, aa)
        for nm in ("prev", "play", "next"):
            rr = R["m_" + nm]
            if self.hover == ("mbtn", nm):
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(fg.red(), fg.green(), fg.blue(), 30))
                p.drawEllipse(rr.center(), 12, 12)
            kind = ("pause" if info.get("playing") else "play") if nm == "play" else nm
            draw_media_btn(p, kind, rr, fg)

    def _paint_bat_module(self, p, r, fg):
        cx, cy = r.center().x(), r.center().y()
        bat = self.dock.bat
        pct = bat[0] if bat else None
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 42), 5))
        p.drawEllipse(QPointF(cx, cy), 21, 21)
        if pct is not None:
            col = QColor("#4ade80") if pct > 20 else QColor("#f87171")
            pen = QPen(col, 5)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            p.drawArc(QRectF(cx - 21, cy - 21, 42, 42), 90 * 16,
                      int(-360 * 16 * max(0, min(100, pct)) / 100.0))
        p.setFont(self.mfont)
        p.setPen(fg)
        p.drawText(QRectF(cx - 20, cy - 10, 40, 20), Qt.AlignCenter,
                   "–" if pct is None else str(pct))
        if bat and bat[1]:
            p.setFont(self.sfont)
            p.setPen(QColor("#facc15"))
            p.drawText(QRectF(cx - 20, cy + 22, 40, 12), Qt.AlignCenter, "⚡")

    def _paint_stats(self, p, R, fg, dim):
        for key, label, col in (("cpu", "CPU", "#38bdf8"), ("ram", "RAM", "#a78bfa")):
            pct = self.dock.cpu_pct if key == "cpu" else self.dock.ram_pct
            draw_stat_block(p, R[key], label, pct, col, fg, self.sfont, self.mfont)

    def _hit(self, pos):
        R = self._layout()
        for nm in ("prev", "play", "next"):
            if R["m_" + nm].adjusted(-3, -3, 3, 3).contains(pos):
                return ("mbtn", nm)
        if R["plus"].adjusted(-2, -2, 2, 2).contains(pos):
            return ("plus", None)
        return (None, None)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.press = self._hit(e.position())

    def mouseMoveEvent(self, e):
        h = self._hit(e.position())
        if h != self.hover:
            self.hover = h
            self.update()
        self.setCursor(Qt.PointingHandCursor if h != (None, None) else Qt.ArrowCursor)

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        h, self.press = self.press, None
        if h is None or h != self._hit(e.position()):
            return
        kind, arg = h
        if kind == "mbtn":
            self.dock.info_click(arg)
            self.update()
        elif kind == "plus":
            c = self.dock.cfg
            c["module_layout"] = (int(c.get("module_layout", 0)) + 1) % len(self.LAYOUTS)
            save_cfg(c)
            self.hover = None
            self.update()

    def leaveEvent(self, e):
        self.hover = None
        self.update()


class MediaBalloon(QWidget):
    M = 14

    def __init__(self, dock):
        super().__init__(dock, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus)
        self.dock = dock
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        self.setFixedSize(354, 152)
        eff = QGraphicsDropShadowEffect(self)
        eff.setBlurRadius(28)
        eff.setOffset(0, 5)
        eff.setColor(QColor(0, 0, 0, 140))
        self.setGraphicsEffect(eff)
        self.info = {"has": False}
        self.pix = None
        self.hover_btn = None
        self.btn_press = None

    def set_media(self, info, pix):
        self.info = info
        self.pix = pix
        self.update()

    def place(self, gpos):
        g = QApplication.primaryScreen().geometry()
        x = max(g.left(), min(gpos.x() - self.width() // 2, g.right() - self.width()))
        y = max(g.top(), min(gpos.y(), g.bottom() - self.height()))
        self.move(x, y)

    def _rects(self):
        M = self.M
        cover = QRectF(M + 14, M + 14, 96, 96)
        tx = cover.right() + 12
        tw = self.width() - 2 * M - 14 - 96 - 12 - 14
        title = QRectF(tx, M + 16, tw, 20)
        artist = QRectF(tx, M + 38, tw, 16)
        btns, bx, by = {}, tx, M + 14 + 96 - 30
        for name in ("prev", "play", "next"):
            btns[name] = QRectF(bx, by, 30, 30)
            bx += 36
        return cover, title, artist, btns

    def _btn_at(self, pos):
        for name, r in self._rects()[3].items():
            if r.contains(pos):
                return name
        return None

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        base, dark = self.dock.colors()
        fg = QColor(255, 255, 255) if dark else QColor(32, 32, 32)
        dim = QColor(fg)
        dim.setAlpha(150)
        M = self.M
        bg = QColor(base)
        bg.setAlpha(242)
        p.setPen(QPen(QColor(255, 255, 255, 45) if dark else QColor(0, 0, 0, 40), 1))
        p.setBrush(bg)
        p.drawRoundedRect(QRectF(M, M, self.width() - 2 * M, self.height() - 2 * M), 12, 12)
        cover, title, artist, btns = self._rects()
        if self.pix:
            path = QPainterPath()
            path.addRoundedRect(cover, 8, 8)
            p.save()
            p.setClipPath(path)
            p.drawPixmap(cover, self.pix, QRectF(self.pix.rect()))
            p.restore()
        else:
            line = QColor(fg)
            line.setAlpha(28)
            p.setPen(Qt.NoPen)
            p.setBrush(line)
            p.drawRoundedRect(cover, 8, 8)
            f = QFont(self.font())
            f.setBold(True)
            p.setFont(f)
            p.setPen(dim)
            p.drawText(cover, Qt.AlignCenter, "♪")
        f = QFont(self.font())
        f.setBold(True)
        f.setPointSizeF(11)
        p.setFont(f)
        p.setPen(fg)
        t = QFontMetrics(f).elidedText(self.info.get("title") or "—", Qt.ElideRight, int(title.width()))
        p.drawText(title, Qt.AlignLeft | Qt.AlignVCenter, t)
        f = QFont(self.font())
        f.setPointSizeF(9.5)
        p.setFont(f)
        p.setPen(dim)
        a = QFontMetrics(f).elidedText(self.info.get("artist") or "", Qt.ElideRight, int(artist.width()))
        p.drawText(artist, Qt.AlignLeft | Qt.AlignVCenter, a)
        for name, r in btns.items():
            if name == self.hover_btn:
                hc = QColor(fg)
                hc.setAlpha(26)
                p.setPen(Qt.NoPen)
                p.setBrush(hc)
                p.drawEllipse(r.center(), 15, 15)
            kind = ("pause" if self.info.get("playing") else "play") if name == "play" else name
            draw_media_btn(p, kind, r, fg)

    def mouseMoveEvent(self, e):
        b = self._btn_at(e.position())
        if b != self.hover_btn:
            self.hover_btn = b
            self.update()
        self.setCursor(Qt.PointingHandCursor if b else Qt.ArrowCursor)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.btn_press = self._btn_at(e.position())

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.btn_press:
            b, self.btn_press = self.btn_press, None
            if self._btn_at(e.position()) == b:
                self.dock.info_click(b)

    def enterEvent(self, e):
        self.dock.balloon_hide.stop()

    def leaveEvent(self, e):
        self.hover_btn = None
        self.update()
        self.dock.balloon_hide.start()


class MediaPanel(QWidget):
    """Ses karıştırıcı + aygıt seçimi + tüm medya oynatıcıları (referans flyout)."""
    M = 12
    CW = 340

    def __init__(self, dock):
        super().__init__(dock, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus)
        self.dock = dock
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        eff = QGraphicsDropShadowEffect(self)
        eff.setBlurRadius(28)
        eff.setOffset(0, 5)
        eff.setColor(QColor(0, 0, 0, 140))
        self.setGraphicsEffect(eff)
        self.vol_out = self.vol_in = None
        self.devs_out = self.devs_in = []
        self.sessions = []
        self.card_pix = {}
        self.card_cols = {}
        self.app_pix = {}
        self.drag = None
        self.hover = None
        self.btn_press = None
        self._audio_sig = None
        self._media_sig = None
        self.hfont = QFont(self.font())
        self.hfont.setPointSizeF(8.5)
        self.rfont = QFont(self.font())
        self.rfont.setPointSizeF(9.0)
        self.tfont = QFont(self.font())
        self.tfont.setBold(True)
        self.tfont.setPointSizeF(10.0)
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.refresh_audio)

    # ---------- veri ----------
    def refresh_audio(self):
        vo, vi = endpoint_volume(0), endpoint_volume(1)
        do, di = audio_endpoints(0), audio_endpoints(1)
        sig = (vo, vi, tuple((d["id"], d["default"]) for d in do),
               tuple((d["id"], d["default"]) for d in di))
        self.vol_out, self.vol_in, self.devs_out, self.devs_in = vo, vi, do[:3], di[:3]
        if sig != self._audio_sig:
            self._audio_sig = sig
            self._resize()
            self.update()

    def set_sessions(self, sessions):
        sessions = sessions[:3]
        sig = tuple((s["sid"], s["title"], s["artist"], s["playing"], bool(s["thumb"]))
                    for s in sessions)
        self.sessions = sessions
        for s in sessions:
            key = (s["sid"], s["title"], s["artist"])
            if key not in self.card_pix or (self.card_pix[key] is None and s["thumb"]):
                pm = None
                if s["thumb"]:
                    q = QPixmap()
                    if q.loadFromData(s["thumb"]) and not q.isNull():
                        side = min(q.width(), q.height())
                        q = q.copy((q.width() - side) // 2, (q.height() - side) // 2, side, side)
                        pm = q.scaled(120, 120, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
                self.card_pix[key] = pm
                self.card_cols[key] = art_colors(pm)
            if s["app"] and s["app"] not in self.app_pix:
                self.app_pix[s["app"]] = self._lookup_app_pix(s["app"])
        keep = {(s["sid"], s["title"], s["artist"]) for s in sessions}
        self.card_pix = {k: v for k, v in self.card_pix.items() if k in keep}
        self.card_cols = {k: v for k, v in self.card_cols.items() if k in keep}
        if sig != self._media_sig:
            self._media_sig = sig
            self._resize()
            self.update()

    def _lookup_app_pix(self, aumid):
        stem = aumid.split("!")[0].lower()
        if stem.endswith(".exe"):
            stem = stem[:-4]
        for ex in self.dock.iexe + [g["exe"] for g in self.dock.win_groups]:
            if ex and Path(ex).stem.lower() == stem:
                return load_pix(ex)
        return None

    # ---------- yerleşim ----------
    def _layout(self):
        L, W = {}, self.CW
        x0, x1 = self.M + 14, self.M + W - 14
        y = self.M + 12
        L["h_vol"] = QRectF(x0, y, x1 - x0, 14)
        y += 18
        for key, vol in (("out", self.vol_out), ("in", self.vol_in)):
            L["ico_" + key] = QRectF(x0, y, 20, 24)
            L["cfg_" + key] = QRectF(x1 - 20, y, 20, 24)
            L["sld_" + key] = QRectF(x0 + 28, y + 10, x1 - 20 - 8 - (x0 + 28), 4)
            L["row_" + key] = QRectF(x0, y, x1 - x0, 24)
            y += 28
        y += 4
        L["sep1"] = y
        y += 9
        for flow, devs in (("out", self.devs_out), ("in", self.devs_in)):
            L["h_" + flow] = QRectF(x0, y, x1 - x0, 14)
            y += 18
            if not devs:
                L["none_" + flow] = QRectF(x0, y, x1 - x0, 20)
                y += 24
            for i, d in enumerate(devs):
                L[f"dev_{flow}_{i}"] = QRectF(x0, y, x1 - x0, 24)
                y += 27
            y += 3
        L["sep2"] = y
        y += 9
        L["h_media"] = QRectF(x0, y, x1 - x0, 14)
        y += 18
        if not self.sessions:
            L["none_media"] = QRectF(x0, y, x1 - x0, 20)
            y += 24
        for i, s in enumerate(self.sessions):
            r = QRectF(x0, y, x1 - x0, 76)
            L[f"card_{i}"] = r
            art = QRectF(r.left() + 8, r.top() + 8, 60, 60)
            L[f"art_{i}"] = art
            L[f"badge_{i}"] = QRectF(art.left() - 4, art.bottom() - 12, 18, 18)
            tx = art.right() + 10
            tw = r.right() - 8 - tx
            L[f"title_{i}"] = QRectF(tx, r.top() + 8, tw, 18)
            L[f"artist_{i}"] = QRectF(tx, r.top() + 26, tw, 14)
            bw = 26
            bx = tx + max(0.0, (tw - 3 * (bw + 10)) / 2)
            for nm in ("prev", "play", "next"):
                L[f"btn_{i}_{nm}"] = QRectF(bx, r.top() + 44, bw, 26)
                bx += bw + 10
            y += 84
        L["bottom"] = y + 2
        return L

    def _resize(self):
        h = int(self._layout()["bottom"] + self.M)
        self.setFixedSize(self.CW + 2 * self.M, h)

    def open_at(self, gpos):
        self.refresh_audio()
        self.set_sessions(self.dock.watcher.sessions)
        g = QApplication.primaryScreen().geometry()
        x = max(g.left(), min(gpos.x() - self.width() // 2, g.right() - self.width()))
        y = max(g.top(), min(gpos.y(), g.bottom() - self.height()))
        self.move(x, y)
        self.show()
        self.raise_()
        self.timer.start()

    def hideEvent(self, e):
        self.timer.stop()
        self.drag = None
        super().hideEvent(e)

    # ---------- çizim ----------
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        base, dark = self.dock.colors()
        fg = QColor(255, 255, 255) if dark else QColor(32, 32, 32)
        dim = QColor(fg)
        dim.setAlpha(150)
        accent = QColor(16, 124, 135)
        L = self._layout()
        bg = QColor(base)
        bg.setAlpha(246)
        p.setPen(QPen(QColor(255, 255, 255, 45) if dark else QColor(0, 0, 0, 40), 1))
        p.setBrush(bg)
        p.drawRoundedRect(QRectF(self.M, self.M, self.CW, self.height() - 2 * self.M), 12, 12)
        p.setFont(self.hfont)
        p.setPen(dim)
        for k, txt in (("h_vol", "Master Volume"), ("h_out", "Output device"),
                       ("h_in", "Input device"), ("h_media", "Media Players")):
            p.drawText(L[k], Qt.AlignLeft | Qt.AlignVCenter, txt)
        sepc = QColor(fg)
        sepc.setAlpha(26)
        p.setPen(QPen(sepc, 1))
        for k in ("sep1", "sep2"):
            p.drawLine(QPointF(self.M + 14, L[k]), QPointF(self.M + self.CW - 14, L[k]))
        for key, vol in (("out", self.vol_out), ("in", self.vol_in)):
            muted = bool(vol and vol[1])
            ic = dim if muted else fg
            if key == "out":
                self._draw_spk(p, L["ico_" + key], ic, muted)
            else:
                self._draw_mic(p, L["ico_" + key], ic, muted)
            tr = L["sld_" + key]
            track = QColor(fg)
            track.setAlpha(36)
            p.setPen(Qt.NoPen)
            p.setBrush(track)
            p.drawRoundedRect(tr, 2, 2)
            pct = (vol[0] if vol else 0) / 100.0
            if muted:
                fill = QColor(fg)
                fill.setAlpha(70)
                p.setBrush(fill)
            else:
                p.setBrush(accent)
            p.drawRoundedRect(QRectF(tr.left(), tr.top(), tr.width() * pct, tr.height()), 2, 2)
            kx = tr.left() + tr.width() * pct
            p.setPen(QPen(QColor(0, 0, 0, 60), 1))
            p.setBrush(QColor(255, 255, 255) if not dark else QColor(235, 235, 235))
            p.drawEllipse(QPointF(kx, tr.center().y()), 6.5, 6.5)
            self._draw_cfg(p, L["cfg_" + key], dim if self.hover != "cfg_" + key else fg)
        p.setFont(self.rfont)
        for flow, devs in (("out", self.devs_out), ("in", self.devs_in)):
            if not devs:
                p.setPen(dim)
                p.drawText(L["none_" + flow], Qt.AlignLeft | Qt.AlignVCenter, "Aygıt bulunamadı.")
            for i, d in enumerate(devs):
                r = L[f"dev_{flow}_{i}"]
                sel = d["default"]
                hov = self.hover == f"dev_{flow}_{i}"
                if sel:
                    p.setPen(Qt.NoPen)
                    p.setBrush(accent)
                    p.drawRoundedRect(r, 6, 6)
                elif hov:
                    hc = QColor(fg)
                    hc.setAlpha(20)
                    p.setPen(Qt.NoPen)
                    p.setBrush(hc)
                    p.drawRoundedRect(r, 6, 6)
                badge = QRectF(r.left() + 4, r.top() + 3, 34, 18)
                bc = QColor(255, 255, 255, 52) if sel else QColor(fg.red(), fg.green(), fg.blue(), 26)
                p.setPen(Qt.NoPen)
                p.setBrush(bc)
                p.drawRoundedRect(badge, 4, 4)
                tc = QColor(255, 255, 255) if sel else fg
                p.setPen(tc)
                f = QFont(self.font())
                f.setPointSizeF(8.0)
                p.setFont(f)
                p.drawText(QRectF(badge.left(), badge.top(), 16, 18), Qt.AlignCenter, "♫")
                self._draw_spk(p, QRectF(badge.left() + 16, badge.top() + 3, 14, 12), tc, False)
                p.setFont(self.rfont)
                p.setPen(tc)
                tx = badge.right() + 8
                name = QFontMetrics(self.rfont).elidedText(d["name"], Qt.ElideRight,
                                                           int(r.right() - 6 - tx))
                p.drawText(QRectF(tx, r.top(), r.right() - 6 - tx, r.height()),
                           Qt.AlignLeft | Qt.AlignVCenter, name)
        if not self.sessions:
            p.setPen(dim)
            p.drawText(L["none_media"], Qt.AlignLeft | Qt.AlignVCenter, "Şu an çalan medya yok.")
        for i, s in enumerate(self.sessions):
            r = L[f"card_{i}"]
            key = (s["sid"], s["title"], s["artist"])
            c1, c2 = self.card_cols.get(key, (QColor(64, 68, 88), QColor(30, 32, 44)))
            grad = QLinearGradient(r.topLeft(), r.topRight())
            grad.setColorAt(0, c1)
            grad.setColorAt(1, c2)
            p.setPen(QPen(QColor(255, 255, 255, 36), 1))
            p.setBrush(grad)
            p.drawRoundedRect(r, 10, 10)
            art = L[f"art_{i}"]
            pm = self.card_pix.get(key)
            if pm:
                ap = QPainterPath()
                ap.addRoundedRect(art, 7, 7)
                p.save()
                p.setClipPath(ap)
                p.drawPixmap(art, pm, QRectF(pm.rect()))
                p.restore()
            else:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 255, 255, 36))
                p.drawRoundedRect(art, 7, 7)
                p.setPen(QColor(255, 255, 255, 200))
                p.setFont(self.tfont)
                p.drawText(art, Qt.AlignCenter, "♪")
            br = L[f"badge_{i}"]
            apix = self.app_pix.get(s["app"])
            p.setPen(QPen(QColor(0, 0, 0, 90), 1))
            if apix:
                p.setBrush(QColor(255, 255, 255))
                p.drawRoundedRect(br, 5, 5)
                p.drawPixmap(br.adjusted(2, 2, -2, -2), apix, QRectF(apix.rect()))
            else:
                hue = (sum(ord(ch) for ch in s["app"]) * 47) % 360 if s["app"] else 210
                p.setBrush(QColor.fromHsv(hue, 150, 190))
                p.drawEllipse(br)
                p.setPen(QColor(255, 255, 255))
                f = QFont(self.font())
                f.setBold(True)
                f.setPointSizeF(8.0)
                p.setFont(f)
                p.drawText(br, Qt.AlignCenter, (s["app"][:1] or "♪").upper())
            p.setFont(self.tfont)
            p.setPen(QColor(255, 255, 255))
            t = QFontMetrics(self.tfont).elidedText(s["title"] or "—", Qt.ElideRight,
                                                    int(L[f"title_{i}"].width()))
            p.drawText(L[f"title_{i}"], Qt.AlignHCenter | Qt.AlignVCenter, t)
            f = QFont(self.font())
            f.setPointSizeF(8.5)
            p.setFont(f)
            p.setPen(QColor(255, 255, 255, 175))
            a = QFontMetrics(f).elidedText(s["artist"] or "", Qt.ElideRight,
                                           int(L[f"artist_{i}"].width()))
            p.drawText(L[f"artist_{i}"], Qt.AlignHCenter | Qt.AlignVCenter, a)
            for nm in ("prev", "play", "next"):
                bk = f"btn_{i}_{nm}"
                br2 = L[bk]
                if self.hover == bk:
                    hc = QColor(255, 255, 255, 40)
                    p.setPen(Qt.NoPen)
                    p.setBrush(hc)
                    p.drawEllipse(br2.center(), 14, 14)
                kind = ("pause" if s["playing"] else "play") if nm == "play" else nm
                draw_media_btn(p, kind, br2, QColor(255, 255, 255,
                                                    255 if self.btn_press == bk else 225))
        p.setFont(self.font())

    def _draw_spk(self, p, r, col, muted):
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        cx, cy = r.center().x(), r.center().y()
        w, h = r.width(), r.height()
        p.drawRect(QRectF(cx - w * 0.34, cy - h * 0.16, w * 0.18, h * 0.32))
        p.drawPolygon(QPolygonF([QPointF(cx - w * 0.16, cy - h * 0.16),
                                 QPointF(cx + w * 0.06, cy - h * 0.34),
                                 QPointF(cx + w * 0.06, cy + h * 0.34),
                                 QPointF(cx - w * 0.16, cy + h * 0.16)]))
        pen = QPen(col, max(1.2, w * 0.07))
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        if muted:
            p.drawLine(QPointF(cx + w * 0.16, cy - h * 0.16), QPointF(cx + w * 0.36, cy + h * 0.16))
            p.drawLine(QPointF(cx + w * 0.36, cy - h * 0.16), QPointF(cx + w * 0.16, cy + h * 0.16))
        else:
            p.drawArc(QRectF(cx - w * 0.02, cy - h * 0.22, w * 0.3, h * 0.44), -60 * 16, 120 * 16)
            p.drawArc(QRectF(cx - w * 0.1, cy - h * 0.36, w * 0.52, h * 0.72), -55 * 16, 110 * 16)

    def _draw_mic(self, p, r, col, muted):
        cx, cy = r.center().x(), r.center().y()
        w, h = r.width(), r.height()
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        p.drawRoundedRect(QRectF(cx - w * 0.11, cy - h * 0.36, w * 0.22, h * 0.46),
                          w * 0.11, w * 0.11)
        pen = QPen(col, max(1.2, w * 0.07))
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(cx - w * 0.24, cy - h * 0.2, w * 0.48, h * 0.44), 180 * 16, 180 * 16)
        p.drawLine(QPointF(cx, cy + h * 0.24), QPointF(cx, cy + h * 0.36))
        if muted:
            p.drawLine(QPointF(cx - w * 0.3, cy - h * 0.34), QPointF(cx + w * 0.3, cy + h * 0.34))

    def _draw_cfg(self, p, r, col):
        pen = QPen(col, max(1.2, r.width() * 0.07))
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        w, h = r.width(), r.height()
        cx, cy = r.center().x(), r.center().y()
        for dy, kx in ((-0.26, 0.18), (0.0, -0.14), (0.26, 0.06)):
            y = cy + h * dy
            p.drawLine(QPointF(cx - w * 0.32, y), QPointF(cx + w * 0.32, y))
            p.setBrush(col)
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(cx + w * kx, y), w * 0.085, w * 0.085)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)

    # ---------- fare ----------
    def _hit(self, pos):
        L = self._layout()
        for key in ("out", "in"):
            if L["sld_" + key].adjusted(-4, -10, 4, 10).contains(pos):
                return "sld_" + key
            if L["ico_" + key].adjusted(-2, -2, 2, 2).contains(pos):
                return "ico_" + key
            if L["cfg_" + key].contains(pos):
                return "cfg_" + key
        for flow, devs in (("out", self.devs_out), ("in", self.devs_in)):
            for i in range(len(devs)):
                if L[f"dev_{flow}_{i}"].contains(pos):
                    return f"dev_{flow}_{i}"
        for i in range(len(self.sessions)):
            for nm in ("prev", "play", "next"):
                if L[f"btn_{i}_{nm}"].adjusted(-2, -2, 2, 2).contains(pos):
                    return f"btn_{i}_{nm}"
        return None

    def _apply_slider(self, key, x):
        tr = self._layout()["sld_" + key]
        pct = round(max(0.0, min(1.0, (x - tr.left()) / tr.width())) * 100)
        flow = 0 if key == "out" else 1
        v = endpoint_volume(flow, set_pct=pct)
        if v is not None:
            if flow == 0:
                self.vol_out = v
                self.dock.vol = v
                self.dock.update()
            else:
                self.vol_in = v
        self.update()

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        h = self._hit(e.position())
        self.btn_press = h
        if h and h.startswith("sld_"):
            self.drag = h[4:]
            self._apply_slider(self.drag, e.position().x())

    def mouseMoveEvent(self, e):
        if self.drag:
            self._apply_slider(self.drag, e.position().x())
            return
        h = self._hit(e.position())
        if h != self.hover:
            self.hover = h
            self.update()
        self.setCursor(Qt.PointingHandCursor if h and not h.startswith("sld_")
                       else (Qt.SizeHorCursor if h else Qt.ArrowCursor))

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        was_drag, self.drag = self.drag, None
        h, self.btn_press = self.btn_press, None
        if was_drag:
            self.refresh_audio()
            return
        if h is None or self._hit(e.position()) != h:
            return
        if h.startswith("ico_"):
            flow = 0 if h == "ico_out" else 1
            v = self.vol_out if flow == 0 else self.vol_in
            if v is not None:
                endpoint_volume(flow, set_mute=not v[1])
                self.refresh_audio()
                if flow == 0:
                    self.dock.vol = self.vol_out
                    self.dock.update()
        elif h.startswith("cfg_"):
            QDesktopServices.openUrl(QUrl("ms-settings:sound"))
        elif h.startswith("dev_"):
            _, flow, i = h.split("_")
            devs = self.devs_out if flow == "out" else self.devs_in
            d = devs[int(i)]
            if not d["default"] and set_default_endpoint(d["id"], 0 if flow == "out" else 1):
                self.refresh_audio()
                self.dock.vol = self.vol_out
                self.dock.update()
        elif h.startswith("btn_"):
            _, i, nm = h.split("_")
            s = self.sessions[int(i)]
            self.dock.watcher.command(nm, s["sid"])
            if nm == "play":
                s["playing"] = not s["playing"]
                self._media_sig = None
                self.update()

    def enterEvent(self, e):
        self.dock.panel_hide.stop()

    def leaveEvent(self, e):
        self.hover = None
        self.update()
        self.dock.panel_hide.start()

# ======================================================================
#  Notch: üst çentik (boşta hap + gözler, açılınca panel)
# ======================================================================
MOD_ALT, MOD_CONTROL, MOD_NOREPEAT = 0x0001, 0x0002, 0x4000
WM_HOTKEY = 0x0312
NOTCH_HOTKEY_ID = 0xB00F


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _MSG(ctypes.Structure):
    _fields_ = [("hwnd", ctypes.c_void_p), ("message", ctypes.c_uint),
                ("wParam", ctypes.c_ulonglong), ("lParam", ctypes.c_longlong),
                ("time", ctypes.c_uint), ("pt", _POINT)]


class HotkeyFilter(QAbstractNativeEventFilter):
    """Ctrl+Alt+N: notch'u sabitler / sabiti kaldırır (global kısayol)."""

    def __init__(self, cb):
        super().__init__()
        self.cb = cb
        try:
            ok = ctypes.windll.user32.RegisterHotKey(
                None, NOTCH_HOTKEY_ID, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, ord("N"))
        except Exception:
            ok = False
        self.registered = bool(ok)

    def nativeEventFilter(self, event_type, message):
        try:
            msg = ctypes.cast(int(message), ctypes.POINTER(_MSG)).contents
            if msg.message == WM_HOTKEY and int(msg.wParam) == NOTCH_HOTKEY_ID:
                self.cb()
        except Exception:
            pass
        return False, 0




def sky_name(code):
    for top, name in ((0, "Açık"), (3, "Bulutlu"), (48, "Sisli"), (67, "Yağmurlu"),
                      (77, "Karlı"), (82, "Sağanak"), (86, "Karlı")):
        if code <= top:
            return name
    return "Fırtına"

class DeskWidget(QWidget):
    """Masaüstünde sürüklenebilir şeffaf bilgi kartı (Saat, Hava, Ezan Vakti, Su)."""
    def __init__(self, notch):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnBottomHint | Qt.Tool)
        self.notch, self.grab_at = notch, None
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(230, 180)
        g = QApplication.primaryScreen().availableGeometry()
        x, y = notch.dock.cfg.get("widget_pos") or (g.x() + g.width() - 254, g.y() + 60)
        self.move(max(g.x(), min(x, g.x() + g.width() - 230)),
                  max(g.y(), min(y, g.y() + g.height() - 180)))

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        base, dark = self.notch.dock.colors()
        fg = QColor(255, 255, 255) if dark else QColor(30, 30, 30)
        dim = QColor(fg)
        dim.setAlpha(170)
        bg = QColor(base)
        bg.setAlpha(215)
        p.setPen(QPen(QColor(255, 255, 255, 40) if dark else QColor(0, 0, 0, 35), 1))
        p.setBrush(bg)
        p.drawRoundedRect(QRectF(self.rect()), 18, 18)

        f = QFont(self.notch.tfont)
        f.setPointSizeF(26)
        p.setFont(f)
        p.setPen(fg)
        now = QDateTime.currentDateTime()
        p.drawText(QRectF(16, 10, 198, 44), Qt.AlignVCenter, now.toString("HH:mm"))

        w, t = getattr(self.notch, "weather", None), now.toString("HH:mm")
        nxt = next(((n, v) for n, v in getattr(self.notch, "prayers", {}).items() if v > t), None)
        lines = [
            QLocale.system().toString(now, "d MMMM dddd"),
            f"☁  {w['city']}: {w['temp']}° {w['sky']}" if w else "☁  Hava: yükleniyor…",
            f"🕌  {nxt[0]}: {nxt[1]}" if nxt else "🕌  Vakit: yükleniyor…",
            f"💧  Su: {self.notch._water()} bardak"
        ]
        p.setFont(self.notch.sfont)
        for i, line in enumerate(lines):
            p.setPen(dim if i == 0 else fg)
            p.drawText(QRectF(16, 58 + i * 27, 198, 22), Qt.AlignVCenter, line)

    def mousePressEvent(self, e):
        if e.button() == Qt.RightButton:
            self.notch.dock.cfg["desktop_widget"] = False
            save_cfg(self.notch.dock.cfg)
            self.hide()
        elif e.button() == Qt.LeftButton:
            self.grab_at = e.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, e):
        if self.grab_at is not None:
            self.move(e.globalPosition().toPoint() - self.grab_at)

    def mouseReleaseEvent(self, e):
        if self.grab_at is not None:
            self.grab_at = None
            self.notch.dock.cfg["widget_pos"] = [self.x(), self.y()]
            save_cfg(self.notch.dock.cfg)

class Notch(QWidget):
    """Çentik arayüzü: boşta ekranın tepesinde kompakt bir hap (gözler + saat);
    üzerine gelince / tıklayınca müzik, sistem, hava, takvim gibi sayfalar açılır.
    İmleç çekilince ya da dışarı tıklanınca kendini toplar; Ctrl+Alt+N sabitler."""
    PILL_W, PILL_H = 176, 34
    PANEL_W, PANEL_H = 740, 248
    TABS = (("Ana Sayfa", "home"), ("Müzik", "music"), ("Sistem", "sys"),
            ("Su", "water"), ("Namaz", "prayer"), ("Hava", "weather"), ("Raf", "shelf"),
            ("Takvim", "cal"))

    def __init__(self, dock):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                         | Qt.WindowDoesNotAcceptFocus)
        self.dock = dock
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.lyrics = []
        self.lyrics_key = None
        self.widget = DeskWidget(self)
        self.k = 0.0                 # 0 = hap, 1 = panel
        self.k_to = 0.0
        self.pinned = False
        self.page = "home"
        self.hover = None
        self.press = None
        self.drag_vol = False
        self.pupil = (0.0, 0.0)
        self.blink_until = 0.0
        self.blink_at = time.monotonic() + 2.2
        self._outside = 0
        self._slow = 0

        now = QDateTime.currentDateTime()
        loc = QLocale.system()
        self.time_s = loc.toString(now, "HH:mm")
        self.date_s = loc.toString(now, "d MMM ddd")

        f = self.font()
        f.setPointSizeF(8.5)
        self.sfont = f
        f2 = QFont(f)
        f2.setBold(True)
        f2.setPointSizeF(9.0)
        self.mfont = f2
        f3 = QFont(f)
        f3.setBold(True)
        f3.setPointSizeF(14.0)
        self.tfont = f3

        self.anim = QTimer(self)
        self.anim.setInterval(16)
        self.anim.timeout.connect(self._anim_step)
        self.watch = QTimer(self)
        self.watch.setInterval(100)
        self.watch.timeout.connect(self._watch)
        self.wx_timer = QTimer(self)                 # hava efekti (yalnızca Hava sekmesi açıkken)
        self.wx_timer.setInterval(40)
        self.wx_timer.timeout.connect(self.update)
        self._sysinfo = {}
        self.netmeter = ducksys.NetMeter()
        self.cal_offset = 0          # takvim: bugüne göre ay farkı
        self.cal_sel = None          # seçili gün (QDate) ya da None = bugün

        if not hasattr(self, "prayers"):
            self.prayers = {}
        if not hasattr(self, "weather"):
            self.weather = None

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            self.page = "shelf"
            self.set_open(True)
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if paths:
            shelf = self.dock.cfg.setdefault("shelf", [])
            for p in paths:
                if p not in shelf:
                    shelf.insert(0, p)
            save_cfg(self.dock.cfg)
            self.update()
        e.acceptProposedAction()

    def _fetch_lyrics(self, title, artist):
        key = (title, artist)
        if not title or key == self.lyrics_key:
            return
        self.lyrics_key = key
        self.lyrics = []
        def work():
            import urllib.parse
            try:
                q = urllib.parse.urlencode({"track_name": title, "artist_name": artist})
                req = urllib.request.Request(f"https://lrclib.net/api/get?{q}", headers={"User-Agent": f"{APP}/{APP_VERSION}"})
                with urllib.request.urlopen(req, timeout=5) as r:
                    data = json.loads(r.read().decode("utf-8"))
                parsed = []
                for line in (data.get("syncedLyrics") or "").splitlines():
                    m = re.match(r"\[(\d+):(\d+(?:\.\d+)?)\](.*)", line)
                    if m and m.group(3).strip():
                        parsed.append((int(m.group(1)) * 60 + float(m.group(2)), m.group(3).strip()))
                if self.lyrics_key == key:
                    self.lyrics = parsed
            except Exception:
                pass
        threading.Thread(target=work, daemon=True).start()

    def _current_lyric(self):
        info = self.dock.media_info
        if not info.get("has"):
            return ""
        self._fetch_lyrics(info.get("title", ""), info.get("artist", ""))
        cur = ""
        for sec, txt in self.lyrics:
            if info.get("pos", 0.0) >= sec:
                cur = txt
            else:
                break
        return cur

    # ---------- açma / kapama ----------
    def _apply_geo(self):
        g = QApplication.primaryScreen().geometry()
        w = self.PILL_W + (self.PANEL_W - self.PILL_W) * self.k
        h = self.PILL_H + (self.PANEL_H - self.PILL_H) * self.k
        self.setGeometry(int(g.x() + (g.width() - w) / 2), g.y(), int(w), int(h))

    def set_open(self, on):
        want = 1.0 if on else 0.0
        if self.k_to == want:
            return
        self.k_to = want
        if on:
            self._outside = 0
        if not self.anim.isActive():
            self.anim.start()

    def toggle_pin(self):
        self.pinned = not self.pinned
        if self.pinned:
            self.set_open(True)
        self.update()

    def _anim_step(self):
        d = self.k_to - self.k
        if abs(d) < 0.02:
            self.k = self.k_to
            self.anim.stop()
        else:
            self.k += d * 0.22
        if getattr(self, 'widget', None) and self.dock.cfg.get('desktop_widget', True):
            self.widget.show()
        self._apply_geo()
        self.update()

    # ---------- periyodik gözlem ----------
    def _update_sysinfo(self):
        """Sistem sekmesi ayrıntıları: bellek, disk, çalışma süresi, süreç sayısı, ağ hızı."""
        try:
            self._sysinfo = {
                "mem": ducksys.mem_info() or {},
                "disk": ducksys.disk_info() or {},
                "uptime": ducksys.uptime(),
                "proc": ducksys.process_count(),
                "net": self.netmeter.sample() or (0.0, 0.0),
            }
        except Exception:
            pass

    def _watch(self):
        self._slow += 1
        now = time.monotonic()
        if self.page in ("prayer", "home") and self.k > 0.1 and self._slow % 10 == 0:
            self._load_prayers()
            self.update()
        wx_on = self.page == "weather" and self.k > 0.1 and self.isVisible()
        if wx_on and not self.wx_timer.isActive():
            self.wx_timer.start()
        elif not wx_on and self.wx_timer.isActive():
            self.wx_timer.stop()
        if self._slow % 5 == 0:                      # saat
            dt = QDateTime.currentDateTime()
            loc = QLocale.system()
            t, d = loc.toString(dt, "HH:mm"), loc.toString(dt, "d MMM ddd")
            if (t, d) != (self.time_s, self.date_s):
                self.time_s, self.date_s = t, d
                if getattr(self, 'widget', None) and self.widget.isVisible():
                    self._load_prayers()
                    self._load_weather()
                    self.widget.update()
                self.update()
        if now < self.blink_until:
            self.update()                            # göz kırpma sürüyor
        elif now >= self.blink_at:
            self.blink_until = now + 0.24
            self.blink_at = self.blink_until + random.uniform(2.6, 6.4)
            self.update()
        if self.k < 0.3 and self.dock.cfg.get("notch_eyes", True) \
                and now >= self.blink_until:         # bebekler imleci izler
            gp = QCursor.pos()
            c = self.geometry().center()
            px = max(-1.0, min(1.0, (gp.x() - c.x()) / 240.0))
            py = max(-1.0, min(1.0, (gp.y() - c.y()) / 170.0))
            if abs(px - self.pupil[0]) > 0.12 or abs(py - self.pupil[1]) > 0.12:
                self.pupil = (px, py)
                self.update()
        if self._slow % 10 == 0:                     # veri: dock'un poll'ünü sürer
            self.dock.poll()
            self._update_sysinfo()
            if self.k > 0.1:
                self.update()
        if self.k > 0.9 and not self.pinned:         # imleç çekildi / dışarı tıklandı
            inside = self.geometry().contains(QCursor.pos())
            out_press = False
            try:
                if ctypes.windll.user32.GetAsyncKeyState(0x01) & 0x8000 and not inside:
                    out_press = True
            except Exception:
                pass
            if out_press:
                self.set_open(False)
            elif not inside:
                self._outside += 100
                if self._outside >= 600:
                    self.set_open(False)
            else:
                self._outside = 0

    # ---------- yerleşim ----------
    def _buttons(self):
        if self.page == "water":
            return [("+1 bardak", lambda: self._water_add(1)),
                    ("Geri al", lambda: self._water_add(-1))]
        return []

    def _card(self, p, r, c1, c2, radius=14):
        g = QLinearGradient(r.topLeft(), r.bottomRight())
        g.setColorAt(0, QColor(c1))
        g.setColorAt(1, QColor(c2))
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawRoundedRect(r, radius, radius)

    def _text(self, p, r, text, size=9, color="#ffffff", align=Qt.AlignCenter, bold=False):
        f = QFont(self.tfont if bold else self.mfont)
        f.setPointSizeF(size)
        p.setFont(f)
        p.setPen(QColor(color))
        p.drawText(r, align, text)

    def _icon(self, p, kind, x, y, s):
        """Kodla çizilen hava / vakit ikonu; (x, y) merkez, s boyut."""
        p.save()
        p.translate(x, y)
        p.scale(s / 40, s / 40)
        p.setPen(Qt.NoPen)
        if kind == "moon":
            moon, cut = QPainterPath(), QPainterPath()
            moon.addEllipse(QPointF(0, 0), 14, 14)
            cut.addEllipse(QPointF(7, -5), 12, 12)
            p.setBrush(QColor("#e2e8f0"))
            p.drawPath(moon.subtracted(cut))
        elif kind in ("Açık", "Bulutlu"):
            sx, sy = (0, 0) if kind == "Açık" else (7, -7)
            p.setPen(QPen(QColor("#fbbf24"), 2.5, Qt.SolidLine, Qt.RoundCap))
            for i in range(8):
                a = i * math.pi / 4
                p.drawLine(QPointF(sx + 13 * math.cos(a), sy + 13 * math.sin(a)),
                           QPointF(sx + 17 * math.cos(a), sy + 17 * math.sin(a)))
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#fbbf24"))
            p.drawEllipse(QPointF(sx, sy), 9, 9)
        if kind not in ("Açık", "moon"):
            p.setPen(Qt.NoPen)
            p.setBrush(QColor("#f1f5f9"))
            for cx, cy, rad in ((-7, 3, 8), (2, -2, 10), (10, 4, 7)):
                p.drawEllipse(QPointF(cx, cy), rad, rad)
            p.drawRoundedRect(QRectF(-14, 3, 30, 9), 4, 4)
            if kind != "Bulutlu":
                p.setPen(QPen(QColor("#38bdf8"), 2.5, Qt.SolidLine, Qt.RoundCap))
                for dx in (-7, 2, 11):
                    if kind == "Karlı":
                        p.drawPoint(QPointF(dx, 17))
                    else:
                        p.drawLine(QPointF(dx, 15), QPointF(dx - 3, 20))
        p.restore()

    def _paint_extra(self, p, L, fg, dim):
        W, ink, soft = self.width(), fg.name(), dim.name()
        area = QRectF(18, 46, W - 36, 190)
        if self.page == "weather":
            w = self.weather
            if not w:
                self._text(p, area, "Hava durumu bekleniyor…", color=soft)
                return
            hero = QRectF(area.x(), area.y(), 200, 190)
            wc1, wc2 = duckweather.weather_style(w["sky"])
            self._card(p, hero, wc1, wc2, 16)
            duckweather.paint_weather_effect(p, hero, w["sky"], time.monotonic())
            cx, cy = hero.center().x(), hero.y() + 86
            days = w.get("days") or []
            his = [d[2] for d in days] or [w["temp"]]
            los = [d[3] for d in days] or [w["temp"]]
            lo_all, hi_all = min(los), max(his)
            if hi_all <= lo_all:
                hi_all = lo_all + 1
            fr = (w["temp"] - lo_all) / float(hi_all - lo_all)
            fr = max(0.0, min(1.0, fr))
            p.setBrush(Qt.NoBrush)
            pen0 = QPen(QColor(255, 255, 255, 46), 8)
            pen0.setCapStyle(Qt.RoundCap)
            p.setPen(pen0)
            p.drawEllipse(QPointF(cx, cy), 46, 46)
            grad = QConicalGradient(cx, cy, 90)
            grad.setColorAt(0.0, QColor("#22c55e"))
            grad.setColorAt(0.55, QColor("#84cc16"))
            grad.setColorAt(1.0, QColor("#facc15"))
            pen1 = QPen(QBrush(grad), 8)
            pen1.setCapStyle(Qt.RoundCap)
            p.setPen(pen1)
            p.drawArc(QRectF(cx - 46, cy - 46, 92, 92), 90 * 16, int(-360 * 16 * fr))
            self._text(p, QRectF(cx - 42, cy - 28, 84, 30), f"{w['temp']}°", 22, "#ffffff", bold=True)
            self._text(p, QRectF(cx - 42, cy + 2, 84, 16), w["sky"], 9, "#e2e8f0")
            sub = w.get("city", "")
            if w.get("feels") is not None:
                sub += f" · hissedilen {w['feels']}°"
            self._text(p, QRectF(hero.x(), hero.bottom() - 20, hero.width(), 16),
                       sub, 8.5, "#cbd5e1")
            dx0 = hero.right() + 16
            row_h = 44
            y0 = area.y() + 4
            bx0 = dx0 + 124
            bx1 = W - 18 - 48
            bw = max(60.0, bx1 - bx0)
            for i, (day, sky, hi_, lo_) in enumerate(days[:4]):
                ry = y0 + i * row_h
                ym = ry + row_h / 2
                if i == 0:
                    label = "Bugün"
                elif i == 1:
                    label = "Yarın"
                else:
                    label = self._day_short(day)
                p.setFont(self.mfont if i == 0 else self.sfont)
                p.setPen(QColor("#ffffff") if i == 0 else QColor("#cbd5e1"))
                p.drawText(QRectF(dx0, ry, 56, row_h), Qt.AlignLeft | Qt.AlignVCenter, label)
                self._icon(p, sky, dx0 + 76, ym, 28)
                self._text(p, QRectF(dx0 + 96, ry, 26, row_h), f"{lo_}°", 9, "#94a3b8",
                           Qt.AlignRight | Qt.AlignVCenter)
                bar = QRectF(bx0, ym - 3, bw, 6)
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 255, 255, 40))
                p.drawRoundedRect(bar, 3, 3)
                xa = bx0 + bw * max(0.0, (lo_ - lo_all) / float(hi_all - lo_all))
                xb = bx0 + bw * max(0.0, min(1.0, (hi_ - lo_all) / float(hi_all - lo_all)))
                if xb - xa < 10:
                    xb = xa + 10
                g2 = QLinearGradient(xa, 0, xb, 0)
                g2.setColorAt(0.0, QColor("#22c55e"))
                g2.setColorAt(0.6, QColor("#eab308"))
                g2.setColorAt(1.0, QColor("#f97316"))
                p.setBrush(QBrush(g2))
                p.drawRoundedRect(QRectF(xa, ym - 3, xb - xa, 6), 3, 3)
                p.setBrush(QColor("#ffffff"))
                p.drawEllipse(QPointF(xb - 3.5, ym), 3.5, 3.5)
                self._text(p, QRectF(bx1 + 4, ry, 42, row_h), f"{hi_}°", 9.5, "#ffffff",
                           Qt.AlignRight | Qt.AlignVCenter)
            return
        if self.page == "prayer":
            if not self.prayers:
                err = getattr(self, "prayer_err", "")
                self._text(p, area, f"Vakitler alınamadı, tekrar denenecek.\n{err}" if err
                           else "Vakitler yükleniyor…", color=soft)
                return
            now = QDateTime.currentDateTime().time()
            now_s = now.hour() * 3600 + now.minute() * 60 + now.second()
            items = sorted(((n, t, int(t[:2]) * 3600 + int(t[3:5]) * 60)
                            for n, t in self.prayers.items()), key=lambda x: x[2])
            nxt = next(((n, t, s_) for n, t, s_ in items if s_ > now_s), None)
            if nxt is None:
                n0, t0, s0 = items[0]
                nxt = (n0, t0, s0 + 86400)
            nn, nt, ns = nxt
            prev = [it for it in items if it[2] <= now_s and it[2] < ns]
            if prev:
                pn, pt, ps = prev[-1]
            else:
                pn, pt, ps = items[-1][0], items[-1][1], items[-1][2] - 86400
            left = ns - now_s
            span = ns - ps
            frac = 0.0 if span <= 0 else max(0.0, min(1.0, (now_s - ps) / float(span)))
            cx, cy = 76, 44 + 62
            rr = QRectF(cx - 42, cy - 42, 84, 84)
            pen0 = QPen(QColor(255, 255, 255, 40), 7)
            pen0.setCapStyle(Qt.RoundCap)
            p.setBrush(Qt.NoBrush)
            p.setPen(pen0)
            p.drawEllipse(QPointF(cx, cy), 42, 42)
            pen1 = QPen(QColor("#38bdf8"), 7)
            pen1.setCapStyle(Qt.RoundCap)
            p.setPen(pen1)
            p.drawArc(rr, 90 * 16, int(-360 * 16 * frac))
            self._text(p, QRectF(cx - 38, cy - 22, 76, 18), nn, 9.5, "#cbd5e1")
            self._text(p, QRectF(cx - 38, cy - 2, 76, 24), nt, 15, "#ffffff", bold=True)
            self._text(p, QRectF(140, 48, 260, 44), nn, 26, "#ffffff",
                       Qt.AlignLeft | Qt.AlignVCenter, bold=True)
            hh, rem = divmod(left, 3600)
            mm, ss = divmod(rem, 60)
            self._text(p, QRectF(140, 92, 280, 26), f"{hh:02d}:{mm:02d}:{ss:02d} kaldı",
                       15, "#e2e8f0", Qt.AlignLeft | Qt.AlignVCenter, bold=True)
            bar = QRectF(140, 128, 250, 6)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 40))
            p.drawRoundedRect(bar, 3, 3)
            p.setBrush(QColor("#38bdf8"))
            p.drawRoundedRect(QRectF(bar.x(), bar.y(), max(6.0, bar.width() * frac), bar.height()), 3, 3)
            p.setBrush(QColor("#ffffff"))
            p.drawEllipse(QPointF(bar.x() + bar.width() * frac, bar.center().y()), 5, 5)
            self._text(p, QRectF(140, 138, 300, 16), f"{pn} {pt} → {nn} {nt}",
                       8.5, "#94a3b8", Qt.AlignLeft | Qt.AlignVCenter)
            self._text(p, QRectF(W - 178, 56, 160, 14), "Konum", 8, "#94a3b8",
                       Qt.AlignRight | Qt.AlignVCenter)
            self._text(p, QRectF(W - 178, 72, 160, 22),
                       self.dock.cfg.get("prayer_city", "Istanbul"), 13, "#ffffff",
                       Qt.AlignRight | Qt.AlignVCenter, bold=True)
            for i, (name, t) in enumerate(self.prayers.items()):
                r = L[f"pr_{i}"]
                on = name == nn
                if on:
                    self._card(p, r, "#0e7490", "#0b2b40", 11)
                    p.setPen(QPen(QColor("#38bdf8"), 1.5))
                    p.setBrush(Qt.NoBrush)
                    p.drawRoundedRect(r, 11, 11)
                else:
                    self._card(p, r, "#1e293b", "#0f172a", 11)
                self._text(p, QRectF(r.x(), r.y() + 5, r.width(), 16), name, 8.5,
                           "#ffffff" if on else "#94a3b8")
                self._text(p, QRectF(r.x(), r.y() + 21, r.width(), 22), t, 11.5,
                           "#ffffff", bold=True)
            return
        if self.page == "cal":
            today = QDate.currentDate()
            sel = getattr(self, "cal_sel", None) or today
            cards = L["cal_cards"]
            for ci, month in enumerate(self._cal_months()):
                card = cards[ci]
                self._card(p, card, "#312e81" if ci == 0 else "#1e293b", "#0f172a")
                self._text(p, QRectF(card.x() + 30, card.y() + 3, card.width() - 60, 22),
                           QLocale.system().toString(month, "MMMM yyyy"), 11, bold=True)
                for key, arrow in (("cal_prev", "\u2039"), ("cal_next", "\u203a")):
                    r = L[key]
                    if self.hover == ("calnav", -1 if key == "cal_prev" else 1):
                        p.setPen(Qt.NoPen)
                        hc = QColor(fg)
                        hc.setAlpha(30)
                        p.setBrush(hc)
                        p.drawEllipse(r.center(), 11, 11)
                    self._text(p, r, arrow, 14, "#e2e8f0", bold=True)
                cw2 = (card.width() - 20) / 7
                for c, wd in enumerate(("Pt", "Sa", "\u00c7a", "Pe", "Cu", "Ct", "Pz")):
                    self._text(p, QRectF(card.x() + 10 + c * cw2, card.y() + 28, cw2, 16),
                               wd, 7.5, "#94a3b8")
            for rect, date_ in L["cal_cells"]:
                is_sel = date_ == sel
                is_today = date_ == today
                if self.hover == ("calday", date_) and not is_sel:
                    p.setPen(Qt.NoPen)
                    hc = QColor(fg)
                    hc.setAlpha(26)
                    p.setBrush(hc)
                    p.drawEllipse(rect.center(), 10, 10)
                if is_today and not is_sel:
                    p.setPen(QPen(QColor("#38bdf8"), 1.5))
                    p.setBrush(Qt.NoBrush)
                    p.drawEllipse(rect.center(), 10, 10)
                if is_sel:
                    p.setPen(Qt.NoPen)
                    p.setBrush(QColor("#0ea5e9"))
                    p.drawEllipse(rect.center(), 10, 10)
                col = "#ffffff" if is_sel else ("#fda4af" if date_.dayOfWeek() > 5 else
                                                ("#7dd3fc" if is_today else "#e2e8f0"))
                self._text(p, rect, str(date_.day()), 8.5, col)
            sel_txt = QLocale.system().toString(sel, "d MMMM yyyy, dddd")
            self._text(p, QRectF(18, 226, W - 112, 16), "Seçili: " + sel_txt, 8.5, "#cbd5e1",
                       Qt.AlignLeft | Qt.AlignVCenter)
            btn = L["cal_today"]
            if self.hover == ("caltoday", None):
                p.setPen(Qt.NoPen)
                hc = QColor(fg)
                hc.setAlpha(30)
                p.setBrush(hc)
                p.drawRoundedRect(btn, 8, 8)
            self._text(p, btn, "Bugün", 8.5, "#7dd3fc", bold=True)
            return
        hero = QRectF(18, 46, W - 36, 116)
        n, goal = self._water(), self.dock.cfg.get("water_goal", 8)
        self._card(p, hero, "#075985", "#0f172a")
        self._text(p, QRectF(hero.x() + 20, hero.y() + 14, 160, 50), f"{n} / {goal}", 28, align=Qt.AlignLeft, bold=True)
        msg = "Hedef tamam!" if n >= goal else f"{goal - n} bardak kaldı"
        self._text(p, QRectF(hero.x() + 22, hero.y() + 72, 160, 22), msg, 10, "#bae6fd", Qt.AlignLeft)
        step = (hero.width() - 210) / goal
        for i in range(goal):
            x, y = hero.x() + 200 + i * step, hero.y() + 28
            gw = min(38, step - 8)
            glass = QPainterPath()
            glass.addPolygon(QPolygonF([QPointF(x, y), QPointF(x + gw, y),
                                        QPointF(x + gw * .82, y + 60), QPointF(x + gw * .18, y + 60)]))
            glass.closeSubpath()
            if i < n:
                p.save()
                p.setClipPath(glass)
                p.fillRect(QRectF(x, y + 12, gw, 50), QColor("#38bdf8"))
                p.restore()
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor("#e0f2fe"), 2))
            p.drawPath(glass)
        accent = "#0284c7"
        for i, (label, _) in enumerate(self._buttons()):
            r = L[f"act_{i}"]
            hot = self.hover == ("act", i)
            self._card(p, r, accent if i == 0 or hot else "#334155", accent if i == 0 else "#334155", 11)
            self._text(p, r, label, 10, bold=True)


    def panel_layout(self):
        W = self.width()
        L = {}
        x0, x1 = 18.0, W - 18.0
        tx = x0
        for label, pid in self.TABS:
            L["tab_" + pid] = QRectF(tx, 6, 62, 26)
            tx += 65
        L["pin"] = QRectF(x1 - 28, 6, 26, 26)
        L["gear"] = QRectF(x1 - 60, 6, 26, 26)
        L["sep"] = 38.0
        py = 46.0
        if self.page == "home":
            hy = py
            L["hm_block"] = QRectF(x0, hy, 190, 190)
            L["hm_art"] = QRectF(x0 + 8, hy + 8, 76, 76)
            L["hm_title"] = QRectF(x0 + 8, hy + 94, 174, 20)
            L["hm_artist"] = QRectF(x0 + 8, hy + 113, 174, 16)
            L["hm_prev"] = QRectF(x0 + 12, hy + 146, 30, 30)
            L["hm_play"] = QRectF(x0 + 50, hy + 142, 36, 36)
            L["hm_next"] = QRectF(x0 + 94, hy + 146, 30, 30)
            L["hm_cal"] = QRectF(x0 + 198, hy, 150, 190)
            L["hm_weather"] = QRectF(x0 + 356, hy, 110, 190)
            L["hm_water"] = QRectF(x0 + 474, hy, x1 - (x0 + 474), 190)
            L["hw_add"] = QRectF(x0 + 478, hy + 152, 106, 28)
        elif self.page == "music":
            L["art"] = QRectF(x0, py, 96, 96)
            tw = x1 - 24 - (x0 + 112)
            L["title"] = QRectF(x0 + 112, py + 6, tw, 22)
            L["artist"] = QRectF(x0 + 112, py + 30, tw, 17)
            for i, nm in enumerate(("prev", "play", "next")):
                L["btn_" + nm] = QRectF(x0 + 112 + i * 44, py + 56, 34, 34)
            L["vol_pill"] = QRectF(x0, py + 112, 232, 28)
            L["spk"] = QRectF(x0 + 6, py + 114, 24, 24)
            L["vol_track"] = QRectF(x0 + 38, py + 123, 118, 6)
            L["vol_pct"] = QRectF(x0 + 162, py + 114, 62, 24)
        elif self.page == "sys":
            ring_y = py + 37
            centers = [W * k / 8 for k in (1, 3, 5, 7)]
            L["rings"] = [QRectF(cx - 37, ring_y - 37, 74, 74) for cx in centers]
            L["labels"] = [QRectF(cx - 70, ring_y + 42, 140, 16) for cx in centers]
            tw = (x1 - x0 - 3 * 8) / 4
            for row in range(2):
                ty = py + 106 + row * 42
                for i in range(4):
                    L[f"tile_{row}_{i}"] = QRectF(x0 + i * (tw + 8), ty, tw, 38)
            L["bat_tile"] = L["tile_1_1"]
            L["vol_tile"] = L["tile_1_2"]
        elif self.page == "prayer":
            ng = 6
            gap = 6
            cw = (x1 - x0 - gap * (ng - 1)) / ng
            for i in range(ng):
                L[f"pr_{i}"] = QRectF(x0 + i * (cw + gap), 172, cw, 48)
        elif self.page in ("water", "weather"):
            L["big"] = QRectF(x0, py + 8, x1 - x0, 76)
            n = len(self._buttons())
            for i in range(n):
                bw = (x1 - x0 - 8 * (n - 1)) / n
                L[f"act_{i}"] = QRectF(x0 + i * (bw + 8), py + 124, bw, 36)
        elif self.page == "shelf":
            for i in range(5):
                y = py + i * 30
                L[f"srow_{i}"] = QRectF(x0, y, x1 - x0, 28)
                L[f"sdel_{i}"] = QRectF(x1 - 22, y + 7, 14, 14)
            L["sadd"] = QRectF(x0, py + 152, x1 - x0, 28)
        elif self.page == "cal":
            cw = (W - 46) / 2
            L["cal_cards"] = [QRectF(18, 44, cw, 178), QRectF(18 + (W - 28) / 2, 44, cw, 178)]
            L["cal_prev"] = QRectF(L["cal_cards"][0].left() + 4, 46, 24, 22)
            L["cal_next"] = QRectF(L["cal_cards"][1].right() - 28, 46, 24, 22)
            L["cal_today"] = QRectF(x1 - 70, 224, 70, 18)
            L["cal_cells"] = self._cal_cells(L["cal_cards"])
        return L

    def _cal_months(self):
        """Takvimde gösterilen iki ay (cal_offset'e göre)."""
        today = QDate.currentDate()
        first = QDate(today.year(), today.month(), 1).addMonths(int(getattr(self, "cal_offset", 0)))
        return [first, first.addMonths(1)]

    def _cal_cells(self, cards):
        """Takvim ızgarası: [(QRectF, QDate), ...]; çizim ve tıklama aynı geometriyi kullanır."""
        import calendar
        cells = []
        for ci, month in enumerate(self._cal_months()):
            card = cards[ci]
            cw = (card.width() - 20) / 7
            for r, week in enumerate(calendar.monthcalendar(month.year(), month.month())):
                for c, day in enumerate(week):
                    if day:
                        rect = QRectF(card.x() + 10 + c * cw, card.y() + 48 + r * 20, cw, 20)
                        cells.append((rect, QDate(month.year(), month.month(), day)))
        return cells

    # ---------- çizim ----------
    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        base, dark = self.dock.colors()
        fg = QColor(255, 255, 255) if dark else QColor(30, 30, 30)
        dim = QColor(fg)
        dim.setAlpha(150)
        r = QRectF(0, 0, self.width(), self.height())
        rad = 17 + 3 * self.k
        path = QPainterPath()                        # tepesi ekrana yapışık, altı yuvarlak
        path.moveTo(r.left(), r.top())
        path.lineTo(r.right(), r.top())
        path.lineTo(r.right(), r.bottom() - rad)
        path.quadTo(r.right(), r.bottom(), r.right() - rad, r.bottom())
        path.lineTo(r.left() + rad, r.bottom())
        path.quadTo(r.left(), r.bottom(), r.left(), r.bottom() - rad)
        path.closeSubpath()
        bgc = QColor(base)
        bgc.setAlpha(248)
        p.setPen(QPen(QColor(255, 255, 255, 45) if dark else QColor(0, 0, 0, 45), 1))
        p.setBrush(bgc)
        p.drawPath(path)
        p.setClipPath(path)
        if self.k < 0.55:
            p.setOpacity(max(0.0, 1.0 - self.k * 1.9))
            self._paint_pill(p, fg, dim, dark)
        if self.k >= 0.45:
            p.setOpacity(min(1.0, max(0.0, (self.k - 0.45) / 0.55)))
            self._paint_panel(p, fg, dim, dark)
        p.setOpacity(1.0)

    def _paint_pill(self, p, fg, dim, dark):
        W, H = self.width(), self.height()
        cy = H * 0.62
        eyes_on = self.dock.cfg.get("notch_eyes", True)
        if eyes_on:
            now = time.monotonic()
            sc = 1.0
            if now < self.blink_until:
                ph = max(0.0, min(1.0, (self.blink_until - now) / 0.24))
                sc = max(0.06, 1.0 - 0.94 * math.sin(math.pi * ph))
            self._draw_eyes(p, 36, cy, sc, fg, dark)
        p.setFont(self.tfont)
        p.setPen(fg)
        tr = QRectF(W - 116, 0, 100, H) if eyes_on else QRectF(0, 0, W - 16, H)
        p.drawText(tr, Qt.AlignRight | Qt.AlignVCenter, self.time_s or "--:--")
        if self.dock.media_info.get("has"):
            p.setFont(self.mfont)
            p.setPen(dim)
            p.drawText(QRectF(tr.left() - 22, 0, 18, H), Qt.AlignCenter, "♪")

    def _draw_eyes(self, p, cx, cy, sc, fg, dark):
        pw, ph = 8.0, 11.0
        pupil = QColor(22, 24, 30) if dark else QColor(245, 245, 245)
        for sx in (-1, 1):
            ex = cx + sx * 10.5
            p.setPen(Qt.NoPen)
            p.setBrush(fg)
            if sc < 0.18:
                p.drawRoundedRect(QRectF(ex - pw / 2, cy - 0.8, pw, 1.6), 0.8, 0.8)
            else:
                p.drawEllipse(QPointF(ex, cy), pw / 2, ph * sc / 2)
                p.setBrush(pupil)
                p.drawEllipse(QPointF(ex + self.pupil[0] * 2.0, cy + self.pupil[1] * 1.6),
                              2.0, 2.0)

    def _paint_panel(self, p, fg, dim, dark):
        L = self.panel_layout()
        x0, x1 = 18.0, self.width() - 18.0
        p.setFont(self.sfont)
        for label, pid in self.TABS:
            r = L["tab_" + pid]
            act = self.page == pid
            if act or self.hover == ("tab", pid):
                p.setPen(Qt.NoPen)
                c = QColor(fg)
                c.setAlpha(34 if act else 20)
                p.setBrush(c)
                p.drawRoundedRect(r, 7, 7)
            p.setPen(fg if act else dim)
            p.drawText(r, Qt.AlignCenter, label)
        self._draw_pin(p, L["pin"], fg, self.pinned, self.hover == ("pin", None))
        if self.hover == ("gear", None):
            p.setPen(Qt.NoPen)
            hc = QColor(fg)
            hc.setAlpha(20)
            p.setBrush(hc)
            p.drawRoundedRect(L["gear"], 7, 7)
        gpix = self.dock.gear_pix
        p.drawPixmap(L["gear"].adjusted(3, 3, -3, -3), gpix, QRectF(gpix.rect()))
        p.setPen(QColor(fg.red(), fg.green(), fg.blue(), 40))
        p.drawLine(QPointF(x0, L["sep"]), QPointF(x1, L["sep"]))
        if self.page == "home":
            self._paint_home(p, L, fg, dim)
        elif self.page == "music":
            self._paint_music(p, L, fg, dim, dark)
        elif self.page == "sys":
            self._paint_sys(p, L, fg, dim)
        elif self.page == "shelf":
            self._paint_shelf(p, L, fg, dim)
        elif self.page in ("water", "prayer", "weather", "cal"):
            self._paint_extra(p, L, fg, dim)

    def _next_prayer(self):
        """Sonraki vakit: (ad, saat, kalan saniye) ya da None."""
        try:
            if not self.prayers:
                return None
            now = QDateTime.currentDateTime().time()
            now_s = now.hour() * 3600 + now.minute() * 60 + now.second()
            items = sorted(((n, t, int(t[:2]) * 3600 + int(t[3:5]) * 60)
                            for n, t in self.prayers.items()), key=lambda x: x[2])
            for n, t, sec in items:
                if sec > now_s:
                    return n, t, sec - now_s
            n, t, sec = items[0]
            return n, t, sec + 86400 - now_s
        except Exception:
            return None

    def _day_short(self, day):
        """'MM-DD' → 'Pzt' gibi kısa gün adı; anlaşılmazsa olduğu gibi."""
        try:
            m_ = int(str(day)[-5:-3])
            dd = int(str(day)[-2:])
            today = QDate.currentDate()
            yr = today.year() + (1 if m_ < today.month() - 6 else 0)
            qd = QDate(yr, m_, dd)
            if not qd.isValid():
                return str(day)
            return ("Pzt", "Sal", "Çar", "Per", "Cum", "Cmt", "Paz")[qd.dayOfWeek() - 1]
        except Exception:
            return str(day)

    def _paint_home(self, p, L, fg, dim):
        """Ana Sayfa: müzik · hafta şeridi + sonraki vakit · hava · su halkası."""
        info = self.dock.media_info
        self._card(p, L["hm_block"], "#1e293b", "#0f172a", 14)
        art = L["hm_art"]
        pix = self.dock.media_pix
        if info.get("has") and pix is not None:
            path = QPainterPath()
            path.addRoundedRect(art, 10, 10)
            p.save()
            p.setClipPath(path)
            p.drawPixmap(art, pix, QRectF(pix.rect()))
            p.restore()
        else:
            self._card(p, art, "#334155", "#1e293b", 10)
            p.setFont(self.tfont)
            p.setPen(QColor(255, 255, 255, 170))
            p.drawText(art, Qt.AlignCenter, "♪")
        p.setFont(self.mfont)
        p.setPen(QColor("#ffffff"))
        t = QFontMetrics(self.mfont).elidedText(info.get("title") or "Çalan yok",
                                                Qt.ElideRight, int(L["hm_title"].width()))
        p.drawText(L["hm_title"], Qt.AlignLeft | Qt.AlignVCenter, t)
        p.setFont(self.sfont)
        p.setPen(QColor("#94a3b8"))
        a = QFontMetrics(self.sfont).elidedText(info.get("artist") or "", Qt.ElideRight,
                                                int(L["hm_artist"].width()))
        p.drawText(L["hm_artist"], Qt.AlignLeft | Qt.AlignVCenter, a)
        for nm in ("prev", "play", "next"):
            r = L["hm_" + nm]
            if self.hover == ("mbtn", nm):
                p.setPen(Qt.NoPen)
                hc = QColor(255, 255, 255, 28)
                p.setBrush(hc)
                p.drawEllipse(r.center(), 16, 16)
            kind = ("pause" if info.get("playing") else "play") if nm == "play" else nm
            draw_media_btn(p, kind, r, QColor("#ffffff"))
        cb = L["hm_cal"]
        self._card(p, cb, "#1e293b", "#0f172a", 14)
        today = QDate.currentDate()
        self._text(p, QRectF(cb.x(), cb.y() + 6, cb.width(), 16),
                   QLocale.system().toString(today, "MMMM yyyy"), 8.5, "#cbd5e1")
        start = today.addDays(1 - today.dayOfWeek())
        cw = cb.width() / 7.0
        for i in range(7):
            d = start.addDays(i)
            cell = QRectF(cb.x() + i * cw, cb.y() + 24, cw, 42)
            self._text(p, QRectF(cell.x(), cell.y(), cw, 14),
                       ("Pt", "Sa", "Ça", "Pe", "Cu", "Ct", "Pz")[i], 6.5, "#94a3b8")
            if d == today:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#0ea5e9"))
                p.drawEllipse(QPointF(cell.center().x(), cell.y() + 27), 10, 10)
                col = "#ffffff"
            else:
                col = "#e2e8f0" if d.month() == today.month() else "#64748b"
            self._text(p, QRectF(cell.x(), cell.y() + 17, cw, 20), str(d.day()), 9.5,
                       col, bold=(d == today))
        p.setPen(QPen(QColor(255, 255, 255, 30), 1))
        p.drawLine(QPointF(cb.x() + 10, cb.y() + 74), QPointF(cb.right() - 10, cb.y() + 74))
        np = self._next_prayer()
        if np:
            nn, nt, left = np
            hh, mm = divmod(left // 60, 60)
            self._text(p, QRectF(cb.x() + 10, cb.y() + 84, cb.width() - 20, 14),
                       "Sonraki vakit", 8, "#94a3b8", Qt.AlignLeft | Qt.AlignVCenter)
            self._text(p, QRectF(cb.x() + 10, cb.y() + 100, cb.width() - 20, 20),
                       f"{nn}  {nt}", 10.5, "#ffffff", Qt.AlignLeft | Qt.AlignVCenter, True)
            self._text(p, QRectF(cb.x() + 10, cb.y() + 122, cb.width() - 20, 16),
                       f"{hh} sa {mm} dk kaldı", 8.5, "#7dd3fc",
                       Qt.AlignLeft | Qt.AlignVCenter)
        else:
            self._text(p, QRectF(cb.x() + 10, cb.y() + 84, cb.width() - 20, 40),
                       "Vakitler yükleniyor…", 8.5, "#94a3b8",
                       Qt.AlignLeft | Qt.AlignVCenter)
        wb = L["hm_weather"]
        self._card(p, wb, "#1e293b", "#0f172a", 14)
        w = self.weather
        if w:
            self._icon(p, w["sky"], wb.center().x(), wb.y() + 36, 44)
            self._text(p, QRectF(wb.x(), wb.y() + 60, wb.width(), 36), f"{w['temp']}°", 22, "#ffffff", bold=True)
            self._text(p, QRectF(wb.x(), wb.y() + 98, wb.width(), 16), w["sky"], 9, "#e2e8f0")
            self._text(p, QRectF(wb.x(), wb.y() + 116, wb.width(), 14), w.get("city", ""), 7.5, "#94a3b8")
        else:
            self._text(p, wb, "Hava\nyükleniyor…", 8.5, "#94a3b8")
        wa = L["hm_water"]
        self._card(p, wa, "#1e293b", "#0f172a", 14)
        n, goal = self._water(), max(1, self.dock.cfg.get("water_goal", 8))
        pct = max(0.0, min(1.0, n / float(goal)))
        cx, cy = wa.center().x(), wa.y() + 58
        p.setBrush(Qt.NoBrush)
        pen0 = QPen(QColor(255, 255, 255, 40), 6)
        p.setPen(pen0)
        p.drawEllipse(QPointF(cx, cy), 31, 31)
        pen1 = QPen(QColor("#38bdf8"), 6)
        pen1.setCapStyle(Qt.RoundCap)
        p.setPen(pen1)
        p.drawArc(QRectF(cx - 31, cy - 31, 62, 62), 90 * 16, int(-360 * 16 * pct))
        self._text(p, QRectF(cx - 28, cy - 12, 56, 24), f"%{int(pct * 100)}", 13, "#ffffff", bold=True)
        self._text(p, QRectF(wa.x(), cy + 36, wa.width(), 14), f"{n} / {goal} bardak", 8.5, "#cbd5e1")
        btn = L["hw_add"]
        hot = self.hover == ("hwadd", None)
        self._card(p, btn, "#0ea5e9" if hot else "#0284c7", "#0369a1" if hot else "#075985", 10)
        self._text(p, btn, "+1 bardak", 9, "#ffffff", bold=True)

    def _draw_pin(self, p, r, fg, active, hov):
        if hov or active:
            p.setPen(Qt.NoPen)
            c = QColor(fg)
            c.setAlpha(34 if active else 20)
            p.setBrush(c)
            p.drawRoundedRect(r, 7, 7)
        col = fg if active else QColor(fg.red(), fg.green(), fg.blue(), 170)
        pen = QPen(col, 1.7)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        cx, cy = r.center().x(), r.center().y()
        p.drawEllipse(QPointF(cx, cy - 2), 3.4, 3.4)
        if active:
            p.setPen(Qt.NoPen)
            p.setBrush(col)
            p.drawEllipse(QPointF(cx, cy - 2), 1.8, 1.8)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
        p.drawLine(QPointF(cx, cy + 1.4), QPointF(cx, cy + 8.5))

    def _paint_music(self, p, L, fg, dim, dark):
        info = self.dock.media_info
        pix = self.dock.media_pix
        art = L["art"]
        c1, c2 = art_colors(pix)
        self._card(p, QRectF(10, 40, self.width() - 20, 198), c1.darker(190), "#0f172a")
        fg, dim = QColor("#ffffff"), QColor("#cbd5e1")
        dark = True
        if info.get("has") and pix is not None:
            path = QPainterPath()
            path.addRoundedRect(art, 10, 10)
            p.save()
            p.setClipPath(path)
            p.drawPixmap(art, pix, QRectF(pix.rect()))
            p.restore()
        else:
            c1, c2 = art_colors(pix)
            grad = QLinearGradient(art.topLeft(), art.bottomRight())
            grad.setColorAt(0, c1)
            grad.setColorAt(1, c2)
            p.setPen(QPen(QColor(255, 255, 255, 40) if dark else QColor(0, 0, 0, 25), 1))
            p.setBrush(grad)
            p.drawRoundedRect(art, 10, 10)
            p.setFont(self.tfont)
            p.setPen(QColor(255, 255, 255, 210) if info.get("has") else dim)
            p.drawText(art, Qt.AlignCenter, "♪")
        p.setFont(self.mfont)
        p.setPen(fg)
        t = QFontMetrics(self.mfont).elidedText(info.get("title") or "Çalan yok",
                                                Qt.ElideRight, int(L["title"].width()))
        p.drawText(L["title"], Qt.AlignLeft | Qt.AlignVCenter, t)
        p.setFont(self.sfont)
        p.setPen(dim)
        a = QFontMetrics(self.sfont).elidedText(info.get("artist") or "",
                                                Qt.ElideRight, int(L["artist"].width()))
        p.drawText(L["artist"], Qt.AlignLeft | Qt.AlignVCenter, a)
        lyric = self._current_lyric()
        if lyric:
            p.setPen(QColor(14, 165, 183))
            p.drawText(QRectF(L["artist"].left(), L["artist"].bottom() + 1, L["artist"].width(), 16), Qt.AlignLeft | Qt.AlignVCenter, lyric)
        for nm in ("prev", "play", "next"):
            r = L["btn_" + nm]
            if self.hover == ("mbtn", nm):
                p.setPen(Qt.NoPen)
                hc = QColor(fg)
                hc.setAlpha(24)
                p.setBrush(hc)
                p.drawEllipse(r.center(), 17, 17)
            kind = ("pause" if info.get("playing") else "play") if nm == "play" else nm
            draw_media_btn(p, kind, r, fg)
        vol = self.dock.vol
        muted = bool(vol and vol[1])
        pill = L["vol_pill"]
        hot = self.hover in (("vol", None), ("mute", None))
        p.setPen(QPen(QColor(255, 255, 255, 50 if hot else 34), 1))
        p.setBrush(QColor(255, 255, 255, 22 if hot else 12))
        p.drawRoundedRect(pill, pill.height() / 2, pill.height() / 2)
        self._draw_spk_small(p, L["spk"], dim if muted else fg, muted)
        tr = L["vol_track"]
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(255, 255, 255, 42))
        p.drawRoundedRect(tr, tr.height() / 2, tr.height() / 2)
        pct = (vol[0] if vol else 0) / 100.0
        acc = QColor(14, 165, 183) if not muted else QColor(255, 255, 255, 120)
        p.setBrush(acc)
        p.drawRoundedRect(QRectF(tr.left(), tr.top(), max(tr.height(), tr.width() * pct), tr.height()),
                          tr.height() / 2, tr.height() / 2)
        kx = tr.left() + tr.width() * pct
        p.setPen(QPen(QColor(0, 0, 0, 70), 1))
        p.setBrush(QColor(245, 245, 245))
        p.drawEllipse(QPointF(kx, tr.center().y()), 7.5, 7.5)
        p.setFont(self.sfont)
        p.setPen(QColor("#e2e8f0") if not muted else dim)
        p.drawText(L["vol_pct"], Qt.AlignLeft | Qt.AlignVCenter,
                   "Sessiz" if muted else f"%{vol[0] if vol else 0}")

    def _draw_spk_small(self, p, r, col, muted):
        cx, cy = r.center().x(), r.center().y()
        w, h = r.width(), r.height()
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        p.drawRect(QRectF(cx - w * 0.36, cy - h * 0.17, w * 0.2, h * 0.34))
        p.drawPolygon(QPolygonF([QPointF(cx - w * 0.16, cy - h * 0.17),
                                 QPointF(cx + w * 0.08, cy - h * 0.36),
                                 QPointF(cx + w * 0.08, cy + h * 0.36),
                                 QPointF(cx - w * 0.16, cy + h * 0.17)]))
        pen = QPen(col, 1.6)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        if muted:
            p.drawLine(QPointF(cx + w * 0.18, cy - h * 0.16), QPointF(cx + w * 0.42, cy + h * 0.16))
            p.drawLine(QPointF(cx + w * 0.42, cy - h * 0.16), QPointF(cx + w * 0.18, cy + h * 0.16))
        else:
            p.drawArc(QRectF(cx + w * 0.06, cy - h * 0.24, w * 0.3, h * 0.48),
                      -55 * 16, 110 * 16)

    @staticmethod
    def _temp_col(t):
        if t is None:
            return QColor(100, 116, 139)
        if t >= 85:
            return QColor(239, 68, 68)
        if t >= 70:
            return QColor(245, 158, 11)
        return QColor(14, 165, 183)

    def _paint_sys(self, p, L, fg, dim):
        d = self.dock
        temp, fan = d.sens.temp, d.sens.fan
        vals = [
            (None if d.cpu_pct is None else d.cpu_pct / 100.0, "CPU",
             QColor(14, 165, 183), f"%{d.cpu_pct}" if d.cpu_pct is not None else "–"),
            (None if d.ram_pct is None else d.ram_pct / 100.0, "RAM",
             QColor(139, 92, 246), f"%{d.ram_pct}" if d.ram_pct is not None else "–"),
            (None if temp is None else min(100.0, temp / 100.0), "Sıcaklık",
             self._temp_col(temp), f"{temp:.0f}°" if temp is not None else "–"),
            (None if fan is None else min(100.0, fan / 2400.0), "Fan",
             QColor(59, 130, 246), f"{fan:.0f}" if fan is not None else "–"),
        ]
        for i, (pct, label, col, vtxt) in enumerate(vals):
            ring = L["rings"][i]
            self._card(p, QRectF(ring.center().x() - (self.width() / 4 - 20) / 2, 44,
                                 self.width() / 4 - 20, 104), col.darker(260), "#111827")
            fg, dim = QColor("#ffffff"), QColor("#cbd5e1")
            track = QColor(fg)
            track.setAlpha(30)
            pen = QPen(track, 5)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(ring.center(), 32, 32)
            if pct is not None:
                pen = QPen(col, 5)
                pen.setCapStyle(Qt.RoundCap)
                p.setPen(pen)
                p.drawArc(ring.adjusted(5, 5, -5, -5), 90 * 16, int(-360 * 16 * pct))
            p.setFont(self.mfont)
            p.setPen(fg)
            p.drawText(ring, Qt.AlignCenter, vtxt)
            p.setFont(self.sfont)
            p.setPen(dim)
            p.drawText(L["labels"][i], Qt.AlignHCenter | Qt.AlignVCenter, label)
        si = getattr(self, "_sysinfo", None) or {}
        mem, disk = si.get("mem") or {}, si.get("disk") or {}
        up, proc = si.get("uptime"), si.get("proc")
        down, upb = si.get("net") or (0.0, 0.0)
        bat = d.bat
        vol = d.vol
        tiles = [
            ("Disk " + str(disk.get("drive", "C:")),
             "–" if not disk else
             f"%{disk.get('pct', 0)} · {ducksys.fmt_bytes(disk.get('free', 0))} boş",
             "#e2e8f0"),
            ("Bellek",
             "–" if not mem else
             f"{ducksys.fmt_bytes(mem.get('used', 0))} / {ducksys.fmt_bytes(mem.get('total', 0))}",
             "#e2e8f0"),
            ("Çalışma süresi", "–" if up is None else ducksys.fmt_duration(up), "#e2e8f0"),
            ("Süreç", "–" if proc is None else str(proc), "#e2e8f0"),
            ("Ağ", f"↓{ducksys.fmt_speed(down)} ↑{ducksys.fmt_speed(upb)}", "#93c5fd"),
            ("Pil", "Pil yok" if not bat else f"%{bat[0]}" + (" ⚡" if bat[1] else ""),
             "#86efac" if bat else "#cbd5e1"),
            ("Ses", "Sessiz" if (vol and vol[1]) else (f"%{vol[0]}" if vol else "–"), "#67e8f9"),
            ("Çekirdek", f"{os.cpu_count() or '–'} iş parçacığı", "#e2e8f0"),
        ]
        fval = QFont(self.mfont)
        fval.setPointSizeF(9.5)
        for i, (label, value, col) in enumerate(tiles):
            row, ci = divmod(i, 4)
            r = L[f"tile_{row}_{ci}"]
            self._card(p, r, "#1e293b", "#0f172a", 10)
            p.setFont(self.sfont)
            p.setPen(QColor("#94a3b8"))
            p.drawText(QRectF(r.x() + 10, r.y() + 3, r.width() - 20, 13),
                       Qt.AlignLeft | Qt.AlignVCenter, label)
            p.setFont(fval)
            p.setPen(QColor(col))
            txt = QFontMetrics(fval).elidedText(value, Qt.ElideRight, int(r.width() - 20))
            p.drawText(QRectF(r.x() + 10, r.y() + 16, r.width() - 20, 19),
                       Qt.AlignLeft | Qt.AlignVCenter, txt)


    def _paint_shelf(self, p, L, fg, dim):
        shelf = self.dock.cfg.get("shelf", [])
        f = self.sfont
        p.setFont(f)
        fm = QFontMetrics(f)
        for i in range(min(5, len(shelf))):
            r, dele = L[f"srow_{i}"], L[f"sdel_{i}"]
            if self.hover in (("srow", i), ("sdel", i)):
                p.setPen(Qt.NoPen)
                c = QColor(fg)
                c.setAlpha(16)
                p.setBrush(c)
                p.drawRoundedRect(r, 7, 7)
            name = os.path.basename(shelf[i]) or shelf[i]
            ext = os.path.splitext(name)[1][1:5].upper() or "DOS"
            col = QColor.fromHsv(sum(map(ord, ext)) * 37 % 360, 170, 190)
            self._card(p, r, "#334155" if self.hover == ("srow", i) else "#1e293b", "#111827", 8)
            badge = QRectF(r.x() + 6, r.y() + 4, 42, 20)
            self._card(p, badge, col, col.darker(140), 5)
            self._text(p, badge, ext, 7.5, bold=True)
            p.setFont(f)
            p.setPen(QColor("#ffffff"))
            tw = dele.left() - badge.right() - 18
            p.drawText(QRectF(badge.right() + 10, r.top(), tw, r.height()), Qt.AlignLeft | Qt.AlignVCenter,
                       fm.elidedText(name, Qt.ElideRight, int(tw)))
            p.setPen(fg if self.hover == ("sdel", i) else dim)
            p.drawText(dele, Qt.AlignCenter, "✕")
        if not shelf:
            p.setPen(dim)
            p.drawText(QRectF(18, 52, self.width() - 36, 90), Qt.AlignCenter, "Dosyaları buraya sürükleyip bırakın veya aşağıdan ekleyin.")
        add = L["sadd"]
        pen = QPen(QColor(fg.red(), fg.green(), fg.blue(), 70), 1.2)
        pen.setStyle(Qt.DashLine)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(add, 8, 8)
        p.setPen(dim)
        p.drawText(add, Qt.AlignCenter, "+  Rafa dosya ekle")

    # ---------- fare ----------
    def _hit(self, pos):
        if self.k < 0.6:
            return ("pill", None)
        L = self.panel_layout()
        for _, pid in self.TABS:
            if L["tab_" + pid].contains(pos):
                return ("tab", pid)
        if L["pin"].contains(pos):
            return ("pin", None)
        if L["gear"].contains(pos):
            return ("gear", None)
        if self.page == "music":
            for nm in ("prev", "play", "next"):
                if L["btn_" + nm].adjusted(-3, -3, 3, 3).contains(pos):
                    return ("mbtn", nm)
            if L["spk"].adjusted(-2, -2, 2, 2).contains(pos):
                return ("mute", None)
            if L["vol_track"].adjusted(-4, -10, 4, 10).contains(pos):
                return ("vol", None)
        elif self.page == "home":
            for nm in ("prev", "play", "next"):
                if L["hm_" + nm].adjusted(-3, -3, 3, 3).contains(pos):
                    return ("mbtn", nm)
            if L["hw_add"].contains(pos):
                return ("hwadd", None)
            if L["hm_weather"].contains(pos):
                return ("tab", "weather")
            if L["hm_cal"].contains(pos):
                return ("tab", "cal")
            if L["hm_water"].contains(pos):
                return ("tab", "water")
            if L["hm_block"].contains(pos):
                return ("tab", "music")
        elif self.page == "sys":
            if L["vol_tile"].contains(pos):
                return ("mute", None)
            if L["bat_tile"].contains(pos):
                return ("bat", None)
        elif self.page in ("water", "prayer", "weather"):
            for i in range(len(self._buttons())):
                if L[f"act_{i}"].contains(pos):
                    return ("act", i)
        elif self.page == "shelf":
            shelf = self.dock.cfg.get("shelf", [])
            for i in range(min(5, len(shelf))):
                if L[f"sdel_{i}"].adjusted(-2, -2, 2, 2).contains(pos):
                    return ("sdel", i)
                if L[f"srow_{i}"].contains(pos):
                    return ("srow", i)
            if L["sadd"].contains(pos):
                return ("sadd", None)
        elif self.page == "cal":
            for rect, date_ in L.get("cal_cells", []):
                if rect.contains(pos):
                    return ("calday", date_)
            if L["cal_prev"].contains(pos):
                return ("calnav", -1)
            if L["cal_next"].contains(pos):
                return ("calnav", 1)
            if L["cal_today"].contains(pos):
                return ("caltoday", None)
        return (None, None)

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        h = self._hit(e.position())
        self.press = h
        if h[0] == "vol":
            self.drag_vol = True
            self._set_vol(e.position().x())

    def mouseMoveEvent(self, e):
        h = self._hit(e.position())
        if h != self.hover:
            self.hover = h
            self.update()
        if self.drag_vol:
            self._set_vol(e.position().x())
        self.setCursor(Qt.PointingHandCursor if h != (None, None) else Qt.ArrowCursor)

    def mouseReleaseEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        was_drag, self.drag_vol = self.drag_vol, False
        h, self.press = self.press, None
        if was_drag:
            return
        if h is None or self._hit(e.position()) != h:
            return
        kind, arg = h
        if kind == "pill":
            self.set_open(True)
        elif kind == "tab":
            self.page = arg
            self.hover = None
            if arg in ("prayer", "home"):
                self._load_prayers()
            if arg in ("weather", "home"):
                self._load_weather()
            self.update()
        elif kind == "pin":
            self.toggle_pin()
        elif kind == "gear":
            QTimer.singleShot(0, self.dock.open_settings)
        elif kind == "act":
            self._buttons()[arg][1]()
            self.update()
        elif kind == "hwadd":
            self._water_add(1)
            self.update()
        elif kind == "mbtn":
            self._media_cmd(arg)
        elif kind == "mute":
            self._toggle_mute()
        elif kind == "bat":
            QDesktopServices.openUrl(QUrl("ms-settings:batterysaver"))
        elif kind == "calday":
            self.cal_sel = arg
            self.update()
        elif kind == "calnav":
            self.cal_offset = max(-60, min(60, getattr(self, "cal_offset", 0) + arg))
            self.update()
        elif kind == "caltoday":
            self.cal_offset = 0
            self.cal_sel = None
            self.update()
        elif kind == "srow":
            shelf = self.dock.cfg.get("shelf", [])
            if 0 <= arg < len(shelf):
                try:
                    os.startfile(shelf[arg])
                except Exception:
                    ducklog.log_exc("shelf aç")
        elif kind == "sdel":
            shelf = self.dock.cfg.get("shelf", [])
            if 0 <= arg < len(shelf):
                del shelf[arg]
                save_cfg(self.dock.cfg)
                self.hover = None
                self.update()
        elif kind == "sadd":
            files, _ = QFileDialog.getOpenFileNames(self, "Rafa dosya ekle")
            if files:
                shelf = self.dock.cfg.setdefault("shelf", [])
                for f in files:
                    if f not in shelf:
                        shelf.insert(0, f)
                save_cfg(self.dock.cfg)
                self.update()

    # ---------- eylemler ----------
    def _media_cmd(self, name):
        self.dock.watcher.command(name, self.dock.media_info.get("sid"))
        if name == "play":
            info = dict(self.dock.media_info)
            info["playing"] = not info.get("playing")
            self.dock.media_info = info
            self.dock.watcher.info = info
            self.update()

    def _set_vol(self, x):
        tr = self.panel_layout()["vol_track"]
        pct = round(max(0.0, min(1.0, (x - tr.left()) / max(1.0, tr.width()))) * 100)
        v = endpoint_volume(0, set_pct=pct)
        if v is not None:
            self.dock.vol = v
            self.update()

    def _toggle_mute(self):
        v = self.dock.vol
        if v is not None:
            endpoint_volume(0, set_mute=not v[1])
            self.dock.vol = endpoint_volume(0)
            self.update()

    # ---------- olaylar ----------
    def wheelEvent(self, e):
        """Müzik sayfasındaki ses hapı üzerinde tekerlek: sesi %5 adımlarla ayarla."""
        if self.page == "music" and self.k > 0.5:
            r = self.panel_layout().get("vol_pill")
            if r is not None and r.contains(e.position()):
                v = self.dock.vol
                if v is not None:
                    step = 5 if e.angleDelta().y() > 0 else -5
                    nv = endpoint_volume(0, set_pct=max(0, min(100, v[0] + step)))
                    if nv is not None:
                        self.dock.vol = nv
                        self.update()
                    e.accept()
                    return
        super().wheelEvent(e)

    def enterEvent(self, e):
        if self.dock.cfg.get("notch_hover_open", True) and self.k < 0.6:
            self.set_open(True)

    def leaveEvent(self, e):
        self.hover = None
        self.update()



    def _water(self):
        today = QDateTime.currentDateTime().toString("yyyy-MM-dd")
        w = self.dock.cfg.get("water") or {}
        return w.get("n", 0) if w.get("day") == today else 0

    def _water_add(self, d):
        self.dock.cfg["water"] = {"day": QDateTime.currentDateTime().toString("yyyy-MM-dd"), "n": max(0, self._water() + d)}
        save_cfg(self.dock.cfg)

    def _load_prayers(self):
        cfg = self.dock.cfg
        city = cfg.get("prayer_city", "Istanbul")
        date = QDateTime.currentDateTime().toString("dd-MM-yyyy")
        key = [date, city]
        if getattr(self, "prayer_key", None) == key and self.prayers:
            return
        cache = cfg.get("prayer_cache") or {}
        if cache.get("key") == key:                       # bugünün kayıtlı verisi
            self.prayers, self.prayer_key, self.prayer_err = cache["times"], key, ""
            return
        now = time.monotonic()
        if getattr(self, "prayer_key", None) == key and now < getattr(self, "prayer_retry", 0):
            return                                        # istek sürüyor / az önce denendi
        self.prayers, self.prayer_key, self.prayer_err = {}, key, ""
        self.prayer_retry = now + 30

        def work():
            import urllib.parse
            q = urllib.parse.urlencode({"city": city, "country": "Turkey", "method": 13})
            url = f"https://api.aladhan.com/v1/timingsByCity/{date}?{q}"
            try:
                try:
                    req = urllib.request.Request(url, headers={"User-Agent": "DuckDock"})
                    with urllib.request.urlopen(req, timeout=10) as r:
                        raw = r.read()
                except Exception:                         # Windows'un kendi curl'ü ile dene
                    res = subprocess.run(["curl", "-sSfL", "--max-time", "12", url],
                                         capture_output=True, timeout=15,
                                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                    if res.returncode:
                        raise RuntimeError(res.stderr.decode(errors="replace").strip())
                    raw = res.stdout
                t = json.loads(raw)["data"]["timings"]
                times = {tr: t[k][:5] for tr, k in (
                    ("İmsak", "Fajr"), ("Güneş", "Sunrise"), ("Öğle", "Dhuhr"),
                    ("İkindi", "Asr"), ("Akşam", "Maghrib"), ("Yatsı", "Isha"))}
                cfg["prayer_cache"] = {"key": key, "times": times}
                self.prayers = times
                save_cfg(cfg)
            except Exception as ex:
                print("Namaz API hatasi:", ex)
                self.prayer_err = str(ex)[:110]

        threading.Thread(target=work, daemon=True).start()

    def _load_weather(self):
        if time.monotonic() < getattr(self, "weather_at", 0.0) and getattr(self, "weather", None):
            return
        self.weather_at = time.monotonic() + 1800
        city = self.dock.cfg.get("prayer_city", "Istanbul")

        def get(base_url, **q):
            import ssl, urllib.parse
            ctx = ssl.create_default_context()
            url = base_url + "?" + urllib.parse.urlencode(q)
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10, context=ctx) as r:
                return json.loads(r.read().decode("utf-8"))

        def work():
            try:
                g = get("https://geocoding-api.open-meteo.com/v1/search", name=city, count=1, countryCode="TR")["results"][0]
                d = get("https://api.open-meteo.com/v1/forecast",
                        latitude=g["latitude"], longitude=g["longitude"], timezone="auto",
                        current="temperature_2m,weather_code,apparent_temperature", forecast_days=4,
                        daily="weather_code,temperature_2m_max,temperature_2m_min")
                c, f = d["current"], d["daily"]
                self.weather = {
                    "city": g.get("name", city),
                    "temp": round(c["temperature_2m"]),
                    "sky": sky_name(c["weather_code"]),
                    "feels": round(c.get("apparent_temperature", c["temperature_2m"])),
                    "days": [(t[5:], sky_name(k), round(hi), round(lo)) for t, k, hi, lo in zip(
                        f["time"], f["weather_code"], f["temperature_2m_max"], f["temperature_2m_min"])]
                }
                if getattr(self, "widget", None):
                    self.widget.update()
                self.update()
            except Exception as ex:
                print("Hava API hatasi:", ex)
                self.weather_at = time.monotonic() + 30

        threading.Thread(target=work, daemon=True).start()

    def showEvent(self, e):
        if getattr(self, 'widget', None) and self.dock.cfg.get('desktop_widget', True):
            self.widget.show()
        self._load_prayers()
        self._load_weather()
        self._apply_geo()
        self.watch.start()
        self.update()

    def hideEvent(self, e):
        self.watch.stop()
        self.drag_vol = False
        super().hideEvent(e)


# ======================================================================
#  Güncelleme denetimi / otomatik güncelleme (GitHub releases)
# ======================================================================
UPDATE_REPO = "msdemir79/DuckDock"
_NO_WINDOW = 0x08000000
_DETACHED = 0x00000008


def gh_token():
    """GitHub token'ı Git Credential Manager'dan sessizce alınır; saklanmaz, loglanmaz."""
    try:
        p = subprocess.run(["git", "credential", "fill"],
                           input="protocol=https\nhost=github.com\n\n",
                           capture_output=True, text=True, timeout=20,
                           creationflags=_NO_WINDOW)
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


def download_update(asset, token, dest, progress=None):
    req = urllib.request.Request(
        asset["url"],
        headers={"Authorization": f"Bearer {token}",
                 "Accept": "application/octet-stream",
                 "User-Agent": f"{APP}-{APP_VERSION}"})
    h = hashlib.sha256()
    done, total = 0, int(asset.get("size") or 0)
    with urllib.request.urlopen(req, timeout=180) as r, open(dest, "wb") as f:
        while True:
            chunk = r.read(262144)
            if not chunk:
                break
            f.write(chunk)
            h.update(chunk)
            done += len(chunk)
            if progress:
                progress(done, total)
    dig = asset.get("digest") or ""
    if dig.startswith("sha256:") and h.hexdigest() != dig[7:]:
        raise ValueError("İndirilen dosya doğrulanamadı (SHA-256 uyuşmuyor).")
    if total and done != total:
        raise ValueError("İndirme eksik tamamlandı.")
    return dest


def launch_installer(path):
    """Uygulama kapandıktan sonra sessiz kurulum + yeniden başlatma (detached cmd)."""
    exe = sys.executable if getattr(sys, "frozen", False) else ""
    bat = os.path.join(tempfile.gettempdir(), "duckdock_update.bat")
    lines = ["@echo off", "timeout /t 2 /nobreak >nul", f'"{path}" /SILENT /NORESTART']
    if exe:
        lines.append(f'start "" "{exe}"')
    Path(bat).write_text("\r\n".join(lines) + "\r\n", encoding="mbcs")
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
            rel = fetch_latest_release(self._tok)
            tag = rel.get("tag_name") or ""
            asset = next((a for a in rel.get("assets", [])
                          if (a.get("name") or "").endswith(".exe")), None)
            self.result.emit({"tag": tag, "newer": ver_tuple(tag) > ver_tuple(APP_VERSION),
                              "asset": asset, "notes": rel.get("body") or ""})
        except Exception as ex:
            self.failed.emit(str(ex))
        finally:
            self.busy = False

    def download(self, rel):
        if self.busy or not rel.get("asset"):
            return
        self.busy = True
        self.pending = rel
        threading.Thread(target=self._download, args=(rel,), daemon=True).start()

    def _download(self, rel):
        try:
            dest = os.path.join(tempfile.gettempdir(), f"DuckDock-Setup-{rel['tag']}.exe")
            download_update(rel["asset"], self._tok, dest,
                            lambda d, t: self.progress.emit(d, t))
            self.ready.emit(dest)
        except Exception as ex:
            self.failed.emit(str(ex))
        finally:
            self.busy = False


# ======================================================================
#  Ayarlar penceresi
# ======================================================================
NAV_GLYPHS = ["", "", "", "", "", "", "", ""]
ROW_GLYPHS = {"up": ("", "↑"), "down": ("", "↓"), "del": ("", "✕")}

_icon_family = None


def icon_family():
    global _icon_family
    if _icon_family is None:
        fams = QFontDatabase.families()
        _icon_family = next((f for f in ("Segoe Fluent Icons", "Segoe MDL2 Assets")
                             if f in fams), "")
    return _icon_family


def glyph_pix(ch, color, size=16):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    f = QFont(icon_family())
    f.setPixelSize(size)
    p.setFont(f)
    p.setPen(QColor(color))
    p.drawText(pm.rect(), Qt.AlignCenter, ch)
    p.end()
    return pm


def _mix(a, b, t):
    ca, cb = QColor(a), QColor(b)
    return QColor(round(ca.red() + (cb.red() - ca.red()) * t),
                  round(ca.green() + (cb.green() - ca.green()) * t),
                  round(ca.blue() + (cb.blue() - ca.blue()) * t)).name()


def fluent_palette(dark):
    if dark:
        P = dict(bg="#202020", nav="#1c1c1c", card="#2b2b2b", border="#3d3d3d", text="#ffffff",
                 sub="#b8b8b8", accent="#4cc2ff", accent_hover="#6ccbff", accent_text="#000000",
                 control="#333333", hover="#3c3c3c", sel="#404040", track="#6b6b6b")
    else:
        P = dict(bg="#f3f3f3", nav="#eeeeee", card="#ffffff", border="#e0e0e0", text="#1a1a1a",
                 sub="#616161", accent="#0067c0", accent_hover="#1975c5", accent_text="#ffffff",
                 control="#fdfdfd", hover="#f3f3f3", sel="#e6e6e6", track="#c8c8c8")
    P["card_hover"] = _mix(P["card"], P["hover"], 0.6)
    P["pill"] = _mix(P["nav"], P["accent"], 0.16)
    P["pill_hover"] = _mix(P["nav"], P["accent"], 0.09)
    return P


def fluent_qss(P):
    fam = icon_family()
    icon_font = f"font-family: '{fam}';" if fam else ""
    return f"""
QDialog {{ background: {P['bg']}; }}
QLabel {{ color: {P['text']}; font-family: 'Segoe UI Variable Text','Segoe UI'; font-size: 13px;
         background: transparent; }}
QLabel#title {{ font-size: 26px; font-weight: 600;
               font-family: 'Segoe UI Variable Display','Segoe UI Semibold','Segoe UI'; }}
QLabel#sub {{ color: {P['sub']}; font-size: 12px; }}
QLabel#section {{ font-size: 14px; font-weight: 600; padding-top: 8px; }}
QLabel#navhead {{ font-size: 15px; font-weight: 600; }}
QWidget#navpanel {{ background: {P['nav']}; border-right: 1px solid {P['border']}; }}
QWidget#navheadbox {{ background: {P['nav']}; }}
QWidget#page {{ background: {P['bg']}; }}
QWidget#ctlbox {{ background: transparent; }}
QFrame#card {{ background: {P['card']}; border: none; border-radius: 8px; }}
QFrame#card:hover {{ background: {P['card_hover']}; }}
QWidget#row {{ background: transparent; border-radius: 6px; }}
QWidget#row:hover {{ background: {P['hover']}; }}
QListWidget#nav {{ background: transparent; border: none; padding: 4px 8px; outline: 0;
                  font-size: 13px; }}
QListWidget#nav::item {{ color: {P['text']}; padding: 9px 12px; border-radius: 6px; margin: 2px 0; }}
QListWidget#nav::item:hover {{ background: {P['pill_hover']}; }}
QListWidget#nav::item:selected {{ background: {P['pill']}; color: {P['text']}; }}
QListWidget#itemlist {{ background: transparent; border: none; color: {P['text']}; outline: 0; }}
QListWidget#itemlist::item {{ border-radius: 6px; }}
QListWidget#itemlist::item:hover {{ background: {P['hover']}; }}
QListWidget#itemlist::item:selected {{ background: {P['sel']}; }}
QPushButton {{ background: {P['control']}; color: {P['text']}; border: 1px solid {P['border']};
              border-radius: 5px; padding: 6px 16px; font-size: 13px; }}
QPushButton:hover {{ background: {P['hover']}; }}
QPushButton:pressed {{ background: {P['sel']}; }}
QPushButton:disabled {{ color: {P['sub']}; }}
QPushButton#accent {{ background: {P['accent']}; color: {P['accent_text']}; border: 1px solid {P['accent']}; }}
QPushButton#accent:hover {{ background: {P['accent_hover']}; }}
QPushButton#icon {{ background: transparent; border: none; border-radius: 6px; padding: 6px 9px;
                   color: {P['sub']}; {icon_font} font-size: 14px; }}
QPushButton#icon:hover {{ background: {P['sel']}; color: {P['text']}; }}
QPushButton#icon:pressed {{ background: {P['track']}; }}
QSlider::groove:horizontal {{ height: 4px; background: {P['track']}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {P['accent']}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {P['accent']}; width: 12px; height: 12px; margin: -6px 0;
                             border-radius: 8px; border: 2px solid {P['card']}; }}
QComboBox {{ background: {P['control']}; color: {P['text']}; border: 1px solid {P['border']};
            border-radius: 5px; padding: 5px 12px; min-width: 210px; }}
QComboBox:hover {{ background: {P['hover']}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{ background: {P['card']}; color: {P['text']}; border: 1px solid {P['border']};
                              selection-background-color: {P['sel']}; selection-color: {P['text']};
                              outline: 0; padding: 4px; }}
QLineEdit {{ background: {P['control']}; color: {P['text']}; border: 1px solid {P['border']};
            border-bottom: 2px solid {P['border']}; border-radius: 5px; padding: 6px 10px;
            min-width: 280px; selection-background-color: {P['accent']}; }}
QLineEdit:focus {{ border-bottom: 2px solid {P['accent']}; }}
QScrollArea {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {P['track']}; border-radius: 3px; min-height: 30px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QMenu {{ background: {P['card']}; color: {P['text']}; border: 1px solid {P['border']};
        border-radius: 6px; padding: 4px; }}
QMenu::item {{ padding: 6px 22px; border-radius: 4px; }}
QMenu::item:selected {{ background: {P['sel']}; }}
"""


class Toggle(QAbstractButton):
    """WinUI tarzı açma/kapama anahtarı."""

    def __init__(self, checked, P):
        super().__init__()
        self.P = P
        self.setCheckable(True)
        self.setChecked(checked)
        self.setFixedSize(44, 22)
        self.setCursor(Qt.PointingHandCursor)
        self._k = 1.0 if checked else 0.0
        self._anim = QPropertyAnimation(self, b"knob", self)
        self._anim.setDuration(120)
        self.toggled.connect(self._go)

    def _go(self, on):
        self._anim.stop()
        self._anim.setEndValue(1.0 if on else 0.0)
        self._anim.start()

    def _get(self):
        return self._k

    def _set(self, v):
        self._k = v
        self.update()

    knob = Property(float, _get, _set)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(1, 1, self.width() - 2, self.height() - 2)
        acc = QColor(self.P["accent"])
        if self._k > 0.5:
            p.setPen(Qt.NoPen)
            p.setBrush(acc)
        else:
            p.setPen(QPen(QColor(self.P["sub"]), 1))
            p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        d = 12
        x = 6 + self._k * (self.width() - 12 - d)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(self.P["accent_text"]) if self._k > 0.5 else QColor(self.P["sub"]))
        p.drawEllipse(QRectF(x, (self.height() - d) / 2, d, d))


class SettingsDialog(QDialog):
    PAGES = ["Öğeler", "Görünüm", "Çentik", "Dock", "Hatırlatıcılar", "Bilgi ve Medya",
             "Tanılama", "Hakkında"]
    THEMES = [("Otomatik (sistem temasını izle)", "auto"), ("Açık", "light"),
              ("Koyu", "dark"), ("Özel renk", "custom")]
    GEARS = [("Her zaman göster", "always"), ("Fareyle gelince göster", "hover"),
             ("Gizle", "never")]
    STYLES = [("Karolar ve medya kartı", "tiles"), ("Klasik (düz ikonlar)", "classic")]

    def __init__(self, dock):
        super().__init__(None)
        self.dock = dock
        c = dock.cfg
        self.dark = dock.colors()[1]
        self.P = fluent_palette(self.dark)
        self.setStyleSheet(fluent_qss(self.P))
        self.setWindowTitle(f"{APP} Ayarlar")
        self.resize(920, 660)
        self.setMinimumSize(780, 540)
        self.items = [dict(it) for it in dock.items]
        self.color = c["color"]
        self.fam = icon_family()

        self._apply_timer = QTimer(self)
        self._apply_timer.setSingleShot(True)
        self._apply_timer.setInterval(120)
        self._apply_timer.timeout.connect(self.apply)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        panel = QWidget()
        panel.setObjectName("navpanel")
        panel.setFixedWidth(230)
        pv = QVBoxLayout(panel)
        pv.setContentsMargins(0, 0, 0, 0)
        pv.setSpacing(0)
        head = QWidget()
        head.setObjectName("navheadbox")
        hv = QVBoxLayout(head)
        hv.setContentsMargins(20, 18, 12, 10)
        hv.setSpacing(2)
        nh = QLabel(APP)
        nh.setObjectName("navhead")
        hv.addWidget(nh)
        vs = QLabel(f"Sürüm {APP_VERSION}")
        vs.setObjectName("sub")
        hv.addWidget(vs)
        pv.addWidget(head)
        self.nav = QListWidget()
        self.nav.setObjectName("nav")
        for name, ch in zip(self.PAGES, NAV_GLYPHS):
            it = QListWidgetItem(name)
            if self.fam:
                it.setIcon(QIcon(glyph_pix(ch, self.P["sub"])))
            self.nav.addItem(it)
        pv.addWidget(self.nav, 1)
        root.addWidget(panel)

        right = QVBoxLayout()
        right.setContentsMargins(32, 24, 32, 18)
        right.setSpacing(12)
        self.title = QLabel()
        self.title.setObjectName("title")
        right.addWidget(self.title)
        self.stack = QStackedWidget()
        right.addWidget(self.stack, 1)
        for pg in (self.page_items(), self.page_look(), self.page_notch(), self.page_behavior(),
                   self.page_reminders(), self.page_info(), self.page_diag(), self.page_about()):
            self.stack.addWidget(self.scroll(pg))
        root.addLayout(right, 1)

        self.nav.currentRowChanged.connect(self.go)
        self.nav.setCurrentRow(0)

        for s in (self.s_size[1], self.s_scale[1], self.s_op[1], self.s_rad[1]):
            s.valueChanged.connect(lambda _=0: self.schedule())
        for cb in (self.cmb_theme, self.cmb_gear):
            cb.currentIndexChanged.connect(lambda _=0: self.schedule())
        for t in (self.t_labels, self.t_hide, self.t_reserve, self.t_quick, self.t_windows,
                  self.t_start, self.t_media, self.t_vol, self.t_bat, self.t_clock,
                  self.t_cpu, self.t_ram, self.t_temp, self.t_fan):
            t.toggled.connect(lambda _=False: self.schedule())
        self.ed_url.editingFinished.connect(self.schedule)
        self.ed_city.editingFinished.connect(self.schedule)
        for nt in (self.t_notch, self.t_ndock, self.t_tbreplace, self.t_widget, self.t_eyes,
                   self.t_hover, self.t_fullscreen, self.t_modbar):
            nt.toggled.connect(lambda _=False: self.schedule())
        for b in self.tab_boxes.values():
            b.toggled.connect(lambda _=False: self.schedule())
        for sp in (self.sp_water_goal, self.sp_remind_water, self.sp_remind_prayer):
            sp.valueChanged.connect(lambda _=0: self.schedule())

    def showEvent(self, e):
        super().showEvent(e)
        try:   # Windows 10/11 koyu başlık çubuğu
            import ctypes
            v = ctypes.c_int(1 if self.dark else 0)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                ctypes.c_void_p(int(self.winId())), 20, ctypes.byref(v), 4)
        except Exception:
            pass

    def go(self, i):
        self.stack.setCurrentIndex(i)
        self.title.setText(self.PAGES[i])
        if self.fam:
            for r, ch in enumerate(NAV_GLYPHS):
                col = self.P["accent"] if r == i else self.P["sub"]
                self.nav.item(r).setIcon(QIcon(glyph_pix(ch, col)))

    def schedule(self):
        self._apply_timer.start()

    # ---------- yapı taşları ----------
    def scroll(self, w):
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setFrameShape(QFrame.NoFrame)
        sa.setAlignment(Qt.AlignHCenter)
        sa.setWidget(w)
        sa.viewport().setAutoFillBackground(False)
        return sa

    def page(self):
        w = QWidget()
        w.setObjectName("page")
        w.setMaximumWidth(880)
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 12, 0)
        v.setSpacing(8)
        return w, v

    def card(self, title, desc=None, control=None):
        f = QFrame()
        f.setObjectName("card")
        h = QHBoxLayout(f)
        h.setContentsMargins(18, 14, 18, 14)
        txt = QVBoxLayout()
        txt.setSpacing(2)
        txt.addWidget(QLabel(title))
        if desc:
            d = QLabel(desc)
            d.setObjectName("sub")
            d.setWordWrap(True)
            txt.addWidget(d)
        h.addLayout(txt, 1)
        if control is not None:
            h.addWidget(control, 0, Qt.AlignRight | Qt.AlignVCenter)
        return f

    def section(self, text):
        lbl = QLabel(text)
        lbl.setObjectName("section")
        return lbl

    def slider(self, lo, hi, val, suffix):
        box = QWidget()
        box.setObjectName("ctlbox")
        h = QHBoxLayout(box)
        h.setContentsMargins(0, 0, 0, 0)
        s = QSlider(Qt.Horizontal)
        s.setRange(lo, hi)
        s.setValue(val)
        s.setFixedWidth(220)
        lbl = QLabel(f"{val}{suffix}")
        lbl.setMinimumWidth(52)
        lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        s.valueChanged.connect(lambda v: lbl.setText(f"{v}{suffix}"))
        h.addWidget(s)
        h.addWidget(lbl)
        return box, s

    def combo(self, options, current):
        cb = QComboBox()
        for t, v in options:
            cb.addItem(t, v)
        vals = [v for _, v in options]
        cb.setCurrentIndex(vals.index(current) if current in vals else 0)
        return cb

    def icon_btn(self, key, tip, fn):
        ch = ROW_GLYPHS[key][0] if self.fam else ROW_GLYPHS[key][1]
        b = QPushButton(ch)
        b.setObjectName("icon")
        b.setToolTip(tip)
        b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(fn)
        return b

    # ---------- sayfalar ----------
    def page_items(self):
        w, v = self.page()
        f = QFrame()
        f.setObjectName("card")
        fv = QVBoxLayout(f)
        fv.setContentsMargins(18, 14, 18, 14)
        fv.addWidget(QLabel("Dock'ta görünecek öğeler"))
        d = QLabel("Uygulama, klasör ve kabuk öğeleri (Bu Bilgisayar, Denetim Masası…) ekleyebilirsin.")
        d.setObjectName("sub")
        d.setWordWrap(True)
        fv.addWidget(d)
        self.lst = QListWidget()
        self.lst.setObjectName("itemlist")
        self.lst.setMinimumHeight(300)
        self.lst.setSpacing(2)
        fv.addWidget(self.lst)
        row = QHBoxLayout()
        for text, fn in (("Uygulama…", self.add_file), ("Klasör…", self.add_folder)):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        sp = QPushButton("Özel ▾")
        sm = QMenu(sp)
        for name, path in specials():
            sm.addAction(name, lambda checked=False, n=name, p=path: self.add_item(p, n))
        sp.setMenu(sm)
        row.addWidget(sp)
        row.addStretch()
        fv.addLayout(row)
        v.addWidget(f)
        v.addStretch()
        self.refresh()
        return w

    def page_look(self):
        c = self.dock.cfg
        w, v = self.page()
        self.cmb_theme = self.combo(self.THEMES, c["theme"])
        self.cmb_theme.currentIndexChanged.connect(self.theme_changed)
        v.addWidget(self.card("Tema", "Otomatik seçeneği Windows'un açık/koyu modunu izler.",
                              self.cmb_theme))
        self.cmb_style = self.combo(self.STYLES, c.get("dock_style", "tiles"))
        v.addWidget(self.card("Dock görünümü",
                              "Karolar: yuvarlak ikon zeminleri, gradyanlı medya kartı ve gelişmiş "
                              "ses paneli. Klasik: düz ikonlar ve medya balonu.",
                              self.cmb_style))
        self.btn_color = QPushButton()
        self.btn_color.clicked.connect(self.pick_color)
        v.addWidget(self.card("Özel arka plan rengi", "Sadece 'Özel renk' temasında kullanılır.",
                              self.btn_color))
        self.paint_color()
        self.theme_changed()
        v.addWidget(self.section("Boyut ve görünüm"))
        self.s_size = self.slider(24, 96, c["icon_size"], " px")
        self.s_scale = self.slider(100, 400, int(c["max_scale"] * 100), " %")
        self.s_op = self.slider(30, 100, c["opacity"], " %")
        self.s_rad = self.slider(0, 32, c["radius"], " px")
        v.addWidget(self.card("İkon boyutu", None, self.s_size[0]))
        v.addWidget(self.card("Büyütme oranı", "Fare üstüne gelince ikonun ne kadar büyüyeceği.",
                              self.s_scale[0]))
        v.addWidget(self.card("Saydamlık", "Dock arka planının opaklığı.", self.s_op[0]))
        v.addWidget(self.card("Köşe yuvarlaklığı", None, self.s_rad[0]))
        self.t_labels = Toggle(c["show_labels"], self.P)
        v.addWidget(self.card("Ad etiketleri", "Üzerine gelince uygulama adını göster.", self.t_labels))
        v.addStretch()
        return w

    def page_notch(self):
        c = self.dock.cfg
        w, v = self.page()
        v.addWidget(self.section("Çentik"))
        self.t_notch = Toggle(c.get("ui_mode", "notch") == "notch", self.P)
        v.addWidget(self.card("Çentik Modu", "Ekranın üst ortasında dinamik çentik kullan.", self.t_notch))
        self.t_ndock = Toggle(c.get("notch_dock", True), self.P)
        v.addWidget(self.card("Alt Dock", "Notch modundayken ekranın altında macOS tarzı Dock göster.", self.t_ndock))
        self.t_tbreplace = Toggle(c.get("taskbar_replace", True), self.P)
        v.addWidget(self.card("Windows görev çubuğu yerine geç",
                              "Windows görev çubuğunu gizler; DuckDock alt dock'u tam genişlikte "
                              "görev çubuğu olur (uygulamalar, CPU/RAM, saat).", self.t_tbreplace))
        self.t_widget = Toggle(c.get("desktop_widget", True), self.P)
        v.addWidget(self.card("Masaüstü Widget'ı", "Saat, hava durumu, ezan vakti ve su kartı.", self.t_widget))
        self.t_eyes = Toggle(c.get("notch_eyes", True), self.P)
        v.addWidget(self.card("Notch Gözleri", "Boştayken çentik içinde fareyi izleyen gözler.", self.t_eyes))
        self.t_hover = Toggle(c.get("notch_hover_open", True), self.P)
        v.addWidget(self.card("Üzerine gelince aç",
                              "Kapalıysa çentik yalnızca tıklayınca açılır. Ctrl+Alt+N sabitler.",
                              self.t_hover))
        self.t_modbar = Toggle(c.get("module_bar", True), self.P)
        v.addWidget(self.card("2. görev çubuğu (modül çubuğu)",
                              "İsteğe bağlı ve tek başına kullanılabilir: alt görev çubuğunun üstünde "
                              "(Alt Dock kapalıyken ekranın altında) saat, müzik, pil ve CPU/RAM "
                              "modülleri; ＋ düğmesi modüllerin sırasını değiştirir.",
                              self.t_modbar))
        self.ed_city = duckextra.CityCombo(c.get("prayer_city", "Istanbul"))
        v.addWidget(self.card("Şehir (Ezan Vakti ve Hava Durumu)",
                              "Listeden seçin ya da yazmaya başlayın", self.ed_city))
        v.addWidget(self.section("Çentikte görünen sekmeler"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(6)
        self.tab_boxes = {}
        off = c.get("hidden_tabs", [])
        for i, (pid, label) in enumerate(duckextra.OPTIONAL):
            box = QCheckBox(label)
            box.setChecked(pid not in off)
            grid.addWidget(box, i // 3, i % 3)
            self.tab_boxes[pid] = box
        gridw = QWidget()
        gridw.setLayout(grid)
        v.addWidget(gridw)
        note = QLabel("Ana Sayfa ve Müzik her zaman görünür. Bu seçim yalnızca çentiği etkiler.")
        note.setObjectName("sub")
        note.setWordWrap(True)
        v.addWidget(note)
        v.addStretch()
        return w

    def page_behavior(self):
        c = self.dock.cfg
        w, v = self.page()
        v.addWidget(self.section("Dock davranışı"))
        self.t_hide = Toggle(c["autohide"], self.P)
        v.addWidget(self.card("Otomatik gizle",
                              "Dock gizlenir, ekran kenarında küçük bir sekme kalır.", self.t_hide))
        self.t_reserve = Toggle(c["reserve_space"], self.P)
        v.addWidget(self.card("Ekranda yer ayır",
                              "Üstte dock için alan ayrılır; büyütülmüş pencereler dock'un altından "
                              "başlar. Otomatik gizle açıkken çalışmaz.", self.t_reserve))
        self.t_quick = Toggle(c["show_quick"], self.P)
        v.addWidget(self.card("Hızlı işlemler",
                              "Başlat, Ara, Görev Görünümü ve Bildirimler düğmeleri.", self.t_quick))
        self.t_windows = Toggle(c["show_windows"], self.P)
        v.addWidget(self.card("Çalışan pencereler",
                              "Sabitlenmemiş açık pencereler de dock'ta görünür.", self.t_windows))
        self.cmb_gear = self.combo(self.GEARS, c["gear_mode"])
        v.addWidget(self.card("Ayarlar (çark) düğmesi", "Dock üzerindeki ayarlar kısayolu.",
                              self.cmb_gear))
        self.t_start = Toggle(c["autostart"], self.P)
        v.addWidget(self.card("Windows ile başlat", f"Oturum açınca {APP} otomatik çalışır.",
                              self.t_start))
        self.t_update = Toggle(c.get("update_check", True), self.P)
        v.addWidget(self.card("Güncelleme denetimi",
                              "Açılışta ve 24 saatte bir GitHub'daki son sürüm denetlenir. "
                              "GitHub oturumu Git Credential Manager'dan sessizce alınır.",
                              self.t_update))
        self.t_update_auto = Toggle(c.get("update_auto", True), self.P)
        v.addWidget(self.card("Otomatik güncelle",
                              "Yeni sürüm bulununca indirilir, SHA-256 doğrulanır ve sessizce "
                              "kurulur; DuckDock yeniden başlar. Kapalıyken tray menüsünden "
                              "elle kurarsın.", self.t_update_auto))
        v.addStretch()
        return w

    def page_reminders(self):
        c = self.dock.cfg
        w, v = self.page()
        v.addWidget(self.section("Hatırlatıcılar"))
        self.sp_water_goal = QSpinBox()
        self.sp_water_goal.setRange(1, 16)
        self.sp_water_goal.setSuffix(" bardak")
        self.sp_water_goal.setValue(int(c.get("water_goal", 8)))
        v.addWidget(self.card("Günlük su hedefi",
                              "Çentikteki Su sekmesindeki bardak hedefi.", self.sp_water_goal))
        self.sp_remind_water = QSpinBox()
        self.sp_remind_water.setRange(0, 240)
        self.sp_remind_water.setSuffix(" dk")
        self.sp_remind_water.setSpecialValueText("Kapalı")
        self.sp_remind_water.setValue(int(c.get("remind_water", 60)))
        v.addWidget(self.card("Su hatırlatma aralığı",
                              "0 = kapalı. Zamanı gelince ekranın üstünde kısa bir uyarı şeridi çıkar.",
                              self.sp_remind_water))
        self.sp_remind_prayer = QSpinBox()
        self.sp_remind_prayer.setRange(0, 60)
        self.sp_remind_prayer.setSuffix(" dk")
        self.sp_remind_prayer.setSpecialValueText("Kapalı")
        self.sp_remind_prayer.setValue(int(c.get("remind_prayer", 10)))
        v.addWidget(self.card("Namaz vaktine kadar uyar",
                              "Vakitten kaç dakika önce uyarılsın; 0 = kapalı.", self.sp_remind_prayer))
        v.addWidget(self.section("Görünürlük"))
        self.t_fullscreen = Toggle(c.get("hide_fullscreen", True), self.P)
        v.addWidget(self.card("Tam ekran uygulamalarda gizlen",
                              "Oyun ya da video tam ekrandayken çentik ve dock görünmez.", self.t_fullscreen))
        v.addStretch()
        return w

    def page_info(self):
        c = self.dock.cfg
        w, v = self.page()
        v.addWidget(self.section("Dock'taki bilgi şeridi"))
        self.t_media = Toggle(c["show_media"], self.P)
        v.addWidget(self.card("Çalan medya",
                              "Başlık, sanatçı, kapak ve önceki / oynat-duraklat / sonraki düğmeleri. "
                              "Çalışması için 'winrt' paketleri kurulu olmalı.", self.t_media))
        self.t_vol = Toggle(c["show_volume"], self.P)
        v.addWidget(self.card("Ses düzeyi", "Tıklayınca ses / aygıt / medya paneli açılır.", self.t_vol))
        self.t_bat = Toggle(c["show_battery"], self.P)
        v.addWidget(self.card("Pil durumu", "Pil yoksa görünmez.", self.t_bat))
        self.t_clock = Toggle(c["show_clock"], self.P)
        v.addWidget(self.card("Saat ve tarih", None, self.t_clock))
        self.t_cpu = Toggle(c["show_cpu"], self.P)
        v.addWidget(self.card("İşlemci kullanımı", None, self.t_cpu))
        self.t_ram = Toggle(c["show_ram"], self.P)
        v.addWidget(self.card("Bellek (RAM) kullanımı", None, self.t_ram))
        self.t_temp = Toggle(c["show_temp"], self.P)
        v.addWidget(self.card("Sıcaklık", "Veri yoksa görünmez.", self.t_temp))
        self.t_fan = Toggle(c["show_fan"], self.P)
        v.addWidget(self.card("Fan hızı", "Veri yoksa görünmez.", self.t_fan))
        v.addWidget(self.section("Sıcaklık ve fan kaynağı"))
        self.ed_url = QLineEdit(c["sensor_url"])
        v.addWidget(self.card(
            "Sensör sunucusu adresi",
            "Windows sıcaklık ve fan hızını uygulamalara doğrudan vermez. LibreHardwareMonitor'u "
            "(yönetici olarak) çalıştırıp Options ▸ Remote Web Server'ı aç; adres genelde "
            "http://localhost:8085/data.json olur.", self.ed_url))
        v.addStretch()
        return w

    def page_diag(self):
        """Tanılama: sürüm bilgileri, dosya yolları ve son log satırları."""
        import platform
        w, v = self.page()
        v.addWidget(self.section("Sürüm bilgileri"))
        info = QLabel(f"{APP} {APP_VERSION}  ·  Python {platform.python_version()}  ·  "
                      f"{platform.system()} {platform.release()}")
        info.setObjectName("sub")
        info.setWordWrap(True)
        info.setTextInteractionFlags(Qt.TextSelectableByMouse)
        box = QFrame()
        box.setObjectName("card")
        bl = QVBoxLayout(box)
        bl.setContentsMargins(18, 14, 18, 14)
        bl.addWidget(info)
        v.addWidget(box)
        v.addWidget(self.section("Dosyalar"))
        paths = QLabel(f"Ayarlar: {CFG_FILE}\nYedek: {CFG_BACKUP}\nLog: {ducklog.log_path()}")
        paths.setObjectName("sub")
        paths.setWordWrap(True)
        paths.setTextInteractionFlags(Qt.TextSelectableByMouse)
        box2 = QFrame()
        box2.setObjectName("card")
        bl2 = QVBoxLayout(box2)
        bl2.setContentsMargins(18, 14, 18, 14)
        bl2.addWidget(paths)
        v.addWidget(box2)
        v.addWidget(self.section("Son log satırları"))
        self.diag_text = QPlainTextEdit()
        self.diag_text.setReadOnly(True)
        self.diag_text.setMinimumHeight(220)
        self.diag_text.setStyleSheet(
            "QPlainTextEdit { background: %s; color: %s; border: 1px solid %s; border-radius: 6px; "
            "padding: 8px; font-family: Consolas; font-size: 12px; }"
            % (self.P["card"], self.P["text"], self.P["border"]))
        self.diag_text.setPlainText(ducklog.tail(80) or "(henüz log yok)")
        v.addWidget(self.diag_text)
        row = QHBoxLayout()
        for text, fn in (("Yenile", self.refresh_diag), ("Panoya kopyala", self.copy_diag),
                         ("Log klasörünü aç", self.open_log_folder)):
            b = QPushButton(text)
            b.clicked.connect(lambda _=False, f=fn: f())
            row.addWidget(b)
        row.addStretch()
        v.addLayout(row)
        v.addStretch()
        return w

    def refresh_diag(self):
        if hasattr(self, "diag_text"):
            self.diag_text.setPlainText(ducklog.tail(80) or "(henüz log yok)")

    def copy_diag(self):
        if hasattr(self, "diag_text"):
            QApplication.clipboard().setText(self.diag_text.toPlainText())

    def open_log_folder(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(ducklog.log_path()).parent)))

    def page_about(self):
        w, v = self.page()
        ic = QLabel()
        ic.setPixmap(app_icon().pixmap(72, 72))
        ic.setAlignment(Qt.AlignCenter)
        lbl = QLabel(f"{APP} {APP_VERSION}\nWindows için çentik, dock ve görev çubuğu.\n\n"
                     f"Ayarlar dosyası:\n{CFG_FILE}")
        lbl.setObjectName("sub")
        lbl.setWordWrap(True)
        lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        v.addWidget(self.card("Hakkında"))
        v.addWidget(ic)
        v.addWidget(lbl)
        v.addStretch()
        return w

    # ---------- öğe listesi ----------
    def refresh(self, sel=None):
        self.lst.clear()
        fm = QFontMetrics(self.font())
        for i, it in enumerate(self.items):
            item = QListWidgetItem()
            item.setSizeHint(QSize(10, 50))
            self.lst.addItem(item)
            row = QWidget()
            row.setObjectName("row")
            h = QHBoxLayout(row)
            h.setContentsMargins(8, 4, 6, 4)
            h.setSpacing(10)
            ic = QLabel()
            ic.setFixedSize(28, 28)
            ic.setPixmap(load_pix(it["path"]).scaled(28, 28, Qt.KeepAspectRatio,
                                                    Qt.SmoothTransformation))
            h.addWidget(ic)
            tv = QVBoxLayout()
            tv.setSpacing(1)
            tv.addWidget(QLabel(it["name"]))
            pl = QLabel(fm.elidedText(it["path"], Qt.ElideMiddle, 460))
            pl.setObjectName("sub")
            tv.addWidget(pl)
            h.addLayout(tv, 1)
            h.addWidget(self.icon_btn("up", "Yukarı taşı", lambda _=False, k=i: self.move_row(k, -1)))
            h.addWidget(self.icon_btn("down", "Aşağı taşı", lambda _=False, k=i: self.move_row(k, 1)))
            h.addWidget(self.icon_btn("del", "Kaldır", lambda _=False, k=i: self.rem_row(k)))
            self.lst.setItemWidget(item, row)
        if sel is not None and 0 <= sel < len(self.items):
            self.lst.setCurrentRow(sel)

    def add_item(self, path, name=None):
        it = make_item(path, name)
        if not any(i["path"].lower() == it["path"].lower() for i in self.items):
            self.items.append(it)
        self.refresh(len(self.items) - 1)
        self.schedule()

    def add_file(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "Uygulama seç", "", "Uygulamalar (*.exe *.lnk *.bat *.cmd);;Tüm dosyalar (*)")
        for f in files:
            self.add_item(f)

    def add_folder(self):
        d = QFileDialog.getExistingDirectory(self, "Klasör seç")
        if d:
            self.add_item(d)

    def rem_row(self, i):
        if 0 <= i < len(self.items):
            del self.items[i]
            self.refresh(min(i, len(self.items) - 1))
            self.schedule()

    def move_row(self, i, d):
        n = i + d
        if 0 <= i < len(self.items) and 0 <= n < len(self.items):
            self.items[i], self.items[n] = self.items[n], self.items[i]
            self.refresh(n)
            self.schedule()

    # ---------- tema / renk ----------
    def theme_changed(self):
        self.btn_color.setEnabled(self.cmb_theme.currentData() == "custom")

    def paint_color(self):
        fg = '#fff' if QColor(self.color).lightness() < 128 else '#000'
        self.btn_color.setText(self.color)
        self.btn_color.setStyleSheet(f"background:{self.color}; color:{fg};")

    def pick_color(self):
        c = QColorDialog.getColor(QColor(self.color), self, "Renk seç")
        if c.isValid():
            self.color = c.name()
            self.paint_color()
            self.schedule()

    # ---------- anında uygula ----------
    def apply(self):
        """Değişiklikleri dock'a anında yansıtır (canlı önizleme)."""
        c = self.dock.cfg
        c["items"] = [dict(i) for i in self.items]
        c["icon_size"] = self.s_size[1].value()
        c["max_scale"] = self.s_scale[1].value() / 100
        c["opacity"] = self.s_op[1].value()
        c["radius"] = self.s_rad[1].value()
        c["theme"] = self.cmb_theme.currentData()
        c["dock_style"] = self.cmb_style.currentData()
        c["color"] = self.color
        c["gear_mode"] = self.cmb_gear.currentData()
        c["show_labels"] = self.t_labels.isChecked()
        c["autohide"] = self.t_hide.isChecked()
        c["reserve_space"] = self.t_reserve.isChecked()
        c["show_quick"] = self.t_quick.isChecked()
        c["show_windows"] = self.t_windows.isChecked()
        c["autostart"] = self.t_start.isChecked()
        c["update_check"] = self.t_update.isChecked()
        c["update_auto"] = self.t_update_auto.isChecked()
        c["show_media"] = self.t_media.isChecked()
        c["show_cpu"] = self.t_cpu.isChecked()
        c["show_ram"] = self.t_ram.isChecked()
        c["show_temp"] = self.t_temp.isChecked()
        c["show_fan"] = self.t_fan.isChecked()
        c["show_volume"] = self.t_vol.isChecked()
        c["show_battery"] = self.t_bat.isChecked()
        c["show_clock"] = self.t_clock.isChecked()
        c["sensor_url"] = self.ed_url.text().strip() or DEFAULTS["sensor_url"]
        c["ui_mode"] = "notch" if self.t_notch.isChecked() else "dock"
        c["notch_dock"] = self.t_ndock.isChecked()
        c["taskbar_replace"] = self.t_tbreplace.isChecked()
        c["desktop_widget"] = self.t_widget.isChecked()
        c["notch_eyes"] = self.t_eyes.isChecked()
        c["notch_hover_open"] = self.t_hover.isChecked()
        c["module_bar"] = self.t_modbar.isChecked()
        c["hidden_tabs"] = [pid for pid, b in self.tab_boxes.items() if not b.isChecked()]
        c["water_goal"] = self.sp_water_goal.value()
        c["remind_water"] = self.sp_remind_water.value()
        c["remind_prayer"] = self.sp_remind_prayer.value()
        c["hide_fullscreen"] = self.t_fullscreen.isChecked()
        old_city = c.get("prayer_city")
        c["prayer_city"] = self.ed_city.text().strip() or "Istanbul"
        if self.dock.notch is not None:
            if c["prayer_city"] != old_city:
                self.dock.notch.prayer_key = None
                self.dock.notch.weather_at = 0.0
                self.dock.notch._load_prayers()
                self.dock.notch._load_weather()
            if hasattr(self.dock.notch, "widget") and c["desktop_widget"] and self.dock.notch.isVisible():
                self.dock.notch.widget.show()
            else:
                getattr(self.dock.notch, "widget", None) and self.dock.notch.widget.hide()
        self.dock.apply_settings()
        if self.dock.notch is not None and hasattr(self.dock.notch, "extras"):
            self.dock.notch.extras.apply_tabs()


# ======================================================================
def app_icon():
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return QIcon(str(base / "assets" / "duckdock.ico"))


def main():
    try:
        ducklog.install()
        ducklog.get_logger().info("%s %s başlatılıyor", APP, APP_VERSION)
    except Exception:
        pass
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName(APP)
    app.setWindowIcon(app_icon())

    had_legacy = migrate_legacy()
    lock = QLockFile(os.path.join(tempfile.gettempdir(), APP.lower() + ".lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(100):
        sys.exit(0)  # zaten çalışıyor

    cfg = load_cfg()
    if had_legacy and not cfg["autostart"]:
        cfg["autostart"] = True
    save_cfg(cfg)                                  # eski anahtarları diskten de temizle
    try:
        win_tray_set(True)                         # önceki oturumdan gizli kalmışsa geri getir
    except Exception:
        pass
    dock = Dock(cfg)
    if cfg.get("ui_mode", "notch") == "notch":
        dock.set_mode(True)
    else:
        dock.show()
        if cfg["autohide"]:
            QTimer.singleShot(1500, lambda: dock.slide(False))
    hk = HotkeyFilter(dock.hotkey_pin)
    app.installNativeEventFilter(hk)

    tray = QSystemTrayIcon(app_icon(), app)
    tray.setToolTip(APP)
    menu = QMenu()
    menu.addAction("Notch'u Aç", dock.open_notch)
    act_notch = menu.addAction("Çentik Modu")
    act_notch.setCheckable(True)
    act_notch.setChecked(cfg.get("ui_mode", "notch") == "notch")
    act_notch.toggled.connect(lambda on: (cfg.update({"ui_mode": "notch" if on else "dock"}), save_cfg(cfg), dock.set_mode(on)))
    dock._tray_notch_act = act_notch
    menu.addAction("Uygulama ekle…", dock.pick_app)
    menu.addAction("Klasör ekle…", dock.pick_folder)
    menu.addAction("Ayarlar…", dock.open_settings)
    act_install = menu.addAction("Yeni sürümü kur", lambda: start_install())
    act_install.setVisible(False)
    menu.addAction("Güncellemeleri denetle", lambda: manual_check())
    menu.addSeparator()
    menu.addAction("Çıkış", app.quit)
    tray.setContextMenu(menu)
    tray.show()

    updater = UpdateChecker(cfg)
    state = {"manual": False}

    def manual_check():
        state["manual"] = True
        updater.check()

    def start_install():
        if updater.pending:
            updater.download(updater.pending)

    def on_result(res):
        manual, state["manual"] = state["manual"], False
        if res["newer"] and res["asset"]:
            act_install.setText(f"Yeni sürümü kur ({res['tag']})")
            act_install.setVisible(True)
            if cfg["update_auto"]:
                tray.showMessage(APP, f"{res['tag']} indiriliyor…",
                                 QSystemTrayIcon.Information, 4000)
                updater.download(res)
            elif manual:
                notes = (res["notes"] or "").strip()
                if len(notes) > 700:
                    notes = notes[:700] + "…"
                b = QMessageBox.question(None, APP,
                                         f"Yeni sürüm var: {res['tag']}\n\n{notes}\n\nİndirip kur?",
                                         QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
                if b == QMessageBox.Yes:
                    updater.download(res)
            else:
                tray.showMessage(APP, f"Yeni sürüm var: {res['tag']} — tray menüsünden kurabilirsin.",
                                 QSystemTrayIcon.Information, 6000)
        elif manual:
            QMessageBox.information(None, APP, f"Güncelsiniz: sürüm {APP_VERSION}.")

    def on_failed(msg):
        manual, state["manual"] = state["manual"], False
        if not manual:
            return
        if msg == "noauth":
            QMessageBox.warning(None, APP, "GitHub oturumu bulunamadı.\n"
                                "Git Credential Manager'da github.com girişi gerekli.")
        else:
            QMessageBox.warning(None, APP, f"Güncelleme denetlenemedi:\n{msg}")

    def on_progress(d, t):
        tray.setToolTip(f"{APP} — güncelleme indiriliyor %{int(d * 100 / max(1, t))}")

    def on_ready(path):
        tray.setToolTip(APP)
        tag = updater.pending["tag"] if updater.pending else ""
        tray.showMessage(APP, f"{tag} kuruluyor; DuckDock yeniden başlatılacak…",
                         QSystemTrayIcon.Information, 5000)
        QTimer.singleShot(1200, lambda: install_now(path))

    def install_now(path):
        launch_installer(path)
        tray.hide()
        dock.remove_appbar()
        app.quit()

    updater.result.connect(on_result)
    updater.failed.connect(on_failed)
    updater.progress.connect(on_progress)
    updater.ready.connect(on_ready)

    if cfg["update_check"]:
        QTimer.singleShot(8000, lambda: cfg["update_check"] and updater.check())
        daily = QTimer(app)
        daily.setInterval(24 * 3600 * 1000)
        daily.timeout.connect(lambda: cfg["update_check"] and updater.check())
        daily.start()

    app.aboutToQuit.connect(dock.restore_taskbar)
    code = app.exec()
    dock.restore_taskbar()
    dock.remove_appbar()
    lock.unlock()
    sys.exit(code)


import duckextra                                  # ek özellikler
duckextra.install(sys.modules[__name__])


if __name__ == "__main__":
    main()
