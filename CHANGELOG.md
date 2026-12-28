# Sürüm Notları

DuckDock'un önemli değişiklikleri bu dosyada tutulur. Sürümler `MAJOR.MINOR.PATCH` biçimini izler; tarihler ISO 8601 (YYYY-AA-GG) düzenindedir. En yeni sürüm en üsttedir.

## [1.8.1] - 2026-12-28

**Bağımsız 2. görev çubuğu, Alt Dock düzeltmesi ve ekran görüntüleri**

- **Bağımsız 2. görev çubuğu (modül çubuğu):** `module_bar` açıkken Alt Dock kapalı olsa da ekranın altına ortalanıp tek başına görünür (Windows görev çubuğu görünürse onun üstüne). Klasik `dock` modunda da görünür; `module_bar` kapatılınca gizlenir. `Ayarlar > Çentik` açıklaması "İsteğe bağlı ve tek başına kullanılabilir..." olarak güncellendi.
- **Alt Dock düzeltmesi:** Alt Dock kapatıldığında alt dock artık gerçekten gizleniyor.
- **README:** "Ekran Görüntüleri" bölümü `assets/screenshots/` görselleriyle yenilendi (hero, görev çubuğu, 2. görev çubuğu ve 8 sekme).
- **Sürüm:** `APP_VERSION` ve `installer.iss` 1.8.1'e yükseltildi.

## [1.8.0] - 2026-12-27

**DuckDock görev çubuğu: Windows görev çubuğunun yerine geçen tam genişlik bar**

### Eklenenler

- **Görev çubuğu modu (`taskbar_replace`, varsayılan `True`):** Çentik modu ve Alt Dock açıkken alt dock, ekranın en altına yapışık tam ekran genişliğinde bir görev çubuğuna dönüşür. Solda hızlı düğmeler (Başlat, Ara, Görev Görünümü, Bildirimler), sabitlenmiş uygulamalar, açık pencereler ve ayarlar (çark); sağda CPU/RAM blokları ile saat/tarih bulunur.
- **CPU/RAM blokları:** Renkli nokta + `CPU`/`RAM` etiketi, büyük `%NN` değeri, durum sözcüğü (`Rahat` <35, `Orta` <65, `Meşgul` <85, `Yüksek` ≥85), ince dolgu çubuğu ve 8 karelik gösterge. CPU `#38bdf8`, RAM `#a78bfa`; `Ayarlar > Bilgi ve Medya`'daki CPU/RAM anahtarlarına uyar.
- **Windows entegrasyonu:** Windows görev çubuğu (`Shell_TrayWnd` ve ikincil `Shell_SecondaryTrayWnd`) `ShowWindow(SW_HIDE)` ile gizlenir; `SPI_SETWORKAREA` ile çalışma alanı bar yüksekliği kadar (varsayılan 60 px) kısaltılır. Gizleme durumu saniyede bir tazelenir; Explorer görev çubuğunu geri açarsa yeniden gizlenir.
- **Geri getirme:** `Ayarlar > Çentik > Windows görev çubuğu yerine geç` kapatılınca, çentik/dock modu değişince veya uygulama kapanınca Windows görev çubuğu ve çalışma alanı geri gelir; açılışta önceki oturumdan gizli kalmışsa geri gösterilir.
- **Görünüm ve hata durumu:** Görev çubuğu modunda büyütme animasyonu ve ad etiketleri kapalıdır; pencere tam bar yüksekliğindedir, opaklık en az ~%92'dir. Sabitlenmiş öğe yukarı sürüklenerek kaldırılabilir. Gizleme başarısız olursa Tanılama günlüğüne "Windows görev çubuğu gizlenemedi; DuckDock'u yönetici olarak çalıştırmayı deneyin." uyarısı yazılır.

### Değişenler

- **Modül çubuğu → 2. görev çubuğu (modül çubuğu):** Alt dock üstündeki 620×82 px'lik şerit artık bu adla anılıyor; `Ayarlar > Çentik > 2. görev çubuğu (modül çubuğu)` anahtarıyla isteğe bağlı (varsayılan açık).
- `DEFAULTS` sözlüğüne `taskbar_replace` (`True`) eklendi.
- **Sürüm:** `APP_VERSION` ve `installer.iss` 1.8.0'a yükseltildi.

## [1.7.0] - 2026-12-27

**Modül çubuğu: dock üstünde saat, müzik, pil ve CPU/RAM şeridi**

### Eklenenler

- **Modül çubuğu:** Çentik modunda alt dock açıkken dock'un hemen üstünde ortalanmış 620×82 px'lik yuvarlak şerit. İçinde 3×3 nokta simgesi + `+` düğmesi, noktalı piksel saat (`HH:mm`), müzik modülü (kapak, başlık/sanatçı, önceki / oynat-duraklat / sonraki), pil halkası (yüzde; şarjdayken `⚡`, pil yoksa `–`) ve CPU/RAM blokları (yüzde, `Rahat`/`Orta`/`Meşgul`/`Yüksek`, ince çubuk, 8 karelik dolgu) bulunur. Yalnızca çentik modunda ve Alt Dock açıkken görünür; dock modunda gizlenir.
- **`+` ile sıra değiştirme:** Her tıklama üç düzeni döndürür: `[Müzik · Pil · CPU/RAM]` → `[CPU/RAM · Müzik · Pil]` → `[Pil · CPU/RAM · Müzik]`. Seçilen sıra `module_layout` ayarında kalıcı tutulur; müzik düğmeleri tıklanabilir.
- **Ayar anahtarları:** `Ayarlar > Çentik > Modül çubuğu` anahtarı (`module_bar`) eklendi; kapatınca çubuk gizlenir. `DEFAULTS` sözlüğüne `module_bar` (`True`) ve `module_layout` (`0`) eklendi.
- **Sürüm:** `APP_VERSION` ve `installer.iss` 1.7.0'a yükseltildi.

## [1.6.0] - 2026-12-27

**Ana Sayfa panosu, yenilenen Namaz ve Hava sayfaları**

### Eklenenler

- **Ana Sayfa sekmesi (`home`):** Çentiğin yeni varsayılan sayfası; dört modülü yan yana gösterir:
  - **Müzik mini kartı:** Kapak, başlık/sanatçı, önceki / oynat-duraklat / sonraki (tıklanabilir).
  - **Hafta şeridi:** İçinde bulunulan haftanın 7 günü (`Pt`–`Pz`); bugün vurgulanır. Altında "Sonraki vakit" (ad + saat) ve "X sa Y dk kaldı" geri sayımı yer alır.
  - **Hava mini kartı:** İkon, sıcaklık, durum ve şehir.
  - **Su halkası:** Yüzde halkası, "n / hedef bardak" ve "+1 bardak" düğmesi.
  - Bloklara tıklamak ilgili sekmeye gider (müzik, hava, takvim, su); oynat düğmeleri çalışır.
- **Yenilenen Namaz sayfası:** Solda ilerleme yaylı halka (içinde sonraki vakit adı + saati), ortada büyük vakit adı, "HH:MM:SS kaldı" geri sayımı, ilerleme çubuğu ve "önceki → sonraki" satırı; sağda Konum + şehir; altta 6 vakit çipi (İmsak…Yatsı), sıradaki vakit vurgulu.
- **Yenilenen Hava sayfası:** Solda haftanın min–maks aralığına göre gradyan yay çizen sıcaklık halkası (içinde sıcaklık + durum, altında "şehir · hissedilen X°"); sağda 4 günlük liste (Bugün/Yarın/Pzt…, ikon, en düşük, gradyanlı aralık barı, en yüksek). Open-Meteo'dan `apparent_temperature` (hissedilen sıcaklık) da alınıyor; yağmur/kar/şimşek efektleri korunuyor.

### Değişenler

- Çentikte artık 8 sekme var: **Ana Sayfa**, Müzik, Sistem, Su, Namaz, Hava, Raf, Takvim. Varsayılan açılış sayfası **Ana Sayfa** oldu.
- **Ayarlar > Çentik** sayfasındaki not "Ana Sayfa ve Müzik her zaman görünür" olarak güncellendi; `OPTIONAL` sekme listesi değişmedi (Sistem, Su, Namaz, Hava, Raf, Takvim).
- **Sürüm:** `APP_VERSION` ve `installer.iss` 1.6.0'a yükseltildi.

## [1.5.1] - 2026-12-27

**Görevler sekmesi kaldırıldı; takvim ve ses denetimi yenilendi**

### Kaldırılanlar

- **Görevler sekmesi:** Çentikten Görevler sekmesi ve görev ekleme/tamamlama/silme akışı kaldırıldı. Çentikte artık yedi sekme var: Müzik, Sistem, Su, Namaz, Hava, Raf, Takvim.
- **Görev hatırlatıcısı:** `14:30 Toplantı` biçimindeki görevlerin hatırlatılması kaldırıldı; su ve namaz hatırlatıcıları korunuyor.
- **`tasks` ayar anahtarı:** Eski `settings.json` dosyalarındaki `tasks` kaydı yüklenirken temizleniyor.

### Değişenler

- **İnteraktif takvim:** `‹` / `›` oklarıyla ay ileri/geri gidilebiliyor (iki ay yan yana); bir güne tıklayınca seçiliyor (mavi dolgu), bugün halkayla işaretli. Alt satırda `Seçili: 27 Aralık 2026, Pazar` bilgisi ve **Bugün** düğmesi var.
- **Ses hapı:** Müzik sekmesindeki ses denetimi kompakt, yuvarlatılmış bir hap oldu: hoparlör simgesi + kısa kaydırıcı (~118 px) + `%` değeri. Hoparlör simgesine tıklamak sessize alır/açar; hap üzerinde fare tekerleği sesi %5'lik adımlarla değiştirir; imleç el şeklinde görünür.
- **Sürüm:** `APP_VERSION` ve `installer.iss` 1.5.1'e yükseltildi.

## [1.5.0] - 2026-12-27

**Özellik turu: hava efektleri, zengin sistem ekranı, tek ayar merkezi, genie animasyonu**

### Eklenenler

- **Hava efektleri (`duckweather.py`):** Çentik > Hava sekmesindeki ana kart artık gökyüzü durumuna göre canlı: Yağmurlu (eğik yağmur), Sağanak (yoğun yağmur + sıçrama), Fırtına (şimşek çakması + yağmur), Karlı (kar taneleri), Sisli (sis şeritleri), Bulutlu (kayan bulutlar), Açık (güneş parıltısı). Kart gradyanı da duruma göre değişiyor; `weather_style()` gradyanı, `paint_weather_effect()` animasyonu üretir. Animasyon yalnızca Hava sekmesi açıkken çalışır.
- **Zengin Sistem ekranı (`ducksys.py`):** Dört halka (CPU, RAM, Sıcaklık, Fan) ve 2 satır × 4 döşeme: Disk (kullanım % + boş alan), Bellek (kullanılan/toplam), Çalışma süresi, Süreç sayısı, Ağ (↓ indirme, ↑ yükleme hızı), Pil, Ses, Çekirdek/iş parçacığı sayısı. Ağ hızı `ctypes` + `GetIfTable` (iphlpapi) ile ölçülür; bellek, disk, çalışma süresi ve süreç sayısı da bu modülden gelir. `ducksys.py` PySide6 bağımlılığı olmadan çalışır.
- **Tek ayar merkezi:** Ayarlar penceresi sekiz sayfaya ayrıldı: Öğeler, Görünüm, Çentik, Dock, Hatırlatıcılar, Bilgi ve Medya, Tanılama, Hakkında.
  - Yeni **Çentik** sayfası: Çentik Modu, Alt Dock, Masaüstü Widget'ı, Notch Gözleri, Üzerine gelince aç, şehir ve Çentikte görünen sekmeler (Sistem, Su, Namaz, Hava, Raf, Takvim).
  - Yeni **Hatırlatıcılar** sayfası: günlük su hedefi, su hatırlatma aralığı (0 = kapalı), namaz vakti uyarısı, tam ekran uygulamalarda gizlen.
  - `Ctrl+Shift+Space` komut paneli artık yalnızca **Notlar** ve **Pano** sekmelerinden oluşuyor; hatırlatıcı, şehir ve sekme ayarları Ayarlar penceresine taşındı.
- **Genie animasyonu (`duckfx.py`):** Küçültme, geri yükleme ve kapatmada macOS tarzı genie (dilimli huni) efekti. `GenieGhost`, pencere görüntüsünü yatay dilimlerle dock ikonuna doğru daraltır; geri yüklemede aynı hareketin tersi oynatılır. Küçültmede dock ikonu ayrıca zıplar.

### Değişenler

- **Tüm ayarlar `DEFAULTS` içinde:** `hidden_tabs`, `water_goal`, `remind_water`, `remind_prayer`, `hide_fullscreen`, `desktop_widget`, `notch_dock`, `note`, `water`, `prayer_cache` ve `widget_pos` varsayılan değerleriyle eklendi. Ölü `cfg_version` anahtarı yüklenirken temizleniyor; `hidden_tabs` içindeki kaldırılmış sekme izleri de ayıklanıyor.
- **Ayarlar penceresi:** Eski "Davranış" sayfası "Dock" olarak sadeleştirildi; çentik ve hatırlatıcı ayarları kendi sayfalarına ayrıldı. Su hedefi, hatırlatma aralıkları ve tam ekran gizlenme artık `Ayarlar > Hatırlatıcılar` sayfasında.
- **Sürüm:** `APP_VERSION` 1.5.0'a yükseltildi.
- **Dokümantasyon:** README ve CHANGELOG 1.5.0 özellikleriyle güncellendi.

### Düzeltilenler

- **`apply_tabs`:** 1.4.0 sonrasında gizlenen sekme seçiliyken geçersiz `"media"` sayfasına düşülmesi düzeltildi; artık ilk görünür sekme seçiliyor.
- **Raf:** Raf tıklamaları (dosyayı açma, raftan kaldırma, dosya ekleme) düzeltildi.
- **Ayar penceresi:** Yeni sayfalarla ilgili artık kod ve sinyal bağlantıları temizlendi.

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
