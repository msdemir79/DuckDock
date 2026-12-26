"""Ek özellikler: hatırlatıcılar, canlı çentik, pano, notlar, komut kutusu,
ayarlar, odak istatistiği ve tam ekranda gizlenme."""
import array, ctypes, math, random, sys, time
from PySide6.QtCore import Qt, QTimer, QRectF, QDateTime, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QCompleter, QDialog, QFormLayout, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
                               QLineEdit, QListWidget, QPlainTextEdit, QPushButton, QSpinBox,
                               QTabWidget, QVBoxLayout, QWidget)

OPTIONAL = (("sys", "Sistem"), ("timer", "Sayaç"), ("water", "Su"), ("prayer", "Namaz"),
            ("weather", "Hava"), ("shelf", "Raf"), ("cal", "Takvim"), ("ask", "Sor"))

CITIES = """Adana Adıyaman Afyonkarahisar Ağrı Aksaray Amasya Ankara Antalya Ardahan Artvin Aydın Balıkesir
Bartın Batman Bayburt Bilecik Bingöl Bitlis Bolu Burdur Bursa Çanakkale Çankırı Çorum Denizli Diyarbakır Düzce
Edirne Elazığ Erzincan Erzurum Eskişehir Gaziantep Giresun Gümüşhane Hakkari Hatay Iğdır Isparta İstanbul İzmir
Kahramanmaraş Karabük Karaman Kars Kastamonu Kayseri Kırıkkale Kırklareli Kırşehir Kilis Kocaeli Konya Kütahya
Malatya Manisa Mardin Mersin Muğla Muş Nevşehir Niğde Ordu Osmaniye Rize Sakarya Samsun Siirt Sinop Sivas
Şanlıurfa Şırnak Tekirdağ Tokat Trabzon Tunceli Uşak Van Yalova Yozgat Zonguldak""".split()


def ascii_name(text):
    return text.strip().translate(str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU"))


class FoldCompleter(QCompleter):
    """Türkçe harf ve büyük/küçük ayrımı olmadan arar: "ist" → İstanbul."""

    def splitPath(self, path):
        return [ascii_name(path).lower()]

    def pathFromIndex(self, index):
        return index.data(Qt.DisplayRole)


class CityCombo(QComboBox):
    editingFinished = Signal()                 # ayar penceresi otomatik kaydetme için

    def __init__(self, current):
        super().__init__()
        self.current = current
        for name in CITIES:
            self.addItem(name, ascii_name(name))
            self.setItemData(self.count() - 1, ascii_name(name).lower(), Qt.UserRole + 1)
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.NoInsert)
        comp = FoldCompleter(self.model(), self)
        comp.setCompletionRole(Qt.UserRole + 1)
        comp.setFilterMode(Qt.MatchContains)
        self.setCompleter(comp)
        self.lineEdit().editingFinished.connect(self.editingFinished)
        self.activated.connect(lambda _: self.editingFinished.emit())
        i = self.match_index(current)
        if i >= 0:
            self.setCurrentIndex(i)
        else:                                  # listede olmayan eski değer (ilçe vb.) korunur
            self.setEditText(current)

    def match_index(self, text):
        return self.findData(ascii_name(text).lower(), Qt.UserRole + 1, Qt.MatchFixedString)

    def text(self):
        """Kaydedilecek şehir; yarım yazılmışsa önceki değer kalır."""
        i = self.match_index(self.currentText())
        return self.itemData(i) if i >= 0 else self.current

class PeakMeter:
    """Varsayılan hoparlörün anlık ses seviyesi (0..1); okunamazsa None."""

    def __init__(self, app):
        self.app, self.meter, self.born = app, None, 0.0

    def level(self):
        if sys.platform != "win32":
            return None
        try:
            ct, wt, PTR, ole32, guid, vcall = self.app._ca()
            if time.monotonic() - self.born > 5:          # aygıt değişebilir: yenile
                self.born = time.monotonic()
                if self.meter:
                    self.app._ca_release(vcall, self.meter)
                self.meter, dev, meter = None, PTR(), PTR()
                enum = self.app._ca_enum(guid, vcall, ole32, ct, PTR)
                iid = guid("{C02216F6-8C67-4B5B-9D00-D008E73E0064}")   # IAudioMeterInformation
                if vcall(enum.value, 4, [wt.UINT, wt.UINT, PTR], 0, 1, ct.byref(dev)) >= 0:
                    if vcall(dev.value, 3, [PTR, wt.DWORD, PTR, PTR],
                             ct.byref(iid), 23, None, ct.byref(meter)) >= 0:
                        self.meter = meter
                self.app._ca_release(vcall, dev, enum)
            if not self.meter:
                return None
            peak = ct.c_float()
            vcall(self.meter.value, 3, [PTR], ct.byref(peak))
            return peak.value
        except Exception:
            return None

BANDS = 28


def spectrum(samples, rate):
    """Goertzel ile 50 Hz - 12 kHz arası BANDS adet bandın genliği."""
    n, out = len(samples), []
    for b in range(BANDS):
        freq = 50 * (12000 / 50) ** (b / (BANDS - 1))
        k = max(1, round(freq * n / rate))
        c = 2 * math.cos(2 * math.pi * k / n)
        s1 = s2 = 0.0
        for v in samples:
            s1, s2 = v + c * s1 - s2, s1
        # tizler doğası gereği zayıftır; görünür olsun diye yükselt
        out.append(math.sqrt(max(0.0, s1 * s1 + s2 * s2 - c * s1 * s2)) / n * (1 + b / 6))
    return out


class Loopback:
    """Hoparlörden çıkan sesi dinler (PyAudioWPatch). Ses kaydedilmez, yalnızca ölçülür."""

    def __init__(self):
        self.pa = self.stream = None
        self.bands, self.at, self.peak, self.retry, self.ok = [0.0] * BANDS, 0.0, 1.0, 0.0, True

    def start(self):
        if sys.platform != "win32" or not self.ok or time.monotonic() < self.retry:
            return
        if self.stream and time.monotonic() - self.at < 5:
            return
        self.stop()                                  # ses aygıtı değişmiş olabilir
        self.retry = time.monotonic() + 5
        try:
            import pyaudiowpatch as pyaudio
        except ImportError:
            self.ok = False
            print("Ekolayzır için: py -m pip install PyAudioWPatch")
            return
        try:
            self.pa = pyaudio.PyAudio()
            dev = self.pa.get_default_wasapi_loopback()
            channels, rate = dev["maxInputChannels"], int(dev["defaultSampleRate"])

            def heard(data, frames, info, status):
                mono = array.array("h", data)[::channels]
                raw = spectrum(mono, rate)
                self.peak = max(max(raw), self.peak * 0.995, 60.0)     # otomatik kazanç
                self.bands = [(v / self.peak) ** 0.7 for v in raw]
                self.at = time.monotonic()
                return (None, pyaudio.paContinue)

            self.stream = self.pa.open(format=pyaudio.paInt16, channels=channels, rate=rate,
                                       input=True, input_device_index=dev["index"],
                                       frames_per_buffer=1024, stream_callback=heard)
            self.at = time.monotonic()
        except Exception as ex:
            print("Ses dinlenemedi:", ex)
            self.stop()

    def stop(self):
        try:
            if self.stream:
                self.stream.close()
            if self.pa:
                self.pa.terminate()
        except Exception:
            pass
        self.pa = self.stream = None

    def levels(self):
        """Güncel bantlar; dinleme yoksa None (sessizlikte sıfırlar)."""
        if not self.stream:
            return None
        return self.bands if time.monotonic() - self.at < 0.25 else [0.0] * BANDS


class Extras:
    def __init__(self, app, notch):
        self.app, self.n, self.cfg = app, notch, notch.dock.cfg
        self.clips, self.said, self.panel = [], set(), None
        self.water_at, self.timer_was_done, self.hidden, self.key_was = time.monotonic(), False, [], False
        self.toast = QLabel(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.toast.setAttribute(Qt.WA_ShowWithoutActivating)
        self.toast.setAlignment(Qt.AlignCenter)
        self.toast.setStyleSheet("background:#4c1d95;color:white;padding:14px;font-size:14px")
        self.hide_toast = QTimer(notch, singleShot=True, timeout=self.toast.hide)
        QApplication.clipboard().dataChanged.connect(self.clip)
        self.tick_timer = QTimer(notch, timeout=self.tick)
        self.tick_timer.start(1000)
        self.key_timer = QTimer(notch, timeout=self.hotkey)
        self.key_timer.start(60)
        self.apply_tabs()
        self.meter, self.bars = PeakMeter(app), [0.0] * BANDS
        self.ear = Loopback()
        self.eq_timer = QTimer(notch, timeout=self.animate)
        self.eq_timer.start(40)

    def playing(self):
        info = getattr(self.n.dock, "media_info", None) or {}
        return bool(info.get("playing"))

    def music(self):
        """Kapalı çentikte ekolayzır gösterilsin mi?"""
        return self.playing() and not self.live()

    def animate(self):
        closed = self.n.k < 0.05 and self.music()
        page = self.n.k > 0.95 and self.n.page == "music"
        if not (self.n.isVisible() and (closed or page)):
            self.ear.stop()
            return
        if self.playing():
            self.ear.start()
        target = self.ear.levels()
        if target is None:                       # kütüphane yoksa genel ses seviyesi
            level = self.meter.level()
            t = time.monotonic()
            if level is None:
                level = 0.5 if self.playing() else 0.0
            target = [min(1.0, level ** 0.6) * (0.55 + 0.45 * math.sin(t * (6 + i % 5) + i * 1.7))
                      * random.uniform(0.7, 1.15) for i in range(BANDS)]
        if not self.playing():
            target = [0.0] * BANDS
        self.bars = [min(1.0, new if new > old else max(new, old * 0.8))
                     for old, new in zip(self.bars, target)]
        self.n.update()

    def apply_tabs(self):
        off = self.cfg.get("hidden_tabs", [])
        self.n.TABS = tuple(t for t in type(self.n).TABS if t[1] not in off)
        if self.n.page in off:
            self.n.page = "media"
        # panel genişliği görünen sekme sayısına göre (içerik sığsın diye en az 600)
        self.n.PANEL_W = min(type(self.n).PANEL_W, max(600, 65 * len(self.n.TABS) + 100))
        self.n._apply_geo()
        self.n.update()

    def notify(self, text):
        g = QApplication.primaryScreen().geometry()
        self.toast.setText(text)
        self.toast.adjustSize()
        self.toast.move(g.center().x() - self.toast.width() // 2, g.y() + 48)
        self.toast.show()
        self.hide_toast.start(8000)
        QApplication.beep()

    def clip(self):
        # parola yöneticilerinin "geçmişe alma" işaretine uy; pano yalnızca bellekte tutulur
        md = QApplication.clipboard().mimeData()
        if md is None or any("ExcludeClipboardContent" in f for f in md.formats()):
            return
        t = md.text().strip() if md.hasText() else ""
        if t:
            self.clips = ([t] + [c for c in self.clips if c != t])[:10]

    def next_prayer(self):
        now = QDateTime.currentDateTime().time()
        mins = now.hour() * 60 + now.minute()
        for name, t in (getattr(self.n, "prayers", None) or {}).items():
            left = int(t[:2]) * 60 + int(t[3:5]) - mins
            if left > 0:
                return name, left
        return None

    def tick(self):
        now = QDateTime.currentDateTime()
        day, hm = now.toString("yyyy-MM-dd"), now.toString("HH:mm")
        self.n._load_prayers()
        nxt = self.next_prayer()
        before = self.cfg.get("remind_prayer", 10)
        if nxt and before and nxt[1] <= before and (day, nxt[0]) not in self.said:
            self.said.add((day, nxt[0]))
            self.notify(f"{nxt[0]} vaktine {nxt[1]} dakika kaldı")
        every = self.cfg.get("remind_water", 60)
        if every and time.monotonic() - self.water_at >= every * 60:
            self.water_at = time.monotonic()
            self.notify("Su içme zamanı")
        for t in self.cfg.get("tasks", []):          # "14:30 Toplantı" gibi görevler
            text = t.get("text", "")
            if text.startswith(hm + " ") and not t.get("done") and (day, text) not in self.said:
                self.said.add((day, text))
                self.notify("Görev: " + text[6:])
        done = getattr(self.n, "timer_done", False)
        if done and not self.timer_was_done and self.n.timer_len >= 15 * 60:
            focus = self.cfg.setdefault("focus", {})
            focus[day] = focus.get(day, 0) + self.n.timer_len // 60
            self.app.save_cfg(self.cfg)
        self.timer_was_done = done
        if self.music():
            size = (112, 26)
        else:
            size = (200 if self.live() else type(self.n).PILL_W, type(self.n).PILL_H)
        if size != (self.n.PILL_W, self.n.PILL_H):
            self.n.PILL_W, self.n.PILL_H = size
            self.n._apply_geo()
        if self.n.k < 0.05:
            self.n.update()
        self.fullscreen()

    def focus_text(self):
        focus = self.cfg.get("focus", {})
        today = QDateTime.currentDateTime()
        week = sum(focus.get(today.addDays(-i).toString("yyyy-MM-dd"), 0) for i in range(7))
        return f"Odak: bugün {focus.get(today.toString('yyyy-MM-dd'), 0)} dk · son 7 gün {week} dk"

    def live(self):
        """Kapalı çentikte gösterilecek bilgi; yoksa boş."""
        if getattr(self.n, "timer_end", 0):
            s = self.n._remaining()
            return f"⏱ {s // 60:02d}:{s % 60:02d}"
        nxt = self.next_prayer()
        if nxt and nxt[1] <= 30:
            return f"☾ {nxt[0]} {nxt[1]} dk"
        return ""

    def hotkey(self):
        if sys.platform != "win32":
            return
        key = ctypes.windll.user32.GetAsyncKeyState
        down = all(key(v) & 0x8000 for v in (0x11, 0x10, 0x20))   # Ctrl+Shift+Boşluk
        if down and not self.key_was:
            self.open_panel()
        self.key_was = down

    def fullscreen(self):
        if sys.platform != "win32":
            return
        from ctypes import wintypes
        u = ctypes.windll.user32
        u.GetForegroundWindow.restype = wintypes.HWND
        h = u.GetForegroundWindow()
        r, cls, pid = wintypes.RECT(), ctypes.create_unicode_buffer(64), wintypes.DWORD()
        u.GetWindowRect(wintypes.HWND(h), ctypes.byref(r))
        u.GetClassNameW(wintypes.HWND(h), cls, 64)
        u.GetWindowThreadProcessId(wintypes.HWND(h), ctypes.byref(pid))
        full = (bool(h) and pid.value != QApplication.applicationPid()
                and cls.value not in ("Progman", "WorkerW", "Shell_TrayWnd")
                and r.left <= 0 and r.top <= 0 and r.right >= u.GetSystemMetrics(0)
                and r.bottom >= u.GetSystemMetrics(1))
        if full and not self.hidden and self.cfg.get("hide_fullscreen", True):
            self.hidden = [w for w in (self.n, self.n.dock) if w.isVisible()]
            for w in self.hidden:
                w.hide()
        elif not full and self.hidden:
            for w in self.hidden:
                w.show()
            self.hidden = []

    def open_panel(self):
        if self.panel:
            self.panel.close()
        self.panel = Panel(self)
        self.panel.show()
        self.panel.raise_()
        self.panel.activateWindow()
        self.panel.cmd.setFocus()


class Panel(QDialog):
    """Komut kutusu + notlar, pano ve ayarlar."""

    def __init__(self, x):
        super().__init__(None, Qt.WindowStaysOnTopHint)
        self.x = x
        cfg = x.cfg
        self.setWindowTitle("DuckDock Paneli")
        self.resize(480, 560)
        root = QVBoxLayout(self)
        self.cmd = QLineEdit(placeholderText="Hesap, komut veya soru yazıp Enter’a basın")
        self.out = QLabel(wordWrap=True)
        self.cmd.returnPressed.connect(self.run)
        root.addWidget(self.cmd)
        root.addWidget(self.out)
        tabs = QTabWidget()
        root.addWidget(tabs)

        self.note = QPlainTextEdit(cfg.get("note", ""))
        tabs.addTab(self.note, "Notlar")

        clips = QListWidget()
        for c in x.clips:
            clips.addItem(" ".join(c.split())[:80])
        clips.itemClicked.connect(lambda it: QApplication.clipboard().setText(x.clips[clips.row(it)]))
        tabs.addTab(clips, "Pano (tıkla, kopyala)")

        page = QWidget()
        col = QVBoxLayout(page)

        def group(title, layout):
            box = QGroupBox(title)
            box.setLayout(layout)
            col.addWidget(box)
            return layout

        self.city = CityCombo(cfg.get("prayer_city", "Istanbul"))
        group("Konum (namaz ve hava)", QFormLayout()).addRow("İl", self.city)
        form = group("Hatırlatmalar", QFormLayout())
        self.nums = {}
        for key, label, default, top, unit in (("water_goal", "Günlük su hedefi", 8, 16, " bardak"),
                                               ("remind_water", "Su hatırlatma aralığı", 60, 240, " dk"),
                                               ("remind_prayer", "Vakitten önce uyar", 10, 60, " dk")):
            box = QSpinBox(minimum=1 if key == "water_goal" else 0, maximum=top, suffix=unit)
            if key != "water_goal":
                box.setSpecialValueText("Kapalı")
            box.setValue(cfg.get(key, default))
            form.addRow(label, box)
            self.nums[key] = box
        grid = group("Görünen sekmeler", QGridLayout())
        self.tabs_on = {}
        for i, (pid, label) in enumerate(OPTIONAL):
            box = QCheckBox(label)
            box.setChecked(pid not in cfg.get("hidden_tabs", []))
            grid.addWidget(box, i // 4, i % 4)
            self.tabs_on[pid] = box
        self.full = QCheckBox("Tam ekran uygulamalarda gizlen")
        self.full.setChecked(cfg.get("hide_fullscreen", True))
        group("Davranış", QVBoxLayout()).addWidget(self.full)
        col.addStretch()
        tabs.addTab(page, "Ayarlar")

        row = QHBoxLayout()
        row.addWidget(QLabel(x.focus_text()))
        row.addStretch()
        save = QPushButton("Kaydet", autoDefault=False, clicked=self.close)
        row.addWidget(save)
        root.addLayout(row)

    def run(self):
        text = self.cmd.text().strip()
        if text:
            self.x.n._run_ask(text)
            self.out.setText(self.x.n.ask_answer)
            QTimer.singleShot(4000, self, lambda: self.out.setText(self.x.n.ask_answer))
            self.cmd.clear()

    def done(self, r):                       # kapatırken (Esc dahil) kaydet
        cfg = self.x.cfg
        cfg["note"] = self.note.toPlainText()
        cfg["prayer_city"] = self.city.text()
        for key, box in self.nums.items():
            cfg[key] = box.value()
        cfg["hide_fullscreen"] = self.full.isChecked()
        cfg["hidden_tabs"] = [p for p, b in self.tabs_on.items() if not b.isChecked()]
        self.x.n.weather, self.x.n.weather_at = None, 0.0
        self.x.n.weather_key = None
        self.x.app.save_cfg(cfg)
        self.x.apply_tabs()
        super().done(r)

    def closeEvent(self, e):
        self.done(0)


def paint_equalizer(w, bars):
    p = QPainter(w)
    p.setRenderHint(QPainter.Antialiasing)
    p.setCompositionMode(QPainter.CompositionMode_Source)
    p.fillRect(w.rect(), Qt.transparent)
    p.setCompositionMode(QPainter.CompositionMode_SourceOver)
    W, H, rad = w.width(), w.height(), 12
    path = QPainterPath()
    path.moveTo(0, 0)
    path.lineTo(W, 0)
    path.lineTo(W, H - rad)
    path.quadTo(W, H, W - rad, H)
    path.lineTo(rad, H)
    path.quadTo(0, H, 0, H - rad)
    path.closeSubpath()
    p.fillPath(path, QColor(14, 14, 18, 245))
    step = (W - 24) / len(bars)
    p.setPen(Qt.NoPen)
    for i, v in enumerate(bars):
        h = 3 + v * (H - 10)
        p.setBrush(QColor.fromHsv(int(i * 300 / len(bars)), 200, 255))
        p.drawRoundedRect(QRectF(12 + i * step + 1, (H - h) / 2, step - 2, h), 2, 2)


def install(app):
    """duckdock modülündeki Notch sınıfına ek özellikleri bağlar."""
    Notch = app.Notch
    init, paint = Notch.__init__, Notch.paintEvent

    def new_init(self, *a, **k):
        init(self, *a, **k)
        self.extras = Extras(app, self)

    def new_paint(self, e):
        paint(self, e)
        x = getattr(self, "extras", None)
        text = x.live() if x and self.k < 0.05 else ""
        if x and self.k < 0.05 and x.music():
            paint_equalizer(self, x.bars[::2])
        elif text:
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing)
            r = QRectF(14, 4, self.width() - 28, self.height() - 8)
            path = QPainterPath()
            path.addRoundedRect(r, 10, 10)
            p.fillPath(path, QColor("#1e1b4b"))
            p.setFont(self.mfont)
            p.setPen(QColor("#ffffff"))
            p.drawText(r, Qt.AlignCenter, p.fontMetrics().elidedText(text, Qt.ElideRight, int(r.width()) - 16))

    Notch.__init__, Notch.paintEvent = new_init, new_paint
    music = Notch._paint_music

    def new_music(self, p, L, fg, dim, dark):
        music(self, p, L, fg, dim, dark)
        x = getattr(self, "extras", None)
        if x:
            step = (self.width() - 60) / BANDS
            p.setPen(Qt.NoPen)
            for i, v in enumerate(x.bars):
                h = 3 + v * 38
                p.setBrush(QColor.fromHsv(int(i * 300 / BANDS), 200, 255))
                p.drawRoundedRect(QRectF(30 + i * step + 2, 232 - h, step - 4, h), 3, 3)

    Notch._paint_music = new_music
    Notch.contextMenuEvent = lambda self, e: self.extras.open_panel()
