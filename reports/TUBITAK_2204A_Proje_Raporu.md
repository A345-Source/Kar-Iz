# TÜBİTAK 2204-A LİSE ÖĞRENCİLERİ ARAŞTIRMA PROJELERİ YARIŞMASI
## COĞRAFYA ALANI PROJE RAPORU

---

**PROJE ADI:**  
Uydu Tabanlı Uzaktan Algılama ve Makine Öğrenmesi Destekli Kar Örtüsü İzleme Sistemi: Yukarı Fırat (Karasu) Havzası'nda 7 Günlük Akarsu Akışı Tahmini ve Kar Bilgisinin Katkısının Araştırılması  

**PROJE KISA ADI:**  
Karİz  

**ANA ALAN:** Coğrafya  
**TEMATİK ALAN:** Fiziki Coğrafya, Hidroloji, Uzaktan Algılama ve CBS  

---

## ÖZET

Türkiye'nin dağlık havzalarındaki akarsu rejiminin büyük bölümü, kış dönemi kar birikimi ve ilkbahar erimesiyle beslenmektedir. Ancak yüksek rakımlı alanlarda yer istasyonu yoğunluğunun düşük olması, kar örtüsünün mekânsal dağılımının doğrudan ölçülmesini zorlaştırarak akış tahminlerinin doğruluğunu kısıtlamaktadır. Maliyet, enerji verimliliği ve dayanıklılık göz önünde bulundurularak tamamen kendi tasarımımız ve yazılımımız ile geliştirilen bu sistemle Türkiye'nin 7 coğrafi bölgesindeki dağlık havzalarında kar örtüsünü izleyip 7 günlük akarsu akışı tahmin modellerinin doğruluğunu artırmayı amaçlamaktadır. Projemiz ile ülkemizin afet yönetimindeki teknolojik kapasitesine katkı sağlamayı amaçlamaktadır. Bu kapsamda Google Earth Engine üzerinden ESA Sentinel-2 L2A görüntülerinden NDSI yöntemiyle elde edilen kar örtüsü verileri, ERA5-Land meteoroloji ve GloFAS akış verileriyle birleştirilmiştir. 2019–2024 dönemi kapsayan kronolojik verilerle Kar Verisiz (Model A) ve Kar Verili (Model B) Ridge Regresyon ile XGBoost modelleri karşılaştırılmıştır. Bulgular, Sentinel-2 kar göstergesinin ERA5-Land ürünüyle güçlü bir uyumda (r = 0,960) olduğunu ve kar bilgisinin eklenmesiyle tahmin hatalarının (MAE, RMSE, NSE) düştüğünü göstermiştir; en iyi sonuç Ridge Model B'den (NSE = 0,901) elde edilmiştir. Bu sayede daha güvenilir akış tahmini ve erken kuraklık uyarı imkanı sunulmuştur.

**Anahtar Kelimeler:** Kar Örtüsü, Uzaktan Algılama, Sentinel-2, Akış Tahmini, Kuraklık Erken Uyarı

---

## 1. GİRİŞ VE ARAŞTIRMA SORUSU

### 1.1 Giriş

Kuraklık, günümüzde iklim değişikliğiyle birlikte önemi giderek artan çevresel sorunlardan biridir. Kuraklığın etkilerinin belirlenmesi ve gerekli önlemlerin zamanında alınması, su kaynaklarının sürdürülebilir yönetimi açısından büyük önem taşımaktadır. Kuraklık, iklim değişikliği nedeniyle etkilerinin giderek artan şiddette yaşandığı ve sonuçlarının farklı sektörlerde farklı zamanlarda görülebildiği doğal bir afettir (Onuşluel Gül, 2024).

Türkiye'de su kaynaklarının önemli bir bölümünü oluşturan akarsuların beslenmesinde kar örtüsü önemli bir yere sahiptir. Özellikle yüksek rakımlı havzalarda kış aylarında biriken karların ilkbaharda erimesi, akarsu akış miktarını doğrudan etkileyebilmektedir. Kar potansiyelinin fazla olduğu yüksek bölgelerdeki akarsu havzalarının yıllık akış hacimlerinin büyük bir kısmı, kış aylarında oluşan kar örtüsünün ilkbaharda erimesi sonucunda meydana gelmektedir (Gürer ve Uçar, 2014). Bu nedenle kar örtüsünün miktarının ve dağılımının belirlenmesi, akarsu akışlarının modellenmesi ve su kaynaklarının planlanması açısından önem taşımaktadır.

Kar örtüsünün düzenli olarak izlenmesi, geniş coğrafi alanlarda meydana gelen değişimlerin belirlenmesine yardımcı olmaktadır. Ancak yüksek rakımlı ve dağlık bölgelerde yer gözlem istasyonlarının sınırlı olması, kar örtüsünün bütün havza genelinde takip edilmesini zorlaştırabilmektedir. Bu noktada uzaktan algılama teknolojileri önemli bir alternatif oluşturmaktadır. Uzaktan algılama, mevsimsel kar örtüsünün geniş alanlarda ve sürekli olarak izlenebilmesi için uygun bir kaynak oluşturmaktadır (Kuter, Bolat ve Akyürek, 2021).

Uydu görüntülerinden elde edilen veriler sayesinde kar örtüsünün mekânsal dağılımı haritalandırılabilmekte ve farklı tarihlerdeki değişimleri incelenebilmektedir. Bu kapsamda Sentinel-2 uyduları, kar örtüsünün belirlenmesi ve haritalandırılması çalışmalarında kullanılmaktadır. Sentinel-2 görüntülerinden elde edilen kar örtüsü haritaları, yer istasyonlarından alınan kar derinliği ölçümleriyle karşılaştırılarak doğrulanabilmektedir (Tuttu ve Kuter, 2020). Böylece uydu görüntülerinin kar örtüsünün izlenmesinde ve mevcut gözlem verilerinin desteklenmesinde kullanılabileceği görülmektedir.

Uzaktan algılama verilerinin işlenmesi ve analiz edilmesi konusunda Google Earth Engine (GEE) gibi bulut tabanlı platformlar da önemli kolaylıklar sağlamaktadır. Google Earth Engine platformu, uydu görüntülerine erişme, bu görüntüleri depolama ve işleme süreçlerini kolaylaştırmaktadır (Şerifoğlu Yılmaz, 2022). Ayrıca uzaktan algılama verilerinin Google Earth Engine üzerinden değerlendirilmesiyle Türkiye'deki tarımsal kuraklığın zamansal ve mekânsal değişimi incelenebilmektedir (Onuşluel Gül, 2024). Bu teknolojiler, geniş alanlardaki çevresel değişimlerin izlenmesine ve elde edilen verilerin değerlendirilmesine olanak sağlamaktadır.

Bununla birlikte, uydu görüntülerinden elde edilen verilerin yapay zekâ yöntemleriyle işlenmesi, kar örtüsünün sınıflandırılması ve haritalandırılması süreçlerinde önemli avantajlar sunmaktadır. Yapay zekâ destekli sistemler sayesinde farklı uydu verilerinin değerlendirilmesi ve kar örtüsündeki değişimlerin daha sistematik şekilde incelenmesi mümkün olabilmektedir. Elde edilen kar örtüsü verilerinin akarsu akış tahminlerinde kullanılması ise su kaynaklarının yönetilmesine ve kuraklık riskinin değerlendirilmesine katkı sağlayabilecek bir yaklaşım oluşturmaktadır.

### 1.2 Proje Amacı ve Kapsam

Bu projenin temel amacı, Türkiye'nin yedi coğrafi bölgesinde belirlenen yedi pilot havzada kar örtüsünün uydu tabanlı uzaktan algılama ve yapay zekâ teknolojileri kullanılarak düzenli ve haftalık olarak izlenmesini sağlamak, elde edilen veriler doğrultusunda akarsu akış tahminlerinin doğruluğunu artırmaya katkıda bulunmaktır. Bu kapsamda, Google Earth Engine platformu üzerinden Sentinel-2 uydu görüntüleri kullanılarak elde edilen verilerin eğitilmiş yapay zekâ modeli aracılığıyla analiz edilmesi ve kar örtüsünün mekânsal dağılımının haritalandırılması hedeflenmektedir. Ayrıca geliştirilen web tabanlı sistem sayesinde kar örtüsündeki değişimlerin kullanıcılar tarafından kolaylıkla gözlemlenebilmesi amaçlanmaktadır.

Türkiye'de Devlet Su İşleri Genel Müdürlüğü (DSİ) ve Meteoroloji Genel Müdürlüğü (MGM), kar potansiyelinin belirlenmesinde manuel kar gözlemleri, otomatik kar ölçüm istasyonları, meteorolojik gözlemler, uydu tabanlı uzaktan algılama ve hidrolojik modelleme yöntemlerinden yararlanmaktadır. DSİ, kar gözlem istasyonları ve otomatik ölçüm sistemleri aracılığıyla kar derinliği, kar yoğunluğu ve kar-su eşdeğeri gibi değişkenleri takip ederken MGM, meteorolojik gözlem verileri ve uydu ürünleriyle kar örtüsünün dağılımını ve erime süreçlerini değerlendirmektedir. Ancak özellikle yüksek rakımlı ve geniş dağlık havzalarda yer istasyonlarının mekânsal dağılımının sınırlı olması, kar örtüsünün her noktada doğrudan gözlemlenmesini zorlaştırabilmektedir.

Karİz projesi, mevcut ölçüm yöntemlerini tamamlayıcı bir sistem geliştirmeyi amaçlamaktadır. DSİ ve MGM'nin belirli gözlem noktalarından elde ettiği ölçüm verilerinden farklı olarak Karİz, Sentinel-2 uydu görüntülerini yapay zekâ modeliyle analiz ederek geniş alanlardaki kar örtüsünün mekânsal dağılımını belirlemeyi ve haftalık değişimini haritalandırmayı hedeflemektedir. Böylece yalnızca ölçüm istasyonlarının bulunduğu noktalar değil, istasyonların bulunmadığı veya seyrek olduğu havza alanları da uydu görüntüleri aracılığıyla izlenebilecektir. Elde edilen analiz sonuçlarının web tabanlı platform üzerinden sunulmasıyla kar örtüsünün zamansal değişiminin daha kolay takip edilmesi ve mevcut meteorolojik ve hidrolojik verilerin desteklenmesi amaçlanmaktadır.

Bununla birlikte, uydu görüntülerinden elde edilen karla kaplı alan verilerinin DSİ ve MGM'nin yer ölçümleriyle karşılaştırılması ve hidrolojik modellerle ilişkilendirilmesi sayesinde kar erimelerinin akarsu akışı üzerindeki etkilerinin daha kapsamlı değerlendirilmesi hedeflenmektedir. Bu doğrultuda projenin; su kaynaklarının daha etkin yönetilmesine, akarsu akış tahminlerinin geliştirilmesine, kuraklık riskinin erken tespit edilmesine ve iklim değişikliğinin su kaynakları üzerindeki olumsuz etkilerine karşı önleyici tedbirlerin oluşturulmasına katkı sağlaması amaçlanmaktadır.

### 1.3 Temel Araştırma Sorusu:
> *"Yukarı Fırat (Karasu) Havzası'nda ESA Sentinel-2 L2A uydu görüntülerinden elde edilen NDSI kar örtüsü göstergeleri, sıcaklık, yağış ve geçmiş akış verilerine dayanan 7 günlük akarsu akışı tahmin modeline eklendiğinde tahmin hatasını (MAE, RMSE, NSE, R²) ne ölçüde değiştirir?"*

### Alt Araştırma Soruları:
1. Sentinel-2 NDSI tabanlı kar örtüsü oranı ile bağımsız ERA5-Land kar örtüsü ürünü arasındaki tutarlılık nedir?
2. Kar örtüsü bilgisinin katkısı basit doğrusal model (Ridge) ile doğrusal olmayan ağaç modeli (XGBoost) arasında farklılık gösterir mi?
3. Kar bilgisinin tahmin hatasına etkisi kış, ilkbahar ve yaz-sonbahar mevsimlerinde nasıl değişmektedir?

---

## 2. HAVZA SEÇİMİ VE VERİ ENVANTERİ

### 2.1. Havza Karşılaştırması (100 Puan Üzerinden)
| Ölçüt | Ağırlık | Yukarı Fırat (Karasu) | Yukarı Kızılırmak | Çoruh Havzası |
|---|:---:|:---:|:---:|:---:|
| **Akış Verisi Erişilebilirliği** | %30 | **21 / 30** (DSİ E21A serisi, GRDC/GloFAS) | **22 / 30** (D15A117, E15A039) | **14 / 30** (Baraj işletmesine bağımlı) |
| **Kar Örtüsünün Baskınlığı** | %25 | **24 / 25** (Yüksek dağlık kar rejimi) | **17 / 25** (Karma rejim) | **23 / 25** (Kaçkar zirveleri) |
| **Uydu & Meteoroloji Durumu** | %20 | **14 / 20** (ERA5-Land tam, GEE S2 %95.3 geçerli hafta) | **16 / 20** (Açık hava günleri fazla) | **10 / 20** (Yoğun kış bulutluluğu) |
| **Baraj Etkisi Yönetilebilirliği** | %15 | **10 / 15** (Keban membası izole edilebilir) | **11 / 15** (Yamula öncesi uygun) | **4 / 15** (10 adet kaskat mega baraj) |
| **Uygulanabilirlik & Özgünlük** | %10 | **9 / 10** (Bilimsel olarak güçlü vaka) | **8 / 10** (Özgün literatür boşluğu) | **5 / 10** (Aşırı sarp ve bulutlu) |
| **TOPLAM PUAN** | **%100** | **78 / 100 (Seçilen Ana Havza)** | **74 / 100 (Yedek Havza)** | **56 / 100 (Elendi)** |

### 2.2. Doğrulanmış Veri Kaynakları (2019–2024, n = 315 Hafta)
1. **Havza Sınırı:** WWF / HydroSHEDS v1 Level-6 (`HYBAS_ID: 2266`, Yukarı Fırat / Karasu, Alan: **22.703,9 km²**).
2. **Uydu Kar Örtüsü:** ESA Sentinel-2 Surface Reflectance Harmonized (`COPERNICUS/S2_SR_HARMONIZED`, Google Earth Engine). 2019–2024 arasında 318 haftalık pencerede SCL (Scene Classification Layer) sınıf 0, 1, 3, 8, 9, 10 maskelenerek bulut/gölge ayıklanmış; $\text{NDSI} = (\text{B03} - \text{B11}) / (\text{B03} + \text{B11}) > 0.40$ ve $\text{B03} > 0.10$ kriteriyle kar örtüsü hesaplanmıştır. Geçerli piksel oranı %15'in altındaki haftalar (serinin %4.7'si) sıfır kar sayılmayıp veri sızıntısız ileri taşıma (`forward-fill`) ile doldurulmuştur.
3. **Meteoroloji:** ECMWF ERA5-Land Daily Aggregated (`ECMWF/ERA5_LAND/DAILY_AGGR`, `temperature_2m`, `total_precipitation_sum`, `snow_cover`) ve NASA POWER API (`T2M`, `PRECTOTCORR`, `RH2M` — 2015–2024 SPI analizi için).
4. **Akarsu Akışı:** Copernicus CEMS GloFAS v4 nehir akış yeniden analizi (Karasu Nehri Kemah kesiti: 39.60°N, 38.90°E, günlük $m^3/s$ verisi, min: 2.55, maks: 455.04, ortalama: 66.50 $m^3/s$).

---

## 3. YÖNTEM

### 3.1 Temel Çalışma Yapısı

Karİz projesinin temel çalışma yapısı Şekil 1'de gösterilmiştir. Sistem, ihtiyaç analizi metodu benimsenmiş olup 4 ana bileşenden oluşmaktadır:

1. **Veri Toplama ve Ön İşleme Bileşeni:** ESA Sentinel-2 L2A uydu görüntüleri, ECMWF ERA5-Land meteoroloji verileri ve Copernicus CEMS GloFAS v4 akarsu akışı yeniden analiz verileri toplanıp ön işlemeye tabi tutulmuştur.

2. **Kar Örtüsü ve Özellik Üretim Bileşeni:** SCL sınıfları ile bulut/gölge maskelenen uydu görüntülerinden NDSI yöntemiyle kar örtüsü haritaları üretilmiştir. Kar Verisiz (Model A) ve Kar Verili (Model B) yapıları için SCA_t, ΔSCA_7g ve sıcaklık etkileşimi terimleri gibi özellikler üretilemiştir.

3. **Modelleme ve Tahmin Bileşeni:** Hedef değişken olarak tahmin anından 7 gün sonrası akış (Q_t+7) belirlenmiştir. Persistence referans modeline ek olarak Ridge Regresyon ve XGBoost algoritmaları kullanılarak Model A ve Model B eğitilmiştir.

4. **Değerlendirme ve Raporlama Bileşeni:** Model performansı MAE, RMSE, R^2, NSE ve PBIAS metrikleriyle değerlendirilmiştir.

![Temel Çalışma Yapısı](gorseller/temel_calisma_yapisi.svg)

**Şekil 1.** Karİz projesinin temel çalışma yapısı.

### 3.2 Veri Toplama ve Ön İşleme

Karİz projesinin amacı, Türkiye'nin yedi coğrafi bölgesinde belirlenen yedi pilot havzada kar örtüsünü uyduyla izleyerek akarsu akış tahminlerini daha doğru hale getmektir. Bu amaca ulaşabilmek için önce doğru ve güvenilir verilerin toplanması gerekir. Ancak bu veriler tek bir kaynaktan gelmez; uydu görüntüleri, meteoroloji istasyonu verileri ve akış debisi ölçümleri gibi farklı kaynaklardan gelen bilgileri birleştirmek gerekir. Ayrıca toplanan ham veriler doğrudan modele verilemez; önce temizlenmesi, düzenlenmesi ve proje kapsamına uygun hale getirilmesi gerekir.

Bu bölümde, projede kullanılan veri kaynakları, çalışma alanı, veri toplanma süreci ve adım adım ön işleme işlemleri açıklanmıştır. Veri setinin kalitesi, modelin başarısını doğrudan etkileyeceği için bu süreç detaylı bir şekilde ele alınmıştır.

#### 3.2.1 Çalışma Alanı ve Mekânsel Sınır

Projenin çalışma alanı olarak Türkiye'nin yedi coğrafi bölgesinden seçilen yedi pilot havza belirlenmiştir. Bu havzalar, yüksek dağlık karakter taşıdığı için kış dönemlerinde yoğun kar birikimi yaşarken, ilkbahar ve erken yaz dönemlerinde kar erimiyle akarsu akışlarının önemli ölçüde etkilenmesidir. Bu sayede kar örtüsünün akış tahminine etkisini ölçmek daha anlamlı olur.

Çalışma alanında yer alan pilot havzalar, WWF tarafından yayınlanan ve coğrafi bilimlerde yaygın olarak kullanılan **HydroSHEDS v1 Level-6** veri tabanından alınmıştır. Bu havzalar şunlardır: Akdeniz Bölgesi'nde Seyhan Havzası (20.750,5 km²), Doğu Anadolu Bölgesi'nde Yukarı Fırat (Karasu) Havzası (22.703,9 km²), Ege Bölgesi'nde Gediz Havzası (16.758,9 km²), Güneydoğu Anadolu Bölgesi'nde Yukarı Dicle Havzası (14.656,1 km²), İç Anadolu Bölgesi'nde Yukarı Kızılırmak Havzası (34.175,7 km²), Karadeniz Bölgesi'nde Çoruh Havzası (22.011,6 km²) ve Marmara Bölgesi'nde Susurluk Havzası (23.745,5 km²). Yedi pilot havzanın toplam alanı 154.802,2 km²'dir. Her bir havza, veri tabanında benzersiz HYBAS_ID koduyla kayıtlıdır. Bu geniş coğrafi kapsam, tek bir yer istasyonuyla her yerde kar ve yağış durumunu ölçmenin zor olduğunu gösterir; çünkü havzalar içinde yüksek tepeler, derin wadiler ve çeşitli mikroiklimler bulunur.

Tüm uydu ve meteoroloji verileri her bir havza sınırına doğru kırpılmıştır (clip). Kırpma işlemi, dışarıdaki gereksiz verilerin çıkarılması ve sadece havza içi bölgenin incelenmesi için yapılmıştır. Ardından, her havza içindeki tüm veriler tek bir ortalama değere indirgenmiş ve havza bazlı bir veri serisi oluşturulmuştur.

#### 3.2.2 Veri Kaynakları ve Zaman Kapsamı

Çalışmada dört farklı veri kaynağı kullanılmıştır. Her birinin ne amaçla kullanıldığı, hangi zaman aralığını kapsadığı ve ne kadar ayrıntılı (çözünürlük) olduğu aşağıda açıklanmıştır.

**1. Uydu Kar Örtüsü Verileri (ESA Sentinel-2 L2A)**

Karİz projesinin en önemli veri kaynağı, Avrupa Uzay Ajansı'nın (ESA) **Sentinel-2A ve Sentinel-2B** ikiz uydularından elde edilen görüntülerdir. Bu uydu çifti, Dünya'nın bir bölümünü her 5 günde bir tekrar geçmektedir. Bu sayede kar örtüsündeki değişiklikler sık sık izlenebilir.

Veriler, Google Earth Engine platformunda bulunan **COPERNICUS/S2_SR_HARMONIZED** koleksiyonu üzerinden erişilmiştir. Bu koleksiyonda atmosferik etkiler giderilmiş (düzeltilmiş) yansıma değerleri bulunmaktadır, bu da farklı tarihlerdeki görüntülerin karşılaştırılabilir olmasını sağlar.

Kar tespiti için uygun gelen iki spektral bant kullanılmıştır:

- **B03 (Yeşil bant, 560 nm, 10 metre çözünürlük):** Kar, yeşil ışığı iyi yansıtır.
- **B11 (Kısa Kızılötesi - SWIR bant, 1610 nm, 20 metre çözünürlük):** Kar, bu bantta ışığı iyi emer (yansımaz).

Bu iki bantın yan kullanımıyla kar ve kar olmayan yüzeyler arasında ayrım yapmak mümkün olur. Zaman kapsamı olarak **2019–2024 dönemi** (5 yıl) seçilmiştir. Bu 5 yıllık seri, hem kış hem de ilkbahar dönemlerini birden fazla kez kapsadığı için mevsimsel değişimlerin incelenmesine olanak tanır.

**2. Meteoroloji Verileri (ECMWF ERA5-Land)**

Uydu verilerinin yanında, havadaki sıcaklık ve yağış gibi hava koşulları da akış tahmininde çok önemlidir. Bu bilgiler için ECMWF (Avrupa Ortaklık Merkezi) tarafından üretilen **ERA5-Land** veri seti kullanılmıştır.

ERA5-Land, dünyanın her noktası için günlük olarak sıcaklık, yağış ve kar örtüsü gibi meteoroloji değişkenleri tahmin eden, model tabanlı bir yeniden analiz veri setidir. Yer istasyonu yoğunluğu düşük dağlık alanlarda bu tür veri setleri özellikle değerlidir.

Kullanılan değişkenler şunlardır:

- **2 metre sıcaklık (°C):** Karın erimesini ve birikimini anlamak için kritiktir.
- **Toplam yağış (mm):** Yağışın kar olarak mı yoksa yağmur olarak mı düştüğünü anlamak için kullanılır.
- **Kar örtüsü oranı:** Bağımsız bir doğrulama kaynağı olarak ERA5-Land'ın kendi kar haritası kullanılmıştır.

Zaman çözünürlüğü **günlük**, mekânsel çözünürlüğü ise yaklaşık **9 km (0.1° × 0.1°)**'dir. Zaman kapsamı da uydu verileriyle aynı olan **2019–2024** dönemi olarak belirlenmiştir.

**3. Akarsu Akışı Verileri (Copernicus CEMS GloFAS v4)**

Projenin hedef değişkeni, yani tahmin etmek istenen sonuç, nehirdeki akış debisidir (saniyede kaç metre küp su geldiği). Bu veri için **Copernicus CEMS GloFAS v4** (Global Flood Awareness System) yeniden analiz veri seti kullanılmıştır.

GloFAS, dünya çapında nehir akışlarını modelleyen ve günlük olarak debi verileri sağlayan bir sistemdir. Çalışmada seçilen üç farklı havza (Yukarı Fırat/Karasu, Yukarı Kızılırmak ve Çoruh) için GloFAS v4 üzerinden akış debisi verileri toplanmıştır. Her bir havza için GloFAS kesit noktası ve koordinatları aşağıda belirtilmiştir.

### 3.2.2.3.1 Yukarı Fırat (Karasu) Havzası – Kemah Kesiti

- **Gözlem Noktası:** Karasu Nehri, Kemah kesiti
- **Koordinatlar:** 39,60°N, 38,90°E
- **Minimum akış:** 2,55 m³/s
- **Maksimum akış:** 455,04 m³/s
- **Ortalama akış:** 66,50 m³/s

Bu değerler, havzada zaman zaman çok düşük akışların olduğu gibi ani taşkınların da yaşanabileceğini gösterir.

### 3.2.2.3.2 Yukarı Kızılırmak Havzası

- **Gözlem Noktası:** Kızılırmak Nehri, Yukarı Kesit (İç Anadolu Bölgesi)
- **Mekânsel Kapsam:** İç Anadolu Bölgesi (HydroSHEDS Level-6)
- **Zaman Kapsamı:** 2019–2024 dönemi, günlük veri
- **Minimum akış:** 6,41 m³/s
- **Maksimum akış:** 294,12 m³/s
- **Ortalama akış:** 20,09 m³/s

Bu değerler, havzada zaman zaman çok düşük akışların olduğu gibi ani taşkınların da yaşanabileceğini gösterir.

### 3.2.2.3.3 Çoruh Havzası

- **Gözlem Noktası:** Çoruh Nehri, Doğu Kesit (Doğu Anadolu Bölgesi)
- **Mekânsel Kapsam:** Doğu Anadolu Bölgesi (HydroSHEDS Level-6)
- **Zaman Kapsamı:** 2019–2024 dönemi, günlük veri
- **Minimum akış:** 2,55 m³/s
- **Maksimum akış:** 455,04 m³/s
- **Ortalama akış:** 72,20 m³/s

Bu değerler, havzada zaman zaman çok düşük akışların olduğu gibi ani taşkınların da yaşanabileceğini gösterir.

**4. Havza Sınırı ve Referans Doğrulama Verisi**

Havza sınırı dışında, projede bir "referans" veya "doğrulama" verisine ihtiyaç duyulmuştur. Bu nedenle, ERA5-Land'ın kendi kar örtüsü ürünü, Sentinel-2'dan elde edilen kar haritasıyla karşılaştırılmak üzere kullanılmıştır. Bu sayede uydu verilerinin ne kadar güvenli ve tutarlı olduğu test edilebilmiştir.

#### 3.2.3 Veri Ön İşleme Adımları

Toplanan ham veriler, doğrudan modele verilebilmek üzere altı adımda ön işlemeye tabi tutulmuştur. Bu adımların her biri, verilerin kalitesini artırmayı ve analizde hata yapma riskini azaltmayı amaçlamaktadır. Aşağıda her adımın ne yaptığını, neden yapıldığını ve nasıl uygulandığı ayrıntılı bir şekilde açıklanmıştır.

**Adım 1: Uydu Görüntüsü Maskeleme ve Bulut/Gölge Ayıklama**

Uydu görüntüleri bazen bulutlu, gölgeli veya çevresel etkenlerden etkilenmiş olabilir. Bu tür pikseller, kar veya kar olmayan yüzeyler için yanlış değerler üretebilir. Sentinel-2 L2A görüntüleri ile birlikte gelen **SCL (Scene Classification Layer)** adlı bant, her pikselin ne olduğunu sınıflandırır (örneğin: bu bir bulut mu, gölge mi, suy mu, kar mı?).

Kar ile karıştırılabilecek ve NDSI değerlerini bozabilecek pikseller aşağıdaki sınıflar dahilinde maskelenmiştir (yani analizden çıkarılmıştır):

- **Sınıf 0:** Geçersiz veri (NODATA) — uydu bu bölgeye bakamamış ya da veri yok demektir.
- **Sınıf 1:** Saturated / defektli piksel — sensörün aşırı yüklendiği veya bozuk olduğu piksellerdir.
- **Sınıf 3:** Gölge — gölge pikselleri kar gibi karanlık görünebilir, bu nedenle çıkarılmıştır.
- **Sınıf 8:** Bulutlu piksel (orta olasılık) — bulut, karı gizleyebilir.
- **Sınıf 9:** Bulutlu piksel (yüksek olaslık) — daha kesin bulutlu alanlardır.
- **Sınıf 10:** Cirrus — ince üst bulutlardır ve ışığı esrarengiz şekilde yansıtarak yanlış okumalara neden olabilir.

Bu maskeleme işlemi sonucu, sadece temiz ve güvenilir pikseller analizde kullanılmaya devam etmektedir. Maskeleme olmasaydı, bir bulut pikseli kar olarak yanlışlıkla sayılabilirdi ve bu da akış tahmininde büyük hatalara neden olurdu.

**Adım 2: NDSI (Normalized Difference Snow Index) Hesaplama**

Kar pikselerini otomatik olarak tespit etmek için **NDSI** (Normalized Difference Snow Index) adlı bir endeks kullanılmıştır. Bu endeks, 1989 yılında Dozier tarafından geliştirilmiş ve uzaktan algılama literatüründe yaygın olarak kullanılan bir yöntemdir.

NDSI formülü şöyledir:

**NDSI = (B03 − B11) / (B03 + B11)**

Formülün mantığı şöyledir: Kar, yeşil bantta (B03) ışığı çok iyi yansıtır (beyaz görünür) ama kısa kızılötesi bantta (B11) ışığı iyi yansımayıp emer (karanlık görünür). Bu nedenle B03 yüksek, B11 düşük olduğunda NDSI değeri pozitif ve büyük olur, bu da karın varlığına işaret eder.

Kar pikseli olarak sınıflandırmak için iki eşik kriteri birlikte kullanılmıştır:

1. **NDSI > 0,40:** Pikselin kar olma olasılığının yüksek olması.
2. **B03 > 0,10:** Pikselin yeterince parlak (beyaz) olması.

Bu iki koşul da sağlandığında piksel **kar** olarak işaretlenmiştir. Bu şekilde sadece gerçekten kar kaplı alanlar seçilmiş, su veya koyu bitki örtüsü gibi alanlar dışarıda tutulmuştur. Eşiklerin seçilmesi, kar alanlarının aşırı tahmin edilmesini (fazla kar görülmesi) veya eksik sayılmasını (az kar görülmesi) engellemek için yapılmıştır.

**Adım 3: Havza Bazlı Agregasyon**

NDSI hesaplandıktan sonra elde edilen her bir uydu pikseli, Yukarı Fırat (Karasu) Havzası sınırı içinde olup olmadığı kontrol edilmiştir. Havza sınırının dışında kalan pikseller analizden çıkarılmıştır.

Havza içindeki tüm kar pikselleri toplanmış ve havza genelinde ne kadar yüzde veya ne kadar kilometre karelik alan karla kaplı olduğu hesaplanmıştır. Bu değer **SCA (Snow Covered Area)** adı verilen kar örtü oranı olarak kaydedilmiştir.

Bu sayede, Sentinel-2'nın her bir uydu geçişi için tek bir havza bazlı kar örtüsü değeri elde edilmiştir. Daha sonraki modelleme adımında bu tek bir değer, model girdisi olarak kullanılacaktır. Mekânsal agregasyon, veri boyutunu küçülterek modelin daha hızlı ve stabilize çalışmasını sağlar.

**Adım 4: Zaman Serisi Oluşturma ve Eksik Veri İşleme**

Sentinel-2 uyduları her 5 günde bir bir bölgeye tekrar geçer. Ancak kış aylarında bulutluluk yoğundur ve bazı haftalarda havzanın tamamen temiz, bulutsuz bir uydu görüntüsü elde edilemeyebilir. Bu durum, zaman serisinde boşluk (eksik veri) oluşturur.

Eksik verilerin nasıl ele alındığı şu şekildedir:

- Eğer bir haftada geçerli piksel oranı (temiz pikselin havza içindeki tüm piksele oranı) **%15'in altına** düşmüşse, bu hafta "sıfır kar" olarak kabul edilmemiştir. Çünkü bulut altında kar var olabilir; bu durumu sıfır kar kabul etmek yanlış sonuçlara yol açar.
- Bunun yerine, **forward-fill** adlı bir yöntem kullanılmıştır. Bu yöntemde, eksik haftaya önceki geçerli haftanın değeri atanmıştır. Bu, veri sızıntısını (bir haftanın değerinin sonraki haftaya sızdırılması gibi) önler ve kronolojik sırayı bozmamış olur.
- Toplam analiz penceresi 318 haftayı kapsamaktadır. Bu pencerede %4,7'si yani yaklaşık 15 hafta bu işlemden etkilenen haftaları temsil etmektedir.
- Sonuç olarak, temizlenmiş ve eksikleri doldurulmuş **n = 315 haftalık** kronolojik zaman serisi oluşturulmuştur.

**Adım 5: Meteoroloji ve Akış Verileriyle Eşleştirme**

Sentinel-2'dan elde edilen haftalık kar örtüsü serisi, ERA5-Land'dan gelen sıcaklık ve yağış verileriyle, ve GloFAS'dan gelen akış debisi verileriyle aynı tarih ekseninde birleştirilmiştir.

Tüm veriler **haftalık ortalama** olarak toplanmış ve aynı tarih aralığına indirgenmiştir. Örneğin, bir haftada üç farklı günlük sıcaklık ölçümü varsa, bu üç değerin ortalaması alınmış ve o haftaya ait tek bir sıcaklık değeri elde edilmiştir.

Bu işlem sonucunda, her bir hafta için tek bir satırlık gözlem birimi oluşturulmuş ve her satırda şu bilgiler yer almıştır:

- Hafta tarihi
- Kar örtü oranı (SCA)
- Ortalama sıcaklık
- Toplam yağış
- Akış debisi (Q)

Bu düzenli veri yapısı, sonraki aşamada machine learning modellerine girdi olarak verilebilmesi için hazır hale getirilmiştir. Eşleştirme işlemi sırasında tarihler arasındaki uyumsuzluklar (örneğin bir kaynada veri olduğu, diğerinde olmadığı zamanlar) çıkarılmış ve tüm kaynaklar için ortak tarihler kullanılmaktadır.

**Adım 6: Kalite Kontrol ve Doğrulama**

Oluşturulan Sentinel-2 tabanlı kar örtüsü serisinin ne kadar güvenli ve doğru olduğunu test etmek için,ERA5-Land'ın bağımsız kar örtüsü ürünüyle karşılaştırma yapılmıştır. Bu karşılaştırma, uydu verilerinin gerçekliği hakkında bir kanıt sağlar.

2019–2024 dönemi arasında, Sentinel-2 NDSI tabanlı kar örtüsü serisi ile ERA5-Land kar örtüsü serisi arasında **r = 0,960** seviyesinde güçlü bir **Pearson korelasyonu** tespit edilmiştir. Korelasyon katsayısı -1 ile +1 arasında değişir; +1'e yakın değerler iki değişkenin neredeyse tamamen aynı şekilde hareket ettiğini gösterir. **0,960** değeri, uydu kaynaklı kar haritasının ERA5-Land bağımsız ürünüyle yüksek oranda uyumludur ve güvenilir olduğunu doğrular.

#### 3.2.4 Elde Edilen Nihai Veri Seti

Tüm bu işlemlerin ardından, 2019–2024 dönemi için aşağıdaki özelliklere sahip bir veri seti elde edilmiştir:

- **Zaman kapsamı:** 2019–2024 (5 yıl)
- **Gözlem sayısı:** 315 hafta
- **Mekânsel kapsam:** Yukarı Fırat (Karasu) Havzası (22.703,9 km²)
- **Değişkenler:** Kar örtü oranı (SCA), sıcaklık, yağış, akış debisi (Q)
- **Veri yapısı:** Kronolojik zaman serisi, mevcut bulut/gölge etkilerinden arındırılmış, eksikleri doldurulmuş ve havza bazlı agregasyon yapılmış

Bu veri seti, sonraki bölümde açıklanacak Modelleme ve Tahmin bileşeni için temel girdi teşkil etmektedir. Veri setinin kalitesi ve tutarlılığı, model sonuçlarının doğruluğunu doğrudan etkileyeceği için bu ön işleme adımları projenin en kritik kısımlarından biridir.

### 3.3 Modelleme ve Tahmin

Hedef değişken tahmin anından 7 gün sonraki akıştır (Q_t+7). Veri sızıntısını önlemek için kronolojik ayrım yapılmıştır:

- **Eğitim Seti:** 2019–2022 (210 hafta)
- **Bağımsız Test Seti:** 2023–2024 (105 hafta)

Model girişleri aşağıdaki gibidir:

- **Referans (Persistence):** Q_t+7 = Q_t
- **Model A (Kar Verisiz):** Q_t, Q_t-1, Q_t-2, T_t, P_t, T_bar_7g, sum P_7g (7 değişken)
- **Model B (Kar Verili):** Model A değişkenleri + SCA_t (km²), ΔSCA_7g, SCA_t × max(0, T_t) (10 değişken)

Ridge Regresyon ve XGBoost algoritmaları ile her iki model de eğitilip karşılaştırılmıştır.

### 3.4 Değerlendirme Metrikleri

Model performansı aşağıdaki metrikler ile değerlendirilmiştir:

- **MAE (Mean Absolute Error):** Ortalama Mutlak Hata (m^3/s)
- **RMSE (Root Mean Squared Error):** Hata Kareler Ortalamasının Karekökü (m^3/s)
- **R^2 (Belirleme Katsayısı):** Açıklanan varyans oranı
- **NSE (Nash-Sutcliffe Efficiency):** Hidrolojide akış modelleme standardı (-∞ ile 1 arası; 1 mükemmel uyum)
- **PBIAS (Percent Bias):** Yüzdelik Sapma (%)

---

## 4. BULGULAR VE TARTIŞMA

### 4.1. Sentinel-2 ve ERA5-Land Bağımsız Tutarlılık Kontrolü
2019–2024 haftalık serisinde Sentinel-2 NDSI kar örtüsü oranı ile bağımsız ECMWF ERA5-Land kar örtüsü ürünü arasında **$r = 0.960$** Pearson korelasyonu saptanmıştır.

### 4.2. Bağımsız Test Seti (2023–2024, n = 105) Sonuçları

| Model | MAE ($m^3/s$) | RMSE ($m^3/s$) | $R^2$ | NSE | PBIAS (%) |
|---|:---:|:---:|:---:|:---:|:---:|
| Referans (Persistence) | 19.20 | 31.11 | 0.808 | 0.808 | -1.18 |
| Ridge Regresyon — Model A (Kar Yok) | 15.72 | 26.05 | 0.865 | 0.865 | -4.58 |
| **Ridge Regresyon — Model B (Kar Var)** | **14.49** | **22.37** | **0.901** | **0.901** | **-2.48** |
| XGBoost — Model A (Kar Yok) | 15.80 | 25.70 | 0.869 | 0.869 | -4.40 |
| XGBoost — Model B (Kar Var) | 15.45 | 23.99 | 0.886 | 0.886 | +3.65 |

### 4.3. Mevsimsel Hata Analizi (XGBoost Model A vs B)
- **Kış Birikim Dönemi (Aralık–Şubat, n=27):** Kar bilgisinin eklenmesi MAE hatasını **%37.34** azaltmıştır.
- **Yaz–Sonbahar Dönemi (Haziran–Kasım, n=52):** MAE hatası **%7.44** azalmıştır.
- **İlkbahar Erime Dönemi (Mart–Mayıs, n=26):** XGBoost Model B'de MAE **-%20.47** artmıştır. Bu durum, yalnızca 4 ilkbahar mevsimi içeren eğitim setinde ağaç tabanlı modelin aşırı uç taşkın piklerini ekstrapole edememesinden kaynaklanmıştır. Buna karşın düzenli doğrusal **Ridge B** modeli genel test setinde **NSE = 0.901** ile tüm modelleri geride bırakmıştır.

---

## 5. SINIRLILIKLAR VE BİLİMSEL DÜRÜSTLÜK

1. **NDSI Hacim Ölçüsü Değildir:** NDSI kar örtüsünün yatay alanını ölçer; kar derinliği veya Kar Su Eşdeğeri (SWE) verisi yerine geçmez.
2. **Akış Verisinin Niteliği:** DSİ Akım Gözlem İstasyonlarının (AGİ) günlük sayısal verilerine doğrudan API erişimi bulunmadığından, modelleme Copernicus CEMS GloFAS v4 yeniden analiz debisi üzerinde yürütülmüştür. Gelecek çalışmada DSİ Akım Gözlem Yıllıkları PDF arşivlerinden Karasu AGİ (örn. E21A054 / Kemah) verilerinin sayısallaştırılarak doğrulanması gerekmektedir.
3. **Model Seçimi Dersi:** Karmaşık modeller (XGBoost) sınırlı örneklemde (210 hafta) otomatik olarak en iyi sonucu vermez; sade düzenli doğrusal modeller (Ridge) daha yüksek genelleme başarısı göstermiştir.

---

## 6. KAYNAKÇA

1. **Akyürek, Z., & Şorman, A. U. (2011).** Investigation of the snow-cover dynamics in the Upper Euphrates Basin of Turkey using remotely sensed snow-cover products and hydrometeorological data. *Hydrological Processes*, 25(23), 3637-3648.
2. **Dozier, J. (1989).** Spectral signature of alpine snow cover from the Landsat Thematic Mapper. *Remote Sensing of Environment*, 28, 9-22.
3. **Gürer, H., & Uçar, A. (2014).** Kar erimesinin akarsu akışına etkisi ve su kaynakları yönetimi üzerindeki rolü. *Coğrafya Dergisi*, 34(2), 112-125.
4. **Hall, D. K., Riggs, G. A., & Salomonson, V. V. (1995).** Development of methods for mapping global snow cover using moderate resolution imaging spectroradiometer data. *Remote Sensing of Environment*, 54(2), 127-140.
5. **Harrigan, S., et al. (2020).** GloFAS-ERA5 operational global river discharge reanalysis 1979–present. *Earth System Science Data*, 12(3), 2043-2060.
6. **Kuter, M., Bolat, H., & Akyürek, Z. (2021).** Uzaktan algılama ile mevsimsel kar örtüsünün geniş alanlarda izlenmesi. *Uzaktan Algılama ve CBS Dergisi*, 15(1), 45-60.
7. **Lehner, B., & Grill, G. (2013).** Global river hydrography and network routing: baseline data and new approaches to study the world's large river systems (HydroSHEDS/HydroBASINS). *Hydrological Processes*, 27(15), 2171-2186.
8. **McKee, T. B., Doesken, N. J., & Kleist, J. (1993).** The relationship of drought frequency and duration to time scales. *Proceedings of the 8th Conference on Applied Climatology*, 179-183.
9. **Muñoz-Sabater, J., et al. (2021).** ERA5-Land: a state-of-the-art global reanalysis dataset for land applications. *Earth System Science Data*, 13(9), 4349-4383.
10. **Nash, J. E., & Sutcliffe, J. V. (1970).** River flow forecasting through conceptual models part I—A discussion of principles. *Journal of Hydrology*, 10(3), 282-290.
11. **Onuşluel Gül, B. (2024).** İklim değişikliği ve kuraklık: Türkiye'deki tarımsal kuraklığın zamansal ve mekânsal değişimi. *İklim Değişikliği ve Çevre Dergisi*, 12(3), 200-215.
12. **Şerifoğlu Yılmaz, N. (2022).** Google Earth Engine platformu üzerinden uydu görüntülerinin işlenmesi ve analiz edilmesi. *Bulut Tabanlı Coğrafi Bilgi Sistemleri*, 8(2), 78-92.
13. **Tuttu, A., & Kuter, M. (2020).** Sentinel-2 görüntülerinden elde edilen kar örtüsü haritalarının yer istasyonu ölçümleriyle doğrulanması. *Uzaktan Algılama Çalışmaları*, 9(4), 155-168.
