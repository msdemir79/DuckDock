"""DuckDock "Sistem" sekmesi için ctypes/stdlib tabanlı sistem bilgisi toplama modülü.

PySide6 bağımlılığı yoktur; yalnızca standart kütüphane ve Windows API'leri kullanılır.
Arayüz çiziminin her koşulda güvenli kalması için toplama fonksiyonları hata durumunda
istisna fırlatmak yerine None döner.

Fonksiyonlar:
    mem_info()      -> fiziksel bellek kullanımı (GlobalMemoryStatusEx)
    disk_info()     -> disk kullanımı (shutil.disk_usage)
    uptime()        -> sistemin açık kalma süresi, saniye (GetTickCount64)
    process_count() -> çalışan süreç sayısı (EnumProcesses)
    NetMeter        -> toplam ağ indirme/yükleme hızı, B/s (GetIfTable / iphlpapi)
    fmt_bytes / fmt_speed / fmt_duration -> Türkçe okunur biçimlendirme

Kendi kendini denemek için:  python ducksys.py
"""
from __future__ import annotations

import ctypes
import math
import os
import shutil
import time

__all__ = [
    "mem_info",
    "disk_info",
    "uptime",
    "process_count",
    "fmt_bytes",
    "fmt_speed",
    "fmt_duration",
    "NetMeter",
]

# 1024 tabanlı birimler; "B" tam sayı, üst birimler bir ondalıkla yazılır.
_KB = 1024.0
_UNITS = ("B", "KB", "MB", "GB", "TB")

# 32 bitlik ağ sayaçlarının sarma sınırı (DWORD).
_DWORD_MOD = 1 << 32

# MIB_IFROW sabitleri (iphlpapi / ifmib.h).
# ÖNEMLİ: MIB_IFROW.dwOperStatus, ifmib.h'de INTERNAL_IF_OPER_STATUS türündedir;
# IF_OPER_STATUS (IfOperStatusUp = 1) DEĞİLDİR. Bu eski enumda 0 = non-operational,
# 1 = unreachable, 2 = disconnected, 3 = connecting, 4 = connected, 5 = operational.
# Windows 10/11'de açık bir Ethernet/Wi-Fi arayüzü 5 döndürür (GetIfTable); 1 döndüren
# arayüz "unreachable" demektir. Bu yüzden açık arayüzler 4 ve 5 kabul edilir.
_IF_OPER_STATUS_CONNECTED = 4
_IF_OPER_STATUS_OPERATIONAL = 5
_IF_TYPE_SOFTWARE_LOOPBACK = 24

# GetIfTable ilk çağrıda gerekli tampon boyutunu bu hata koduyla bildirir.
_ERROR_INSUFFICIENT_BUFFER = 122

# İki örnek arası en küçük süre: daha kısası gürültülü dev hız sıçraması üretir.
_MIN_SAMPLE_DT = 0.05

# Makul olmayan dev sıçramalara karşı üst sınır (100 GiB/s); aşılırsa önceki hız korunur.
_MAX_PLAUSIBLE_BPS = 100.0 * _KB ** 3


# ---------------------------------------------------------------------------
# Bellek
# ---------------------------------------------------------------------------

class _MEMORYSTATUSEX(ctypes.Structure):
    """Windows MEMORYSTATUSEX yapısı (winbase.h); 64 bitte 64 bayttır."""

    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def mem_info() -> dict | None:
    """Fiziksel bellek bilgisini GlobalMemoryStatusEx ile okur.

    Dönen sözlük: {"total": bayt, "avail": bayt, "used": bayt, "pct": yüzde}.
    Hata durumunda None döner.
    """
    try:
        kernel32 = ctypes.windll.kernel32
        global_memory_status_ex = kernel32.GlobalMemoryStatusEx
        global_memory_status_ex.argtypes = [ctypes.POINTER(_MEMORYSTATUSEX)]
        global_memory_status_ex.restype = ctypes.c_int
        durum = _MEMORYSTATUSEX()
        durum.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
        if not global_memory_status_ex(ctypes.byref(durum)):
            return None
        total = int(durum.ullTotalPhys)
        avail = int(durum.ullAvailPhys)
        if total <= 0:
            return None
        # API'den beklenmedik bir değer gelirse aralığı koru.
        avail = max(0, min(avail, total))
        used = total - avail
        pct = int(round(used * 100.0 / total))
        return {
            "total": total,
            "avail": avail,
            "used": used,
            "pct": max(0, min(100, pct)),
        }
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Disk
# ---------------------------------------------------------------------------

def disk_info(path: str | None = None) -> dict | None:
    """Disk kullanımını shutil.disk_usage ile okur.

    path verilmezse sistem sürücüsü (SystemDrive, genellikle C:\\) kullanılır.
    Dönen sözlük: {"total", "used", "free": bayt, "pct": yüzde, "drive": "C:"}.
    Hata durumunda None döner.
    """
    try:
        if path is None:
            drive = (os.environ.get("SystemDrive") or "C:").rstrip("\\/") or "C:"
            kok = drive + "\\"
        else:
            kok = os.fspath(path)
            drive, _ = os.path.splitdrive(os.path.abspath(kok))
            drive = (drive or (os.environ.get("SystemDrive") or "C:")).rstrip("\\/") or "C:"
        kullanim = shutil.disk_usage(kok)
        total = int(kullanim.total)
        used = int(kullanim.used)
        free = int(kullanim.free)
        if total <= 0:
            return None
        pct = int(round(used * 100.0 / total))
        return {
            "total": total,
            "used": used,
            "free": free,
            "pct": max(0, min(100, pct)),
            "drive": drive,
        }
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Çalışma süresi ve süreç sayısı
# ---------------------------------------------------------------------------

def uptime() -> float | None:
    """Sistemin açık kaldığı süreyi saniye olarak döner (GetTickCount64).

    Hata durumunda None döner.
    """
    try:
        kernel32 = ctypes.windll.kernel32
        get_tick_count64 = kernel32.GetTickCount64
        get_tick_count64.argtypes = []
        get_tick_count64.restype = ctypes.c_ulonglong
        return float(get_tick_count64()) / 1000.0
    except Exception:
        return None


def process_count() -> int | None:
    """EnumProcesses (psapi) ile çalışan süreç sayısını döner.

    Tampon 4096 PID'e göredir; yetmezse gerekli boyutla bir kez daha denenir.
    Hata durumunda None döner.
    """
    try:
        psapi = ctypes.windll.psapi
        enum_processes = psapi.EnumProcesses
        enum_processes.argtypes = [
            ctypes.POINTER(ctypes.c_ulong),
            ctypes.c_ulong,
            ctypes.POINTER(ctypes.c_ulong),
        ]
        enum_processes.restype = ctypes.c_int
        pid_boyutu = ctypes.sizeof(ctypes.c_ulong)
        kapasite = 4096
        for deneme in range(2):
            pids = (ctypes.c_ulong * kapasite)()
            gerekli = ctypes.c_ulong(0)
            if enum_processes(pids, ctypes.sizeof(pids), ctypes.byref(gerekli)):
                sayi = int(gerekli.value) // pid_boyutu
                return max(0, min(sayi, kapasite))
            # Başarısız çağrıda gerekli bayt sayısı döner; tampon yetmediyse büyüt.
            gerekli_adet = int(gerekli.value) // pid_boyutu
            if deneme == 0 and kapasite < gerekli_adet <= 100000:
                kapasite = gerekli_adet + 64
                continue
            return None
        return None
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Biçimlendirme
# ---------------------------------------------------------------------------

def _fmt_amount(value: float, suffix: str = "") -> str:
    """1024 tabanlı boyut/hız değerini Türkçe ondalık virgülle yazar.

    Tam sayıya denk gelen ondalıklar ("512,0 MB") ",0" atılarak "512 MB" olur.
    """
    try:
        v = float(value)
    except (TypeError, ValueError, OverflowError):
        return "0 B" + suffix
    if not math.isfinite(v):
        return "0 B" + suffix
    isaret = "-" if v < 0 else ""
    v = abs(v)
    if v < _KB:
        bayt = int(round(v))
        # 1023,9 B yuvarlanınca 1024 B olur; bu durumda KB dalına düş.
        if bayt < 1024:
            return f"{'-' if isaret and bayt else ''}{bayt} B{suffix}"
    indeks = 1
    v /= _KB
    while v >= _KB and indeks < len(_UNITS) - 1:
        v /= _KB
        indeks += 1
    # 1023,96 KB gibi yuvarlanınca üst birime taşan değerleri düzelt.
    if indeks < len(_UNITS) - 1 and round(v, 1) >= _KB:
        v /= _KB
        indeks += 1
    metin = f"{v:.1f}".replace(".", ",")
    if metin.endswith(",0"):
        metin = metin[:-2]
    return f"{isaret}{metin} {_UNITS[indeks]}{suffix}"


def fmt_bytes(n: float) -> str:
    """Bayt miktarını okunur biçime çevirir: 1536 -> "1,5 KB", 0 -> "0 B"."""
    return _fmt_amount(n)


def fmt_speed(bps: float) -> str:
    """Saniyedeki bayt hızını okunur biçime çevirir: 0 -> "0 B/s"."""
    try:
        v = float(bps)
    except (TypeError, ValueError, OverflowError):
        v = 0.0
    if not math.isfinite(v) or v < 0:
        v = 0.0
    return _fmt_amount(v, "/s")


def fmt_duration(sec: float) -> str:
    """Süreyi kısa Türkçe birimlerle yazar: "3g 4sa 12dk", "4sa 12dk", "12dk", "45sn"."""
    try:
        total = int(float(sec))
    except (TypeError, ValueError, OverflowError):
        return "0sn"
    if total < 0:
        total = 0
    gun, kalan = divmod(total, 86400)
    saat, kalan = divmod(kalan, 3600)
    dakika, saniye = divmod(kalan, 60)
    parcalar = []
    if gun:
        parcalar.append(f"{gun}g")
    if saat:
        parcalar.append(f"{saat}sa")
    if dakika:
        parcalar.append(f"{dakika}dk")
    if saniye or not parcalar:
        parcalar.append(f"{saniye}sn")
    return " ".join(parcalar)


# ---------------------------------------------------------------------------
# Ağ hızı (GetIfTable)
# ---------------------------------------------------------------------------

class _MIB_IFROW(ctypes.Structure):
    """Windows MIB_IFROW yapısı (ifmib.h); boyutu 860 bayttır.

    DWORD alanları Windows'ta c_ulong (4 bayt) olarak tanımlanır.
    """

    _fields_ = [
        ("wszName", ctypes.c_wchar * 256),
        ("dwIndex", ctypes.c_ulong),
        ("dwType", ctypes.c_ulong),
        ("dwMtu", ctypes.c_ulong),
        ("dwSpeed", ctypes.c_ulong),
        ("dwPhysAddrLen", ctypes.c_ulong),
        ("bPhysAddr", ctypes.c_ubyte * 8),
        ("dwAdminStatus", ctypes.c_ulong),
        ("dwOperStatus", ctypes.c_ulong),
        ("dwLastChange", ctypes.c_ulong),
        ("dwInOctets", ctypes.c_ulong),
        ("dwInUcastPkts", ctypes.c_ulong),
        ("dwInNUcastPkts", ctypes.c_ulong),
        ("dwInDiscards", ctypes.c_ulong),
        ("dwInErrors", ctypes.c_ulong),
        ("dwInUnknownProtos", ctypes.c_ulong),
        ("dwOutOctets", ctypes.c_ulong),
        ("dwOutUcastPkts", ctypes.c_ulong),
        ("dwOutNUcastPkts", ctypes.c_ulong),
        ("dwOutDiscards", ctypes.c_ulong),
        ("dwOutErrors", ctypes.c_ulong),
        ("dwOutQLen", ctypes.c_ulong),
        ("dwDescrLen", ctypes.c_ulong),
        ("bDescr", ctypes.c_ubyte * 256),
    ]


def _if_row_eligible(row: _MIB_IFROW) -> bool:
    """Yalnızca açık (connected/operational) ve loopback olmayan arayüzler hesaba katılır."""
    return (
        row.dwOperStatus in (_IF_OPER_STATUS_CONNECTED, _IF_OPER_STATUS_OPERATIONAL)
        and row.dwType != _IF_TYPE_SOFTWARE_LOOPBACK
    )


def _drop_filter_layers(rows: list[tuple[int, str, int, int]]) -> list[tuple[int, int, int]]:
    """Aynı adaptörün WFP/QoS gibi filtre katmanı satırlarını ayıklar.

    GetIfTable, Windows 10/11'de her fiziksel adaptör için ana satırın yanında
    "Realtek ...-WFP Native MAC Layer LightWeight Filter-0000", "...-QoS Packet
    Scheduler-0000" gibi ek satırlar da döndürür. Bu katmanlar aynı trafiği
    yansıttığı için hepsini toplamak hızı 3-4 katına şişirir. Açıklaması başka
    bir açık arayüzün açıklamasıyla "ana açıklama-" biçiminde başlayan satırlar
    filtre katmanı sayılır; ana arayüzler (ve farklı adaptörler) korunur.

    Girdi: (dwIndex, açıklama, in_octets, out_octets) satırları.
    Çıktı: (dwIndex, in_octets, out_octets) satırları.
    """
    aciklamalar = [descr for _, descr, _, _ in rows if descr]
    temiz: list[tuple[int, int, int]] = []
    for index, descr, gelen, giden in rows:
        filtre_mi = any(descr != ana and descr.startswith(ana + "-") for ana in aciklamalar)
        if not filtre_mi:
            temiz.append((index, gelen, giden))
    return temiz


def _read_if_table() -> list[tuple[int, int, int]] | None:
    """GetIfTable ile açık, loopback olmayan arayüzlerin (index, in, out) listesini döner.

    İlk çağrı yalnızca gerekli tampon boyutunu öğrenir; ikinci çağrı tabloyu doldurur.
    Filtre katmanı satırları (_drop_filter_layers) ayıklanır; loopback ve kapalı
    arayüzler atlanır.
    Hata durumunda None döner.
    """
    try:
        iphlpapi = ctypes.windll.iphlpapi
        get_if_table = iphlpapi.GetIfTable
        get_if_table.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_ulong),
            ctypes.c_int,
        ]
        get_if_table.restype = ctypes.c_ulong
        boyut = ctypes.c_ulong(0)
        sonuc = get_if_table(None, ctypes.byref(boyut), False)
        # İlk çağrı tampon yetersizliği (122) bildirir; boş tabloda 0 da dönebilir.
        if sonuc not in (0, _ERROR_INSUFFICIENT_BUFFER) or boyut.value < 4:
            return None
        if boyut.value > 16 * 1024 * 1024:  # anlamsız büyük ayırma isteğine karşı koru
            return None
        tampon = ctypes.create_string_buffer(boyut.value)
        sonuc = get_if_table(ctypes.cast(tampon, ctypes.c_void_p), ctypes.byref(boyut), False)
        if sonuc != 0:
            return None
        satir_boyutu = ctypes.sizeof(_MIB_IFROW)
        adet = ctypes.c_ulong.from_buffer_copy(tampon, 0).value
        # GetIfTable'ın bildirdiği boyut bazen kapasiteyi (hizalama payıyla) yansıtır;
        # dwNumEntries'ı tampona sığacak şekilde sınırla.
        en_fazla = max(0, (len(tampon) - 4) // satir_boyutu)
        adet = min(int(adet), en_fazla)
        satirlar: list[tuple[int, str, int, int]] = []
        for i in range(adet):
            satir = _MIB_IFROW.from_buffer_copy(tampon, 4 + i * satir_boyutu)
            if not _if_row_eligible(satir):
                continue
            uzunluk = max(0, min(int(satir.dwDescrLen), ctypes.sizeof(satir.bDescr)))
            ham_descr = bytes(satir.bDescr[:uzunluk]).split(b"\x00", 1)[0]
            descr = ham_descr.decode("latin-1", "replace")
            satirlar.append((int(satir.dwIndex), descr, int(satir.dwInOctets), int(satir.dwOutOctets)))
        return _drop_filter_layers(satirlar)
    except Exception:
        return None


def _counter_delta(cur: int, prev: int) -> int:
    """32 bitlik sayaç farkı; cur < prev ise sarmalanmayı (+2^32) hesaba katar."""
    delta = cur - prev
    if delta < 0:
        delta += _DWORD_MOD
    return delta


class NetMeter:
    """GetIfTable sayaçlarından toplam ağ indirme/yükleme hızını (B/s) hesaplar.

    Örnek kullanım:
        meter = NetMeter()
        meter.sample()          # ilk çağrı: (0.0, 0.0) - yalnızca taban ölçümü
        ... 0.5 sn sonra ...
        indirme, yukleme = meter.sample()   # B/s; hata olursa None
    """

    def __init__(self):
        # Arayüz başına (dwIndex -> (in_octets, out_octets)); arayüz eklenip
        # kalktığında toplamın sıçramaması için tek tek izlenir.
        self._prev: dict[int, tuple[int, int]] | None = None
        self._prev_time: float | None = None
        self._last: tuple[float, float] = (0.0, 0.0)

    def sample(self) -> tuple[float, float] | None:
        """(indirme_Bps, yükleme_Bps) döndürür; ilk çağrı (0.0, 0.0), hata None.

        - Loopback ve kapalı (operational/connected olmayan) arayüzler atlanır.
        - 32 bit sayaç sarmalanması (cur < prev -> +2^32) hesaba katılır.
        - dt < 0.05 sn ise gürültülü dev sıçrama üretmemek için önceki hız korunur.
        - Arayüz sıfırlanması gibi makul olmayan dev sıçramalar da yutulur.

        Not: GetIfTable'ın MIB_IFROW.dwOperStatus alanı INTERNAL_IF_OPER_STATUS
        enumudur; açık arayüz 5 (operational) veya 4 (connected) döndürür. Ayrıca
        WFP/QoS filtre katmanı satırları aynı trafiği ikinci kez saymamak için
        ayıklanır.
        """
        # Yeterli süre geçmediyse tabloyu hiç okumadan önceki hızı koru; taban
        # zamanını ilerletme ki sonraki gerçek örnek tüm bayt farkını hesaplasın.
        if self._prev is not None and self._prev_time is not None:
            if time.monotonic() - self._prev_time < _MIN_SAMPLE_DT:
                return self._last
            ilk = False
        else:
            ilk = True
        satirlar = _read_if_table()
        if satirlar is None:
            return None
        simdi = time.monotonic()
        guncel = {index: (gelen, giden) for index, gelen, giden in satirlar}
        if ilk:
            self._prev = guncel
            self._prev_time = simdi
            self._last = (0.0, 0.0)
            return self._last
        dt = simdi - self._prev_time
        if dt < _MIN_SAMPLE_DT:
            return self._last
        toplam_gelen = 0
        toplam_giden = 0
        for index, (gelen, giden) in guncel.items():
            eski = self._prev.get(index)
            if eski is None:
                continue  # Yeni açılan arayüz: bu turda taban kabul edilir, fark sayılmaz.
            toplam_gelen += _counter_delta(gelen, eski[0])
            toplam_giden += _counter_delta(giden, eski[1])
        indirme = toplam_gelen / dt
        yukleme = toplam_giden / dt
        self._prev = guncel
        self._prev_time = simdi
        if not (math.isfinite(indirme) and math.isfinite(yukleme)):
            return self._last
        if indirme > _MAX_PLAUSIBLE_BPS or yukleme > _MAX_PLAUSIBLE_BPS:
            # Arayüz sıfırlanması / indeks yeniden kullanımı gibi durumlarda oluşan
            # dev sıçramayı yut; önceki makul hızı koru.
            return self._last
        self._last = (indirme, yukleme)
        return self._last


# ---------------------------------------------------------------------------
# Öz test: python ducksys.py
# ---------------------------------------------------------------------------

def _self_test() -> int:
    """Modülü klavye girişi olmadan uçtan uca dener; dönüş 0 ise tüm testler geçti."""
    global _read_if_table
    hatalar: list[str] = []
    toplam = 0

    def kontrol(ad: str, kosul: bool, ayrinti: str = "") -> None:
        nonlocal toplam
        toplam += 1
        durum = "OK" if kosul else "HATA"
        print(f"[{durum}] {ad}" + (f" - {ayrinti}" if ayrinti else ""))
        if not kosul:
            hatalar.append(ad)

    print("=== DuckDock ducksys.py oz testi ===")

    # --- Yapı doğrulaması ---------------------------------------------------
    satir_boyutu = ctypes.sizeof(_MIB_IFROW)
    kontrol("MIB_IFROW boyutu 860 bayt", satir_boyutu == 860, f"{satir_boyutu} bayt")
    ofsetler = (
        _MIB_IFROW.dwType.offset,
        _MIB_IFROW.dwOperStatus.offset,
        _MIB_IFROW.dwInOctets.offset,
        _MIB_IFROW.dwOutOctets.offset,
        _MIB_IFROW.dwOutOctets.offset + 4,
        _MIB_IFROW.bDescr.offset,
    )
    kontrol(
        "MIB_IFROW alan ofsetleri (516, 544, 552, 576, 580, 604)",
        ofsetler == (516, 544, 552, 576, 580, 604),
        str(ofsetler),
    )
    ms_boyutu = ctypes.sizeof(_MEMORYSTATUSEX)
    kontrol("MEMORYSTATUSEX boyutu 64 bayt", ms_boyutu == 64, f"{ms_boyutu} bayt")

    # --- Arayüz filtresi ----------------------------------------------------
    ornek = _MIB_IFROW()
    ornek.dwType = 6  # IF_TYPE_ETHERNET_CSMACD
    ornek.dwOperStatus = _IF_OPER_STATUS_OPERATIONAL
    kontrol("Arayüz filtresi: operational (5) Ethernet kabul", _if_row_eligible(ornek))
    ornek.dwOperStatus = _IF_OPER_STATUS_CONNECTED
    kontrol("Arayüz filtresi: connected (4) Ethernet kabul", _if_row_eligible(ornek))
    ornek.dwType = _IF_TYPE_SOFTWARE_LOOPBACK
    ornek.dwOperStatus = _IF_OPER_STATUS_OPERATIONAL
    kontrol("Arayüz filtresi: loopback red", not _if_row_eligible(ornek))
    ornek.dwType = 71  # IF_TYPE_IEEE80211
    kontrol("Arayüz filtresi: açık Wi-Fi kabul", _if_row_eligible(ornek))
    ornek.dwOperStatus = 0  # INTERNAL_IF_OPER_STATUS: non-operational
    kontrol("Arayüz filtresi: non-operational (0) red", not _if_row_eligible(ornek))
    ornek.dwOperStatus = 1  # INTERNAL_IF_OPER_STATUS: unreachable (IF_OPER_STATUS_UP değil)
    kontrol("Arayüz filtresi: unreachable (1) red", not _if_row_eligible(ornek))
    ornek.dwOperStatus = 2  # disconnected
    kontrol("Arayüz filtresi: disconnected (2) red", not _if_row_eligible(ornek))
    ornek.dwOperStatus = 3  # connecting
    kontrol("Arayüz filtresi: connecting (3) red", not _if_row_eligible(ornek))

    # --- Filtre katmanı ayıklama -------------------------------------------
    ornek_satirlar = [
        (10, "Realtek PCIe GbE Family Controller", 5000, 6000),
        (15, "Realtek PCIe GbE Family Controller-WFP Native MAC Layer LightWeight Filter-0000", 4990, 5990),
        (16, "Realtek PCIe GbE Family Controller-QoS Packet Scheduler-0000", 4980, 5980),
        (11, "Intel(R) Wi-Fi 6 AX201 160MHz", 100, 200),
        (12, "Intel(R) Wi-Fi 6 AX201 160MHz-WFP Native MAC Layer LightWeight Filter-0000", 90, 190),
        (8, "WAN Miniport (IP)", 0, 0),
        (18, "WAN Miniport (IP)-WFP Native MAC Layer LightWeight Filter-0000", 0, 0),
    ]
    temiz_satirlar = _drop_filter_layers(ornek_satirlar)
    kontrol(
        "Filtre katmanları ayıklanır; ana arayüzler kalır",
        temiz_satirlar == [(10, 5000, 6000), (11, 100, 200), (8, 0, 0)],
        repr(temiz_satirlar),
    )

    # --- Biçimlendirme ------------------------------------------------------
    bicim_testleri = [
        (fmt_bytes(0), "0 B"),
        (fmt_bytes(512), "512 B"),
        (fmt_bytes(1536), "1,5 KB"),
        (fmt_bytes(1024), "1 KB"),
        (fmt_bytes(820 * 1024), "820 KB"),
        (fmt_bytes(512 * 1024 ** 2), "512 MB"),
        (fmt_bytes(1.2 * 1024 ** 3), "1,2 GB"),
        (fmt_bytes(2.5 * 1024 ** 4), "2,5 TB"),
        (fmt_bytes(1023.96 * 1024), "1 MB"),
        (fmt_bytes(1023.9), "1 KB"),
        (fmt_bytes(-1536), "-1,5 KB"),
        (fmt_bytes(-0.4), "0 B"),
        (fmt_bytes(float("nan")), "0 B"),
        (fmt_speed(0), "0 B/s"),
        (fmt_speed(340 * 1024), "340 KB/s"),
        (fmt_speed(1.2 * 1024 ** 2), "1,2 MB/s"),
        (fmt_speed(-5), "0 B/s"),
        (fmt_duration(0), "0sn"),
        (fmt_duration(59), "59sn"),
        (fmt_duration(90), "1dk 30sn"),
        (fmt_duration(12 * 60), "12dk"),
        (fmt_duration(4 * 3600 + 12 * 60), "4sa 12dk"),
        (fmt_duration(3 * 86400 + 4 * 3600 + 12 * 60), "3g 4sa 12dk"),
        (fmt_duration(3661), "1sa 1dk 1sn"),
        (fmt_duration(-5), "0sn"),
    ]
    for sira, (elde, beklenen) in enumerate(bicim_testleri):
        kontrol(f"Biçim #{sira + 1}: {beklenen!r}", elde == beklenen, f"elde={elde!r}")

    # --- Bellek -------------------------------------------------------------
    mem = mem_info()
    kontrol("mem_info() sözlük döndü", isinstance(mem, dict), repr(mem))
    if isinstance(mem, dict) and {"total", "avail", "used", "pct"} <= set(mem):
        total, avail, used, pct = mem["total"], mem["avail"], mem["used"], mem["pct"]
        kontrol("mem_info anahtarları tam", set(mem) == {"total", "avail", "used", "pct"}, str(sorted(mem)))
        kontrol(
            "mem_info değerleri int",
            all(type(x) is int for x in (total, avail, used, pct)),
            f"{total}, {avail}, {used}, {pct}",
        )
        kontrol("mem_info total > 0", total > 0, f"{fmt_bytes(total)}")
        kontrol("mem_info 0 <= avail <= total", 0 <= avail <= total, f"avail={fmt_bytes(avail)}")
        kontrol("mem_info used == total - avail", used == total - avail, f"used={used}")
        if total > 0:
            kontrol("mem_info pct == round(used/total*100)", pct == round(used * 100 / total), f"pct={pct}")
        kontrol("mem_info 0 <= pct <= 100", 0 <= pct <= 100, f"pct={pct}")
        print(f"     Bellek: {fmt_bytes(used)} / {fmt_bytes(total)} (%{pct})")

    # --- Disk ---------------------------------------------------------------
    disk = disk_info()
    beklenen_drive = (os.environ.get("SystemDrive") or "C:").rstrip("\\/") or "C:"
    kontrol("disk_info() sözlük döndü", isinstance(disk, dict), repr(disk))
    if isinstance(disk, dict) and {"total", "used", "free", "pct", "drive"} <= set(disk):
        total, used, free = disk["total"], disk["used"], disk["free"]
        kontrol(
            "disk_info anahtarları tam",
            set(disk) == {"total", "used", "free", "pct", "drive"},
            str(sorted(disk)),
        )
        kontrol(
            "disk_info değerleri int",
            all(type(x) is int for x in (total, used, free, disk["pct"])),
            f"{total}, {used}, {free}, {disk['pct']}",
        )
        kontrol(
            "disk_info drive sistem sürücüsü",
            disk["drive"] == beklenen_drive,
            f"drive={disk['drive']!r}, beklenen={beklenen_drive!r}",
        )
        kontrol("disk_info total > 0", total > 0, f"{fmt_bytes(total)}")
        kontrol(
            "disk_info used + free == total",
            used + free == total,
            f"{used} + {free} = {used + free}, total={total}",
        )
        kontrol("disk_info 0 <= pct <= 100", 0 <= disk["pct"] <= 100, f"pct={disk['pct']}")
        if total > 0:
            kontrol(
                "disk_info pct == round(used/total*100)",
                disk["pct"] == round(used * 100 / total),
                f"pct={disk['pct']}",
            )
        print(f"     Disk {disk['drive']}: {fmt_bytes(used)} / {fmt_bytes(total)} (%{disk['pct']}), boş {fmt_bytes(free)}")
    diske_ozel = disk_info(beklenen_drive + "\\")
    kontrol(
        "disk_info('C:\\\\') aynı sürücüyü döndü",
        isinstance(diske_ozel, dict) and diske_ozel.get("drive") == beklenen_drive,
        repr(diske_ozel),
    )
    try:
        hatali_disk = disk_info("\x00")
    except Exception as exc:  # hata durumunda None bekleniyor
        hatali_disk = f"istisna: {exc!r}"
    kontrol("disk_info geçersiz yol -> None (istisna yok)", hatali_disk is None, repr(hatali_disk))

    # --- Çalışma süresi -----------------------------------------------------
    up = uptime()
    kontrol("uptime() float döndü", isinstance(up, float), repr(up))
    if isinstance(up, float):
        kontrol("uptime() > 0", up > 0, f"{up:.2f} sn")
        kontrol(
            "uptime() sonlu ve makul (< 10 yıl)",
            math.isfinite(up) and up < 10 * 365 * 86400,
            fmt_duration(up),
        )
        print(f"     Çalışma süresi: {fmt_duration(up)} ({up:.1f} sn)")

    # --- Süreç sayısı -------------------------------------------------------
    surec = process_count()
    kontrol("process_count() int döndü", type(surec) is int, repr(surec))
    if type(surec) is int:
        kontrol("process_count() > 0", surec > 0, str(surec))
        kontrol("process_count() makul (< 100000)", surec < 100000, str(surec))
        print(f"     Süreç sayısı: {surec}")

    # --- Arayüz tablosu -----------------------------------------------------
    ham_satirlar = _read_if_table()
    kontrol("_read_if_table() liste döndü", isinstance(ham_satirlar, list), repr(ham_satirlar)[:80])
    if isinstance(ham_satirlar, list):
        kontrol(
            "_read_if_table satırları (index, in, out) int üçlüsü",
            all(isinstance(s, tuple) and len(s) == 3 and all(type(v) is int for v in s) for s in ham_satirlar),
            f"{len(ham_satirlar)} açık arayüz",
        )
        kontrol(
            "_read_if_table sayaçları DWORD aralığında",
            all(0 <= s[1] < _DWORD_MOD and 0 <= s[2] < _DWORD_MOD for s in ham_satirlar),
        )
        kontrol(
            "_read_if_table arayüz indeksleri tekil (filtre katmanı yok)",
            len({s[0] for s in ham_satirlar}) == len(ham_satirlar),
            f"{len(ham_satirlar)} satır",
        )

    # --- NetMeter -----------------------------------------------------------
    nm = NetMeter()
    ilk = nm.sample()
    kontrol("NetMeter ilk örnek (0.0, 0.0)", isinstance(ilk, tuple) and ilk == (0.0, 0.0), repr(ilk))
    time.sleep(0.5)
    ikinci = nm.sample()
    kontrol(
        "NetMeter ikinci örnek (float, float) ikilisi",
        isinstance(ikinci, tuple) and len(ikinci) == 2 and all(type(x) is float for x in ikinci),
        repr(ikinci),
    )
    if isinstance(ikinci, tuple) and len(ikinci) == 2:
        indirme, yukleme = ikinci
        kontrol("NetMeter hızları sonlu", math.isfinite(indirme) and math.isfinite(yukleme), repr(ikinci))
        kontrol(
            "NetMeter hızları negatif değil",
            indirme >= 0 and yukleme >= 0,
            f"indirme={fmt_speed(indirme)}, yükleme={fmt_speed(yukleme)}",
        )
        print(f"     Ağ: indirme {fmt_speed(indirme)}, yükleme {fmt_speed(yukleme)}")

    # dt < 0.05 koruması: hemen ardından gelen örnek önceki hızı aynen korumalı.
    nm_hizli = NetMeter()
    nm_hizli._prev = {}
    nm_hizli._prev_time = time.monotonic()
    nm_hizli._last = (123.0, 456.0)
    hizli = nm_hizli.sample()
    kontrol("NetMeter dt < 0.05 -> önceki hız korunur", hizli == (123.0, 456.0), repr(hizli))

    # 32 bit sayaç sarmalanması.
    kontrol("_counter_delta normal artış", _counter_delta(1500, 1000) == 500)
    kontrol("_counter_delta sıfır fark", _counter_delta(42, 42) == 0)
    kontrol("_counter_delta 32-bit sarma", _counter_delta(100, _DWORD_MOD - 100) == 200)

    eski_okuyucu = _read_if_table
    try:
        _read_if_table = lambda: [(7, 1000, 2000)]
        nm_sarma = NetMeter()
        nm_sarma._prev = {7: (_DWORD_MOD - 100, 1000)}
        nm_sarma._prev_time = time.monotonic() - 1.0
        sarma_sonucu = nm_sarma.sample()
    finally:
        _read_if_table = eski_okuyucu
    kontrol(
        "NetMeter 32-bit sayaç sarmasını hıza yansıtır (indirme ~1100, yükleme ~1000 B/s)",
        isinstance(sarma_sonucu, tuple)
        and len(sarma_sonucu) == 2
        and 1000.0 <= sarma_sonucu[0] <= 1100.0
        and 900.0 <= sarma_sonucu[1] <= 1000.0,
        repr(sarma_sonucu),
    )

    try:
        _read_if_table = lambda: None
        nm_hata = NetMeter()
        hata_sonucu = nm_hata.sample()
    finally:
        _read_if_table = eski_okuyucu
    kontrol("NetMeter GetIfTable hatası -> None", hata_sonucu is None, repr(hata_sonucu))

    # --- Özet ---------------------------------------------------------------
    if hatalar:
        print(f"\nSONUÇ: {len(hatalar)} test başarısız ({toplam} testten).")
        for ad in hatalar:
            print(f"  - {ad}")
        return 1
    print(f"\nSONUÇ: Tüm testler geçti ({toplam}/{toplam}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(_self_test())
