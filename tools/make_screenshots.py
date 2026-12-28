# -*- coding: utf-8 -*-
"""DuckDock README ekran görüntüleri (offscreen, 1280x720 mantıksal ekran, koyu tema).

Kullanım:  python tools/make_screenshots.py
Çıktı:     assets/screenshots/*.png
"""
import os, sys, shutil, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "screenshots")
TMP = os.path.join(ROOT, "_shotstmp")
shutil.rmtree(TMP, ignore_errors=True)
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(TMP, "Roaming"), exist_ok=True)
os.makedirs(os.path.join(TMP, "Local"), exist_ok=True)
os.environ["APPDATA"] = os.path.join(TMP, "Roaming")
os.environ["LOCALAPPDATA"] = os.path.join(TMP, "Local")
os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_QPA_FONTDIR"] = r"C:\Windows\Fonts"
sys.path.insert(0, ROOT)

import duckdock as d
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QRect, QRectF, QPointF, QDate, QDateTime
from PySide6.QtGui import (QImage, QPixmap, QPainter, QColor, QLinearGradient,
                           QRadialGradient, QFont, QPen, QBrush, QPainterPath, QPolygonF)

app = QApplication([])

RealApp = d.QApplication


class FakeScreen:
    def geometry(self): return QRect(0, 0, 1280, 720)
    def availableGeometry(self): return QRect(0, 0, 1280, 688)
    def devicePixelRatio(self): return 1.0


class AppProxy:
    def primaryScreen(self): return FakeScreen()
    def __getattr__(self, name): return getattr(RealApp, name)


d.QApplication = AppProxy()
d.win_tray_visible = lambda: False
d.win_tray_set = lambda show: True
d.win_work_area = lambda: (0, 0, 1280, 688)
d.win_set_work_area = lambda rect: True

today = QDate.currentDate()
today_iso = today.toString("yyyy-MM-dd")
W, H = 1280, 720
DOCK_H = 60

cfg = dict(d.DEFAULTS)
cfg.update({
    "theme": "dark",
    "ui_mode": "notch",
    "notch_dock": True,
    "taskbar_replace": True,
    "module_bar": True,
    "module_layout": 0,
    "water_goal": 8,
    "water": {"day": today_iso, "n": 5},
    "show_windows": False,
    "items": [
        {"path": r"C:\Windows\System32\notepad.exe", "name": "Not Defteri"},
        {"path": r"C:\Windows\explorer.exe", "name": "Dosya Gezgini"},
        {"path": r"C:\Windows\System32\cmd.exe", "name": "Terminal"},
    ],
    "shelf": [r"C:\Users\msdem\Documents\2027-butce.xlsx",
              r"C:\Users\msdem\Downloads\sunum.pdf",
              r"C:\Users\msdem\Desktop\notlar.txt",
              r"C:\Users\msdem\Downloads\proje.zip"],
    "socket": None,
})


def _app_icon(kind):
    """Sabitlenmiş uygulamalar için basit çizilmiş ikonlar (offscreen'de kabuk ikonu gelmiyor)."""
    pm = QPixmap(128, 128)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    if kind == "notepad":
        g = QLinearGradient(0, 0, 0, 128)
        g.setColorAt(0, QColor("#3b82f6"))
        g.setColorAt(1, QColor("#1d4ed8"))
        p.setBrush(g)
        p.drawRoundedRect(QRectF(4, 4, 120, 120), 26, 26)
        p.setBrush(QColor("#f8fafc"))
        p.drawRoundedRect(QRectF(30, 18, 68, 92), 9, 9)
        pen = QPen(QColor("#60a5fa"), 5)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        for i in range(4):
            yy = 40 + i * 15
            p.drawLine(QPointF(42, yy), QPointF(86 - (10 if i == 3 else 0), yy))
    elif kind == "explorer":
        p.setBrush(QColor("#fbbf24"))
        p.drawRoundedRect(QRectF(10, 30, 108, 78), 14, 14)
        p.setBrush(QColor("#fcd34d"))
        p.drawRoundedRect(QRectF(10, 22, 52, 26), 10, 10)
        p.setBrush(QColor("#f59e0b"))
        p.drawRoundedRect(QRectF(10, 42, 108, 12), 4, 4)
        p.setBrush(QColor("#fef3c7"))
        p.drawRoundedRect(QRectF(24, 60, 80, 34), 8, 8)
    elif kind == "terminal":
        g = QLinearGradient(0, 0, 0, 128)
        g.setColorAt(0, QColor("#334155"))
        g.setColorAt(1, QColor("#0f172a"))
        p.setBrush(g)
        p.drawRoundedRect(QRectF(4, 4, 120, 120), 26, 26)
        pen = QPen(QColor("#22d3ee"), 9)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        p.drawPolyline(QPolygonF([QPointF(32, 42), QPointF(56, 64), QPointF(32, 86)]))
        p.drawLine(QPointF(64, 88), QPointF(92, 88))
    p.end()
    return pm


_ICON_PATHS = {
    os.path.normcase(r"C:\Windows\System32\notepad.exe"): _app_icon("notepad"),
    os.path.normcase(r"C:\Windows\explorer.exe"): _app_icon("explorer"),
    os.path.normcase(r"C:\Windows\System32\cmd.exe"): _app_icon("terminal"),
}
_orig_load_pix = d.load_pix


def _shot_load_pix(path):
    try:
        hit = _ICON_PATHS.get(os.path.normcase(str(path)))
        if hit is not None:
            return hit
    except Exception:
        pass
    return _orig_load_pix(path)


d.load_pix = _shot_load_pix
d.os.cpu_count = lambda: 16

dock = d.Dock(cfg)
dock.poll_timer.stop()
dock.timer.stop()
dock.cpu_pct = 37
dock.ram_pct = 54
dock.vol = (60, False)
dock.bat = (84, False)
dock.sens.temp = 52.0
dock.sens.fan = 1180.0

# ---------- kapak resmi (çizilen demo kapak) ----------
def make_cover(size=320):
    img = QImage(size, size, QImage.Format_ARGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    g = QLinearGradient(0, 0, 0, size)
    g.setColorAt(0.0, QColor("#4c1d95"))
    g.setColorAt(0.45, QColor("#be185d"))
    g.setColorAt(0.72, QColor("#f97316"))
    g.setColorAt(1.0, QColor("#fde68a"))
    p.fillRect(0, 0, size, size, g)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#fde68a"))
    p.drawEllipse(QPointF(size * 0.62, size * 0.58), size * 0.16, size * 0.16)
    # deniz / ufuk
    p.setBrush(QColor(30, 27, 75, 180))
    p.drawRect(0, int(size * 0.80), size, int(size * 0.20))
    p.setBrush(QColor(253, 230, 138, 70))
    for i in range(4):
        yy = size * 0.84 + i * size * 0.045
        p.drawRoundedRect(QRectF(size * 0.22 - i * 8, yy, size * 0.34 + i * 16, 3), 1.5, 1.5)
    p.end()
    return QPixmap.fromImage(img)


cover = make_cover()
dock.media_pix = cover
dock.media_info = {"has": True, "title": "Deniz Kenarı", "artist": "DuckDock",
                   "playing": True, "pos": 62.0, "sid": "demo"}

# ---------- çentik ----------
notch = d.Notch(dock)
dock.notch = notch
notch.k = 1.0
notch.k_to = 1.0
notch.lyrics = [(0, "Deniz kenarında bir akşamüstü"), (12, "Rüzgâr sessizce esiyor"),
                (26, "Dalgalar anlatıyor derdini"), (40, "DuckDock hep yanında")]
notch.lyrics_key = ("Deniz Kenarı", "DuckDock")
notch.prayers = {"İmsak": "06:50", "Güneş": "08:20", "Öğle": "13:10",
                 "İkindi": "15:23", "Akşam": "17:46", "Yatsı": "19:05"}
notch.prayer_key = [QDateTime.currentDateTime().toString("dd-MM-yyyy"), "Istanbul"]
notch.prayer_err = ""
notch.weather = {"city": "İstanbul", "temp": 9, "sky": "Bulutlu", "feels": 6,
                 "days": [("12-28", "Bulutlu", 11, 4), ("12-29", "Yağmurlu", 9, 5),
                          ("12-30", "Açık", 12, 3), ("12-31", "Karlı", 7, 1)]}
notch.weather_at = time.monotonic() + 10 ** 9
notch._sysinfo = {
    "mem": {"used": 9.8 * 2 ** 30, "total": 16 * 2 ** 30},
    "disk": {"drive": "C:", "pct": 62, "free": 180 * 2 ** 30},
    "uptime": 3 * 3600 + 2520, "proc": 187, "net": (12400.0, 3200.0),
}
notch.cal_sel = today.addDays(3)

notch.show()
app.processEvents()
notch.k = 1.0
notch.k_to = 1.0
notch._apply_geo()
app.processEvents()
notch.watch.stop()
try:
    notch.wx_timer.stop()
except Exception:
    pass
notch.cal_sel = today.addDays(3)

# ---------- arka plan ----------
def make_bg(w, h):
    img = QImage(w, h, QImage.Format_ARGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    g = QLinearGradient(0, 0, w, h)
    g.setColorAt(0.0, QColor("#0b1220"))
    g.setColorAt(0.5, QColor("#101a2e"))
    g.setColorAt(1.0, QColor("#1f2937"))
    p.fillRect(0, 0, w, h, g)
    rg = QRadialGradient(w * 0.85, h * 0.08, max(w, h) * 0.75)
    rg.setColorAt(0.0, QColor(56, 189, 248, 42))
    rg.setColorAt(1.0, QColor(56, 189, 248, 0))
    p.fillRect(0, 0, w, h, rg)
    rg2 = QRadialGradient(w * 0.08, h * 0.95, max(w, h) * 0.7)
    rg2.setColorAt(0.0, QColor(139, 92, 246, 46))
    rg2.setColorAt(1.0, QColor(139, 92, 246, 0))
    p.fillRect(0, 0, w, h, rg2)
    p.end()
    return img


def save_panel(img, name, pad_x=40, pad_y=26):
    cw, ch = img.width() + 2 * pad_x, img.height() + 2 * pad_y
    bg = make_bg(cw, ch)
    p = QPainter(bg)
    p.setRenderHint(QPainter.Antialiasing)
    p.drawImage(pad_x, pad_y, img)
    p.end()
    bg.save(os.path.join(OUT, name), "PNG")
    print("  ->", name, cw, "x", ch)


pages = {}
for pid in ("home", "music", "sys", "water", "prayer", "weather", "shelf", "cal"):
    notch.page = pid
    notch.hover = None
    notch.update()
    app.processEvents()
    qimg = notch.grab().toImage()
    pages[pid] = qimg
    save_panel(qimg, pid + ".png")
print("sekme goruntuleri ok")

# ---------- 2. gorev cubugu + tam gorev cubugu ----------
dock.show()
dock.shown = True
dock.reposition()
dock.update()
app.processEvents()
dock.sync_module_bar()
app.processEvents()
mb = dock.module_bar
print("module bar:", mb is not None and mb.isVisible(), "pos", mb.x(), mb.y() if mb else None)
mb_img = mb.grab().toImage()
save_panel(mb_img, "modulebar.png")

task_img = dock.grab().toImage()
print("taskbar:", task_img.width(), "x", task_img.height())
tb_bg = make_bg(task_img.width(), task_img.height() + 20)
tp = QPainter(tb_bg)
tp.setRenderHint(QPainter.Antialiasing)
tp.drawImage(0, 10, task_img)
tp.end()
tb_bg.save(os.path.join(OUT, "taskbar.png"), "PNG")
print("  -> taskbar.png", task_img.width(), "x", task_img.height() + 20)

# ---------- hero ----------
hero = make_bg(1280, 720)
hp = QPainter(hero)
hp.setRenderHint(QPainter.Antialiasing)
icon = QPixmap(os.path.join(ROOT, "assets", "icon_main.png"))
if not icon.isNull():
    big = icon.scaled(460, 460, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    hp.setOpacity(0.10)
    hp.drawPixmap((1280 - big.width()) // 2, 180, big)
    hp.setOpacity(1.0)
hp.drawImage(330, 10, pages["home"])
hp.drawImage((1280 - mb_img.width()) // 2, 660 - mb_img.height() - 12, mb_img)
hp.drawImage(0, 660, task_img)
hp.end()
hero.save(os.path.join(OUT, "hero.png"), "PNG")
print("  -> hero.png 1280 x 720")

shutil.rmtree(TMP, ignore_errors=True)
print("SHOTS OK")
