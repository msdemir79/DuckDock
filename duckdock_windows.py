"""Windows shell helpers used for taskbar and fullscreen behavior."""
import ctypes
import re


ABS_AUTOHIDE = 1
ABS_ALWAYSONTOP = 2


def parse_lhm(data):
    """Parse temperatures and fan RPMs from a LibreHardwareMonitor data tree."""
    temps, fans = [], []

    def walk(node, path):
        text = str(node.get("Text", ""))
        value = str(node.get("Value", "") or "")
        children = node.get("Children") or []
        current_path = path + [text]
        if not children and value:
            match = re.match(r"\s*(-?\d+(?:[.,]\d+)?)\s*(.*)", value)
            if match:
                number = float(match.group(1).replace(",", "."))
                unit = match.group(2).upper()
                if "°C" in unit or unit.strip() == "C":
                    temps.append((" ".join(current_path).lower(), number))
                elif "RPM" in unit:
                    fans.append((" ".join(current_path).lower(), number))
        for child in children:
            walk(child, current_path)

    walk(data, [])
    cpu_like = [temp for temp in temps
                if any(key in temp[0] for key in ("cpu", "ryzen", "intel", "amd", "core"))]
    pool = cpu_like or temps
    temp = None
    for key in ("package", "tctl", "tdie", "average", "max"):
        hit = [item for item in pool if key in item[0]]
        if hit:
            temp = hit[0][1]
            break
    if temp is None and pool:
        temp = pool[0][1]
    spin = [fan[1] for fan in fans if fan[1] > 0]
    return temp, (max(spin) if spin else None)


def taskbar_state():
    """Read taskbar state through SHAppBarMessage(ABM_GETSTATE)."""
    try:
        from ctypes import wintypes

        class APPBARDATA(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", ctypes.c_void_p),
                        ("uCallbackMessage", wintypes.UINT), ("uEdge", wintypes.UINT),
                        ("rc", wintypes.RECT), ("lParam", ctypes.c_ssize_t)]

        shell = ctypes.windll.shell32
        shell.SHAppBarMessage.argtypes = [wintypes.DWORD, ctypes.c_void_p]
        shell.SHAppBarMessage.restype = ctypes.c_size_t
        data = APPBARDATA()
        data.cbSize = ctypes.sizeof(data)
        return int(shell.SHAppBarMessage(4, ctypes.byref(data)))
    except Exception:
        return None


def set_taskbar_state(state):
    """Set taskbar state, then verify the shell accepted it."""
    try:
        from ctypes import wintypes

        class APPBARDATA(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", ctypes.c_void_p),
                        ("uCallbackMessage", wintypes.UINT), ("uEdge", wintypes.UINT),
                        ("rc", wintypes.RECT), ("lParam", ctypes.c_ssize_t)]

        shell = ctypes.windll.shell32
        shell.SHAppBarMessage.argtypes = [wintypes.DWORD, ctypes.c_void_p]
        shell.SHAppBarMessage.restype = ctypes.c_size_t
        data = APPBARDATA()
        data.cbSize = ctypes.sizeof(data)
        data.lParam = state
        shell.SHAppBarMessage(10, ctypes.byref(data))
        current = taskbar_state()
        return current is not None and current & (ABS_AUTOHIDE | ABS_ALWAYSONTOP) == state
    except Exception:
        return False


class TaskbarAutoHide:
    """Temporarily apply taskbar auto-hide and restore the pre-launch state."""

    def __init__(self, get_state=taskbar_state, set_state=set_taskbar_state):
        self.get_state = get_state
        self.set_state = set_state
        self.previous_state = None

    def set_enabled(self, enabled):
        if enabled:
            if self.previous_state is not None:
                return True
            previous = self.get_state()
            if previous is None:
                return False
            self.previous_state = previous
            if previous & ABS_AUTOHIDE:
                return True
            if not self.set_state(ABS_AUTOHIDE):
                self.previous_state = None
                return False
            return True
        if self.previous_state is None:
            return True
        if not self.set_state(self.previous_state):
            return False
        self.previous_state = None
        return True

    def restore(self):
        return self.set_enabled(False)


def fullscreen_requires_hide(state):
    """Return whether Windows reports a fullscreen app or presentation."""
    return state in (3, 4)


def query_fullscreen_state():
    """Return fullscreen status, or None when SHQueryUserNotificationState is unavailable."""
    try:
        state = ctypes.c_uint()
        query = ctypes.windll.shell32.SHQueryUserNotificationState
        query.argtypes = [ctypes.POINTER(ctypes.c_uint)]
        query.restype = ctypes.c_long
        if query(ctypes.byref(state)) < 0:
            return None
        return fullscreen_requires_hide(state.value)
    except Exception:
        return None
