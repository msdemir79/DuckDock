# DuckDock

<p align="center">
  <img src="assets/icon_main.png" width="120" alt="DuckDock simgesi">
</p>

<p align="center">
  <strong>Windows 10/11 için üst çentik + macOS tarzı dock.</strong><br>
  Sürüm 1.8.1 · PySide6 · Tek geliştirici: <a href="https://github.com/msdemir79">msdemir79</a> · Depo: <a href="https://github.com/msdemir79/DuckDock">msdemir79/DuckDock</a>
</p>

DuckDock, ekranın üst ortasında duran üst çentiği macOS tarzı bir alt dock ile birleştiren PySide6 tabanlı bir Windows 10/11 uygulamasıdır. Boştayken ekranın üst ortasında yalnızca gözleri, saati ve çalan şarkının notunu gösteren kompakt bir hap olarak durur; üzerine gelince ya da tıklayınca sekmeli panele açılır. Alttaki dock'tan uygulamalarınızı başlatabilir, açık pencereleri görebilir; pencereleri genie animasyonuyla küçültüp geri yükleyebilirsiniz. Windows görev çubuğunun yerine geçen DuckDock görev çubuğu, Ana Sayfa panosu, canlı hava efektleri, ayrıntılı Sistem ekranı, 2. görev çubuğu (modül çubuğu), masaüstü widget'ı, hatırlatıcılar, `Ctrl+Shift+Space` not/pano paneli ve sekiz sayfalık tek ayar merkezi günlük kullanımı tamamlar.

Hesap, abonelik ya da bulut senkronizasyonu gerekmez. Ayar, not ve raf bilgileri bilgisayarınızda kalır; yalnızca şarkı sözleri, hava durumu, namaz vakitleri ve güncelleme denetimi için internet kullanılır (bkz. [Gizlilik](#gizlilik)).

## İçindekiler

- [Özellikler](#özellikler)
- [Ekran Görüntüleri](#ekran-görüntüleri)
- [Kısayollar](#kısayollar)
- [Kurulum](#kurulum)
- [Ayarlar ve Veriler](#ayarlar-ve-veriler)
- [Proje Yapısı](#proje-yapısı)
- [Derleme](#derleme)
- [Sorun Giderme](#sorun-giderme)
- [Gizlilik](#gizlilik)
- [Katkı](#katkı)
- [Yol Haritası](#yol-haritası)

## Özellikler

### Üst çentik

- **Boşta kompakt hap:** Ekranın üst ortasında gözler, saat ve çalan şarkının notu görünür.
- **Açılan panel:** Hapın üzerine gelmek ya da tıklamak paneli açar. Sabit değilken dışarı tıklamak veya imleci bir süre dışarıda bırakmak çentiği yeniden toplar. **Ayarlar > Çentik > Üzerine gelince aç** kapatılırsa çentik yalnızca tıklayınca açılır.
- **Sabitleme:** `Ctrl+Alt+N` çentiği sabitler / sabiti kaldırır. Paneldeki sabitleme (raptiye) düğmesi de aynı işi yapar; sistem tepsisi menüsündeki **Notch'u Aç** ise çentiği sabitlenmiş olarak açar.
- **Gözler:** Boştaki gözler imleci izler ve rastgele aralıklarla göz kırpar. **Ayarlar > Çentik > Notch Gözleri** ile kapatılabilir.
- **Sekmeler:** Panelin üstünde sekiz sekme bulunur; varsayılan sayfa **Ana Sayfa**'dır. Aşağıdaki tabloda özetlenmiştir.

### Çentik sekmeleri

Sistem, Su, Namaz, Hava, Raf ve Takvim sekmeleri **Ayarlar > Çentik > Çentikte görünen sekmeler** onay kutularıyla gizlenebilir. **Ana Sayfa** ve **Müzik** her zaman görünür kalır.

| Sekme | Ne yapar? |
| --- | --- |
| **Ana Sayfa** | Dört modül yan yana: müzik mini kartı, hafta şeridi + sonraki vakit geri sayımı, hava mini kartı ve su halkası. Bloklara tıklamak ilgili sekmeye gider. |
| **Müzik** | Kapak, başlık/sanatçı, önceki / oynat-duraklat / sonraki düğmeleri, kompakt ses hapı (hoparlör simgesi + kaydırıcı + % değeri), eşzamanlı şarkı sözleri (LRCLIB) ve sessizken kapanan ekolayzır çubukları. |
| **Sistem** | Dört gösterge halkası (CPU, RAM, Sıcaklık, Fan) ve 2×4 bilgi döşemesi: Disk, Bellek, Çalışma süresi, Süreç, Ağ, Pil, Ses, Çekirdek. Ayrıntılar aşağıda. |
| **Su** | Günlük bardak sayacı ve hedefi; `+1 bardak` ve `Geri al` düğmeleri. |
| **Namaz** | Solda ilerleme halkası, ortada büyük vakit adı ve `HH:MM:SS kaldı` geri sayımı, sağda Konum + şehir, altta 6 vakit çipi. |
| **Hava** | Solda haftalık aralığa göre sıcaklık halkası ve `şehir · hissedilen X°`; sağda 4 günlük tahmin listesi. Canlı hava efektleri korunuyor. |
| **Raf** | Dosyaları sürükle-bırak ya da dosya seçiciyle ekleme; satıra tıklayınca açma, `✕` ile raftan kaldırma. |
| **Takvim** | İki ay yan yana; `‹` / `›` oklarıyla ay geçişi, güne tıklayarak seçim, bugün işareti ve **Bugün** düğmesi. |

#### Ana Sayfa (varsayılan)

Çentik açıldığında ilk görünen sayfa Ana Sayfa'dır. Dört modülü yan yana gösterir:

- **Müzik mini kartı:** Kapak, başlık/sanatçı ve önceki / oynat-duraklat / sonraki düğmeleri. Düğmeler tıklanabilir; kartın geri kalanına tıklamak Müzik sekmesine gider.
- **Hafta şeridi:** İçinde bulunulan haftanın 7 günü (`Pt`–`Pz`); bugün vurgulanır. Altında **Sonraki vakit** (vakit adı + saati) ve `X sa Y dk kaldı` biçiminde geri sayım yer alır. Şeride tıklamak Takvim sekmesine gider.
- **Hava mini kartı:** Hava ikonu, sıcaklık, gökyüzü durumu ve şehir. Tıklamak Hava sekmesine gider.
- **Su halkası:** Yüzde halkası, `n / hedef bardak` bilgisi ve `+1 bardak` düğmesi. Halkanın geri kalanına tıklamak Su sekmesine gider; `+1 bardak` doğrudan su ekler.

Hava veya namaz verisi henüz gelmediyse ilgili blok yükleniyor durumunu gösterir.

#### Müzik, şarkı sözleri ve ekolayzır

- **Medya kaynağı:** Çalan şarkı bilgisi Windows medya denetimlerinden (SMTC) okunur; Spotify, tarayıcılar ve VLC gibi medya bilgisi yayınlayan uygulamalarla çalışır. `winrt-*` paketleri gereklidir.
- **Müzik sekmesi:** Kapak, başlık/sanatçı, önceki / oynat-duraklat / sonraki düğmeleri ve kompakt ses hapı.
- **Ses hapı:** Kompakt, yuvarlatılmış bir hap içinde hoparlör simgesi, ~118 px'lik kısa kaydırıcı ve ses yüzdesi (`%NN`; sessizken `Sessiz`) bulunur. Hoparlör simgesine tıklamak sesi kapatır/açar; hap üzerindeyken fare tekerleği sesi %5'lik adımlarla değiştirir. Hapın üzerine gelince imleç el şeklinde görünür.
- **Eşzamanlı sözler:** Parça adı ve sanatçı LRCLIB'de aranır; zaman damgalı sözler çalan konuma göre gösterilir.
- **Ekolayzır:** Hoparlör çıkışı PyAudioWPatch ile dinlenir ve frekans bantları çizilir. Çubuklar ses kesilince kapanır; `PyAudioWPatch` kurulu değilse genel ses seviyesine göre hareket eder. Ses kaydedilmez, yalnızca ölçülür.

#### Sistem ekranı

Sistem sekmesi iki bölümden oluşur. Disk, bellek, çalışma süresi, süreç sayısı ve ağ hızı `ducksys.py` ile; CPU/RAM, sıcaklık ve fan ise mevcut yerel sensör okuyucularıyla toplanır.

**Dört gösterge halkası:** CPU (%), RAM (%), Sıcaklık (°C) ve Fan hızı. Veri yoksa halkanın ortasında `–` görünür.

**İki satır × dört döşeme:**

| Döşeme | Gösterilen |
| --- | --- |
| **Disk** | Sistem sürücüsünün kullanım yüzdesi ve boş alanı (ör. `%62 · 120 GB boş`). |
| **Bellek** | Kullanılan / toplam fiziksel bellek. |
| **Çalışma süresi** | Sistemin açık kaldığı süre. |
| **Süreç** | Çalışan süreç sayısı. |
| **Ağ** | `↓` indirme ve `↑` yükleme hızı; `GetIfTable` ile toplam arayüz hızı. |
| **Pil** | Doluluk yüzdesi ve şarj durumu (`⚡`); pil yoksa `Pil yok`. |
| **Ses** | Ses düzeyi yüzdesi veya `Sessiz`. |
| **Çekirdek** | Mantıksal işlemci (iş parçacığı) sayısı. |

- Bellek (`GlobalMemoryStatusEx`), disk, çalışma süresi (`GetTickCount64`), süreç sayısı (`EnumProcesses`) ve ağ hızı (`GetIfTable`) ölçümleri `ducksys.py` içindedir; ek paket gerektirmez.
- Sıcaklık ve fan sensörleri için [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) önerilir; LHM yoksa sıcaklık için ACPI yedeği denenir, veri yoksa ilgili değer `–` kalır.

#### Namaz

Namaz sekmesi Aladhan'dan alınan günlük vakitleri tek bakışta gösterir:

- **Solda ilerleme halkası:** Bir önceki vakit ile sonraki vakit arasındaki ilerlemeyi yay olarak gösterir; halkanın içinde sonraki vaktin adı ve saati yazar.
- **Ortada:** Büyük punto ile sonraki vakit adı, `HH:MM:SS kaldı` biçiminde canlı geri sayım, ilerleme çubuğu ve önceki → sonraki vakit satırı.
- **Sağda:** `Konum` başlığı ve ayarlardaki şehir adı.
- **Altta:** İmsak, Güneş, Öğle, İkindi, Akşam ve Yatsı çipleri; sıradaki vakit vurgulanır.

Vakit yaklaşınca hatırlatma süresi **Ayarlar > Hatırlatıcılar**'dan ayarlanır (varsayılan 10 dakika; `0` kapalı).

#### Hava durumu ve canlı efektler

Hava sekmesi iki bölümden oluşur:

- **Sıcaklık kartı (sol):** Haftanın en düşük–en yüksek sıcaklık aralığına göre gradyan yay çizen sıcaklık halkası; içinde anlık sıcaklık ve gökyüzü durumu, altında `şehir · hissedilen X°` yazar. Hissedilen sıcaklık Open-Meteo'dan `apparent_temperature` alanıyla gelir.
- **4 günlük tahmin listesi (sağ):** Her satırda gün etiketi (`Bugün`, `Yarın`, `Pzt`…), hava ikonu, en düşük sıcaklık, aralık barı ve en yüksek sıcaklık bulunur. Aralık barı, günün sıcaklık aralığını haftanın min–maks değerlerine göre konumlandırır ve yeşilden turuncuya gradyan kullanır.

Sıcaklık kartının zemini gökyüzü durumuna göre değişen bir gradyan ve canlı hava efekti kullanır. Efektler `duckweather.py` tarafından çizilir; animasyon yalnızca Hava sekmesi açıkken çalışır.

| Gökyüzü | Efekt |
| --- | --- |
| **Yağmurlu** | Eğik yağmur damlaları |
| **Sağanak** | Yoğun yağmur ve sıçramalar |
| **Fırtına** | Şimşek çakması, yağmur ve sıçramalar |
| **Karlı** | Kar taneleri |
| **Sisli** | Sis şeritleri |
| **Bulutlu** | Kayan bulutlar |
| **Açık** | Güneş parıltısı |

Kartın gradyanı da duruma göre değişir (ör. Açık'ta parlak mavi, Fırtına'da koyu lacivert). Sağdaki 4 günlük liste statik hava simgeleri kullanır.

#### Su, raf ve takvim

- **Su:** Günlük bardak sayacı gece yarısı sıfırlanır; hedef **Ayarlar > Hatırlatıcılar**'dan 1–16 bardak arasında ayarlanır (varsayılan 8).
- **Raf:** Dosyaları çentik panelinin üzerine sürükleyip bırakabilir ya da `+ Rafa dosya ekle` ile seçebilirsiniz. Satıra tıklamak dosyayı açar; `✕` yalnızca raf listesinden kaldırır, özgün dosyayı silmez. Raf dosyaların kopyasını tutmaz, yollarını saklar. Raf en fazla 5 dosya gösterir; daha fazlası için listeden dosya silmeniz gerekir.
- **Takvim:** Bu ay ve gelecek ay yan yana gösterilir. Üstteki `‹` / `›` okları iki aylık görünümü birer ay ileri/geri kaydırır. Bir güne tıklamak onu seçer; seçili gün mavi dolgulu daireyle gösterilir, bugün ise (seçili değilse) halkayla işaretlenir. Alt satırda `Seçili: 27 Aralık 2026, Pazar` biçiminde seçili tarih yazar; **Bugün** düğmesi görünümü ve seçimi bugüne döndürür.

### Alttaki dock ve klasik mod

Çentik modunda ekranın altında macOS tarzı bir dock yer alır. Varsayılan olarak **Windows görev çubuğu yerine geç** açıktır; bu durumda alt dock tam genişlikte bir görev çubuğuna dönüşür ve macOS tarzı dock davranışları yerine [Görev çubuğu modu](#görev-çubuğu-modu) geçerlidir. Aşağıdaki liste, ayar kapalıyken geçerli olan klasik alt dock görünümünü anlatır:

- Fareyle üzerine gelince büyüyen ikonlar ve uygulama adı etiketleri
- Çalışan pencereler için göstergeler; sabitlenmemiş açık pencereler de dock'ta görünür
- Hızlı işlemler: Başlat, Ara, Görev Görünümü, Bildirimler
- Çalan medya kartı; ses düzeyi ve aygıt paneli
- Görev çubuğu davranışı: simgeye tıklayınca pencereyi öne getirme veya simge durumuna küçültme
- Pencere küçültme, geri yükleme ve kapatmada genie animasyonu; küçültmede dock ikonu zıplar (bkz. [Genie animasyonu](#genie-animasyonu))

Dock'un hemen üstünde ayrıca **2. görev çubuğu (modül çubuğu)** yer alır; noktalı saat, müzik, pil ve CPU/RAM modüllerini gösterir. **Alt Dock kapalıyken de tek başına ekranın altında görünür**; Windows görev çubuğu görünürse onun üstüne ortalanır (bkz. [2. görev çubuğu (modül çubuğu)](#2-görev-çubuğu-modül-çubuğu)).

Dock, **Karolar + medya kartı** ya da **Klasik (düz ikonlar)** görünümünde kullanılabilir. Tema otomatik (Windows açık/koyu modu), açık, koyu veya özel renk olabilir. İkon boyutu, büyütme oranı, saydamlık, köşe yuvarlaklığı ve ad etiketleri **Ayarlar > Görünüm**'den değiştirilir. Dock'a uygulama, klasör veya hazır kabuk öğeleri (Bu Bilgisayar, Denetim Masası…) eklemek için **Ayarlar > Öğeler**'i ya da sistem tepsisi menüsündeki **Uygulama ekle… / Klasör ekle…** seçeneklerini kullanabilirsiniz. Otomatik gizleme, hızlı işlemler, çalışan pencereler, çark düğmesi ve güncelleme gibi dock davranışları **Ayarlar > Dock** sayfasındadır.

**Klasik dock modu:** Çentik Modu kapatıldığında DuckDock ekranın üstünde tek parça bir dock/üst bar olarak çalışır. Sistem tepsisi menüsündeki **Çentik Modu** anahtarı ya da **Ayarlar > Çentik > Çentik Modu** ile modlar arasında geçebilirsiniz. Alt dock, **Ayarlar > Çentik > Alt Dock** ile kapatılabilir; kapatıldığında alt dock gerçekten gizlenir. **2. görev çubuğu (modül çubuğu)** açıksa Alt Dock kapalıyken de tek başına ekranın altında görünmeye devam eder.

### Görev çubuğu modu

**Ayarlar > Çentik > Windows görev çubuğu yerine geç** açıkken (varsayılan) ve çentik modu ile Alt Dock açıkken alt dock, ekranın en altına yapışık tam ekran genişliğinde bir görev çubuğuna dönüşür ve Windows görev çubuğunun yerini alır.

- **Sol taraf:** Hızlı işlemler (Başlat, Ara, Görev Görünümü, Bildirimler), sabitlenmiş uygulamalar, açık pencereler ve ayarlar (çark) düğmesi.
- **Sağ taraf:** CPU ve RAM blokları ile saat/tarih. Bloklarda renkli nokta, `CPU`/`RAM` etiketi, büyük yüzde değeri, durum sözcüğü (`Rahat` <35, `Orta` <65, `Meşgul` <85, `Yüksek` ≥85), ince dolgu çubuğu ve 8 küçük kare gösterge bulunur. CPU camgöbeği (`#38bdf8`), RAM mor (`#a78bfa`) renktedir; bloklar **Ayarlar > Bilgi ve Medya**'daki CPU ve RAM görünürlük anahtarlarına uyar.
- **Windows entegrasyonu:** Windows görev çubuğu (ana ve ikincil ekranlar; `Shell_TrayWnd` / `Shell_SecondaryTrayWnd`) `ShowWindow(SW_HIDE)` ile gizlenir; `SPI_SETWORKAREA` ile birincil ekranın çalışma alanı bar yüksekliği kadar (varsayılan 60 px) kısaltılır. Böylece maksimize pencereler çubuğun altına girmez. Gizleme durumu saniyede bir tazelenir; Explorer görev çubuğunu geri açarsa yeniden gizlenir.
- **Görünüm:** Görev çubuğu modunda büyütme animasyonu ve ad etiketleri kapalıdır; pencere tam bar yüksekliğindedir ve çubuk opaklığı en az ~%92'dir. Sabitlenmiş bir öğe yukarı sürüklenip bırakılarak kaldırılabilir.
- **Geri getirme:** Ayar veya Alt Dock kapatıldığında, çentik/dock modu değiştiğinde veya DuckDock kapandığında Windows görev çubuğu ve çalışma alanı geri getirilir. Açılışta önceki oturumdan gizli kalmış bir görev çubuğu varsa geri gösterilir.
- **Gizlenemezse:** Örneğin yönetici izni yoksa Tanılama günlüğüne "Windows görev çubuğu gizlenemedi; DuckDock'u yönetici olarak çalıştırmayı deneyin." uyarısı yazılır.

**2. görev çubuğu (modül çubuğu)** bu modda alt dock'un hemen üstünde görünür. Alt Dock kapatıldığında görev çubuğu modu sona erer; 2. görev çubuğu açıksa **tek başına ekranın altında** (Windows görev çubuğu görünürse onun üstüne ortalanmış olarak) görünmeye devam eder. **Ayarlar > Çentik > 2. görev çubuğu (modül çubuğu)** anahtarıyla kapatılabilir (bkz. [2. görev çubuğu (modül çubuğu)](#2-görev-çubuğu-modül-çubuğu)).

### 2. görev çubuğu (modül çubuğu)

Ekranın ortasında 620×82 px'lik yuvarlatılmış bir şerittir. Alt dock açıkken onun hemen üstünde; **Alt Dock kapalıyken de tek başına ekranın altında** (Windows görev çubuğu görünürse onun üstüne ortalanmış olarak) görünür. Klasik **dock** modunda da görünür. **Ayarlar > Çentik > 2. görev çubuğu (modül çubuğu)** anahtarı açıkken gösterilir; kapatılınca gizlenir.

Soldan sağa içerik:

- **3×3 nokta simgesi ve + düğmesi:** Nokta simgesi dekoratiftir. Altındaki `+` düğmesi her tıklamada üç düzen arasında sırayı döndürür: `[Müzik · Pil · CPU/RAM]` → `[CPU/RAM · Müzik · Pil]` → `[Pil · CPU/RAM · Müzik]`. Seçilen sıra `module_layout` ayarında kalıcı olarak saklanır.
- **Noktalı piksel saat:** 3×5 nokta matrisli rakamlarla `HH:mm` biçiminde saati gösterir.
- **Müzik modülü:** Kapak, başlık/sanatçı ve önceki / oynat-duraklat / sonraki düğmeleri. Düğmeler tıklanabilir.
- **Pil halkası:** Doluluk yüzdesini halka olarak gösterir; şarjdayken `⚡` simgesi çıkar, pil yoksa `–` görünür.
- **CPU ve RAM blokları:** Yüzde değeri, durum sözcüğü (`Rahat`, `Orta`, `Meşgul`, `Yüksek`), ince bir çubuk ve 8 küçük kareden oluşan dolgu göstergesi.

Çubuğun sırası `module_layout` (0–2), açık/kapalı durumu `module_bar` ayarıyla `settings.json` içinde tutulur.

### Genie animasyonu

Dock üzerinden yapılan pencere işlemleri macOS tarzı genie (dilimli huni) efektiyle canlandırılır:

- **Küçültme:** Etkin pencerenin dock simgesine tıklanması, pencereyi yatay dilimlerle dock ikonuna doğru daralan bir huniye dönüştürerek küçültür; dock ikonu ayrıca zıplar.
- **Geri yükleme:** Küçültülmüş pencerenin simgesine tıklanınca aynı hareketin tersi oynatılır; pencere dock ikonundan büyüyerek açılır.
- **Kapatma:** Dock'ta pencere simgesine sağ tıklayıp **Pencereyi kapat** (ya da **Tüm pencereleri kapat**) seçildiğinde pencere genie efektiyle dock ikonuna çekilerek kapatılır.

Animasyon `duckfx.py` içindeki `GenieGhost` bileşeniyle çizilir; pencere görüntüsü alınamazsa işlem efektsiz uygulanır.

### Masaüstü widget'ı

Çentik modunda masaüstünde sürüklenebilir, yarı saydam bir bilgi kartı gösterilir:

- saat ve tarih,
- hava durumu,
- sonraki namaz vakti,
- günlük su sayacı.

Kartı sürükleyerek taşıyabilirsiniz; konumu hatırlanır. Sağ tıklamak kartı gizler; **Ayarlar > Çentik > Masaüstü Widget'ı** ile yeniden açabilirsiniz.

### Hatırlatıcılar ve tam ekran

- **Su hatırlatması:** Varsayılan olarak 60 dakikada bir "Su içme zamanı" bildirimi. **Ayarlar > Hatırlatıcılar > Su hatırlatma aralığı** ile değiştirilir; `0` kapalı demektir.
- **Namaz hatırlatması:** Sonraki vaktin öncesinde (varsayılan 10 dakika) bildirim. Süre **Ayarlar > Hatırlatıcılar > Namaz vaktine kadar uyar** ile değiştirilir; `0` kapalı demektir.
- Bildirimler ekranın üstünde kısa bir kutu ve sesli uyarıyla görünür.
- **Tam ekranda gizlenme:** Öndeki pencere tam ekransa çentik ve dock gizlenir. **Ayarlar > Hatırlatıcılar > Tam ekran uygulamalarda gizlen** ile kapatılabilir.

### Komut paneli (Notlar ve Pano)

`Ctrl+Shift+Space` ile açılan komut paneli iki sekmeden oluşur; ayar içermez:

| Sekme | İçerik |
| --- | --- |
| **Notlar** | Serbest metin notu; panel kapatılırken ayarlarla birlikte kaydedilir. |
| **Pano** | Son 10 metin pano öğesi; birine tıklamak içeriği yeniden panoya kopyalar. |

- Pano geçmişi yalnızca bellekte tutulur; uygulama kapanınca silinir ve diske yazılmaz. Parola yöneticilerinin "panoya alma" (`ExcludeClipboardContent`) işaretlediği içerikler kaydedilmez.
- Notlar `settings.json` içinde saklanır.
- `Esc` paneli kapatır; kapatırken not kaydedilir.
- Hatırlatıcı, şehir ve sekme ayarları artık **Ayarlar** penceresindedir; panelin altındaki ipucu satırı da oraya yönlendirir.

### Sistem tepsisi, güncelleme ve başlangıç

- **Sistem tepsisi:** Notch'u Aç, Çentik Modu, Uygulama ekle…, Klasör ekle…, Ayarlar…, Yeni sürümü kur (yeni sürüm varsa), Güncellemeleri denetle ve Çıkış.
- **Güncelleme denetimi:** **Ayarlar > Dock > Güncelleme denetimi** etkinse açılıştan yaklaşık 8 saniye sonra ve 24 saatte bir GitHub'daki son sürüm denetlenir. GitHub kimlik doğrulaması, Git Credential Manager'daki `github.com` oturumundan sessizce alınır.
- **Otomatik güncelleme:** Yeni sürüm varsa `DuckDock-Setup.exe` indirilir; yayın öğesinde SHA-256 özeti varsa doğrulanır, kurulum sessizce çalıştırılır ve DuckDock yeniden başlatılır. **Ayarlar > Dock > Otomatik güncelle** kapatılırsa yeni sürüm kendiliğinden kurulmaz; sistem tepsisindeki **Yeni sürümü kur** ile elle başlatılır.
- **Windows ile başlat:** **Ayarlar > Dock**'taki anahtar ya da kurulum sihirbazındaki seçenek. Kayıt, kullanıcı düzeyinde `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` altında tutulur.
- **Tek örnek:** Uygulama zaten açıksa ikinci başlatma yeni pencere açmaz; sistem tepsisine bakın.

### Tek ayar merkezi

Tüm uygulama ayarları tek yerde toplandı: **Ayarlar** penceresi. Pencereye sistem tepsisi menüsünden (**Ayarlar…**), dock üzerindeki çark düğmesinden ya da çentik panelindeki çark simgesinden ulaşabilirsiniz. Pencere sekiz sayfadan oluşur:

| Sayfa | İçerik |
| --- | --- |
| **Öğeler** | Dock'ta görünecek öğeler: uygulama, klasör ve hazır kabuk öğeleri ekleme; sıralama ve kaldırma. |
| **Görünüm** | Tema (otomatik / açık / koyu / özel renk), dock görünümü, ikon boyutu, büyütme oranı, saydamlık, köşe yuvarlaklığı ve ad etiketleri. |
| **Çentik** | Çentik Modu, Alt Dock, Windows görev çubuğu yerine geç, Masaüstü Widget'ı, Notch Gözleri, Üzerine gelince aç, 2. görev çubuğu (modül çubuğu), şehir ve Çentikte görünen sekmeler (Sistem, Su, Namaz, Hava, Raf, Takvim; Ana Sayfa ve Müzik her zaman görünür). |
| **Dock** | Otomatik gizle, ekranda yer ayır, hızlı işlemler, çalışan pencereler, ayarlar (çark) düğmesi, Windows ile başlat, güncelleme denetimi ve otomatik güncelleme. |
| **Hatırlatıcılar** | Günlük su hedefi (1–16 bardak), su hatırlatma aralığı (`0` = kapalı), namaz vaktine kadar uyarı (`0` = kapalı) ve tam ekran uygulamalarda gizlenme. |
| **Bilgi ve Medya** | Dock bilgi şeridinin görünürlüğü (medya, ses, pil, saat, CPU, RAM, sıcaklık, fan) ve sensör sunucusu adresi. |
| **Tanılama** | DuckDock, Python ve Windows sürümleri; ayar, yedek ve günlük dosyası yolları; son ~80 günlük satırı; **Yenile**, **Panoya kopyala** ve **Log klasörünü aç** düğmeleri. |
| **Hakkında** | Sürüm bilgisi ve ayar dosyası yolu. |

- `Ctrl+Shift+Space` komut paneli ayar içermez; yalnızca **Notlar** ve **Pano** sekmelerini gösterir. Hatırlatıcı, şehir ve sekme ayarları artık yalnızca **Ayarlar** penceresindedir.
- Tüm ayar anahtarları `duckdock.py` içindeki `DEFAULTS` sözlüğünde varsayılanlarıyla tanımlıdır; `hidden_tabs`, `module_bar`, `module_layout`, `taskbar_replace`, `water_goal`, `remind_water`, `remind_prayer`, `hide_fullscreen`, `desktop_widget`, `notch_dock`, `note`, `water`, `prayer_cache` ve `widget_pos` burada yer alır. Eski sürümlerden kalan ölü `cfg_version` anahtarı yüklenirken atılır.

## Ekran Görüntüleri

Görüntüler DuckDock 1.8.1'den alınmıştır (koyu tema, 1280×720 sanal ekran; içerik demo verileridir). Yeniden üretmek için: `python tools/make_screenshots.py`.

![DuckDock: çentik paneli, 2. görev çubuğu ve görev çubuğu modu](assets/screenshots/hero.png)

### Görev çubuğu modu

Windows görev çubuğunun yerine geçen tam genişlikte DuckDock görev çubuğu. Solda hızlı düğmeler ve sabitlenmiş uygulamalar; sağda CPU/RAM blokları, saat ve tarih.

![Görev çubuğu modu](assets/screenshots/taskbar.png)

### 2. görev çubuğu (modül çubuğu)

Alt dock'un üstünde (Alt Dock kapalıyken tek başına ekranın altında) saat, mini çalar, pil halkası ve CPU/RAM modülleri. `＋` düğmesi modüllerin sırasını değiştirir.

![2. görev çubuğu](assets/screenshots/modulebar.png)

### Çentik sekmeleri

| Ana Sayfa | Müzik |
| --- | --- |
| ![Ana Sayfa](assets/screenshots/home.png) | ![Müzik](assets/screenshots/music.png) |
| **Sistem** | **Su** |
| ![Sistem](assets/screenshots/sys.png) | ![Su](assets/screenshots/water.png) |
| **Namaz** | **Hava** |
| ![Namaz](assets/screenshots/prayer.png) | ![Hava](assets/screenshots/weather.png) |
| **Raf** | **Takvim** |
| ![Raf](assets/screenshots/shelf.png) | ![Takvim](assets/screenshots/cal.png) |

## Kısayollar

| Kısayol | İşlev | Kapsam |
| --- | --- | --- |
| `Ctrl+Alt+N` | Çentiği sabitler / sabiti kaldırır. | Global |
| `Ctrl+Shift+Space` | Komut panelini açar (Notlar ve Pano). | Global |

- `Ctrl+Alt+N` başka bir uygulama tarafından kullanılıyorsa çalışmayabilir; bu durumda paneldeki sabitleme düğmesini kullanın.
- Komut paneli açıkken `Esc` kapatır.

## Kurulum

DuckDock Windows 10 ve Windows 11 (64-bit) içindir.

### Hazır sürüm

En güncel sürümü [GitHub Releases](https://github.com/msdemir79/DuckDock/releases) sayfasından indirebilirsiniz.

- **Kurulum paketi:** `DuckDock-Setup.exe` dosyasını indirip çalıştırın. Sihirbaz, masaüstü kısayolu ve "Windows ile birlikte başlat" seçeneklerini sunar; kurulumun ardından DuckDock'u başlatmayı önerir.
- **Portable kullanım:** Kurulum istemiyorsanız `dist\DuckDock\DuckDock.exe` dosyasını doğrudan çalıştırabilirsiniz (derleme çıktısı). Ayar ve günlük yolları kurulumlu sürümle aynıdır.

> Kurulum dosyası imzasız olduğundan Windows SmartScreen uyarı gösterebilir. Dosyayı yalnızca GitHub Releases sayfasından indirdiğinizden emin olun.

### Kaynaktan çalıştırma

Gereksinimler: Windows 10/11 (64-bit), Python 3 (64-bit) ve `pip`. Komutlar `py` başlatıcısıyla da çalışır.

```powershell
git clone https://github.com/msdemir79/DuckDock.git
cd DuckDock
pip install -r requirements.txt
python duckdock.py
```

- `requirements.txt`; `PySide6-Essentials` ile birlikte medya bilgisi için `winrt-*` paketlerini ve ekolayzır için `PyAudioWPatch` paketini kurar. `winrt-*` yoksa medya bölümü çalışmaz; `PyAudioWPatch` yoksa ekolayzır genel ses seviyesine göre hareket eder. Yeni modüller (`duckweather.py`, `ducksys.py`, `duckfx.py`) ek paket gerektirmez.
- İlk açılışta `%APPDATA%\DuckDock\settings.json` oluşturulur. Varsayılan şehir İstanbul'dur; **Ayarlar > Çentik > Şehir (Ezan Vakti ve Hava Durumu)** alanından değiştirebilirsiniz.

## Ayarlar ve Veriler

Ayarlar penceresinin sayfaları ve içerikleri [Tek ayar merkezi](#tek-ayar-merkezi) bölümünde özetlenir. Bu bölüm, ayarların diskte nerede ve nasıl tutulduğunu anlatır.

### Dosya konumları

| Ne | Konum | Not |
| --- | --- | --- |
| Ayarlar | `%APPDATA%\DuckDock\settings.json` | Tercihler, not, su sayacı, raf yolları, namaz önbelleği ve widget konumu burada tutulur. |
| Ayar yedeği | `%APPDATA%\DuckDock\settings.json.bak` | Kayıttan önce, mevcut `settings.json` geçerliyse güncellenen son iyi kopya. |
| Geçici ayar dosyası | `%APPDATA%\DuckDock\settings.json.tmp` | Atomik kayıt sırasında kullanılır; normalde geride kalmaz. |
| Günlük | `%LOCALAPPDATA%\DuckDock\logs\duckdock.log` | Dönen günlük dosyası; 512 KB'da bir döner, 2 yedek tutulur (`duckdock.log.1`, `duckdock.log.2`). |
| Raf | `settings.json` içindeki `shelf` listesi | Yalnızca dosya yolları saklanır; dosyalar taşınmaz veya kopyalanmaz. |
| Pano geçmişi | Yalnızca RAM | Uygulama kapanınca silinir; diske yazılmaz. |

**Atomik kayıt ve kurtarma:** Ayarlar önce `settings.json.tmp` dosyasına yazılır, mevcut `settings.json` geçerli bir JSON nesnesiyse `settings.json.bak` olarak yedeklenir ve ardından `os.replace` ile atomik olarak değiştirilir. Böylece yazma sırasında yarım kalmış bir JSON dosyası oluşmaz. `settings.json` yoksa ya da bozuksa DuckDock `settings.json.bak` dosyasından yüklemeyi dener ve durumu günlüğe yazar.

**Ayarları sıfırlama:** DuckDock'u kapatın, ardından `settings.json` ve `settings.json.bak` dosyalarını silin. Yalnızca `settings.json` dosyasını silmek yeterli değildir; uygulama yedekten geri yükler. Yedeğe dönmek için bozuk `settings.json` dosyasını silmeniz ya da `.bak` dosyasını `settings.json` olarak kopyalamanız yeterlidir.

> Günlük dosyası, `%LOCALAPPDATA%` yazılamıyorsa sırasıyla `%APPDATA%` ve geçici klasör altında oluşturulur. Gerçek yolu **Ayarlar > Tanılama** sayfasında görürsünüz.

## Proje Yapısı

| Dosya | Görevi |
| --- | --- |
| `duckdock.py` | Ana uygulama: Dock ve görev çubuğu modu, çentik (Notch), 2. görev çubuğu (modül çubuğu), masaüstü widget'ı, ayarlar penceresi, güncelleme denetimi. |
| `duckextra.py` | Notlar ve pano paneli, hatırlatıcılar, canlı çentik ve ekolayzır, tam ekran gizlenme. |
| `duckweather.py` | Hava kartı gradyanları ve animasyonlu hava efektleri (`weather_style`, `paint_weather_effect`). |
| `ducksys.py` | Sistem bilgileri: bellek, disk, çalışma süresi, süreç sayısı ve ağ hızı (`NetMeter`, `ctypes` + `GetIfTable`). |
| `duckfx.py` | macOS tarzı genie pencere animasyonu (`GenieGhost`). |
| `ducklog.py` | Dönen günlük dosyası ve global hata yakalayıcılar (PySide6 bağımlılığı yok). |
| `assets/` | Uygulama simgeleri (`duckdock.ico`, `icon_main.png`, `icon_small.png`) ve `screenshots/` ekran görüntüleri. |
| `DuckDock.spec`, `build.bat`, `installer.iss`, `get_version.py`, `requirements.txt` | Derleme, kurulum paketi, sürüm okuma ve bağımlılıklar. |

## Derleme

`build.bat`, sürümü `duckdock.py` içindeki `APP_VERSION` değerinden (`get_version.py` üzerinden) okur ve üç adımı çalıştırır:

1. `requirements.txt` ve `pyinstaller` paketlerini kurar.
2. `DuckDock.spec` ile PyInstaller derlemesini yapar: `dist\DuckDock\DuckDock.exe`.
3. Inno Setup 6 veya 7 kuruluysa `installer.iss` ile kurulum paketini üretir: `Output\DuckDock-Setup.exe`.

```bat
build.bat
```

- Inno Setup bulunamazsa derleme yarıda kalmaz; yalnızca portable `dist\DuckDock\DuckDock.exe` üretilmiş olur ve bu durum ekrana yazılır.
- Inno Setup'ı elle çalıştırırsanız sürümü `installer.iss` içindeki `MyAppVersion` varsayılanından alır; sürüm yükseltirken `duckdock.py` içindeki `APP_VERSION` ile birlikte güncelleyin.
- Yeni modüller (`duckweather.py`, `ducksys.py`, `duckfx.py`) `duckdock.py` tarafından içe aktarılır; PyInstaller bunları derlemeye otomatik dahil eder.
- Derleme çıktıları (`build/`, `dist/`, `Output/`) `.gitignore` ile dışlanmıştır.
- Modül self-testleri için `python ducklog.py`, `python ducksys.py`, `python duckweather.py` ve `python duckfx.py` komutlarını çalıştırabilirsiniz.

## Sorun Giderme

| Belirti | Olası neden ve çözüm |
| --- | --- |
| Çentik görünmüyor | Sistem tepsisi menüsünde **Çentik Modu** açık mı ve **Notch'u Aç** ile görünür oluyor mu kontrol edin. Tam ekran bir uygulama öndeyse çentik gizlenir. |
| Çentik dışarı tıklayınca kapanmıyor | Çentik sabitlenmiş olabilir; `Ctrl+Alt+N` ya da paneldeki sabitleme düğmesiyle sabitlemeyi kaldırın. **Notch'u Aç** çentiği sabitlenmiş açar. |
| `Ctrl+Alt+N` çalışmıyor | Bu kombinasyonu başka bir uygulama kullanıyor olabilir; onu kapatıp DuckDock'u yeniden başlatın. Paneldeki sabitleme düğmesi aynı işi yapar. |
| Windows görev çubuğu gizlenmiyor | DuckDock'u yönetici olarak çalıştırmayı deneyin; **Ayarlar > Tanılama**'da "Windows görev çubuğu gizlenemedi; DuckDock'u yönetici olarak çalıştırmayı deneyin." uyarısına bakın. İsteğe bağlı olarak **Ayarlar > Çentik > Windows görev çubuğu yerine geç** anahtarını kapatabilirsiniz. |
| `Ctrl+Shift+Space` paneli açmıyor | Başka bir araç veya klavye düzeni bu kombinasyonu yakalıyor olabilir; çakışan aracı kapatın. Ayarlar'a sistem tepsisinden, notlar ve panoya ise yalnızca komut panelinden ulaşılır. |
| Müzik bilgisi gelmiyor | `winrt-*` paketlerinin kurulu olduğundan emin olun (`pip install -r requirements.txt`). Çalan uygulamanın Windows medya denetimlerini desteklemesi gerekir. |
| Ekolayzır hareket etmiyor | `PyAudioWPatch` kurulu değilse genel ses seviyesine göre çalışır: `pip install PyAudioWPatch`. Geçerli bir hoparlör çıkışı yoksa çubuklar sessiz kalır. |
| Hava sekmesindeki efektler görünmüyor | Efekt yalnızca Hava sekmesi açıkken ve hava verisi geldikten sonra sol sıcaklık kartında çalışır. Open-Meteo erişimi için internet bağlantısını ve **Ayarlar > Çentik**'teki şehri kontrol edin. |
| Sistem sekmesinde bazı değerler `–` görünüyor | Ağ hızı ilk ölçümden sonra dolar. Sıcaklık ve fan için aşağıdaki LibreHardwareMonitor adımını izleyin; diğer bilgiler yerel Windows API'lerinden gelir. |
| Sıcaklık ve fan görünmüyor | LibreHardwareMonitor'u yönetici olarak çalıştırıp **Options > Remote Web Server**'ı açın ve adresi **Ayarlar > Bilgi ve Medya > Sensör sunucusu adresi** alanına yazın (varsayılan `http://localhost:8085/data.json`). Fan hızı yalnızca buradan gelir; LHM yoksa sıcaklık için ACPI yedeği denenir, veri yoksa alanlar gizli kalır. |
| Hava veya namaz vakitleri gelmiyor | İnternet erişimini ve **Ayarlar > Çentik**'teki şehri kontrol edin. Namaz vakitleri günlük olarak önbelleğe alınır; hava verisi yaklaşık 30 dakikada bir yenilenir. |
| Güncelleme denetlenemedi / "GitHub oturumu bulunamadı" | Git ve Git Credential Manager kurulu olmalı, `github.com` oturumu açık olmalıdır. Güncel sürümü [GitHub Releases](https://github.com/msdemir79/DuckDock/releases) sayfasından elle de indirebilirsiniz. |
| Ayar dosyası bozuldu / ayarlar sıfırlandı | DuckDock'u kapatın; bozuk `settings.json` varsa `settings.json.bak` otomatik kullanılır. Gerekirse `.bak` dosyasını `settings.json` olarak kopyalayın. Sıfırdan başlamak için iki dosyayı da silin. |
| Raf'taki dosya açılmıyor | Raf dosyanın kopyasını tutmaz, yalnızca yolunu saklar. Dosya taşınmış veya silinmiş olabilir; `✕` ile kaldırıp yeniden ekleyin. |
| `python` komutu tanınmıyor | `py` başlatıcısını deneyin: `py -m pip install -r requirements.txt` ve `py duckdock.py`. |
| Uygulama açılmıyor / ikinci başlatmada bir şey olmuyor | DuckDock zaten çalışıyor olabilir; sistem tepsisindeki simgeye bakın. Ayrıntılar için **Ayarlar > Tanılama**'ya ve günlük dosyasına bakın. |
| Günlük satırlarına nasıl ulaşırım? | **Ayarlar > Tanılama**'da son satırlar görünür; **Panoya kopyala** veya **Log klasörünü aç** düğmelerini kullanabilirsiniz. Varsayılan günlük yolu `%LOCALAPPDATA%\DuckDock\logs\duckdock.log`; gerçek yol Tanılama'da yazar. |

## Gizlilik

DuckDock reklam göstermez, telemetri veya kullanım verisi toplamaz. Ayarlar, notlar, su sayacı ve raf yolları diske yazılır; pano geçmişi yalnızca bellekte tutulur. Bazı özellikler çalışmak için aşağıdaki çevrimiçi servislere bağlanır:

| Özellik | Servis | Gönderilen veri | Ne zaman |
| --- | --- | --- | --- |
| Şarkı sözleri | LRCLIB (`lrclib.net`) | Parça adı ve sanatçı adı | Müzik çalarken söz arandığında |
| Hava durumu | Open-Meteo (`geocoding-api.open-meteo.com`, `api.open-meteo.com`) | Ayarınızdaki şehir adı; ardından enlem ve boylam | Hava sekmesi veya widget açıldığında ve yenilendiğinde |
| Namaz vakitleri | Aladhan (`api.aladhan.com`) | Şehir, ülke (Türkiye) ve tarih | Vakitler yüklendiğinde; günlük önbelleğe alınır |
| Güncelleme denetimi | GitHub (`api.github.com` ve sürüm indirmeleri) | Sürüm bilgisi ve uygulama sürümünü içeren kullanıcı aracısı; GitHub oturum bilgisi Git Credential Manager'dan alınır ve diske yazılmaz | Açılışta, 24 saatte bir veya **Güncellemeleri denetle** ile |
| Sıcaklık ve fan | LibreHardwareMonitor | Yalnızca yerel adres (`localhost:8085`) | Sensör okumaları sırasında |

- `settings.json` düz metin bir JSON dosyasıdır; şehir, notlar ve raf dosya yolları gibi bilgileri içerir. Hassas bilgileri buraya yazmayın.
- Pano geçmişi yalnızca RAM'de tutulur; diske yazılmaz. Parola yöneticilerinin `ExcludeClipboardContent` ile işaretlediği içerikler kaydedilmez.
- Ekolayzır yalnızca hoparlör çıkışının ses düzeyini ölçer; ses kaydetmez.
- Sistem, disk, ağ hızı ve süreç bilgileri (`ducksys.py`) yerel Windows API'leriyle okunur; hiçbir yere gönderilmez.
- Günlük dosyası hata ayrıntılarını ve dosya yollarını içerebilir. Bir hata bildiriminde paylaşmadan önce kişisel bilgileri gözden geçirip temizleyin.
- Üçüncü taraf servislerin kendi gizlilik politikaları geçerlidir; DuckDock bu servislere yalnızca ilgili özelliğin çalışması için gereken veriyi gönderir.

## Katkı

DuckDock tek geliştirici tarafından sürdürülüyor; hata bildirimleri, öneriler ve pull request'ler memnuniyetle karşılanır. Hata ve öneriler için [GitHub Issues](https://github.com/msdemir79/DuckDock/issues) sayfasını kullanabilirsiniz.

- **Hata bildirimi:** Sürüm bilgisini (**Ayarlar > Tanılama**), hatayı yeniden üretme adımlarını, beklenen ve gerçek davranışı, varsa ekran görüntüsünü ekleyin. İlgili günlük satırlarını **Tanılama > Panoya kopyala** ile paylaşabilirsiniz; paylaşmadan önce kişisel bilgileri temizleyin.
- **Pull request:** Küçük ve kapsamı sınırlı değişiklikler yapın. Arayüz metinlerini ve yorumları Türkçe tutun. Yeni ağır bağımlılıklar eklemekten kaçının; `ducklog.py` ve `ducksys.py` yalnızca standart kütüphaneyi kullanmalıdır.
- **Doğrulama:** Değişiklikten sonra `python -m py_compile duckdock.py duckextra.py ducklog.py duckweather.py ducksys.py duckfx.py` çalıştırın; modül self-testlerini (`python ducklog.py`, `python ducksys.py`, `python duckweather.py`, `python duckfx.py`) ve uygulamayı Windows 10/11 üzerinde elle deneyin. Uygulama genelinde otomatik test paketi henüz yoktur; bu, Faz 1'in kapsamındadır.
- Derleme çıktılarını (`build/`, `dist/`, `Output/`) ve ayar yedeklerini (`*.bak`) commit etmeyin; bunlar `.gitignore` ile dışlanmıştır.

## Yol Haritası

| Faz | Durum | Kapsam |
| --- | --- | --- |
| **Faz 0 — Toparlanma** | Tamamlandı (1.4.0) | Kaldırılan özelliklerin temizliği, atomik ayar kaydı ve yedekleme, dönen günlük ve global hata yakalayıcı, Ayarlar > Tanılama, README ve CHANGELOG. |
| **Faz 1 — Modülerleştirme ve testler** | Devam ediyor | 1.5.0'da hava (`duckweather.py`), sistem (`ducksys.py`) ve genie (`duckfx.py`) ayrı modüllere çıkarıldı; `duckdock.py`'nin kalanının bölünmesi, otomatik testler ve duman testleri planlanıyor. |
| **Faz 2 — Ayar merkezi ve bildirimler** | Kısmen tamamlandı (1.5.0) | Tek ayar merkezi sekiz sayfayla tamamlandı; bildirimlerin iyileştirilmesi planlanıyor. |
| **Faz 3 — Yeni özellikler** | Devam ediyor | 1.5.0'da hava efektleri, zengin sistem ekranı ve genie animasyonu; 1.6.0'da Ana Sayfa ile yenilenen Namaz ve Hava sayfaları; 1.7.0'da 2. görev çubuğu (modül çubuğu); 1.8.0'da Windows görev çubuğunun yerine geçen DuckDock görev çubuğu eklendi; yeni sekmeler ve entegrasyonlar planlanıyor. |

---

DuckDock · [GitHub](https://github.com/msdemir79/DuckDock) · [Sorunlar](https://github.com/msdemir79/DuckDock/issues)
