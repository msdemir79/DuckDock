# DuckDock

<p align="center">
  <img src="assets/icon_main.png" width="120" alt="DuckDock simgesi">
</p>

<p align="center">
  <strong>Windows 10/11 için üst çentik + macOS tarzı dock.</strong><br>
  Sürüm 1.4.0 · PySide6 · Tek geliştirici: <a href="https://github.com/msdemir79">msdemir79</a> · Depo: <a href="https://github.com/msdemir79/DuckDock">msdemir79/DuckDock</a>
</p>

DuckDock, ekranın üst ortasında duran üst çentiği macOS tarzı bir alt dock ile birleştiren PySide6 tabanlı bir Windows 10/11 uygulamasıdır. Boştayken ekranın üst ortasında yalnızca gözleri, saati ve çalan şarkının notunu gösteren kompakt bir hap olarak durur; üzerine gelince ya da tıklayınca sekmeli panele açılır. Alttaki dock'tan uygulamalarınızı başlatabilir, açık pencereleri görebilirsiniz. Masaüstü widget'ı, hatırlatıcılar ve `Ctrl+Shift+Space` komut paneli günlük kullanımı tamamlar.

Hesap, abonelik ya da bulut senkronizasyonu gerekmez. Ayar, görev, not ve raf bilgileri bilgisayarınızda kalır; yalnızca şarkı sözleri, hava durumu, namaz vakitleri ve güncelleme denetimi için internet kullanılır (bkz. [Gizlilik](#gizlilik)).

## İçindekiler

- [Özellikler](#özellikler)
- [Ekran Görüntüleri](#ekran-görüntüleri)
- [Kısayollar](#kısayollar)
- [Kurulum](#kurulum)
- [Ayarlar ve Veriler](#ayarlar-ve-veriler)
- [Derleme](#derleme)
- [Sorun Giderme](#sorun-giderme)
- [Gizlilik](#gizlilik)
- [Katkı](#katkı)
- [Yol Haritası](#yol-haritası)

## Özellikler

### Üst çentik

- **Boşta kompakt hap:** Ekranın üst ortasında gözler, saat ve çalan şarkının notu görünür.
- **Açılan panel:** Hapın üzerine gelmek ya da tıklamak paneli açar. Sabit değilken dışarı tıklamak veya imleci bir süre dışarıda bırakmak çentiği yeniden toplar.
- **Sabitleme:** `Ctrl+Alt+N` çentiği sabitler / sabiti kaldırır. Paneldeki sabitleme (raptiye) düğmesi de aynı işi yapar; sistem tepsisi menüsündeki **Notch'u Aç** ise çentiği sabitlenmiş olarak açar.
- **Gözler:** Boştaki gözler imleci izler ve rastgele aralıklarla göz kırpar. **Ayarlar > Davranış > Notch Gözleri** ile kapatılabilir.
- **Sekmeler:** Panelin üstünde sekiz sekme bulunur; aşağıdaki tabloda özetlenmiştir.

### Çentik sekmeleri

Sistem, Su, Namaz, Hava, Raf ve Takvim sekmeleri komut panelindeki **Görünen sekmeler** ayarıyla gizlenebilir. Müzik ve Görevler her zaman görünür kalır.

| Sekme | Ne yapar? |
| --- | --- |
| **Müzik** | Kapak, başlık/sanatçı, önceki / oynat-duraklat / sonraki düğmeleri, ses kaydırıcısı, eşzamanlı şarkı sözleri (LRCLIB) ve sessizken kapanan ekolayzır çubukları. |
| **Sistem** | CPU ve RAM halkaları, sıcaklık, fan, pil ve ses düzeyi. |
| **Görevler** | Görev ekleme, tamamlama ve silme. |
| **Su** | Günlük bardak sayacı ve hedefi; `+1 bardak` ve `Geri al` düğmeleri. |
| **Namaz** | Aladhan'dan günün vakitleri ve sonraki vakit için geri sayım. |
| **Hava** | Open-Meteo'dan anlık durum ve 4 günlük tahmin. |
| **Raf** | Dosyaları sürükle-bırak ya da dosya seçiciyle ekleme; satıra tıklayınca açma, `✕` ile raftan kaldırma. |
| **Takvim** | Bu ay ve gelecek ayın takvimi. |

#### Müzik, şarkı sözleri ve ekolayzır

- **Medya kaynağı:** Çalan şarkı bilgisi Windows medya denetimlerinden (SMTC) okunur; Spotify, tarayıcılar ve VLC gibi medya bilgisi yayınlayan uygulamalarla çalışır. `winrt-*` paketleri gereklidir.
- **Müzik sekmesi:** Kapak, başlık/sanatçı, önceki / oynat-duraklat / sonraki ve ses kaydırıcısı.
- **Eşzamanlı sözler:** Parça adı ve sanatçı LRCLIB'de aranır; zaman damgalı sözler çalan konuma göre gösterilir.
- **Ekolayzır:** Hoparlör çıkışı PyAudioWPatch ile dinlenir ve frekans bantları çizilir. Çubuklar ses kesilince kapanır; `PyAudioWPatch` kurulu değilse genel ses seviyesine göre hareket eder. Ses kaydedilmez, yalnızca ölçülür.

#### Sistem, görev, su, namaz, hava, raf ve takvim

- **Sistem:** CPU ve RAM kullanımı halka olarak gösterilir; sıcaklık, fan, pil ve ses düzeyi eklenir. Sıcaklık ve fan sensörleri için [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) önerilir; veri yoksa ilgili alan gizli kalır.
- **Görevler:** Görev ekleyebilir, tamamlandı olarak işaretleyebilir ve silebilirsiniz. `14:30 Toplantı` biçimindeki görevler hatırlatıcı olarak da kullanılır.
- **Su:** Günlük bardak sayacı gece yarısı sıfırlanır; hedef varsayılan olarak 8 bardaktır.
- **Namaz:** Vakitler Aladhan'dan alınır; sonraki vakit için geri sayım gösterilir ve vakit yaklaşınca hatırlatma yapılır.
- **Hava:** Open-Meteo'dan anlık sıcaklık, gökyüzü durumu ve 4 günlük tahmin alınır.
- **Raf:** Dosyaları çentik panelinin üzerine sürükleyip bırakabilir ya da `+ Rafa dosya ekle` ile seçebilirsiniz. Satıra tıklamak dosyayı açar; `✕` yalnızca raf listesinden kaldırır, özgün dosyayı silmez. Raf dosyaların kopyasını tutmaz, yollarını saklar. Raf en fazla 5 dosya gösterir; daha fazlası için listeden dosya silmeniz gerekir.
- **Takvim:** Bu ay ve gelecek ay yan yana gösterilir; bugünün tarihi işaretlenir.

### Alttaki dock ve klasik mod

Çentik modunda ekranın altında macOS tarzı bir dock yer alır:

- Fareyle üzerine gelince büyüyen ikonlar ve uygulama adı etiketleri
- Çalışan pencereler için göstergeler; sabitlenmemiş açık pencereler de dock'ta görünür
- Hızlı işlemler: Başlat, Ara, Görev Görünümü, Bildirimler
- Çalan medya kartı; ses düzeyi ve aygıt paneli
- Görev çubuğu davranışı: simgeye tıklayınca pencereyi öne getirme veya simge durumuna küçültme

Dock, **Karolar + medya kartı** ya da **Klasik (düz ikonlar)** görünümünde kullanılabilir. Tema otomatik (Windows açık/koyu modu), açık, koyu veya özel renk olabilir. İkon boyutu, büyütme oranı, saydamlık, köşe yuvarlaklığı ve ad etiketleri **Ayarlar > Görünüm**'den değiştirilir. Dock'a uygulama, klasör veya hazır kabuk öğeleri (Bu Bilgisayar, Denetim Masası…) eklemek için **Ayarlar > Öğeler**'i ya da sistem tepsisi menüsündeki **Uygulama ekle… / Klasör ekle…** seçeneklerini kullanabilirsiniz.

**Klasik dock modu:** Çentik Modu kapatıldığında DuckDock ekranın üstünde tek parça bir dock/üst bar olarak çalışır. Sistem tepsisi menüsündeki **Çentik Modu** anahtarı ya da **Ayarlar > Davranış > Çentik Modu** ile modlar arasında geçebilirsiniz. Alt dock, **Ayarlar > Davranış > Alt Dock** ile ayrıca kapatılabilir.

### Masaüstü widget'ı

Çentik modunda masaüstünde sürüklenebilir, yarı saydam bir bilgi kartı gösterilir:

- saat ve tarih,
- hava durumu,
- sonraki namaz vakti,
- günlük su sayacı.

Kartı sürükleyerek taşıyabilirsiniz; konumu hatırlanır. Sağ tıklamak kartı gizler; **Ayarlar > Davranış > Masaüstü Widget'ı** ile yeniden açabilirsiniz.

### Hatırlatıcılar ve tam ekran

- **Su hatırlatması:** Varsayılan olarak 60 dakikada bir "Su içme zamanı" bildirimi. Aralık komut panelinden değiştirilebilir veya kapatılabilir.
- **Namaz hatırlatması:** Sonraki vaktin öncesinde (varsayılan 10 dakika) bildirim.
- **Görev hatırlatması:** `14:30 Toplantı` biçiminde yazılan görevlerin saati gelince bildirim.
- Bildirimler ekranın üstünde kısa bir kutu ve sesli uyarıyla görünür.
- **Tam ekranda gizlenme:** Öndeki pencere tam ekransa çentik ve dock gizlenir. Komut panelindeki **Tam ekran uygulamalarda gizlen** seçeneğiyle kapatılabilir.

### Komut paneli, notlar ve pano

`Ctrl+Shift+Space` ile açılan komut paneli üç sekmeden oluşur:

| Sekme | İçerik |
| --- | --- |
| **Notlar** | Serbest metin notu; panel kapatılırken ayarlarla birlikte kaydedilir. |
| **Pano** | Son 10 metin pano öğesi; birine tıklamak içeriği yeniden panoya kopyalar. |
| **Ayarlar** | Şehir, günlük su hedefi, su ve namaz hatırlatma aralıkları, görünen sekmeler ve tam ekran gizlenme. |

- Pano geçmişi yalnızca bellekte tutulur; uygulama kapanınca silinir ve diske yazılmaz. Parola yöneticilerinin "panoya alma" (`ExcludeClipboardContent`) işaretlediği içerikler kaydedilmez.
- Notlar `settings.json` içinde saklanır.
- `Esc` paneli kapatır; kapatırken notlar ve hızlı ayarlar kaydedilir.

### Sistem tepsisi, güncelleme ve başlangıç

- **Sistem tepsisi:** Notch'u Aç, Çentik Modu, Uygulama ekle…, Klasör ekle…, Ayarlar…, Yeni sürümü kur (yeni sürüm varsa), Güncellemeleri denetle ve Çıkış.
- **Güncelleme denetimi:** Etkinse açılıştan yaklaşık 8 saniye sonra ve 24 saatte bir GitHub'daki son sürüm denetlenir. GitHub kimlik doğrulaması, Git Credential Manager'daki `github.com` oturumundan sessizce alınır.
- **Otomatik güncelleme:** Yeni sürüm varsa `DuckDock-Setup.exe` indirilir; yayın öğesinde SHA-256 özeti varsa doğrulanır, kurulum sessizce çalıştırılır ve DuckDock yeniden başlatılır. **Ayarlar > Davranış > Otomatik güncelle** kapatılırsa yeni sürüm kendiliğinden kurulmaz; sistem tepsisindeki **Yeni sürümü kur** ile elle başlatılır.
- **Windows ile başlat:** **Ayarlar > Davranış**'taki anahtar ya da kurulum sihirbazındaki seçenek. Kayıt, kullanıcı düzeyinde `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` altında tutulur.
- **Tek örnek:** Uygulama zaten açıksa ikinci başlatma yeni pencere açmaz; sistem tepsisine bakın.

## Ekran Görüntüleri

Bu depoda şu anda ekran görüntüsü bulunmuyor. Arayüzü görmek için DuckDock'u çalıştırmanız yeterli; proje simgeleri `assets/` klasöründedir (`duckdock.ico`, `icon_main.png`, `icon_small.png`).

## Kısayollar

| Kısayol | İşlev | Kapsam |
| --- | --- | --- |
| `Ctrl+Alt+N` | Çentiği sabitler / sabiti kaldırır. | Global |
| `Ctrl+Shift+Space` | Komut panelini açar (notlar, pano geçmişi, hızlı ayarlar). | Global |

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

- `requirements.txt`; `PySide6-Essentials` ile birlikte medya bilgisi için `winrt-*` paketlerini ve ekolayzır için `PyAudioWPatch` paketini kurar. `winrt-*` yoksa medya bölümü çalışmaz; `PyAudioWPatch` yoksa ekolayzır genel ses seviyesine göre hareket eder.
- Ayarlar `%APPDATA%\DuckDock\settings.json` dosyasında tutulur; ilk değişiklikte (örneğin namaz vakitleri önbelleğe alındığında) oluşturulur. Varsayılan şehir İstanbul'dur; **Ayarlar > Davranış**'tan veya komut panelinden değiştirebilirsiniz.

## Ayarlar ve Veriler

Ayarlar penceresine sistem tepsisi menüsünden (**Ayarlar…**), dock üzerindeki çark düğmesinden ya da çentik panelindeki çark simgesinden ulaşabilirsiniz.

### Ayar penceresi sayfaları

| Sayfa | İçerik |
| --- | --- |
| **Öğeler** | Dock'ta görünecek öğeler: uygulama, klasör ve hazır kabuk öğeleri ekleme; sıralama ve kaldırma. |
| **Görünüm** | Tema (otomatik / açık / koyu / özel renk), dock görünümü, ikon boyutu, büyütme oranı, saydamlık, köşe yuvarlaklığı ve ad etiketleri. |
| **Davranış** | Çentik Modu, Alt Dock, Masaüstü Widget'ı, Notch Gözleri, şehir, otomatik gizle, ekranda yer ayır, hızlı işlemler, çalışan pencereler, ayarlar düğmesi, Windows ile başlat, güncelleme denetimi ve otomatik güncelleme. |
| **Bilgi ve Medya** | Medya, ses, pil, saat, CPU, RAM, sıcaklık ve fan görünürlüğü; sensör sunucusu adresi. |
| **Tanılama** | DuckDock, Python ve Windows sürümleri; ayar, yedek ve günlük dosyası yolları; son ~80 günlük satırı; **Yenile**, **Panoya kopyala** ve **Log klasörünü aç** düğmeleri. |
| **Hakkında** | Sürüm bilgisi ve ayar dosyası yolu. |

### Dosya konumları

| Ne | Konum | Not |
| --- | --- | --- |
| Ayarlar | `%APPDATA%\DuckDock\settings.json` | Tercihler, görevler, not, su sayacı, raf yolları, namaz önbelleği ve widget konumu burada tutulur. |
| Ayar yedeği | `%APPDATA%\DuckDock\settings.json.bak` | Her kayıttan önce güncellenen son iyi kopya. |
| Geçici ayar dosyası | `%APPDATA%\DuckDock\settings.json.tmp` | Atomik kayıt sırasında kullanılır; normalde geride kalmaz. |
| Günlük | `%LOCALAPPDATA%\DuckDock\logs\duckdock.log` | Dönen günlük dosyası; 512 KB'da bir döner, 2 yedek tutulur (`duckdock.log.1`, `duckdock.log.2`). |
| Raf | `settings.json` içindeki `shelf` listesi | Yalnızca dosya yolları saklanır; dosyalar taşınmaz veya kopyalanmaz. |
| Pano geçmişi | Yalnızca RAM | Uygulama kapanınca silinir; diske yazılmaz. |

**Atomik kayıt ve kurtarma:** Ayarlar önce `settings.json.tmp` dosyasına yazılır, mevcut `settings.json` `settings.json.bak` olarak yedeklenir ve ardından `os.replace` ile atomik olarak değiştirilir. Böylece yazma sırasında yarım kalmış bir JSON dosyası oluşmaz. `settings.json` yoksa ya da bozuksa DuckDock `settings.json.bak` dosyasından yüklemeyi dener ve durumu günlüğe yazar.

**Ayarları sıfırlama:** DuckDock'u kapatın, ardından `settings.json` ve `settings.json.bak` dosyalarını silin. Yalnızca `settings.json` dosyasını silmek yeterli değildir; uygulama yedekten geri yükler. Yedeğe dönmek için bozuk `settings.json` dosyasını silmeniz ya da `.bak` dosyasını `settings.json` olarak kopyalamanız yeterlidir.

> Günlük dosyası, `%LOCALAPPDATA%` yazılamıyorsa sırasıyla `%APPDATA%` ve geçici klasör altında oluşturulur. Gerçek yolu **Ayarlar > Tanılama** sayfasında görürsünüz.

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
- Derleme çıktıları (`build/`, `dist/`, `Output/`) `.gitignore` ile dışlanmıştır.
- Günlük modülünü ayrıca test etmek için `python ducklog.py` komutunu çalıştırabilirsiniz.

## Sorun Giderme

| Belirti | Olası neden ve çözüm |
| --- | --- |
| Çentik görünmüyor | Sistem tepsisi menüsünde **Çentik Modu** açık mı ve **Notch'u Aç** ile görünür oluyor mu kontrol edin. Tam ekran bir uygulama öndeyse çentik gizlenir. |
| Çentik dışarı tıklayınca kapanmıyor | Çentik sabitlenmiş olabilir; `Ctrl+Alt+N` ya da paneldeki sabitleme düğmesiyle sabitlemeyi kaldırın. **Notch'u Aç** çentiği sabitlenmiş açar. |
| `Ctrl+Alt+N` çalışmıyor | Bu kombinasyonu başka bir uygulama kullanıyor olabilir; onu kapatıp DuckDock'u yeniden başlatın. Paneldeki sabitleme düğmesi aynı işi yapar. |
| `Ctrl+Shift+Space` paneli açmıyor | Başka bir araç veya klavye düzeni bu kombinasyonu yakalıyor olabilir; çakışan aracı kapatın. Ayarlar'a sistem tepsisinden, notlar ve panoya ise yalnızca komut panelinden ulaşılır. |
| Müzik bilgisi gelmiyor | `winrt-*` paketlerinin kurulu olduğundan emin olun (`pip install -r requirements.txt`). Çalan uygulamanın Windows medya denetimlerini desteklemesi gerekir. |
| Ekolayzır hareket etmiyor | `PyAudioWPatch` kurulu değilse genel ses seviyesine göre çalışır: `pip install PyAudioWPatch`. Geçerli bir hoparlör çıkışı yoksa çubuklar sessiz kalır. |
| Sıcaklık ve fan görünmüyor | LibreHardwareMonitor'u yönetici olarak çalıştırıp **Options > Remote Web Server**'ı açın ve adresi **Ayarlar > Bilgi ve Medya > Sensör sunucusu adresi** alanına yazın (varsayılan `http://localhost:8085/data.json`). Fan hızı yalnızca buradan gelir; LHM yoksa sıcaklık için ACPI yedeği denenir, veri yoksa alanlar gizli kalır. |
| Hava veya namaz vakitleri gelmiyor | İnternet erişimini ve **Ayarlar > Davranış**'taki şehri kontrol edin. Namaz vakitleri günlük olarak önbelleğe alınır; hava verisi yaklaşık 30 dakikada bir yenilenir. |
| Güncelleme denetlenemedi / "GitHub oturumu bulunamadı" | Git ve Git Credential Manager kurulu olmalı, `github.com` oturumu açık olmalıdır. Güncel sürümü [GitHub Releases](https://github.com/msdemir79/DuckDock/releases) sayfasından elle de indirebilirsiniz. |
| Ayar dosyası bozuldu / ayarlar sıfırlandı | DuckDock'u kapatın; bozuk `settings.json` varsa `settings.json.bak` otomatik kullanılır. Gerekirse `.bak` dosyasını `settings.json` olarak kopyalayın. Sıfırdan başlamak için iki dosyayı da silin. |
| Raf'taki dosya açılmıyor | Raf dosyanın kopyasını tutmaz, yalnızca yolunu saklar. Dosya taşınmış veya silinmiş olabilir; `✕` ile kaldırıp yeniden ekleyin. |
| `python` komutu tanınmıyor | `py` başlatıcısını deneyin: `py -m pip install -r requirements.txt` ve `py duckdock.py`. |
| Uygulama açılmıyor / ikinci başlatmada bir şey olmuyor | DuckDock zaten çalışıyor olabilir; sistem tepsisindeki simgeye bakın. Ayrıntılar için **Ayarlar > Tanılama**'ya ve günlük dosyasına bakın. |
| Günlük satırlarına nasıl ulaşırım? | **Ayarlar > Tanılama**'da son satırlar görünür; **Panoya kopyala** veya **Log klasörünü aç** düğmelerini kullanabilirsiniz. Varsayılan günlük yolu `%LOCALAPPDATA%\DuckDock\logs\duckdock.log`; gerçek yol Tanılama'da yazar. |

## Gizlilik

DuckDock reklam göstermez, telemetri veya kullanım verisi toplamaz. Ayarlar, görevler, notlar, su sayacı ve raf yolları diske yazılır; pano geçmişi yalnızca bellekte tutulur. Bazı özellikler çalışmak için aşağıdaki çevrimiçi servislere bağlanır:

| Özellik | Servis | Gönderilen veri | Ne zaman |
| --- | --- | --- | --- |
| Şarkı sözleri | LRCLIB (`lrclib.net`) | Parça adı ve sanatçı adı | Müzik çalarken söz arandığında |
| Hava durumu | Open-Meteo (`geocoding-api.open-meteo.com`, `api.open-meteo.com`) | Ayarınızdaki şehir adı; ardından enlem ve boylam | Hava sekmesi veya widget açıldığında ve yenilendiğinde |
| Namaz vakitleri | Aladhan (`api.aladhan.com`) | Şehir, ülke (Türkiye) ve tarih | Vakitler yüklendiğinde; günlük önbelleğe alınır |
| Güncelleme denetimi | GitHub (`api.github.com` ve sürüm indirmeleri) | Sürüm bilgisi ve uygulama sürümünü içeren kullanıcı aracısı; GitHub oturum bilgisi Git Credential Manager'dan alınır ve diske yazılmaz | Açılışta, 24 saatte bir veya **Güncellemeleri denetle** ile |
| Sıcaklık ve fan | LibreHardwareMonitor | Yalnızca yerel adres (`localhost:8085`) | Sensör okumaları sırasında |

- `settings.json` düz metin bir JSON dosyasıdır; şehir, görev metinleri, notlar ve raf dosya yolları gibi bilgileri içerir. Hassas bilgileri buraya yazmayın.
- Pano geçmişi yalnızca RAM'de tutulur; diske yazılmaz. Parola yöneticilerinin `ExcludeClipboardContent` ile işaretlediği içerikler kaydedilmez.
- Ekolayzır yalnızca hoparlör çıkışının ses düzeyini ölçer; ses kaydetmez.
- Günlük dosyası hata ayrıntılarını ve dosya yollarını içerebilir. Bir hata bildiriminde paylaşmadan önce kişisel bilgileri gözden geçirip temizleyin.
- Üçüncü taraf servislerin kendi gizlilik politikaları geçerlidir; DuckDock bu servislere yalnızca ilgili özelliğin çalışması için gereken veriyi gönderir.

## Katkı

DuckDock tek geliştirici tarafından sürdürülüyor; hata bildirimleri, öneriler ve pull request'ler memnuniyetle karşılanır. Hata ve öneriler için [GitHub Issues](https://github.com/msdemir79/DuckDock/issues) sayfasını kullanabilirsiniz.

- **Hata bildirimi:** Sürüm bilgisini (**Ayarlar > Tanılama**), hatayı yeniden üretme adımlarını, beklenen ve gerçek davranışı, varsa ekran görüntüsünü ekleyin. İlgili günlük satırlarını **Tanılama > Panoya kopyala** ile paylaşabilirsiniz; paylaşmadan önce kişisel bilgileri temizleyin.
- **Pull request:** Küçük ve kapsamı sınırlı değişiklikler yapın. Arayüz metinlerini ve yorumları Türkçe tutun. Yeni ağır bağımlılıklar eklemekten kaçının; `ducklog.py` yalnızca standart kütüphaneyi kullanmalıdır.
- **Doğrulama:** Değişiklikten sonra `python -m py_compile duckdock.py duckextra.py ducklog.py` çalıştırın, `python ducklog.py` self-testini ve uygulamayı Windows 10/11 üzerinde elle deneyin. Henüz otomatik test paketi yoktur; bu, Faz 1'in kapsamındadır.
- Derleme çıktılarını (`build/`, `dist/`, `Output/`) ve ayar yedeklerini (`*.bak`) commit etmeyin; bunlar `.gitignore` ile dışlanmıştır.

## Yol Haritası

| Faz | Durum | Kapsam |
| --- | --- | --- |
| **Faz 0 — Toparlanma** | Tamamlandı (1.4.0) | Kaldırılan özelliklerin temizliği, atomik ayar kaydı ve yedekleme, dönen günlük ve global hata yakalayıcı, Ayarlar > Tanılama, README ve CHANGELOG. |
| **Faz 1 — Sağlamlaştırma** | Planlanıyor | `duckdock.py` (~5.500 satır) modüllere ayrılacak; otomatik testler ve duman testleri eklenecek. |
| **Faz 2 — Ayar merkezi ve bildirimler** | Planlanıyor | Ayarların tek merkezde toplanması ve bildirimlerin iyileştirilmesi. |
| **Faz 3 — Yeni özellikler** | Planlanıyor | Topluluk geri bildirimine göre yeni sekmeler ve entegrasyonlar. |

---

DuckDock · [GitHub](https://github.com/msdemir79/DuckDock) · [Sorunlar](https://github.com/msdemir79/DuckDock/issues)
