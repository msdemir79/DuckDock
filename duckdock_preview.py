"""Live DWM thumbnail previews for windows hovered in the dock."""
import ctypes
from ctypes import wintypes

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QApplication, QWidget


class _SIZE(ctypes.Structure):
    _fields_ = [("cx", wintypes.LONG), ("cy", wintypes.LONG)]


class _THUMBNAIL_PROPERTIES(ctypes.Structure):
    _fields_ = [
        ("dwFlags", wintypes.DWORD),
        ("rcDestination", wintypes.RECT),
        ("rcSource", wintypes.RECT),
        ("opacity", ctypes.c_ubyte),
        ("fVisible", wintypes.BOOL),
        ("fSourceClientAreaOnly", wintypes.BOOL),
    ]


class DwmThumbnailPreview(QWidget):
    WIDTH = 360
    HEIGHT = 220
    _VISIBLE = 0x00000008
    _DESTINATION = 0x00000001
    _OPACITY = 0x00000004

    def __init__(self, parent=None):
        super().__init__(parent, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                         | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(self.WIDTH, self.HEIGHT)
        try:
            self._dwm = ctypes.windll.dwmapi
        except (AttributeError, OSError):
            self._dwm = None
        self._thumbnail = None
        self._source = None

    def show_for(self, hwnd, position):
        if self._dwm is None:
            return False
        if self._source != hwnd:
            self._unregister()
            try:
                self.show()
                self.winId()
                thumbnail = wintypes.HANDLE()
                register = self._dwm.DwmRegisterThumbnail
                register.argtypes = [wintypes.HWND, wintypes.HWND,
                                     ctypes.POINTER(wintypes.HANDLE)]
                register.restype = ctypes.c_long
                if register(wintypes.HWND(int(self.winId())), wintypes.HWND(int(hwnd)),
                            ctypes.byref(thumbnail)) != 0:
                    self.hide()
                    return False
                self._thumbnail = thumbnail
                self._source = hwnd
                if not self._update_thumbnail():
                    self._unregister()
                    self.hide()
                    return False
            except (AttributeError, OSError):
                self._unregister()
                self.hide()
                return False
        self._place(position)
        return True

    def _place(self, position):
        screen = QApplication.screenAt(position) or QApplication.primaryScreen()
        if screen is None:
            return
        area = screen.availableGeometry()
        x = min(max(area.left(), position.x() + 16), area.right() - self.width() + 1)
        y = min(max(area.top(), position.y() + 16), area.bottom() - self.height() + 1)
        self.move(QPoint(x, y))
        if not self.isVisible():
            self.show()

    def _update_thumbnail(self):
        if not self._thumbnail:
            return False
        try:
            size = _SIZE()
            query = self._dwm.DwmQueryThumbnailSourceSize
            query.argtypes = [wintypes.HANDLE, ctypes.POINTER(_SIZE)]
            if query(self._thumbnail, ctypes.byref(size)) != 0 or size.cx <= 0 or size.cy <= 0:
                return False
            bounds = QRect(10, 10, self.width() - 20, self.height() - 20)
            scale = min(bounds.width() / size.cx, bounds.height() / size.cy)
            width, height = round(size.cx * scale), round(size.cy * scale)
            left = bounds.left() + (bounds.width() - width) // 2
            top = bounds.top() + (bounds.height() - height) // 2
            properties = _THUMBNAIL_PROPERTIES()
            properties.dwFlags = self._VISIBLE | self._DESTINATION | self._OPACITY
            properties.fVisible = True
            properties.opacity = 255
            properties.rcDestination.left = left
            properties.rcDestination.top = top
            properties.rcDestination.right = left + width
            properties.rcDestination.bottom = top + height
            update = self._dwm.DwmUpdateThumbnailProperties
            update.argtypes = [wintypes.HANDLE, ctypes.POINTER(_THUMBNAIL_PROPERTIES)]
            return update(self._thumbnail, ctypes.byref(properties)) == 0
        except (AttributeError, OSError):
            self._unregister()
            self.hide()
            return False

    def hide_preview(self):
        self._unregister()
        self.hide()

    def _unregister(self):
        if self._thumbnail is not None and self._dwm is not None:
            try:
                unregister = self._dwm.DwmUnregisterThumbnail
                unregister.argtypes = [wintypes.HANDLE]
                unregister(self._thumbnail)
            except (AttributeError, OSError):
                pass
        self._thumbnail = None
        self._source = None

    def closeEvent(self, event):
        self._unregister()
        super().closeEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor(255, 255, 255, 110), 1))
        painter.setBrush(QColor(28, 28, 28, 245))
        painter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 10, 10)
