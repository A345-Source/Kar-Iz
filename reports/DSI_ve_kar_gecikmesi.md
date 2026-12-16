# Karİz • İstasyon karşılaştırması ve ilkbahar akışı

Kar örtüsündeki azalma ile bir sonraki haftanın debi artışı arasındaki en belirgin pozitif ilişkiler Çoruh ve Yukarı Fırat’ta görüldü. Bu iki havza için uygun bir istasyon eşleşmesi doğrulanamadı. Üç başka havzadaki DSİ denemesinde en düşük ortalama mutlak hatayı her seferinde son istasyon ölçümünü ileri taşıyan basit tahmin verdi.

## 1. GloFAS ve istasyon ölçümleri

1 Ocak 2019 ile 30 Eylül 2021 arasındaki aynı tarihli günlük debiler eşleştirildi. Uzaklıklar 2021 yıllığında verilen istasyon koordinatları ile projedeki GloFAS sorgu noktası arasındaki yaklaşık kuş uçuşu mesafedir. İstasyon seçimi için ad ve konum esas alındı. Drenaj alanı, yan kollar ve akım düzenlemesi farklılıkları nedeniyle sonuçlar yakın kesitler arası karşılaştırma olarak yorumlanmalıdır.

| Havza ve DSİ istasyonu | Mesafe | Gün | Pearson r | MAE (m³/s) | Ortalama GloFAS − DSİ (m³/s) | NSE |
|---|---:|---:|---:|---:|---:|---:|
| Susurluk • Kocadere Akçasusurluk E03A017 | 4,9 km | 893 | 0,860 | 72,52 | +68,45 | −1,313 |
| Kızılırmak • Dikmencik D15A290 | 11,9 km | 1.004 | 0,718 | 11,21 | −2,59 | 0,490 |
| Seyhan • Tuzla D18A045 | 24,4 km | 1.004 | 0,643 | 79,90 | +15,73 | 0,392 |

Susurluk’ta iki seri birlikte yükselip düşse de GloFAS debiyi ortalama 68,45 m³/s yüksek verdi. Negatif NSE, hata kareleri toplamının gözlem ortalamasını kullanarak elde edilenden büyük olduğunu gösterir.

DSİ su yılı ekimde başlar. Günlük tablolarda KURU sıfır olarak kodlandı, çizgili hücreler dışlandı. Akçasusurluk’ta bu nedenle 111 tarih değerlendirmeye alınmadı. Tam ve sayısal aylarda günlük ortalamalar yıllıktaki aylık değerlerle kontrol edildi. Günlük değerler, özgün hücreler ve fiziksel PDF sayfaları [ölçüm dosyasında](dsi_gunluk.csv) yer alıyor.

## 2. Yedi gün sonraki günlük debiyi istasyonla sınama

Eski deneyin test yılları 2023–2026 idi. Erişilen DSİ kayıtları 2021’de bittiğinden farklı bir zaman ayrımı kullanıldı. Her havzada 2019 sonuna kadar hedefi bilinen 48–49 GloFAS örneğiyle Ridge ve XGBoost yeniden eğitildi. 14 Ocak 2020–30 Eylül 2021 arasında istasyon başına aynı 90 hedef tarihinde DSİ ölçümleriyle karşılaştırıldı. A modeli meteoroloji ve geçmiş debiyi, B modeli bunlara ek olarak kar örtüsü göstergelerini kullandı. DSİ verileri model eğitimine girmedi.

| İstasyon | Son DSİ | Son GloFAS | Ridge A | Ridge B | XGBoost A | XGBoost B |
|---|---:|---:|---:|---:|---:|---:|
| Akçasusurluk | 13,92 | 70,89 | 65,81 | 69,69 | 58,68 | 57,59 |
| Dikmencik | 7,71 | 11,68 | 14,28 | 14,58 | 17,77 | 17,36 |
| Tuzla | 14,88 | 68,54 | 75,49 | 77,79 | 77,68 | 81,32 |

Tablo ortalama mutlak hatayı (m³/s) verir. Düşük değer daha iyidir. Son DSİ ve son GloFAS sütunlarında yedi gün önceki günlük debi tahmin olarak kullanıldı. DSİ referansı yerel ölçüme erişim varsayar. Yerel ölçüm olmadan yapılan karşılaştırmada Akçasusurluk’ta XGBoost B son GloFAS değerini geçti. Kısa eğitim süresi, farklı kesitler ve veri yayın gecikmelerinin hesaba katılmaması genellemeyi sınırlar. [Hedef günler ve tahminler](dsi_tahminler.csv) · [Tüm metrikler](dsi_sonuclari.csv)

## 3. İlkbaharda kar örtüsü ve akış arasındaki gecikme

2019–2026 yıllarının mart, nisan ve mayıs aylarında biten haftalarda önceki haftanın karla kaplı alan oranından mevcut oran çıkarıldı. Her iki haftada da geçerli piksel oranı en az %15 olmalıydı. Eksik değerler doldurulmadı. Debi değişimi, ardışık iki haftanın günlük debi ortalamaları arasındaki farktır. Her satır, kar kaybı ile belirtilen hafta sonundaki debi değişiminin Pearson korelasyonunu verir. Beş gecikmede de aynı başlangıç haftaları kullanıldı.

| GloFAS havzası | Hafta | Aynı hafta | +7 gün | +14 gün | +21 gün | +28 gün |
|---|---:|---:|---:|---:|---:|---:|
| Çoruh | 88 | 0,123 | **0,448** | −0,047 | −0,156 | −0,054 |
| Yukarı Fırat | 89 | −0,016 | **0,395** | 0,020 | −0,075 | 0,008 |
| Yukarı Kızılırmak | 85 | 0,091 | 0,299 | −0,087 | −0,018 | 0,125 |
| Seyhan | 84 | −0,039 | 0,161 | 0,102 | −0,095 | 0,136 |
| Gediz | 81 | −0,205 | −0,317 | 0,058 | 0,106 | 0,002 |
| Yukarı Dicle | 83 | −0,103 | −0,039 | −0,024 | 0,072 | 0,087 |
| Susurluk | 74 | −0,172 | −0,217 | −0,079 | 0,267 | 0,048 |

Yılları bütün halinde 4.000 kez yeniden örnekleyerek hesaplanan yaklaşık %95 aralıkları bir haftalık gecikmede Çoruh için 0,317–0,535, Yukarı Fırat için 0,214–0,508 oldu. Sekiz yıl ve çoklu karşılaştırmalar nedeniyle bu aralıklar keşif amaçlıdır. Haftalık veriler erime suyunun kesin ulaşım süresini belirlemez. Kar örtüsü kaybı eriyen su hacmini doğrudan ölçmez. Yağış, sıcaklık ve barajların etkileri ayrıştırılmadı.

Aynı 2019–2021 ilkbahar haftalarında bir haftalık gecikme için DSİ ve GloFAS korelasyonları sırasıyla Dikmencik’te 0,213 ve 0,059 (35 hafta), Tuzla’da −0,017 ve 0,079 (31 hafta), Akçasusurluk’ta 0,086 ve −0,229 (31 hafta) oldu. Üç yıllık karşılaştırmada ortak ve güçlü bir örüntü görülmedi. [Gecikme sonuçları](kar_gecikme.csv)

## Kaynaklar ve tekrarlama

[DSİ yıllıkları](https://www.dsi.gov.tr/sayfa/detay/744) · [2016–2020 arşivi](https://cdniys.tarimorman.gov.tr/api/File/GetFile/425/Sayfa/744/1092/DosyaGaleri/20162020_akim_gozlem_yilliklari.zip) · [2021 yıllığı](https://cdniys.tarimorman.gov.tr/api/File/GetFile/425/Sayfa/744/1092/DosyaGaleri/dsi2021.pdf)

Proje kökünde `kariz_env/Scripts/python.exe -B reports/istasyon_ve_gecikme.py` komutu kayıtlı gözlemler ve proje verileriyle sonuçları yeniden üretir. PDF tablolarını sıfırdan çıkarmak için pypdfium2 kurulu bir ortamda `python reports/dsi_oku.py 20162020_akim_gozlem_yilliklari.zip dsi2021.pdf` çalıştırılır. Kullanılan fiziksel sayfalar 2019, 2020 ve 2021 sırasıyla E03A017 için 168, 159, 162, D15A290 için 631, 636, 651 ve D18A045 için 781, 778, 791’dir.
