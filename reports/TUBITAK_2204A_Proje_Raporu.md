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

Türkiye'nin doğu havzalarındaki akarsu rejiminin büyük bölümü dağlık alanlardaki kış kar birikimi ve ilkbahar kar erimesiyle beslenmektedir. Bu araştırmanın temel amacı; Yukarı Fırat (Karasu) Havzası'nda (WWF HydroSHEDS Level-6, HYBAS_ID 2266, alan: 22.703,9 km²) ESA Sentinel-2 L2A uydu görüntülerinden NDSI (Normalized Difference Snow Index) yöntemiyle elde edilen kar örtüsü bilgilerinin ($SCA$, $\Delta SCA$), sıcaklık ve yağış verilerine dayanan 7 günlük akarsu akışı tahmin modellerinin doğruluğunu ne ölçüde iyileştirdiğini gerçek verilerle sınamaktır.

Aşama 1 fizibilite değerlendirmesinde Yukarı Fırat (78/100), Yukarı Kızılırmak (74/100) ve Çoruh (56/100) havzaları 100 puan üzerinden karşılaştırılmış; kaskat mega barajlar ve yoğun kış bulutluluğu nedeniyle Çoruh elenerek Yukarı Fırat (Karasu) pilot çalışma sahası seçilmiştir. 2019–2024 dönemini kapsayan 315 haftalık gerçek veri setinde; Google Earth Engine üzerinden Sentinel-2 L2A (SCL bulut maskeli NDSI > 0.40) kar örtüsü, ECMWF ERA5-Land meteoroloji verileri ve Copernicus CEMS GloFAS v4 akarsu akışı yeniden analiz verileri eşleştirilmiştir. Sentinel-2 kar örtüsü oranı ile bağımsız ERA5-Land kar örtüsü arasında $r = 0.960$ düzeyinde güçlü bir uyum gözlenmiştir.

Kronolojik veri ayrımıyla (2019–2022 eğitim, n=210 hafta; 2023–2024 bağımsız test, n=105 hafta) iki ayrı algoritma altında Kar Verisiz (Model A) ve Kar Verili (Model B) yapılar karşılaştırılmıştır. Bağımsız test döneminde:
- **Ridge Regresyon:** Model A ($MAE = 15.72\text{ m}^3/\text{s}$, $RMSE = 26.05$, $NSE = 0.865$) üzerine kar verisinin eklenmesiyle Model B ($MAE = 14.49\text{ m}^3/\text{s}$, $RMSE = 22.37$, $NSE = 0.901$) elde edilmiş ve MAE hatasında **%7.82** iyileşme sağlanmıştır.
- **XGBoost:** Model A ($MAE = 15.80\text{ m}^3/\text{s}$, $RMSE = 25.70$, $NSE = 0.869$) karşısında Model B ($MAE = 15.45\text{ m}^3/\text{s}$, $RMSE = 23.99$, $NSE = 0.886$) genel MAE hatasını **%2.22** azaltmıştır. Mevsimsel incelemede XGBoost Model B kış döneminde %37.34, yaz-sonbaharda %7.44 iyileşme sağlarken, ilkbahar taşkın piklerinde 4 yıllık kısa eğitim serisi nedeniyle -%20.47 hata artışı göstermiştir.

Sonuçlar, uydu kaynaklı kar örtüsü göstergelerinin genel akış tahmin hatasını (RMSE ve NSE) tutarlı biçimde iyileştirdiğini, ancak kısa zaman serilerinde sade düzenli doğrusal modellerin (Ridge B, NSE=0.901) daha karmaşık ağaç tabanlı modellere (XGBoost B, NSE=0.886) kıyasla daha kararlı genelleme yaptığını ortaya koymaktadır.

**Anahtar Kelimeler:** Fiziki Coğrafya, Sentinel-2, NDSI, Kar Örtüsü, Akış Tahmini, ERA5-Land, GloFAS, Yukarı Fırat Havzası.

---

## 1. GİRİŞ VE ARAŞTIRMA SORUSU

Dağlık havzalarda kar örtüsü, kış yağışlarını katı fazda depolayarak ilkbahar ve erken yaz dönemindeki nehir akışını düzenleyen temel hidrolojik unsurdur. Ancak yüksek rakımlı havzalarda yer istasyonu yoğunluğunun düşük olması nedeniyle kar birikiminin mekânsal dağılımını doğrudan ölçmek zordur.

### Temel Araştırma Sorusu:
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

## 3. DENEY TASARIMI (MODEL A vs MODEL B)

Hedef değişken tahmin anından 7 gün sonraki akıştır ($Q_{t+7}$). Veri sızıntısını (data leakage) önlemek için kronolojik ayrım yapılmıştır:
- **Eğitim Seti:** 2019–2022 (210 hafta)
- **Bağımsız Test Seti:** 2023–2024 (105 hafta)

**Model Değişkenleri:**
- **Referans (Persistence):** $\hat{Q}_{t+7} = Q_t$
- **Model A (Kar Verisiz):** $Q_t, Q_{t-1}, Q_{t-2}, T_t, P_t, \bar{T}_{7g}, \sum P_{7g}$ (7 değişken)
- **Model B (Kar Verili):** Model A değişkenleri + $SCA_t$ (km²), $\Delta SCA_{7g}$, $SCA_t \times \max(0, T_t)$ (10 değişken)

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
3. **Hall, D. K., Riggs, G. A., & Salomonson, V. V. (1995).** Development of methods for mapping global snow cover using moderate resolution imaging spectroradiometer data. *Remote Sensing of Environment*, 54(2), 127-140.
4. **Harrigan, S., et al. (2020).** GloFAS-ERA5 operational global river discharge reanalysis 1979–present. *Earth System Science Data*, 12(3), 2043-2060.
5. **Lehner, B., & Grill, G. (2013).** Global river hydrography and network routing: baseline data and new approaches to study the world's large river systems (HydroSHEDS/HydroBASINS). *Hydrological Processes*, 27(15), 2171-2186.
6. **McKee, T. B., Doesken, N. J., & Kleist, J. (1993).** The relationship of drought frequency and duration to time scales. *Proceedings of the 8th Conference on Applied Climatology*, 179-183.
7. **Muñoz-Sabater, J., et al. (2021).** ERA5-Land: a state-of-the-art global reanalysis dataset for land applications. *Earth System Science Data*, 13(9), 4349-4383.
8. **Nash, J. E., & Sutcliffe, J. V. (1970).** River flow forecasting through conceptual models part I—A discussion of principles. *Journal of Hydrology*, 10(3), 282-290.
