"""DuckDock hava durumu efektleri.

Hava sekmesindeki kartın üzerine animasyonlu hava efekti çizer: yağmur, sağanak,
şimşekli fırtına, kar, sis, bulut ve güneş parıltısı. `weather_style(sky)` kart
gradyanının iki rengini, `paint_weather_effect(p, rect, sky, t)` ise `t` anındaki
(saniye) efekti üretir. Tüm konum ve fazlar sabit tamsayı hash'lerinden türetilir;
`random` kullanılmaz, aynı `t` her zaman aynı görüntüyü verir.

Kullanım (entegrasyon örneği)::

    c1, c2 = weather_style(w["sky"])
    self._card(p, hero, c1, c2)
    paint_weather_effect(p, hero, w["sky"], time.monotonic())
    # ... simge ve metinler efektin üstüne çizilir (efekt kendi state'ini geri yükler).

Efekt, kartın yuvarlatılmış köşelerinden taşmaması için `CARD_RADIUS` (14 px)
yarıçaplı yuvarlatılmış dikdörtgene kırpar; piksel koordinatları `rect`e göredir.
"""
import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QLinearGradient, QPainter, QPainterPath, QPen,
                           QPolygonF, QRadialGradient)

__all__ = ["weather_style", "paint_weather_effect"]

# Kartın köşe yarıçapı: duckdock.py'deki `_card` varsayılanı (14) ile aynı.
CARD_RADIUS = 14.0

# Bilinmeyen / boş sky için mevcut varsayılan kart gradyanı.
DEFAULT_STYLE = ("#2563eb", "#0ea5e9")

# sky_name() çıktıları → (koyu/açık uyumlu, canlı) kart gradyanı renkleri.
SKY_STYLES = {
    "Açık": ("#2563eb", "#0ea5e9"),
    "Bulutlu": ("#475569", "#1e293b"),
    "Sisli": ("#5b6b80", "#273346"),
    "Yağmurlu": ("#1e3a8a", "#0f172a"),
    "Karlı": ("#3b82f6", "#1e3a8a"),
    "Sağanak": ("#172554", "#0c1a2e"),
    "Fırtına": ("#1e1b4b", "#0b1020"),
}

_TAU = math.tau
_GOLDEN = 0.6180339887498949


def weather_style(sky: str) -> tuple[str, str]:
    """`sky` için kart gradyanının iki hex rengini döndürür.

    Bilinmeyen, boş ya da metin olmayan değerlerde mevcut varsayılan
    ("#2563eb", "#0ea5e9") döner.
    """
    style = SKY_STYLES.get(sky) if isinstance(sky, str) else None
    return style if style is not None else DEFAULT_STYLE


def _rnd(i: int, salt: int = 0) -> float:
    """(i, salt) çiftinden 0..1 aralığında deterministik sözde-rastgele sayı üretir."""
    x = ((i + 1) * 0x9E3779B1 + (salt + 1) * 0x85EBCA77) & 0xFFFFFFFF
    x ^= x >> 16
    x = (x * 0x7FEB352D) & 0xFFFFFFFF
    x ^= x >> 15
    x = (x * 0x846CA68B) & 0xFFFFFFFF
    x ^= x >> 16
    return (x & 0xFFFFFF) / 16777216.0


# ---------------------------------------------------------------------------
# yağmur / sağanak / fırtına
# ---------------------------------------------------------------------------

# hız çarpanları kart yüksekliğine oranlıdır (h * çarpan = px/sn); uzunluklar px.
_RAIN_PRESETS = {
    "Yağmurlu": dict(count=35, speed=(1.45, 2.75), length=(8.0, 18.0),
                     alpha=(112, 186), wind=(0.16, 0.27), width=(1.2, 1.8), salt=10),
    "Sağanak": dict(count=60, speed=(2.15, 3.60), length=(12.0, 26.0),
                    alpha=(95, 172), wind=(0.24, 0.38), width=(1.25, 1.9), salt=30),
    "Fırtına": dict(count=66, speed=(2.45, 4.05), length=(13.0, 28.0),
                    alpha=(88, 168), wind=(0.28, 0.46), width=(1.3, 2.0), salt=50),
}


def _paint_rain(p, x0, y0, w, h, t, count, speed, length, alpha, wind, width, salt):
    """Eğik yağmur çizgileri: her damla kendi hızı, boyu, eğimi ve alfasıyla düşer."""
    span = h + 20.0
    len_scale = max(0.75, min(1.25, h / 186.0))
    for i in range(count):
        spd = h * (speed[0] + (speed[1] - speed[0]) * _rnd(i, salt + 1))
        p0 = _rnd(i, salt + 2)
        # Altın oran dizilimi: damlalar yatayda dengeli ama tekdüze olmayan dağılır.
        xs = ((i * _GOLDEN + _rnd(i, salt + 3) * 0.35) % 1.0) * (w + 80.0)
        wnd = wind[0] + (wind[1] - wind[0]) * _rnd(i, salt + 4)
        ln = (length[0] + (length[1] - length[0]) * _rnd(i, salt + 5)) * len_scale
        pn = width[0] + (width[1] - width[0]) * _rnd(i, salt + 6)
        a0 = alpha[0] + (alpha[1] - alpha[0]) * _rnd(i, salt + 7)

        phase = (p0 + (t * spd) / span) % 1.0
        y = -10.0 + phase * span
        # Rüzgârla sola süzülür; döngü başında sağdan yeniden girer.
        x = x0 + (xs - wnd * phase * span) % (w + 80.0) - 40.0

        # Üstten ve alttan yumuşak giriş/çıkış için alfa zarfı.
        fade = min(1.0, (y + 10.0) / 13.0, (h + 10.0 - y) / 18.0)
        a = int(a0 * max(0.0, fade))
        if a < 6:
            continue
        p.setPen(QPen(QColor(220, 235, 255, a), pn, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(x, y0 + y), QPointF(x - ln * wnd, y0 + y + ln))


def _paint_bottom_mist(p, x0, y0, w, h, strength):
    """Alt kısma hafif koyu bir pus ekler; yağış sahnesine derinlik verir."""
    if strength <= 0:
        return
    top = y0 + h * 0.52
    g = QLinearGradient(x0, top, x0, y0 + h)
    g.setColorAt(0.0, QColor(6, 14, 30, 0))
    g.setColorAt(0.55, QColor(6, 14, 30, int(strength * 0.45)))
    g.setColorAt(1.0, QColor(6, 14, 30, int(strength)))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(g)
    p.drawRect(QRectF(x0, top, w, h * 0.48))


def _paint_splashes(p, x0, y0, w, h, t, count=12, salt=90):
    """Alt kısımda büyüyüp sönen küçük halka sıçramaları ve damlacıklar."""
    bottom = y0 + h - 4.0
    band = max(8.0, min(16.0, h * 0.08))
    for i in range(count):
        r1 = _rnd(i, salt + 1)
        r2 = _rnd(i, salt + 2)
        r3 = _rnd(i, salt + 3)
        r4 = _rnd(i, salt + 4)
        r5 = _rnd(i, salt + 5)
        cx = x0 + ((i + 0.5 + (r1 - 0.5) * 0.7) / count) * w
        cy = bottom - r2 * band
        rate = 0.85 + 0.75 * r3
        phase = (t * rate + r4) % 1.0
        a = int(115.0 * (1.0 - phase) ** 2)
        if a < 5:
            continue
        rx = 1.8 + (5.0 + 3.0 * r5) * phase
        ry = rx * 0.33
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(205, 232, 255, a), 1.0))
        # Üst yarım yay: su yüzeyinde genişleyen bir halka izlenimi.
        p.drawArc(QRectF(cx - rx, cy - ry, 2.0 * rx, 2.0 * ry), 0, 180 * 16)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(205, 232, 255, a))
        p.drawEllipse(QPointF(cx, cy - 0.6 - 1.6 * phase), 0.8, 0.8)


# Fırtına: her döngüde bir çakma; 6.8 sn periyot + 0..0.9 sn kayma → ~5.9-7.7 sn arayla.
_STORM_PERIOD = 6.8
_STORM_LEN = 0.42


def _storm_flash(t):
    """t'ye göre deterministik şimşek parlaklığı (0..1) ve döngü numarası döndürür."""
    cyc = int(math.floor(t / _STORM_PERIOD))
    off = 0.9 * _rnd(cyc, 211)
    local = t - (cyc * _STORM_PERIOD + off)
    if local < 0.0 or local >= _STORM_LEN:
        return 0.0, cyc
    if local < 0.04:
        k = local / 0.04                 # hızlı yükseliş
    elif local < 0.085:
        k = 1.0                          # ana parlama
    elif local < 0.12:
        k = 1.0 - 0.6 * (local - 0.085) / 0.035   # kısa sönme
    elif local < 0.16:
        k = 0.4 + 0.45 * (local - 0.12) / 0.04    # ikinci çakma
    else:
        u = (local - 0.16) / (_STORM_LEN - 0.16)
        k = 0.85 * (1.0 - u) ** 2        # yumuşak kuyruk
    return max(0.0, min(1.0, k)), cyc


def _paint_bolt(p, x0, y0, w, h, cyc, k):
    """Çakma anında kısa, kırık bir şimşek çizgisi (her döngüde farklı biçim)."""
    segs = 7
    sx = x0 + w * (0.56 + 0.12 * _rnd(cyc, 301))
    sy = y0 + h * (0.03 + 0.05 * _rnd(cyc, 302))
    ex = x0 + w * (0.42 + 0.14 * _rnd(cyc, 303))
    ey = y0 + h * (0.55 + 0.18 * _rnd(cyc, 304))
    pts = []
    for j in range(segs + 1):
        u = j / segs
        if j == 0 or j == segs:
            dx = 0.0
        else:
            yon = -1.0 if (j % 2) else 1.0
            dx = yon * w * (0.025 + 0.05 * _rnd(cyc * 31 + j, 305))
        pts.append(QPointF(sx + (ex - sx) * u + dx, sy + (ey - sy) * u))
    poly = QPolygonF(pts)
    p.setBrush(Qt.BrushStyle.NoBrush)
    # Önce geniş ve soluk bir hale, sonra ince parlak çekirdek.
    p.setPen(QPen(QColor(170, 205, 255, int(72 * k)), 5.0,
                  Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawPolyline(poly)
    p.setPen(QPen(QColor(255, 255, 255, int(205 * k)), 1.5,
                  Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawPolyline(poly)
    # Kısa bir yan dal.
    bstart = pts[3]
    yon = 1.0 if (cyc % 2 == 0) else -1.0
    bx = bstart.x() + yon * w * (0.07 + 0.05 * _rnd(cyc, 306))
    by = bstart.y() + h * (0.12 + 0.05 * _rnd(cyc, 307))
    bmid = QPointF((bstart.x() + bx) / 2.0 - yon * w * 0.025,
                   (bstart.y() + by) / 2.0)
    p.setPen(QPen(QColor(220, 235, 255, int(135 * k)), 1.1,
                  Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawPolyline(QPolygonF([bstart, bmid, QPointF(bx, by)]))


# ---------------------------------------------------------------------------
# kar / sis / bulut
# ---------------------------------------------------------------------------

def _paint_snow(p, x0, y0, w, h, t):
    """Yavaş düşen, yatayda sinüsle salınan, boyu ve alfası farklı 28 kar tanesi."""
    p.setPen(Qt.PenStyle.NoPen)
    span = h + 16.0
    for i in range(28):
        r1 = _rnd(i, 401)
        r2 = _rnd(i, 402)
        r3 = _rnd(i, 403)
        r4 = _rnd(i, 404)
        r5 = _rnd(i, 405)
        r6 = _rnd(i, 406)
        r7 = _rnd(i, 407)
        r8 = _rnd(i, 408)

        bx = ((i * _GOLDEN + r1 * 0.30) % 1.0) * (w + 36.0) - 18.0
        spd = h * (0.11 + 0.20 * r2)
        phase = (r3 + (t * spd) / span) % 1.0
        y = -8.0 + phase * span
        fade = min(1.0, phase * span / 13.0, (1.0 - phase) * span / 16.0)
        if fade <= 0.02:
            continue
        amp = 5.0 + 13.0 * r4
        period = 4.6 + 5.0 * r5
        angle = ((t % period) / period) * _TAU + r6 * _TAU
        x = x0 + bx + amp * math.sin(angle)
        rad = 1.5 + 2.0 * r7
        a = int((150.0 + 80.0 * r8) * fade)
        # Yakın (büyük) tanelere yumuşak bir ışık halesi: derinlik hissi.
        if rad > 2.5:
            hr = rad * 2.8
            hg = QRadialGradient(QPointF(x, y0 + y), hr)
            hg.setColorAt(0.0, QColor(255, 255, 255, max(20, a // 3)))
            hg.setColorAt(0.5, QColor(255, 255, 255, max(10, a // 8)))
            hg.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.setBrush(hg)
            p.drawEllipse(QPointF(x, y0 + y), hr, hr)
        p.setBrush(QColor(255, 255, 255, a))
        p.drawEllipse(QPointF(x, y0 + y), rad, rad)


def _paint_fog(p, x0, y0, w, h, t):
    """Yavaşça sağa-sola süzülen, yumuşak kenarlı 5 açık gri sis şeridi."""
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(5):
        r1 = _rnd(i, 501)
        r2 = _rnd(i, 502)
        r3 = _rnd(i, 503)
        r4 = _rnd(i, 504)
        r5 = _rnd(i, 505)
        r6 = _rnd(i, 506)
        r7 = _rnd(i, 507)
        cy = y0 + h * (0.18 + 0.16 * i + (r1 - 0.5) * 0.07)
        cx0 = x0 + w * (0.5 + (r2 - 0.5) * 0.25)
        rx = w * (0.35 + 0.22 * r3)
        ry = h * (0.065 + 0.055 * r4)
        amp = w * (0.055 + 0.065 * r5)
        period = 10.0 + 10.0 * r6
        phase = ((t % period) / period) * _TAU + r7 * _TAU
        cx = cx0 + amp * math.sin(phase)
        peak = 20.0 + 16.0 * _rnd(i, 509)     # tepe alfa 20..36

        # Eliptik radyal gradyan: p'yi dikeyde ölçekleyip daireyi elips olarak çiziyoruz;
        # böylece şerit hem yatayda hem dikeyde yumuşakça söner.
        g = QRadialGradient(QPointF(0.0, 0.0), rx)
        g.setColorAt(0.0, QColor(236, 240, 247, int(peak)))
        g.setColorAt(0.45, QColor(226, 232, 240, int(peak * 0.72)))
        g.setColorAt(0.78, QColor(226, 232, 240, int(peak * 0.28)))
        g.setColorAt(1.0, QColor(226, 232, 240, 0))
        p.save()
        p.translate(cx, cy)
        p.scale(1.0, ry / rx)
        p.setBrush(g)
        p.drawEllipse(QPointF(0.0, 0.0), rx, rx)
        p.restore()


# Bulut kümesini oluşturan yumuşak yuvarlaklar: (dx, dy, yarıçap) / bulut genişliği.
_CLOUD_PUFFS = (
    (-0.30, 0.06, 0.20),
    (-0.14, -0.08, 0.26),
    (0.06, -0.12, 0.24),
    (0.24, -0.02, 0.21),
    (0.04, 0.08, 0.27),
)

_CLOUD_PERIOD = 58.0   # bulutların soldan sağa bir turu (sn); hepsi aynı periyotta


def _paint_clouds(p, x0, y0, w, h, t):
    """Yavaşça sağa kayan, üst üste yumuşak yuvarlaklardan oluşan 4 bulut kümesi."""
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(4):
        r1 = _rnd(i, 601)
        r2 = _rnd(i, 602)
        r3 = _rnd(i, 603)
        r4 = _rnd(i, 604)
        r5 = _rnd(i, 605)
        r6 = _rnd(i, 606)
        s = w * (0.44 + 0.20 * r1)
        # Başlangıç fazları 0.25 arayla dağıtılır; ortak periyot sayesinde bulutlar
        # gökyüzüne gün boyu dengeli yayılmış kalır (en az 2-3'ü görünür).
        phase = (0.08 + 0.25 * i + 0.10 * r3 + (t % _CLOUD_PERIOD) / _CLOUD_PERIOD) % 1.0
        cx = x0 - s + phase * (w + 2.0 * s)       # soldan girer, sağdan çıkar
        cy = y0 + h * (0.15 + 0.085 * i + (r4 - 0.5) * 0.05)
        peak = 26.0 + 11.0 * r5                    # tepe alfa 26..37 (üst üste binince ~45-65)
        squash = 0.62 + 0.10 * r6
        bob = (1.2 + 1.4 * r2) * math.sin(
            (((t % (_CLOUD_PERIOD * 0.5)) / (_CLOUD_PERIOD * 0.5)) * _TAU) + r3 * _TAU)

        for j, (dx, dy, rad) in enumerate(_CLOUD_PUFFS):
            rr = s * rad * (0.9 + 0.2 * _rnd(i * 7 + j, 607))
            a = int(peak * (0.8 + 0.2 * _rnd(i * 7 + j, 608)))
            g = QRadialGradient(QPointF(0.0, 0.0), rr)
            g.setColorAt(0.0, QColor(255, 255, 255, a))
            g.setColorAt(0.45, QColor(255, 255, 255, int(a * 0.80)))
            g.setColorAt(0.78, QColor(255, 255, 255, int(a * 0.42)))
            g.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.save()
            p.translate(cx + s * dx, cy + s * dy + bob)
            p.scale(1.0, squash)
            p.setBrush(g)
            p.drawEllipse(QPointF(0.0, 0.0), rr, rr)
            p.restore()


# ---------------------------------------------------------------------------
# açık hava
# ---------------------------------------------------------------------------

def _paint_clear(p, x0, y0, w, h, t):
    """Sağ üstte sıcak güneş parıltısı, sol alta doğru soluk huzmeler ve yükselen zerreler."""
    # 1) Güneş çevresinde sıcak, yumuşak parıltı (simge bölgesi).
    cx = x0 + w * 0.76
    cy = y0 + h * 0.28
    rad = max(w, h) * 0.62
    g = QRadialGradient(QPointF(cx, cy), rad)
    g.setColorAt(0.0, QColor(255, 242, 190, 62))
    g.setColorAt(0.30, QColor(255, 238, 175, 38))
    g.setColorAt(0.62, QColor(255, 234, 165, 14))
    g.setColorAt(1.0, QColor(255, 234, 165, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(g)
    p.drawEllipse(QPointF(cx, cy), rad, rad)

    # 2) Güneşten sol alta doğru üç soluk ışık huzmesi.
    for j, deg in enumerate((118.0, 143.0, 168.0)):
        ang = math.radians(deg)
        ux, uy = math.cos(ang), math.sin(ang)
        px, py = -uy, ux                    # ışına dik birim vektör
        start = 14.0 + 4.0 * j
        reach = w * (0.82 + 0.10 * _rnd(j, 701))
        half0 = 3.0 + 2.0 * j
        half1 = w * (0.075 + 0.03 * _rnd(j, 702))
        sx = cx + ux * start
        sy = cy + uy * start
        ex = cx + ux * (start + reach)
        ey = cy + uy * (start + reach)
        poly = QPolygonF([
            QPointF(sx + px * half0, sy + py * half0),
            QPointF(sx - px * half0, sy - py * half0),
            QPointF(ex - px * half1, ey - py * half1),
            QPointF(ex + px * half1, ey + py * half1),
        ])
        a = 13 + 4 * j
        lg = QLinearGradient(QPointF(sx, sy), QPointF(ex, ey))
        lg.setColorAt(0.0, QColor(255, 246, 205, 0))
        lg.setColorAt(0.22, QColor(255, 246, 205, a))
        lg.setColorAt(0.70, QColor(255, 246, 205, int(a * 0.45)))
        lg.setColorAt(1.0, QColor(255, 246, 205, 0))
        p.setBrush(lg)
        p.drawPolygon(poly)

    # 3) Yavaşça yükselen, hafifçe salınan ve parıldayan sıcak zerreler.
    p.setPen(Qt.PenStyle.NoPen)
    span = h + 26.0
    for i in range(14):
        r1 = _rnd(i, 711)
        r2 = _rnd(i, 712)
        r3 = _rnd(i, 713)
        r4 = _rnd(i, 714)
        r5 = _rnd(i, 715)
        r6 = _rnd(i, 716)
        r7 = _rnd(i, 717)
        r8 = _rnd(i, 718)

        bx = ((i * _GOLDEN + r1 * 0.40) % 1.0) * w
        spd = h * (0.028 + 0.060 * r2)
        phase = (r3 + (t * spd) / span) % 1.0
        y = h + 12.0 - phase * span
        fade = min(1.0, phase * span / 15.0, (1.0 - phase) * span / 18.0)
        if fade <= 0.02:
            continue
        amp = 3.0 + 8.0 * r4
        period = 5.0 + 5.5 * r5
        x = x0 + bx + amp * math.sin(((t % period) / period) * _TAU + r6 * _TAU)
        tw_period = 2.2 + 2.4 * r7
        tw = 0.55 + 0.45 * math.sin(((t % tw_period) / tw_period) * _TAU + r6 * _TAU + 1.3)
        a = int((110.0 + 70.0 * r8) * tw * max(0.0, fade))
        if a < 5:
            continue
        rr = 0.8 + 1.4 * (r8 ** 0.8)
        p.setBrush(QColor(255, 240, 178, a // 4))      # soluk hale
        p.drawEllipse(QPointF(x, y0 + y), rr * 2.8, rr * 2.8)
        p.setBrush(QColor(255, 248, 214, a))           # sıcak çekirdek
        p.drawEllipse(QPointF(x, y0 + y), rr, rr)


# ---------------------------------------------------------------------------
# genel API
# ---------------------------------------------------------------------------

def paint_weather_effect(p: QPainter, rect: QRectF, sky: str, t: float) -> None:
    """`rect` içine `sky` türüne göre `t` anındaki (saniye) animasyonlu efekti çizer.

    Kendi save/restore'unu yapar, p'nin penceresini, fontunu, kalem/fırçasını,
    dönüşümünü ve kırpma bölgesini bozmaz; yalnızca `rect`in kart köşe yarıçapı
    kadar yuvarlatılmış hâline (mevcut kırpmayla kesişecek biçimde) kırpar.
    Bilinmeyen/boş sky, boş dikdörtgen ya da geçersiz t için hiçbir şey çizmez.
    `t` büyük/negatif olabilir; sonuç t'ye göre deterministiktir.
    """
    if not isinstance(sky, str) or sky not in SKY_STYLES:
        return
    if not isinstance(rect, QRectF):
        rect = QRectF(rect)
    x0, y0, w, h = rect.x(), rect.y(), rect.width(), rect.height()
    if not (w > 0.0 and h > 0.0):
        return
    if not (math.isfinite(x0) and math.isfinite(y0) and math.isfinite(w) and math.isfinite(h)):
        return
    try:
        t = float(t)
    except (TypeError, ValueError):
        t = 0.0
    if not math.isfinite(t):
        t = 0.0

    # Yuvarlatılmış kırpma yolu: köşelerden taşmamak için; mevcut kırpmayla kesişir.
    clip = QPainterPath()
    clip.addRoundedRect(rect, CARD_RADIUS, CARD_RADIUS)
    p.save()
    try:
        p.setClipPath(clip, Qt.ClipOperation.IntersectClip)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)

        if sky == "Yağmurlu":
            _paint_bottom_mist(p, x0, y0, w, h, 16)
            _paint_rain(p, x0, y0, w, h, t, **_RAIN_PRESETS["Yağmurlu"])
        elif sky == "Sağanak":
            _paint_bottom_mist(p, x0, y0, w, h, 28)
            _paint_rain(p, x0, y0, w, h, t, **_RAIN_PRESETS["Sağanak"])
            _paint_splashes(p, x0, y0, w, h, t, count=12, salt=90)
        elif sky == "Fırtına":
            _paint_bottom_mist(p, x0, y0, w, h, 34)
            _paint_rain(p, x0, y0, w, h, t, **_RAIN_PRESETS["Fırtına"])
            _paint_splashes(p, x0, y0, w, h, t, count=14, salt=140)
            k, cyc = _storm_flash(t)
            # Kuyruk tamamen sönmeden (çok düşük k'da) hayalet şimşek çizmemek için eşik.
            if k > 0.05:
                # Tam dikdörtgeni kaplayan yumuşak beyaz çakma; k sönünce kaybolur.
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(255, 255, 255, int(36 * k)))
                p.drawRect(rect)
                _paint_bolt(p, x0, y0, w, h, cyc, k)
        elif sky == "Karlı":
            _paint_snow(p, x0, y0, w, h, t)
        elif sky == "Sisli":
            _paint_fog(p, x0, y0, w, h, t)
        elif sky == "Bulutlu":
            _paint_clouds(p, x0, y0, w, h, t)
        elif sky == "Açık":
            _paint_clear(p, x0, y0, w, h, t)
    finally:
        p.restore()


# ---------------------------------------------------------------------------
# mini test: `python duckweather.py` (QT_QPA_PLATFORM=offscreen ile)
# ---------------------------------------------------------------------------

def _self_test() -> int:
    """Offscreen QImage üzerinde API'yi, determinizmi, no-op durumunu ve süreyi sınar."""
    import os
    import sys
    import time

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtGui import QGuiApplication, QImage

    app = QGuiApplication.instance() or QGuiApplication([sys.argv[0]])
    W, H = 260, 190
    RECT = QRectF(10.0, 8.0, 240.0, 174.0)
    fmt = QImage.Format.Format_ARGB32_Premultiplied
    base_color = QColor("#111827")

    def fresh():
        img = QImage(W, H, fmt)
        img.fill(base_color)
        return img

    def render(sky, t):
        img = fresh()
        p = QPainter(img)
        paint_weather_effect(p, RECT, sky, t)
        p.end()
        return img

    def diff_count(a, b):
        """İki görüntü arasında farklı kanal değerine sahip piksel sayısı."""
        if a.size() != b.size():
            return W * H
        ba, bb = bytes(a.constBits()), bytes(b.constBits())
        return sum(1 for i in range(0, len(ba), 4) if ba[i:i + 4] != bb[i:i + 4])

    fails = []
    known = list(SKY_STYLES.keys())
    t0 = 1.25
    base = fresh()
    t_start = time.perf_counter()

    # 1) weather_style: tüm bilinen türler geçerli, iki farklı hex renk; bilinmeyen → varsayılan.
    for sky in known:
        style = weather_style(sky)
        ok = (isinstance(style, tuple) and len(style) == 2
              and all(isinstance(c, str) and len(c) == 7 and c.startswith("#")
                      for c in style) and style[0] != style[1])
        if not ok:
            fails.append(f"weather_style({sky!r}) geçersiz: {style!r}")
    for bad in ("", "Bilinmeyen", "yağmurlu", None, 42):
        got = weather_style(bad)
        if got != DEFAULT_STYLE:
            fails.append(f"weather_style({bad!r}) varsayılan değil: {got!r}")

    # 2) Her bilinen tür görüntüyü değiştirir; aynı t deterministiktir; farklı t farklıdır.
    per_sky = {}
    for sky in known:
        img = render(sky, t0)
        changed = diff_count(base, img)
        again = render(sky, t0)
        stable = img == again
        other = render(sky, t0 + 0.37)
        animated = diff_count(img, other) > 0
        per_sky[sky] = changed
        if changed <= 0:
            fails.append(f"{sky}: efekt görüntüyü değiştirmedi")
        if not stable:
            fails.append(f"{sky}: aynı t için görüntü deterministik değil")
        if not animated:
            fails.append(f"{sky}: t değişince görüntü değişmedi (animasyon yok)")

    # 3) Bilinmeyen/boş sky no-op: görüntü ve painter state'i hiç değişmemeli.
    for bad in ("", "Bilinmeyen", "Güneşli", None, " "):
        img = render(bad, t0)
        if img != base:
            fails.append(f"bilinmeyen sky {bad!r} görüntüyü değiştirdi (no-op değil)")

    # 4) Painter state korunuyor mu? Kalem, fırça, font, kırpma, opaklık, render hint.
    probe = fresh()
    p = QPainter(probe)
    orig_pen = QPen(QColor("#ff00aa"), 3.0)
    orig_brush = QColor("#00aa88")
    orig_font = p.font()
    orig_font.setPointSize(13)
    p.setFont(orig_font)
    p.setPen(orig_pen)
    p.setBrush(QBrush(orig_brush))
    p.setOpacity(0.75)
    p.setClipRect(QRectF(20.0, 20.0, 200.0, 150.0))
    p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    before_clip = p.clipBoundingRect()
    before_hints = p.renderHints()
    paint_weather_effect(p, RECT, "Fırtına", 12.345)
    state_ok = (p.pen().color() == QColor("#ff00aa") and p.pen().widthF() == 3.0
                and p.brush().color() == QColor("#00aa88")
                and p.font().pointSize() == 13 and abs(p.opacity() - 0.75) < 1e-9
                and p.clipBoundingRect() == before_clip
                and p.renderHints() == before_hints)
    if not state_ok:
        fails.append("paint_weather_effect painter state'ini geri yüklemedi")
    p.end()

    # 5) rect dışına taşma yok: rect dışındaki pikseller değişmemeli.
    img = fresh()
    p = QPainter(img)
    paint_weather_effect(p, RECT, "Sağanak", t0)
    p.end()
    rx, ry, rw, rh = int(RECT.x()), int(RECT.y()), int(RECT.width()), int(RECT.height())
    outside_diff = 0
    img_bits, base_bits = bytes(img.constBits()), bytes(base.constBits())
    for y in range(H):
        for x in range(W):
            if rx <= x < rx + rw and ry <= y < ry + rh:
                continue
            i = (y * W + x) * 4
            if img_bits[i:i + 4] != base_bits[i:i + 4]:
                outside_diff += 1
    if outside_diff:
        fails.append(f"rect dışına {outside_diff} piksel taştı")

    # 6) Fırtına çakması: döngüde bir an gerçekten parlıyor mu, sonra sönüyor mu?
    # Aynı döngüdeki çakma tepesi (k=1) ile ondan 1.2 sn sonraki sakin anı karşılaştır.
    cyc0 = 0
    flash_t = cyc0 * _STORM_PERIOD + 0.9 * _rnd(cyc0, 211) + 0.06   # tepeye yakın
    calm_t = flash_t + 1.2
    fl = render("Fırtına", flash_t)
    cm = render("Fırtına", calm_t)
    k_peak, _ = _storm_flash(flash_t)
    k_calm, _ = _storm_flash(calm_t)
    bright = sum(fl.pixelColor(x, y).lightness() for y in range(ry, ry + rh, 3)
                 for x in range(rx, rx + rw, 3))
    calm_b = sum(cm.pixelColor(x, y).lightness() for y in range(ry, ry + rh, 3)
                 for x in range(rx, rx + rw, 3))
    if not (k_peak > 0.5 and k_calm == 0.0 and bright > calm_b):
        fails.append(f"Fırtına çakması beklenen parlamayı vermedi (k={k_peak:.2f}/{k_calm:.2f}, "
                     f"parlaklık {bright} <= {calm_b})")

    # 7) Büyük/negatif t çökmemeli ve deterministik kalmalı.
    for huge_t in (1.0e9 + 0.123, -3.7, 0.0):
        a = render("Yağmurlu", huge_t)
        b = render("Yağmurlu", huge_t)
        if a != b:
            fails.append(f"t={huge_t}: determinizm bozuldu")
        if diff_count(base, a) <= 0:
            fails.append(f"t={huge_t}: efekt çizilmedi")

    # 8) Süre ölçümü: her efekt 20 kez ardışık kare olarak çizilir.
    frames = 20
    timing = {}
    for sky in known:
        s = time.perf_counter()
        for f in range(frames):
            render(sky, t0 + f / 30.0)
        timing[sky] = (time.perf_counter() - s) * 1000.0 / frames

    # 9) weather_style hızlı mı? (bilgi amaçlı)
    s = time.perf_counter()
    for _ in range(10000):
        weather_style("Yağmurlu")
    style_us = (time.perf_counter() - s) * 1e6 / 10000.0

    total_ms = (time.perf_counter() - t_start) * 1000.0
    # not: yukarıdaki piksel karşılaştırmaları da toplama dâhil; yalnızca bilgi amaçlı.

    print("duckweather.py mini test")
    print(f"  ortam: offscreen QImage {W}x{H}; sky sayısı: {len(known)}")
    print("  efekt görüntüyü değiştirdi mi / farklı piksel sayısı (t=1.25):")
    for sky in known:
        print(f"    {sky:<9} {per_sky[sky]:>6} piksel   ort. {timing[sky]:5.2f} ms/kare")
    print(f"  weather_style: {style_us:.2f} µs/çağrı")
    print(f"  toplam test süresi: {total_ms:.0f} ms (piksel doğrulamaları dâhil)")
    if fails:
        print(f"SONUÇ: BAŞARISIZ ({len(fails)} sorun)")
        for f in fails:
            print("  -", f)
        return 1
    print("SONUÇ: TÜM TESTLER GEÇTİ")
    return 0


if __name__ == "__main__":
    raise SystemExit(_self_test())
