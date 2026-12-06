"""Reusable presentation helpers and widgets for DuckDock."""
from PySide6.QtCore import Qt, QTimer, QRectF, QPropertyAnimation, Property
from PySide6.QtGui import (QColor, QFont, QFontDatabase, QImage, QPainter, QPainterPath,
                           QPen, QPixmap)
from PySide6.QtWidgets import QAbstractButton, QWidget

NAV_GLYPHS = ["", "", "", "", ""]
ROW_GLYPHS = {"up": ("", "↑"), "down": ("", "↓"), "del": ("", "✕")}

_icon_family = None


def icon_family():
    global _icon_family
    if _icon_family is None:
        families = QFontDatabase.families()
        _icon_family = next((family for family in ("Segoe Fluent Icons", "Segoe MDL2 Assets")
                             if family in families), "")
    return _icon_family


def glyph_pix(ch, color, size=16):
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    font = QFont(icon_family())
    font.setPixelSize(size)
    painter.setFont(font)
    painter.setPen(QColor(color))
    painter.drawText(pixmap.rect(), Qt.AlignCenter, ch)
    painter.end()
    return pixmap


def _mix(a, b, t):
    ca, cb = QColor(a), QColor(b)
    return QColor(round(ca.red() + (cb.red() - ca.red()) * t),
                  round(ca.green() + (cb.green() - ca.green()) * t),
                  round(ca.blue() + (cb.blue() - ca.blue()) * t)).name()


def fluent_palette(dark):
    if dark:
        palette = dict(bg="#202020", nav="#1c1c1c", card="#2b2b2b", border="#3d3d3d",
                       text="#ffffff", sub="#b8b8b8", accent="#4cc2ff", accent_hover="#6ccbff",
                       accent_text="#000000", control="#333333", hover="#3c3c3c",
                       sel="#404040", track="#6b6b6b")
    else:
        palette = dict(bg="#f3f3f3", nav="#eeeeee", card="#ffffff", border="#e0e0e0",
                       text="#1a1a1a", sub="#616161", accent="#0067c0", accent_hover="#1975c5",
                       accent_text="#ffffff", control="#fdfdfd", hover="#f3f3f3",
                       sel="#e6e6e6", track="#c8c8c8")
    palette["card_hover"] = _mix(palette["card"], palette["hover"], 0.6)
    palette["pill"] = _mix(palette["nav"], palette["accent"], 0.16)
    palette["pill_hover"] = _mix(palette["nav"], palette["accent"], 0.09)
    return palette


def fluent_qss(palette):
    family = icon_family()
    icon_font = f"font-family: '{family}';" if family else ""
    return f"""
QDialog {{ background: {palette['bg']}; }}
QLabel {{ color: {palette['text']}; font-family: 'Segoe UI Variable Text','Segoe UI'; font-size: 13px;
         background: transparent; }}
QLabel#title {{ font-size: 26px; font-weight: 600;
               font-family: 'Segoe UI Variable Display','Segoe UI Semibold','Segoe UI'; }}
QLabel#sub {{ color: {palette['sub']}; font-size: 12px; }}
QLabel#section {{ font-size: 14px; font-weight: 600; padding-top: 8px; }}
QLabel#navhead {{ font-size: 15px; font-weight: 600; }}
QWidget#navpanel {{ background: {palette['nav']}; border-right: 1px solid {palette['border']}; }}
QWidget#navheadbox {{ background: {palette['nav']}; }}
QWidget#page {{ background: {palette['bg']}; }}
QWidget#ctlbox {{ background: transparent; }}
QFrame#card {{ background: {palette['card']}; border: none; border-radius: 8px; }}
QFrame#card:hover {{ background: {palette['card_hover']}; }}
QWidget#row {{ background: transparent; border-radius: 6px; }}
QWidget#row:hover {{ background: {palette['hover']}; }}
QListWidget#nav {{ background: transparent; border: none; padding: 4px 8px; outline: 0;
                  font-size: 13px; }}
QListWidget#nav::item {{ color: {palette['text']}; padding: 9px 12px; border-radius: 6px; margin: 2px 0; }}
QListWidget#nav::item:hover {{ background: {palette['pill_hover']}; }}
QListWidget#nav::item:selected {{ background: {palette['pill']}; color: {palette['text']}; }}
QListWidget#itemlist {{ background: transparent; border: none; color: {palette['text']}; outline: 0; }}
QListWidget#itemlist::item {{ border-radius: 6px; }}
QListWidget#itemlist::item:hover {{ background: {palette['hover']}; }}
QListWidget#itemlist::item:selected {{ background: {palette['sel']}; }}
QPushButton {{ background: {palette['control']}; color: {palette['text']}; border: 1px solid {palette['border']};
              border-radius: 5px; padding: 6px 16px; font-size: 13px; }}
QPushButton:hover {{ background: {palette['hover']}; }}
QPushButton:pressed {{ background: {palette['sel']}; }}
QPushButton:disabled {{ color: {palette['sub']}; }}
QPushButton#accent {{ background: {palette['accent']}; color: {palette['accent_text']}; border: 1px solid {palette['accent']}; }}
QPushButton#accent:hover {{ background: {palette['accent_hover']}; }}
QPushButton#icon {{ background: transparent; border: none; border-radius: 6px; padding: 6px 9px;
                   color: {palette['sub']}; {icon_font} font-size: 14px; }}
QPushButton#icon:hover {{ background: {palette['sel']}; color: {palette['text']}; }}
QPushButton#icon:pressed {{ background: {palette['track']}; }}
QSlider::groove:horizontal {{ height: 4px; background: {palette['track']}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {palette['accent']}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: {palette['accent']}; width: 12px; height: 12px; margin: -6px 0;
                             border-radius: 8px; border: 2px solid {palette['card']}; }}
QComboBox {{ background: {palette['control']}; color: {palette['text']}; border: 1px solid {palette['border']};
            border-radius: 5px; padding: 5px 12px; min-width: 210px; }}
QComboBox:hover {{ background: {palette['hover']}; }}
QComboBox::drop-down {{ border: none; width: 24px; }}
QComboBox QAbstractItemView {{ background: {palette['card']}; color: {palette['text']}; border: 1px solid {palette['border']};
                              selection-background-color: {palette['sel']}; selection-color: {palette['text']};
                              outline: 0; padding: 4px; }}
QLineEdit {{ background: {palette['control']}; color: {palette['text']}; border: 1px solid {palette['border']};
            border-bottom: 2px solid {palette['border']}; border-radius: 5px; padding: 6px 10px;
            min-width: 280px; selection-background-color: {palette['accent']}; }}
QLineEdit:focus {{ border-bottom: 2px solid {palette['accent']}; }}
QScrollArea {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {palette['track']}; border-radius: 3px; min-height: 30px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QMenu {{ background: {palette['card']}; color: {palette['text']}; border: 1px solid {palette['border']};
        border-radius: 6px; padding: 4px; }}
QMenu::item {{ padding: 6px 22px; border-radius: 4px; }}
QMenu::item:selected {{ background: {palette['sel']}; }}
"""


class Toggle(QAbstractButton):
    """WinUI tarzı açma/kapama anahtarı."""

    def __init__(self, checked, palette):
        super().__init__()
        self.P = palette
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

    def _set(self, value):
        self._k = value
        self.update()

    knob = Property(float, _get, _set)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(1, 1, self.width() - 2, self.height() - 2)
        accent = QColor(self.P["accent"])
        if self._k > 0.5:
            painter.setPen(Qt.NoPen)
            painter.setBrush(accent)
        else:
            painter.setPen(QPen(QColor(self.P["sub"]), 1))
            painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(rect, rect.height() / 2, rect.height() / 2)
        diameter = 12
        x = 6 + self._k * (self.width() - 12 - diameter)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(self.P["accent_text"]) if self._k > 0.5 else QColor(self.P["sub"]))
        painter.drawEllipse(QRectF(x, (self.height() - diameter) / 2, diameter, diameter))


class Ghost(QWidget):
    """Scaled and faded animation layer for window transitions."""

    _live = set()

    def __init__(self, pixmap, src, dst, grow, mid=None, done=None):
        super().__init__(None)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                            | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.pm = QPixmap.fromImage(pixmap) if isinstance(pixmap, QImage) else pixmap
        self.src, self.dst, self.grow = QRectF(src), QRectF(dst), grow
        self.mid, self.done = mid, done
        self._mid_done = False
        self.t = 0.0
        geometry = self.src.united(self.dst).toRect().adjusted(-8, -8, 8, 8)
        self.setGeometry(geometry)
        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self._step)
        Ghost._live.add(self)
        self.timer.start()
        self.show()

    def _step(self):
        self.t += 16 / 240.0
        if self.mid and not self._mid_done and self.t >= 0.45:
            self._mid_done = True
            self.mid()
        if self.t >= 1.0:
            self.timer.stop()
            self.hide()
            Ghost._live.discard(self)
            if self.done:
                self.done()
            self.deleteLater()
            return
        self.update()

    def paintEvent(self, event):
        progress = min(1.0, self.t)
        progress = progress * progress * (3 - 2 * progress)
        a, b = self.src, self.dst
        rect = QRectF(a.left() + (b.left() - a.left()) * progress,
                      a.top() + (b.top() - a.top()) * progress,
                      a.width() + (b.width() - a.width()) * progress,
                      a.height() + (b.height() - a.height()) * progress)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.setOpacity(1.0 - progress)
        local_rect = rect.translated(-self.x(), -self.y())
        clip = QPainterPath()
        clip.addRoundedRect(local_rect, 10, 10)
        painter.setClipPath(clip)
        painter.drawPixmap(local_rect, self.pm, QRectF(self.pm.rect()))
