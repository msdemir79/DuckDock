"""DuckDock için macOS "genie" (sihirli lamba) pencere animasyonu.

`GenieGhost`, bir pencere görüntüsünü (QPixmap/QImage) kaynak dikdörtgenden
hedef dikdörtgene yatay dilimlerle bükerek taşır. Küçültmede pencere dock
ikonuna doğru bir huni gibi daralır; geri yüklemede aynı hareketin tersi
oynanır (ikon → pencere).

Kullanım (duckdock.py içindeki eski `Ghost` ile birebir arayüz)::

    GenieGhost(pm, src, dst, grow, mid=None, done=None, duration=0.34)

    * pm      : QPixmap veya QImage (pencere görüntüsü)
    * src,dst : QRectF; ekran (global) koordinatı. grow=False ise src pencere,
                dst dock ikonu; grow=True ise src ikon, dst penceredir.
    * mid     : animasyon ~%45'e gelince (t >= 0.45) bir kez çağrılır.
    * done    : animasyon bitince (t >= 1) bir kez çağrılır.
    * duration: saniye; varsayılan 0.34.

Animasyon `time.monotonic()` tabanlıdır; kare hızından bağımsızdır. Zaman
16 ms'lik bir QTimer ile örneklenir. `_live` sınıf kümesi, Python referansı
tutulmayan örneklerin animasyon bitmeden çöp toplanmasını önler.

Genie geometrisi
----------------
N = SLICES yatay dilim için (i = 0 üst ... N-1 alt):

    u = i / (N - 1)                # hız ağırlığı (0 üst, 1 alt)
    c = (i + 0.5) / N              # dilimin kaynak/hedefteki bant oranı
    f = k ** (1 + 1.5 * (1 - u))   # küçültme: alt dilimler daha erken/çabuk
    f = k ** (1 + 1.5 * u)         # geri yükleme: üst dilimler daha erken/çabuk
    k = smoothstep(e), e = t

    w  = lerp(S.w, T.w, f)
    h  = lerp(S.h / N, T.h / N, f)
    x  = lerp(S.cx, T.cx, f)
    y  = lerp(S.top + c*S.h, T.cy + f * (T.top + c*T.h - T.cy), f)

Hedef merkezdeki `f` ağırlıklı açılım, istenen "T.cy'ye vakum" hareketini
korurken uç noktayı garanti eder: f -> 0'da dilim kaynaktaki bandındadır
(k = 0 tam olarak src'yi doldurur); f = 1'de dilim hedefteki kendi bandına
oturur (k = 1 tam olarak dst'yi doldurur). Doğrudan `T.cy` kullanılsaydı
f = 1'de bütün dilimler ikonun ortasında tek bir ince çizgide üst üste
biner, son kare hedef dikdörtgen olmazdı.

Farklı f değerleri komşu dilimlerin merkezlerini birbirinden ayırır; ham
formül ince yatay panjur boşlukları bırakır. Bu yüzden her dilimin alt kenarı
bir sonraki dilimin üst kenarına kadar uzatılır (yalnızca boşluk varsa).
Böylece yüzey dikişsiz kalır; k = 0 ve k = 1'de boşluk olmadığından sonuç
tam src / tam dst olur.

Çizim: her dilim için `p.drawPixmap(dstRect, pm, srcRect)`. Kaynak bant
piksel koordinatındadır (0 .. pm.height()), böylece tüm görüntü kullanılır.
Alfa, k = 0.72'den sonra 0.28'lik dilimde 1.0'dan 0.15'e düşer.

Dikişsiz çizim: dilimler doğrudan pencereye antialiasing ile çizilseydi,
komşu dilimlerin yarım kaplamalı kenarları üst üste gelince ince saydam
"panjur" çizgileri (alfa ≈ 0.75) oluşurdu. Bunun yerine dilimler saydam bir
arabellek QImage'e **AA kapalı** çizilir (iç kısımda tek piksel boşluğu
kalmaz), ardından dilim dikdörtgenlerinin birleşiminden üretilen AA siluet
maskesi `DestinationIn` ile uygulanır. Son görüntü, istenen genel alfa ile
pencereye tek seferde basılır. Böylece dış kenarlar yumuşak, iç yüzey
dikişsizdir; t = 0'da kaynak pikseller birebir korunur, t = 1'de hedef
dikdörtgen tamamen dolar. Arabellekler cihaz piksel oranına (DPR) göre
boyutlandırılır ve yalnızca o karenin kapladığı alan kadar ayrılır. Uç
noktalarda (t = 0 ve t = 1) dilimlere bölmeden tek kopya çizilir: t = 0'da
kaynağın 1:1 kopyası, t = 1'de hedefe ölçeklenmiş kopya. Kesirli DPR'larda
dilim sınırında oluşabilecek tek piksellik boşluklar, her dilimin altına
eklenen ince kaynak-satırı şeridiyle kapatılır.
"""

import math
import os
import sys
import time
import traceback

from PySide6.QtCore import QEventLoop, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QApplication, QWidget


class GenieGhost(QWidget):
    """Pencere görüntüsünü yatay dilimlerle genie efektiyle taşıyan katman."""

    _live = set()           # canlı örnekler (GC önleme); bitince discard edilir
    SLICES = 48             # yatay dilim sayısı (40-56 aralığı)
    PAD = 24                # src ∪ dst birleşimine eklenen saydam pay (px)
    INTERVAL_MS = 16        # QTimer aralığı
    MID_AT = 0.45           # mid callback eşiği (t)
    FADE_START = 0.72       # soldurmanın başladığı k
    FADE_AMOUNT = 0.85      # sonda ulaşılan saydamlık (1 - 0.85 = 0.15)

    def __init__(self, pm, src, dst, grow, mid=None, done=None, duration=0.34):
        super().__init__(None)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                            | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)

        # QImage gelirse QPixmap'e çevir (eski Ghost ile aynı davranış).
        self.pm = QPixmap.fromImage(pm) if isinstance(pm, QImage) else pm
        self.src = QRectF(src)
        self.dst = QRectF(dst)
        self.grow = bool(grow)
        self.mid = mid
        self.done = done
        try:
            duration = float(duration)
        except (TypeError, ValueError):
            duration = 0.34
        self.duration = max(0.001, duration)   # sıfıra bölmeyi önle

        self.t = 0.0            # normalize edilmiş ilerleme [0, 1]
        self._mid_done = False
        self._finished = False
        self._started = 0.0

        # Animasyon alanı: src ∪ dst + 24 px saydam pay; dilimler bu alana sığar.
        area = self.src.united(self.dst).toRect().adjusted(
            -self.PAD, -self.PAD, self.PAD, self.PAD)
        self.setGeometry(area)

        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.setInterval(self.INTERVAL_MS)
        self.timer.timeout.connect(self._step)

        GenieGhost._live.add(self)
        self.show()
        self._started = time.monotonic()
        self.timer.start()

    # ---------- yardımcılar ----------

    @staticmethod
    def _smoothstep(e):
        """e ∈ [0, 1] için yumuşak geçiş (3e² - 2e³)."""
        e = max(0.0, min(1.0, float(e)))
        return e * e * (3.0 - 2.0 * e)

    @classmethod
    def _opacity_for(cls, k):
        """k ∈ [0, 1] için alfa; 0.72'den sonra 1.0 → 0.15."""
        fade = max(0.0, (k - cls.FADE_START) / (1.0 - cls.FADE_START))
        return max(0.0, min(1.0, 1.0 - fade * cls.FADE_AMOUNT))

    def _progress(self):
        """Geçen gerçek zamana göre normalize ilerleme."""
        return max(0.0, min(1.0, (time.monotonic() - self._started) / self.duration))

    def _slices(self, t):
        """t anı için (kaynak_bant, yerel_hedef_dikdörtgen) çiftlerini üretir.

        Dönen hedef dikdörtgenler widget'a göre yereldir (pencere x/y'si
        düşülmüş). Ara kare çizimi ve testler aynı geometriyi kullanır.
        """
        n = self.SLICES
        sw, sh = self.src.width(), self.src.height()
        tw, th = self.dst.width(), self.dst.height()
        pm_w, pm_h = self.pm.width(), self.pm.height()
        if n < 1 or pm_w <= 0 or pm_h <= 0:
            return []

        e = max(0.0, min(1.0, float(t)))
        k = self._smoothstep(e)
        ox, oy = float(self.x()), float(self.y())
        scx, scy = self.src.center().x(), self.src.center().y()
        tcx, tcy = self.dst.center().x(), self.dst.center().y()

        bands = []
        for i in range(n):
            u = i / (n - 1) if n > 1 else 0.0     # 0 üst ... 1 alt
            c = (i + 0.5) / n                    # bandın dikey oranı
            us = u if self.grow else 1.0 - u
            f = k ** (1.0 + 1.5 * us)            # dilimin yer değiştirme oranı

            s_cy = self.src.top() + c * sh       # kaynak bant merkezi
            t_band_cy = self.dst.top() + c * th  # hedef bandın merkezi
            # f = 0'da hedef T.cy; f = 1'de hedef bandın kendisi (uç eşleşmesi).
            t_cy = tcy + f * (t_band_cy - tcy)

            cy = s_cy + (t_cy - s_cy) * f
            cx = scx + (tcx - scx) * f
            w = sw + (tw - sw) * f
            h = (sh / n) + ((th / n) - (sh / n)) * f

            src_rect = QRectF(0.0, i * pm_h / n, pm_w, pm_h / n)
            bands.append([cy - h * 0.5, cy + h * 0.5,
                          cx - w * 0.5, cx + w * 0.5, src_rect])

        # İnce yatay boşlukları (panjur çizgileri) kapat: alt kenarı bir sonraki
        # dilimin üst kenarına uzat. Uçlarda boşluk yoktur, geometri değişmez.
        for i in range(n - 1):
            if bands[i][1] < bands[i + 1][0]:
                bands[i][1] = bands[i + 1][0]

        out = []
        for top, bottom, left, right, src_rect in bands:
            out.append((src_rect, QRectF(left - ox, top - oy,
                                         right - left, bottom - top)))
        return out

    def _preview(self, t):
        """Test/önizleme: animasyonu duraklatır, t anındaki kareyi grab eder."""
        self.timer.stop()
        self.t = max(0.0, min(1.0, float(t)))
        self.update()
        return self.grab()

    @staticmethod
    def _invoke(cb):
        """Callback'i çağır; hata olsa bile animasyonun temizliği sürsün."""
        try:
            cb()
        except Exception:
            traceback.print_exc()

    # ---------- yaşam döngüsü ----------

    def _step(self):
        if self._finished:
            return
        e = self._progress()
        self.t = e

        if self.mid is not None and not self._mid_done and e >= self.MID_AT:
            self._mid_done = True
            self._invoke(self.mid)

        if e >= 1.0:
            self._finish()
            return
        self.update()

    def _finish(self):
        """Animasyonu bitir: timer'ı durdur, gizle, kümeden çıkar, done çağır."""
        if self._finished:
            return
        self._finished = True
        self.t = 1.0
        self.timer.stop()

        # Zamanlayıcı gecikmesiyle mid eşiği atlanmış olabilir; yine de bir kez çağır.
        if self.mid is not None and not self._mid_done:
            self._mid_done = True
            self._invoke(self.mid)

        self.hide()
        GenieGhost._live.discard(self)
        try:
            if self.done is not None:
                self._invoke(self.done)
        finally:
            self.deleteLater()

    # ---------- çizim ----------

    def _render_frame(self):
        """t anındaki kareyi üreten saydam, DPR uyumlu tamponu döndürür.

        Dönüş: (QImage, x, y) — görüntünün pencere içindeki mantıksal sol-üst
        köşesi; çizilecek bir şey yoksa None.

        1) Dilimler (uç noktalar hariç) AA kapalı çizilir → iç yüzey dikişsiz.
        2) Dilim birleşimi AA siluet maskesi olarak DestinationIn ile uygulanır
           → dış kenarlar yumuşak olur.
        3) Genel alfa (soldurma) paintEvent'te pencereye basılırken uygulanır.
        4) Tampon yalnızca karenin kapladığı cihaz-pikseli kutusu kadar
           ayrılır; böylece büyük pencerelerde kare başına maliyet azalır.
        """
        w, h = self.width(), self.height()
        if w <= 0 or h <= 0:
            return None
        dpr = float(self.devicePixelRatioF() or 1.0)
        t = max(0.0, min(1.0, float(self.t)))
        endpoint = t <= 0.0 or t >= 1.0
        slices = [] if endpoint else self._slices(t)
        if not endpoint and not slices:
            return None

        # Bu kare için tamponun cihaz-pikseli kutusu: [px0, px1) x [py0, py1).
        if endpoint:
            r = self.src if t <= 0.0 else self.dst
            local = QRectF(r.x() - self.x(), r.y() - self.y(),
                           r.width(), r.height())
            px0 = max(0, int(math.floor(local.left() * dpr)))
            py0 = max(0, int(math.floor(local.top() * dpr)))
            px1 = min(int(round(w * dpr)), int(math.ceil(local.right() * dpr)))
            py1 = min(int(round(h * dpr)), int(math.ceil(local.bottom() * dpr)))
        else:
            b = slices[0][1]
            for _, r in slices[1:]:
                b = b.united(r)
            px0 = max(0, int(math.floor(b.left() * dpr)) - 2)
            py0 = max(0, int(math.floor(b.top() * dpr)) - 2)
            px1 = min(int(round(w * dpr)), int(math.ceil(b.right() * dpr)) + 2)
            py1 = min(int(round(h * dpr)), int(math.ceil(b.bottom() * dpr)) + 2)

        if px1 <= px0 or py1 <= py0:
            return None
        bw, bh = px1 - px0, py1 - py0
        fx, fy = px0 / dpr, py0 / dpr     # tamponun mantıksal sol-üst köşesi

        frame = QImage(bw, bh, QImage.Format_ARGB32_Premultiplied)
        frame.setDevicePixelRatio(dpr)
        frame.fill(Qt.transparent)

        p = QPainter(frame)
        try:
            p.setRenderHint(QPainter.SmoothPixmapTransform, True)
            p.setRenderHint(QPainter.Antialiasing, False)
            p.translate(-fx, -fy)

            if endpoint:
                # Uç noktalar dilimlere bölünmeden tek kopya çizilir: t=0'da
                # kaynak 1:1 kopya (piksel eşleşmesi), t=1'de hedefe tam ölçek.
                # Soldurma her iki durumda da paintEvent'te uygulanır.
                p.drawPixmap(local, self.pm, QRectF(self.pm.rect()))
                return frame, fx, fy

            for i, (src_rect, dst_rect) in enumerate(slices):
                # Her dilim pm'den kendi yatay bandını alıp hedef dikdörtgenine
                # büker; y eksenindeki farklılık huni/vakum kavisini verir.
                p.drawPixmap(dst_rect, self.pm, src_rect)
                if i < len(slices) - 1:
                    # Kesirli DPR'da (ör. %150) AA kapalı komşu dilimlerin
                    # sınırında bir cihaz pikseli boş kalabilir. Dilimin son
                    # kaynak satırından ince bir şerit, sonraki dilim çizilene
                    # kadar bu boşluğu kapatır; sonraki dilim üstüne biner.
                    row = min(1.0, src_rect.height())
                    strip_src = QRectF(src_rect.left(), src_rect.bottom() - row,
                                       src_rect.width(), row)
                    strip_dst = QRectF(dst_rect.left(), dst_rect.bottom() - 0.25,
                                       dst_rect.width(), 1.5)
                    p.drawPixmap(strip_dst, self.pm, strip_src)

            # Dünya dönüşümünü sıfırla; maskeyi tamponun (0, 0)'ına hizala.
            p.resetTransform()

            # Siluet maskesi: dilimlerin birleşimi (WindingFill) AA ile dolar.
            mask = QImage(bw, bh, QImage.Format_ARGB32_Premultiplied)
            mask.setDevicePixelRatio(dpr)
            mask.fill(Qt.transparent)
            mp = QPainter(mask)
            try:
                mp.setRenderHint(QPainter.Antialiasing, True)
                mp.translate(-fx, -fy)
                path = QPainterPath()
                path.setFillRule(Qt.WindingFill)
                for _, dst_rect in slices:
                    path.addRect(dst_rect)
                mp.fillPath(path, QColor(255, 255, 255, 255))
            finally:
                mp.end()

            # Arabelleğin alfasını maskeyle çarp: dış kenarlar AA olur,
            # iç kısım tamamen opak kalır (panjur dikişi yok).
            p.setCompositionMode(QPainter.CompositionMode_DestinationIn)
            p.drawImage(0, 0, mask)
        finally:
            p.end()
        return frame, fx, fy

    def paintEvent(self, event):
        res = self._render_frame()
        p = QPainter(self)
        try:
            t = max(0.0, min(1.0, float(self.t)))
            p.setOpacity(self._opacity_for(self._smoothstep(t)))
            if res is not None:
                frame, fx, fy = res
                # frame kendi DPR'ını taşır; (fx, fy) mantıksal koordinattır.
                p.drawImage(QPointF(fx, fy), frame)
        finally:
            p.end()


# ---------------------------------------------------------------------------
# Offscreen self-test:  python duckfx.py   (veya cmd /c "...python.exe" duckfx.py)
# ---------------------------------------------------------------------------

def _make_test_pixmap(w=300, h=200):
    """Test için renkli, çizgili bir pencere görüntüsü üretir."""
    from PySide6.QtGui import QColor, QLinearGradient

    pm = QPixmap(w, h)
    grad = QLinearGradient(0, 0, w, h)
    grad.setColorAt(0.0, QColor("#e5533d"))
    grad.setColorAt(0.5, QColor("#f2c14e"))
    grad.setColorAt(1.0, QColor("#3f7fe0"))
    p = QPainter(pm)
    p.fillRect(pm.rect(), grad)
    p.setPen(QColor(255, 255, 255, 180))
    for y in range(14, h, 24):
        p.drawLine(8, y, w - 8, y)
    p.setPen(QColor(20, 24, 34, 200))
    p.drawRect(1, 1, w - 3, h - 3)
    p.end()
    return pm


def _rect_close(a, b, eps=1e-4):
    return (abs(a.x() - b.x()) <= eps and abs(a.y() - b.y()) <= eps
            and abs(a.width() - b.width()) <= eps
            and abs(a.height() - b.height()) <= eps)


def _alpha_stats(img):
    """Alfa istatistikleri: (görünür, kutu, iç_kısmi, kenar_kısmi, min, max).

    * iç_kısmi  : dört komşusu da görünürken alfası en büyük alfadan küçük
                  pikseller → iç yüzeyde dikiş/boşluk şüphesi.
    * kenar_kısmi: en az bir komşusu saydam olan kısmi alfa pikselleri → AA siluet.
    """
    img = img.convertToFormat(QImage.Format_ARGB32)
    w, h = img.width(), img.height()
    stride = img.bytesPerLine()
    raw = bytes(img.constBits())
    rows = []
    count = 0
    x0, y0, x1, y1 = w, h, -1, -1
    mx = 0
    for y in range(h):
        alpha = raw[y * stride:y * stride + w * 4][3::4]
        rows.append(alpha)
        nz = w - alpha.count(0)
        if not nz:
            continue
        count += nz
        xs = [x for x, a in enumerate(alpha) if a]
        if xs[0] < x0:
            x0 = xs[0]
        if xs[-1] > x1:
            x1 = xs[-1]
        if y < y0:
            y0 = y
        y1 = y
        hi = max(alpha)
        if hi > mx:
            mx = hi
    if count == 0:
        return 0, None, 0, 0, 0, 0
    mn = min(a for row in rows for a in row if a)
    interior = edge = 0
    for y in range(1, h - 1):
        row, up, down = rows[y], rows[y - 1], rows[y + 1]
        for x in range(1, w - 1):
            a = row[x]
            if 0 < a < mx:
                if up[x] and down[x] and row[x - 1] and row[x + 1]:
                    interior += 1
                else:
                    edge += 1
    return count, (x0, y0, x1 - x0 + 1, y1 - y0 + 1), interior, edge, mn, mx


def _pump_until(app, predicate, timeout=3.0):
    """Olay döngüsünü predicate doğru olana kadar (en fazla timeout sn) işlet."""
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 10)
        if predicate():
            return True
        time.sleep(0.002)
    app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 10)
    return bool(predicate())


def _run_self_test():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)

    pm = _make_test_pixmap(300, 200)
    src = QRectF(100.0, 100.0, 300.0, 200.0)
    dst = QRectF(20.0, 600.0, 48.0, 48.0)

    passed = []

    def check(cond, msg):
        if not cond:
            raise AssertionError(msg)
        passed.append(msg)
        print(f"  [OK] {msg}")

    def local_rect(g, r):
        return QRectF(r.x() - g.x(), r.y() - g.y(), r.width(), r.height())

    def check_endpoint(g, label, rects, expected):
        check(len(rects) == GenieGhost.SLICES,
              f"{label}: {len(rects)} dilim üretildi")
        bounds = rects[0][1]
        for _, r in rects[1:]:
            bounds = bounds.united(r)
        check(_rect_close(bounds, expected, 1e-3),
              f"{label}: dilim kapsamı {bounds.x():.2f},{bounds.y():.2f} "
              f"{bounds.width():.2f}x{bounds.height():.2f} == beklenen")
        area = sum(r.width() * r.height() for _, r in rects)
        exp_area = expected.width() * expected.height()
        check(abs(area - exp_area) < 0.05,
              f"{label}: dilim alanı toplamı {area:.2f} == {exp_area:.2f} "
              f"(boşluk / üst üste binme yok)")
        ordered = sorted((r for _, r in rects), key=lambda r: r.top())
        joined = all(abs(ordered[i].bottom() - ordered[i + 1].top()) < 1e-3
                     and abs(ordered[i].left() - ordered[i + 1].left()) < 1e-3
                     and abs(ordered[i].right() - ordered[i + 1].right()) < 1e-3
                     for i in range(len(ordered) - 1))
        check(joined, f"{label}: komşu dilimler dikişsiz birleşiyor")

    def check_frames(g, tag, times, probe_src, probe_dst):
        dpr = g.devicePixelRatioF()
        for tv in times:
            shot = g._preview(tv)
            check(not shot.isNull()
                  and shot.width() == max(1, int(round(g.width() * dpr)))
                  and shot.height() == max(1, int(round(g.height() * dpr))),
                  f"{tag} t={tv:.2f}: grab {shot.width()}x{shot.height()}")
            sx = shot.width() / float(g.width())
            sy = shot.height() / float(g.height())
            count, box, interior, edge, mn, mx = _alpha_stats(shot.toImage())
            check(count > 0 and box is not None,
                  f"{tag} t={tv:.2f}: {count} görünür piksel (boş değil)")
            if tv == 0.0:
                exp = local_rect(g, probe_src)
                check(abs(box[0] - exp.x() * sx) <= 2 * sx + 1
                      and abs(box[1] - exp.y() * sy) <= 2 * sy + 1
                      and abs(box[2] - exp.width() * sx) <= 3 * sx + 1
                      and abs(box[3] - exp.height() * sy) <= 3 * sy + 1,
                      f"{tag} t=0.00: boyanan alan {box} ≈ kaynak {exp.x():.0f},"
                      f"{exp.y():.0f} {exp.width():.0f}x{exp.height():.0f}")
                check(mn == 255 and mx == 255,
                      f"{tag} t=0.00: tüm görünür pikseller tam opak (min/max alfa {mn}/{mx})")
            if tv == 1.0:
                exp = local_rect(g, probe_dst)
                check(abs(box[0] - exp.x() * sx) <= 2 * sx + 1
                      and abs(box[1] - exp.y() * sy) <= 2 * sy + 1
                      and abs(box[2] - exp.width() * sx) <= 3 * sx + 1
                      and abs(box[3] - exp.height() * sy) <= 3 * sy + 1,
                      f"{tag} t=1.00: boyanan alan {box} ≈ hedef {exp.x():.0f},"
                      f"{exp.y():.0f} {exp.width():.0f}x{exp.height():.0f}")
                check(mn == mx and abs(mx - 255 * 0.15) <= 2,
                      f"{tag} t=1.00: tek tip %15 alfa (gözlenen {mn}/{mx}, beklenen ≈38)")
            if 0.0 < tv < 1.0:
                union = g.src.united(g.dst)
                ux = (union.x() - g.x()) * sx
                uy = (union.y() - g.y()) * sy
                inside = (box[0] >= ux - 3 * sx and box[1] >= uy - 3 * sy
                          and box[0] + box[2] <= ux + union.width() * sx + 3 * sx
                          and box[1] + box[3] <= uy + union.height() * sy + 3 * sy)
                check(inside, f"{tag} t={tv:.2f}: boyanan alan src∪dst içinde")
                check(edge > 0,
                      f"{tag} t={tv:.2f}: siluet kenarı AA'lı ({edge} kısmi kenar pikseli)")
                check(interior * 100 < count,
                      f"{tag} t={tv:.2f}: iç yüzey dikişsiz "
                      f"(iç kısmi {interior}/{count} < %1)")

    # ---- 1) Küçültme (minimize): uç nokta geometrisi, bayraklar, geometri ----
    print("[1] Küçültme: uç nokta geometrisi / pencere özellikleri")
    probe = GenieGhost(pm, src, dst, False, duration=2.0)
    exp_area = src.united(dst).toRect().adjusted(-24, -24, 24, 24)
    check(probe.geometry() == exp_area,
          f"geometri = src∪dst + 24 px: {probe.geometry().x()},"
          f"{probe.geometry().y()} {probe.geometry().width()}x"
          f"{probe.geometry().height()}")
    flags = probe.windowFlags()
    check(bool(flags & Qt.FramelessWindowHint)
          and bool(flags & Qt.WindowStaysOnTopHint)
          and bool(flags & Qt.Tool)
          and bool(flags & Qt.WindowDoesNotAcceptFocus),
          "pencere bayrakları: Frameless | StaysOnTop | Tool | DoesNotAcceptFocus")
    check(probe.testAttribute(Qt.WA_TranslucentBackground)
          and probe.testAttribute(Qt.WA_ShowWithoutActivating),
          "WA_TranslucentBackground + WA_ShowWithoutActivating")
    check(probe.isVisible(), "show() ile görünür başladı")
    check(probe.timer.interval() == 16, "timer aralığı 16 ms")
    check(probe in GenieGhost._live, "örnek _live kümesinde")

    probe._preview(0.0)   # timer'ı durdur, t=0
    check(not probe.timer.isActive(), "_preview timer'ı durdurdu")

    check_endpoint(probe, "k=0 → src", probe._slices(0.0), local_rect(probe, src))
    check_endpoint(probe, "k=1 → dst", probe._slices(1.0), local_rect(probe, dst))

    # ---- 2) Ara kareler (offscreen grab): 0, 0.3, 0.6, 0.9, 1.0 ----
    print("[2] Ara kareler (grab/render) — boş değil ve src∪dst içinde")
    check_frames(probe, "küçültme", (0.0, 0.3, 0.6, 0.9, 1.0), src, dst)

    # t=0'da kaynak pikselleri birebir korunmalı (DPR=1'de tam eşleşme).
    shot0 = probe._preview(0.0)
    img0 = shot0.toImage().convertToFormat(QImage.Format_ARGB32)
    if abs(shot0.devicePixelRatio() - 1.0) < 1e-9:
        ref = pm.toImage().convertToFormat(QImage.Format_ARGB32)
        x0 = int(round(src.x() - probe.x()))
        y0 = int(round(src.y() - probe.y()))
        diff = bad = 0
        amin = 255
        for y in range(ref.height()):
            for x in range(ref.width()):
                c1 = img0.pixelColor(x0 + x, y0 + y)
                c2 = ref.pixelColor(x, y)
                d = max(abs(c1.red() - c2.red()),
                        abs(c1.green() - c2.green()),
                        abs(c1.blue() - c2.blue()))
                if d > diff:
                    diff = d
                if c1.alpha() < amin:
                    amin = c1.alpha()
                if d or c1.alpha() != 255:
                    bad += 1
        check(bad == 0 and diff == 0 and amin == 255,
              f"t=0: src bölgesi pm ile birebir aynı "
              f"({ref.width() * ref.height()} piksel, max renk farkı {diff}, "
              f"min alfa {amin})")
    else:
        print(f"  [BİLGİ] DPR={shot0.devicePixelRatio():.2f}: t=0 birebir "
              f"piksel karşılaştırması atlandı")

    probe._finish()
    check(probe not in GenieGhost._live, "_finish sonrası _live'dan çıktı")
    app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 30)

    # ---- 3) Geri yükleme (grow=True) + QImage girdisi + uç noktalar ----
    print("[3] Geri yükleme (grow=True): QImage girdisi, uç nokta, ara kareler")
    qimg = QImage(120, 90, QImage.Format_ARGB32)
    qimg.fill(0xFF3A8FD8)
    grow_probe = GenieGhost(qimg, dst, src, True, duration=2.0)
    check(isinstance(grow_probe.pm, QPixmap) and not grow_probe.pm.isNull(),
          "QImage → QPixmap dönüşümü yapıldı")
    check(grow_probe.grow is True, "grow=True korunuyor")
    grow_probe._preview(0.0)
    check_endpoint(grow_probe, "grow k=0 → dst(ikon)",
                   grow_probe._slices(0.0), local_rect(grow_probe, dst))
    check_endpoint(grow_probe, "grow k=1 → src(pencere)",
                   grow_probe._slices(1.0), local_rect(grow_probe, src))
    check_frames(grow_probe, "geri yükleme", (0.0, 0.3, 0.6, 0.9, 1.0), dst, src)
    grow_probe._finish()
    check(grow_probe not in GenieGhost._live,
          "grow probe _finish sonrası _live'dan çıktı")
    app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 30)

    # ---- 4) Yaşam döngüsü: zaman tabanlı ilerleme, mid/done, temizlik ----
    print("[4] Yaşam döngüsü: 0.34 sn, mid≈0.45, done=1.0, _live boşalır")
    state = {"mid": 0, "done": 0, "order": [], "t_mid": None, "t_done": None}

    def on_mid():
        state["mid"] += 1
        state["order"].append("mid")
        state["t_mid"] = time.monotonic() - ghost._started
        state["mid_flag_at_mid"] = ghost._mid_done
        state["mid_visible"] = ghost.isVisible()

    def on_done():
        state["done"] += 1
        state["order"].append("done")
        state["t_done"] = time.monotonic() - ghost._started
        state["duration"] = ghost.duration
        state["timer_active_at_done"] = ghost.timer.isActive()
        state["visible_at_done"] = ghost.isVisible()
        state["finished_at_done"] = ghost._finished
        state["live_left_at_done"] = len(GenieGhost._live)

    ghost = GenieGhost(pm, src, dst, False, mid=on_mid, done=on_done)
    check(abs(ghost.duration - 0.34) < 1e-9, "varsayılan duration = 0.34 sn")
    ok = _pump_until(app, lambda: state["done"] > 0, 2.5)
    check(ok, "animasyon 2.5 sn içinde tamamlandı")
    check(state["mid"] == 1 and state["done"] == 1,
          f"mid {state['mid']} kez, done {state['done']} kez çağrıldı")
    check(state["order"] == ["mid", "done"], "sıra: mid → done")
    check(state["mid_flag_at_mid"] is True and state["mid_visible"] is True,
          "mid, animasyon sürerken ve tam bir kez çağrıldı")
    check(state["finished_at_done"] is True
          and state["timer_active_at_done"] is False
          and state["visible_at_done"] is False
          and state["live_left_at_done"] == 0,
          "done anında: finished, timer durmuş, gizli, _live boş")
    mid_t, done_t = state["t_mid"], state["t_done"]
    check(0.45 * 0.34 - 0.03 <= mid_t <= 0.45 * 0.34 + 0.25,
          f"mid zamanı {mid_t:.3f} sn ≈ 0.45 × 0.34 = {0.45 * 0.34:.3f} sn")
    check(0.34 - 0.02 <= done_t <= 0.34 + 0.35,
          f"done zamanı {done_t:.3f} sn ≈ 0.34 sn (zaman tabanlı)")
    check(mid_t < done_t, "mid, done'dan önce")

    # Ekstra olay işlet: callback'ler tekrar etmemeli, küme boş kalmalı.
    _pump_until(app, lambda: False, 0.12)
    check(state["mid"] == 1 and state["done"] == 1,
          "sonraki olaylarda callback'ler tekrar etmedi")
    check(len(GenieGhost._live) == 0, "_live boş")
    del ghost
    app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 30)

    # ---- 5) grow=True + QImage + özel duration ile tam yaşam döngüsü ----
    print("[5] grow=True + QImage + duration=0.18 yaşam döngüsü")
    gstate = {"mid": 0, "done": 0, "order": [], "t_mid": None, "t_done": None}
    gref = {}

    def g_on_mid():
        gstate["mid"] += 1
        gstate["order"].append("mid")
        gstate["t_mid"] = time.monotonic() - gref["g"]._started

    def g_on_done():
        gstate["done"] += 1
        gstate["order"].append("done")
        gstate["t_done"] = time.monotonic() - gref["g"]._started
        gstate["duration"] = gref["g"].duration
        gstate["live_left"] = len(GenieGhost._live)

    grow2 = GenieGhost(qimg, dst, src, True, mid=g_on_mid, done=g_on_done,
                       duration=0.18)
    gref["g"] = grow2
    check(abs(grow2.duration - 0.18) < 1e-9, "özel duration = 0.18 sn")
    ok = _pump_until(app, lambda: gstate["done"] > 0, 2.0)
    check(ok and gstate["mid"] == 1 and gstate["done"] == 1,
          "grow: mid bir kez, done bir kez çağrıldı")
    check(gstate["order"] == ["mid", "done"], "grow: sıra mid → done")
    check(gstate["live_left"] == 0 and len(GenieGhost._live) == 0,
          "grow: done anında _live boş")
    gmid, gdone = gstate["t_mid"], gstate["t_done"]
    check(0.45 * 0.18 - 0.03 <= gmid <= 0.45 * 0.18 + 0.25,
          f"grow mid zamanı {gmid:.3f} sn ≈ {0.45 * 0.18:.3f} sn")
    check(0.18 - 0.02 <= gdone <= 0.18 + 0.35,
          f"grow done zamanı {gdone:.3f} sn ≈ 0.18 sn")
    del grow2, gref
    _pump_until(app, lambda: False, 0.08)

    print(f"\nSONUÇ: TÜM TESTLER GEÇTİ ({len(passed)} kontrol)")
    return 0


def _main():
    print("GenieGhost offscreen self-test (Qt platform: offscreen)")
    try:
        return _run_self_test()
    except Exception:
        traceback.print_exc()
        print("\nSONUÇ: BAŞARISIZ")
        return 1


if __name__ == "__main__":
    raise SystemExit(_main())
