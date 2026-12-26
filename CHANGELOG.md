# Sürüm Notları

DuckDock'un önemli değişiklikleri bu dosyada tutulur. Sürümler `MAJOR.MINOR.PATCH` biçimini izler; tarihler ISO 8601 (YYYY-AA-GG) düzenindedir. En yeni sürüm en üsttedir.

## [1.4.0] - 2026-12-27

**Faz 0 — Temizlik, günlükleme ve belgeleme**

### Kaldırılanlar

- **Sayaç / Pomodoro:** Çentikteki Sayaç sekmesi, zamanlayıcı akışı ve ilgili ayarlar kaldırıldı. Çentikte artık sekiz sekme var: Müzik, Sistem, Görevler, Su, Namaz, Hava, Raf, Takvim.
- **Sor / yapay zekâ:** Çentikteki Sor sekmesi, AI komut kutusu, `ai_api_key` ayarı ve harici AI çağrıları kaldırıldı.
- **Odak istatistiği:** Odak takibine ve istatistiklerine ait kod ve ayar izleri (`focus`) temizlendi.
- Kaldırılan özelliklerin eski ayar anahtarları (`ai_api_key`, `focus`), ayarlar yüklenirken sessizce atılır. Mevcut `settings.json` dosyaları bu anahtarlar yüzünden bozulmaz.

### Eklenenler

- **`ducklog.py`:** PySide6 bağımlılığı olmayan, dönen dosya günlüğü. Varsayılan olarak `%LOCALAPPDATA%\DuckDock\logs\duckdock.log` dosyasına yazar; dosya 512 KB'da bir döner ve 2 yedek tutulur. Günlük yolu yazılamıyorsa sırasıyla `%APPDATA%` ve geçici klasör denenir; günlük kurulamazsa uygulama çalışmaya devam eder.
- **Global hata yakalayıcı:** `sys.excepthook` ve `threading.excepthook` bağlanır; ana iş parçacığında ya da arka plan iş parçacıklarında yakalanmayan hatalar traceback'iyle günlüğe yazılır.
- **Ayarlar > Tanılama:** DuckDock, Python ve Windows sürüm bilgileri; ayar, yedek ve günlük dosyası yolları; son ~80 günlük satırını gösteren salt okunur alan. **Yenile**, **Panoya kopyala** ve **Log klasörünü aç** düğmeleri eklendi.
- **Dokümantasyon:** `README.md` (kurulum, özellikler, ayarlar, sorun giderme, gizlilik, yol haritası) ve bu `CHANGELOG.md` dosyası eklendi.

### Değişenler

- **Atomik ayar kaydı ve yedek:** Ayarlar önce `settings.json.tmp` dosyasına yazılır, mevcut `settings.json` aynı klasörde `settings.json.bak` olarak yedeklenir, ardından `os.replace` ile atomik olarak değiştirilir. Yazma sırasında yarım kalmış JSON oluşmaz.
- **Ayarlardan kurtarma:** `settings.json` yoksa veya bozuksa `load_cfg()` artık `settings.json.bak` dosyasından yüklemeyi dener ve durumu günlüğe yazar.
- **Sürüm uyumu:** Sürüm 1.4.0'a yükseltildi; `duckdock.py` içindeki `APP_VERSION` ile `installer.iss` içindeki varsayılan `MyAppVersion` hizalandı. `build.bat` sürümü `get_version.py` üzerinden okumaya devam ediyor.
- **Hata görünürlüğü:** Ayar okuma/yazma ve raf dosyası açma gibi noktalardaki hatalar artık `ducklog` üzerinden günlüğe yazılır; sessizce yutulmaz.

### Düzeltilenler

- **Raf eylemleri:** Raf satırına tıklamak dosyayı açar, `✕` dosyayı raftan kaldırır, **+ Rafa dosya ekle** düğmesi dosya seçiciyi açar. Kaldırma işlemi özgün dosyayı silmez.
- **Bozuk ayar dosyası:** Geçersiz `settings.json` karşısında sessizce varsayılanlara dönmek yerine son iyi yedek (`settings.json.bak`) denenir.

## [1.3.0] - 2026-12-26

**Çentik modu, sözlü medya ve alt dock**

### Eklenenler

- **Çentik modu:** Ekranın üst ortasında boşta kompakt bir hap (gözler, saat ve çalan şarkının notu); üzerine gelince ya da tıklayınca açılan panel; dışarı tıklayınca kapanma; `Ctrl+Alt+N` ile sabitleme. Gözler imleci izler ve göz kırpar.
- **Çentik sekmeleri:** Müzik, Sistem, Görevler, Su, Namaz, Hava, Raf ve Takvim sekmeleri.
- **Müzik ve şarkı sözleri:** Kapak, başlık/sanatçı, önceki / oynat-duraklat / sonraki düğmeleri, ses kaydırıcısı ve LRCLIB'den eşzamanlı şarkı sözleri.
- **Ekolayzır:** Hoparlör çıkışını PyAudioWPatch ile ölçen, sessizken kapanan frekans çubukları.
- **Raf:** Dosyaları sürükle-bırak ile rafa ekleme.
- **Hava ve namaz:** Open-Meteo'dan anlık durum ve günlük tahmin; Aladhan'dan namaz vakitleri ve sonraki vakit için geri sayım.
- **Masaüstü widget'ı:** Saat, hava durumu, sonraki namaz vakti ve su sayacını gösteren sürüklenebilir kart.
- **Alt dock:** Çentik modunda ekranın altında macOS tarzı büyüyen ikonlar, çalışan pencere göstergeleri, hızlı düğmeler, medya kartı ve görev çubuğu davranışı.

### Değişenler

- Varsayılan arayüz çentik modu oldu; klasik üst dock modu **Ayarlar > Davranış > Çentik Modu** üzerinden kullanılabilir kaldı.
- Çentik modu için alt dock, masaüstü widget'ı ve Notch Gözleri ayarları eklendi.

---

Daha eski sürümlerin ayrıntıları için depodaki git geçmişine bakabilirsiniz.
