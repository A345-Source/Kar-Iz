# -*- coding: utf-8 -*-
# Karİz Projesi - 5 Sayfalık PDF Özet Raporu Oluşturucu
# Çıktı: C:\Users\aliag\kariz\Kariz_Ozet_Raporu.pdf
import os
from fpdf import FPDF

PDF_CIKIS = r"C:\Users\aliag\kariz\Kariz_Ozet_Raporu.pdf"
FONT_PATH = r"C:\Windows\Fonts\arial.ttf"
FONT_BOLD_PATH = r"C:\Windows\Fonts\arialbd.ttf"
FONT_ITALIC_PATH = r"C:\Windows\Fonts\ariali.ttf"


class OzetPDF(FPDF):
    def header(self):
        self.set_font("Arial", "B", 9)
        self.set_text_color(70, 70, 70)
        self.cell(0, 6, "Karİz - TUBITAK 2204-A Coğrafya Araştırma Projesi", ln=True, align="L")
        self.set_draw_color(0, 102, 204)
        self.set_line_width(0.5)
        self.line(10, self.get_y(), self.w - 10, self.get_y())
        self.ln(2)

    def footer(self):
        self.set_y(-15)
        self.set_font("Arial", "I", 8)
        self.set_text_color(120, 120, 120)
        self.cell(0, 8, f"Sayfa {self.page_no()} / 5  |  Karİz - Yukari Firat (Karasu) Havza Projesi", align="C")


def baslik(pdf, metin, boyut=13):
    pdf.set_font("Arial", "B", boyut)
    pdf.set_text_color(0, 70, 140)
    pdf.cell(0, 8, metin, ln=True)
    pdf.ln(1)


def alt_baslik(pdf, metin):
    pdf.set_font("Arial", "B", 10)
    pdf.set_text_color(0, 102, 204)
    pdf.cell(0, 7, metin, ln=True)
    pdf.ln(1)


def paragraf(pdf, metin, boyut=10):
    pdf.set_font("Arial", "", boyut)
    pdf.set_text_color(40, 40, 40)
    pdf.multi_cell(0, 6, metin)
    pdf.ln(2)


def madde(pdf, metin):
    pdf.set_font("Arial", "", 10)
    pdf.set_text_color(40, 40, 40)
    pdf.cell(6, 6, "-", ln=False)
    pdf.multi_cell(0, 6, metin)
    pdf.ln(1)


def tablo(pdf, basliklar, satirlar, genislikler=None, boyut=9):
    pdf.set_font("Arial", "B", boyut)
    pdf.set_text_color(255, 255, 255)
    pdf.set_fill_color(0, 102, 204)
    if genislikler is None:
        genislikler = [float(pdf.w - 20) / len(basliklar)] * len(basliklar)
    for i, b in enumerate(basliklar):
        pdf.cell(genislikler[i], 7, b, border=1, fill=True, align="C")
    pdf.ln()
    pdf.set_font("Arial", "", boyut)
    pdf.set_text_color(40, 40, 40)
    for satir in satirlar:
        for i, hucre in enumerate(satir):
            pdf.cell(genislikler[i], 7, str(hucre), border=1, align="C")
        pdf.ln()
    pdf.ln(2)


def main():
    pdf = OzetPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_left_margin(15)
    pdf.set_right_margin(15)
    pdf.add_font("Arial", "", FONT_PATH)
    pdf.add_font("Arial", "B", FONT_BOLD_PATH)
    pdf.add_font("Arial", "I", FONT_ITALIC_PATH)

    # ========================== SAYFA 1: KAPAK / OZET ==========================
    pdf.add_page()
    pdf.set_font("Arial", "B", 22)
    pdf.set_text_color(0, 70, 140)
    pdf.ln(30)
    pdf.cell(0, 10, "Karİz", ln=True, align="C")
    pdf.set_font("Arial", "B", 15)
    pdf.set_text_color(0, 102, 204)
    pdf.cell(0, 8, "Uydu Tabanli Uzaktan Algilama ve Makine Ogrenmesi Destekli", ln=True, align="C")
    pdf.cell(0, 8, "Kar Ortusu Izleme Sistemi: Yukari Firat (Karasu) Havzasi'nda", ln=True, align="C")
    pdf.cell(0, 8, "7 Gunluk Akarsu Akisi Tahmini ve Kar Bilgisinin Katkisinin Arastirilmasi", ln=True, align="C")
    pdf.ln(10)
    pdf.set_font("Arial", "", 12)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 6, "Kisa Ad: Karİz", ln=True, align="C")
    pdf.cell(0, 6, "Alan: Coğrafya / Fiziki Coğrafya, Hidroloji, Uzaktan Algilama ve CBS", ln=True, align="C")
    pdf.cell(0, 6, "Turkiye Ulusal Bilimsel ve Teknolojik Arastirma Kurumu (TUBITAK)", ln=True, align="C")
    pdf.cell(0, 6, "2204-A Lise Ogrencileri Arastirma Projeleri Yarismasi", ln=True, align="C")
    pdf.ln(12)
    pdf.set_draw_color(0, 102, 204)
    pdf.line(60, pdf.get_y(), 150, pdf.get_y())
    pdf.ln(10)

    paragraf(pdf, "OZET", boyut=13)
    paragraf(
        pdf,
        "Türkiye'nin dogu havzalarindaki akarsu rejiminin buyuk bolumu daglik alanlardaki kis kar birikimi ve ilkbahar kar erimesiyle beslenmektedir. "
        "Bu araştirmanın temel amacı, Yukari Firat (Karasu) Havzasi'nda (WWF HydroSHEDS Level-6, HYBAS_ID 2266, alan: 22.703,9 km²) ESA Sentinel-2 "
        "L2A uydu görüntülerinden NDSI (Normalized Difference Snow Index) yöntemiyle elde edilen kar ortusu bilgilerinin (SCA, Delta SCA), sıcaklık ve yağış "
        "verilerine dayanan 7 gunluk akarsu akisi tahmin modellerinin dogruluğunu ne ölçüde iyileştirdiğini gerçek verilerle sınamaktır. "
        "Calisma kapsaminda 2019-2024 donemini kapsayan 315 haftalik gerçek veri seti kullanilmistir.",
    )
    paragraf(pdf, "Ana Bulgular", boyut=11)
    madde(pdf, "Sentinel-2 NDSI kar ortusu orani ile bagimsiz ECMWF ERA5-Land kar ortusu urunu arasinda r = 0.960 duzeyinde guculu bir uyum gorulmustur.")
    madde(pdf, "Kis doneminde kar bilgisinin eklenmesi MAE hatasini %37.34 azalmistir (Model A vs Model B, XGBoost).")
    madde(pdf, "Genel test doneminde (2023-2024, n=105) Ridge Model B (Kar Var) NSE = 0.901 ile en basarili model olmuştur.")
    madde(pdf, "XGBoost Model B genel MAE hatasini %2.22 azalmist, XGBoost Model A'ya gore daha iyi genelleme gostermistir.")

    # ========================== SAYFA 2: GIRIS & HAVZA SECIMI ==========================
    pdf.add_page()
    baslik(pdf, "1. Giris ve Arastirma Sorusu")
    paragraf(
        pdf,
        "Daglik havzalarda kar ortusu, kis yağisini katı fazda depolayarak ilkbahar ve erken yaz donemindeki nehir akisini duzenleyen temel hidrolojik unsurdur. "
        "Yuksek rakimli havzalarda yer istasyonu yondugunun dusuk olmasindan dolayi kar birikiminin mekansal dagilimini dogrudan ölçmek zordur. Bu calismada Karİz "
        "projesinde, Sentinel-2 uydu gorsellerinden elde edilen kar ortusu bilgilerinin, sicaklık, bagis ve gecmis akis verilerine dayanan 7 gunluk akarsu akisi tahmin modeline eklenildiğinde "
        "tahmin hatasinin (MAE, RMSE, NSE, R²) nasıl degistigi arastirilmistir."
    )
    paragraf(
        pdf,
        "Temel Arastirma Sorusu: Yukari Firat (Karasu) Havzasi'nda ESA Sentinel-2 L2A uydu gorsellerinden elde edilen NDSI kar ortusu gostergeleri, sicaklık, bagis ve gecmis akis verilerine dayanan 7 gunluk akarsu akisi tahmin modeline eklendiğinde tahmin hatasini ne measure degistirir?"
    )
    paragraf(
        pdf,
        "Alt Arastirma Sorulari:\n"
        "1. Sentinel-2 NDSI tabanli kar ortusu orani ile bagimsiz ERA5-Land kar ortusu urunu arasinda tutarlilik nedir?\n"
        "2. Kar ortusu bilgisinin katkisi basit dogrusal model (Ridge) ile dogrusal olmayan agac modeli (XGBoost) arasinda farklilik gosterir mi?\n"
        "3. Kar bilgisinin tahmin hatasina etkisi kis, ilkbahar ve yaz-sonbahar mevsiminlerde nasıl degismektedir?"
    )

    alt_baslik(pdf, "1.1 Havza Secimi ve Karşılaştirma Analizi (100 Puan Uzerinde)")
    tablo(
        pdf,
        ["Olcüt", "Ağırlık", "Yukari Firat (Karasu)", "Yukari Kizilirmak", "Coruh Havzasi"],
        [
            ["Akis Verisi Erişilebilirligi", "%30", "21/30", "22/30", "14/30"],
            ["Kar Ortusunun Baskinligi", "%25", "24/25", "17/25", "23/25"],
            ["Uydu & Meteoroloji Durumu", "%20", "14/20", "16/20", "10/20"],
            ["Baraj Etkisi Yonetilebilirligi", "%15", "10/15", "11/15", "4/15"],
            ["Uygulanabilirlik & Ozgunluk", "%10", "9/10", "8/10", "5/10"],
            ["TOPLAM PUAN", "%100", "78/100 (Secildi)", "74/100 (Yedek)", "56/100 (Elendi)"],
        ],
        genislikler=[40, 18, 38, 30, 30],
    )
    paragraf(
        pdf,
        "Coruh Havzasi, Yusufeli ve Deriner gibi devasa baraj kaskatlari nedeniyle dogal akis nitesini kaybetmistir. Dogu Karadeniz kis bulutlulugu da Sentinel-2 optik gorsellerinde buyuk bosluklar biraktigi icin elenmistir. "
        "Yukari Firat (Karasu Memba Alt Havzasi), Turkiye'de kar-akisi iliskisinin en belirgin ve literaturde en iyi dogrulanmis sahadir. Keban Baraji rezervuar alanina girmeden onceki memba istasyonları secilerek antropojenik baraj etkisi asgariye indirilmistir."
    )

    # ========================== SAYFA 3: VERI & DENEY TASARIMI ==========================
    pdf.add_page()
    baslik(pdf, "2. Veri Envanteri ve Deney Tasarimi")
    paragraf(
        pdf,
        "Veri seti, 2019-01-15 / 2022-12-31 egitim donemi (n=210 hafta) ve 2023-01-01 / 2024-12-23 bagimsiz test donemi (n=105 hafta) olarak kronolojik olarak ayrilmistir. "
        "Veri sizintisini (data leakage) onlemek icin her iki modelde ayni veri oranlari ve ayni hata metrikleri kullanilmistir."
    )

    alt_baslik(pdf, "2.1 Dogrulanmis Veri Kaynaklari (2019-2024, n=315 Hafta)")
    tablo(
        pdf,
        ["Veri Türü", "Kaynak", "Cozunurluk / Siklik", "Donem"],
        [
            ["Uydu Goruntusu", "ESA Sentinel-2 L2A (Copernicus/GEE)", "10m (B03) & 20m (B11), Haftalik", "2016-2024"],
            ["Meteoroloji", "ECMWF ERA5-Land & NASA POWER", "0.1° (~9 km), Gunluk", "2016-2024"],
            ["Akarsu Akisi", "Copernicus CEMS GloFAS v4", "Gunluk (m³/s), Kemah kesiti", "2019-2024"],
            ["Havza Siniri", "WWF HydroSHEDS Level-6", "HYBAS_ID 2266", "Statik"],
        ],
        genislikler=[30, 55, 55, 40],
    )
    paragraf(
        pdf,
        "NDSI = (B03 - B11) / (B03 + B11) > 0.40 ve B03 > 0.10 kriteriyle kar ortusu hesaplanmistir. Gecerli piksel orani %15'in altindaki haftalar (serinin %4.7'si) sifir kar sayilmamis, "
        "veri sizintisiz ileri tali (forward-fill) ile doldurulmustur. Akis verisi Copernicus CEMS GloFAS v4 yeniden analizi (Karasu Nehri Kemah kesiti: 39.60°N, 38.90°E, gunluk m³/s) uzerinden temin edilmistir."
    )

    alt_baslik(pdf, "2.2 Model Degiskenleri (Hedef: 7 Gun Sonrasi Akis, Q_t+7)")
    tablo(
        pdf,
        ["Model", "Girdiler", "Degisken Sayisi"],
        [
            ["Referans (Persistence)", "Q_t+7 = Q_t", "1"],
            ["Model A (Kar Verisiz)", "Q_t, Q_t-1, Q_t-2, T_t, P_t, ortalama T_7g, toplam P_7g", "7"],
            ["Model B (Kar Verili)", "Model A girdileri + SCA_t, Delta SCA_7g, SCA x max(0, T_t)", "10"],
        ],
        genislikler=[40, 100, 40],
    )
    paragraf(
        pdf,
        "Ridge regresyon ve XGBoost algoritmalari altinda Model A (Kar Yok) ve Model B (Kar Var) yapilari karsilastirilmistir. Model B'de kar ortusu bilgilerinin eklenmesi, "
        "kis birikim donemlerinde ozellikle cok onemli bir katki saglamistir."
    )

    # ========================== SAYFA 4: BULGULAR & SONUCLAR ==========================
    pdf.add_page()
    baslik(pdf, "3. Bulgular ve Test Sonuclari (2023-2024, n=105)")
    tablo(
        pdf,
        ["Model", "MAE (m³/s)", "RMSE (m³/s)", "R²", "NSE", "PBIAS (%)"],
        [
            ["Referans (Persistence)", "19.20", "31.11", "0.808", "0.808", "-1.18"],
            ["Ridge Model A (Kar Yok)", "15.72", "26.05", "0.865", "0.865", "-4.58"],
            ["Ridge Model B (Kar Var)", "14.49", "22.37", "0.901", "0.901", "-2.48"],
            ["XGBoost Model A (Kar Yok)", "15.80", "25.70", "0.869", "0.869", "-4.40"],
            ["XGBoost Model B (Kar Var)", "15.45", "23.99", "0.886", "0.886", "+3.65"],
        ],
        genislikler=[45, 28, 28, 20, 20, 25],
    )
    paragraf(
        pdf,
        "Model B (Kar Var), Model A (Kar Yok) nayina gore genel test doneminde MAE hatasini dusurmustur. Ridge regresyon Model B, NSE = 0.901 ile tum modelleri geride birakmistir. "
        "XGBoost Model B ise genel MAE hatasini %2.22 azalmist, kis doneminde %37.34 iyilesme saglamistir."
    )

    alt_baslik(pdf, "3.1 Mevsimsel Hata Analizi (XGBoost Model A vs B)")
    tablo(
        pdf,
        ["Donem", "Aralar", "n", "MAE Iyilesmesi"],
        [
            ["Kis Birikim", "Aralik - Subat", "27", "%37.34 dusus"],
            ["Yaz-Sonbahar", "Haziran - Kasım", "52", "%7.44 dusus"],
            ["Ilkbahar Erime", "Mart - Mayis", "26", "%20.47 artis"],
        ],
        genislikler=[35, 45, 15, 45],
    )
    paragraf(
        pdf,
        "Ilkbahar erime doneminde XGBoost Model B'de MAE %20.47 artmistir. Bu durum, sadece 4 ilkbahar mevsimi iceren egitim setinde agac tabanli modelin asiri uc taskin piklerini ekstrapole edememesinden kaynaklanmistir. "
        "Buna karsin duzgun duzgun dogrusal Ridge B modeli genel test doneminde NSE = 0.901 ile en yuksek genelleme basarisini gostermistir."
    )

    alt_baslik(pdf, "3.2 Bagimsiz Tutarlilik Kontrolu")
    paragraf(
        pdf,
        "2019-2024 haftalik serisinde Sentinel-2 NDSI kar ortusu orani ile bagimsiz ECMWF ERA5-Land kar ortusu urunu arasinda r = 0.960 Pearson korelasyonu saptanmistir. "
        "Bu, uydu tabanli kar ortusu haritalarinin bagimsiz reanaliz verileriyle tutarlı oldugunu gostermektedir."
    )

    # ========================== SAYFA 5: SINIRLILIKLAR & SONUCLAR ==========================
    pdf.add_page()
    baslik(pdf, "4. Sinirlar, Kaynakca ve Sonuc")

    alt_baslik(pdf, "4.1 Sinirlar ve Bilimsel Duruluk Beyanlari")
    madde(pdf, "NDSI su hacmi degildir: NDSI yatay kar ortusu alanini olcer; kar derinligi veya Kar Su Esdegeri (SWE) verisinin yerine gecmez.")
    madde(pdf, "Akis verisinin niteligi: DSI Akim Gozlem Istasyonlarinin gunluk sayisal verilerine dogrudan API erisimi bulunmadigindan, modelleme Copernicus CEMS GloFAS v4 yeniden analizi debisi uzerinde gerceklestirilmistir.")
    madde(pdf, "Model secimi dersi: Karmaşık modeller (XGBoost) sinirli orneklemde (210 hafta) otomatik olarak en iyi sonucu vermez; duzgun dogrusal modeller (Ridge) daha yuksek genelleme basarisi gostermistir.")
    madde(pdf, "Akis dusuklugu sadece hidrolojik dusuk akis riski olarak tanimlanmistir; tarimsal veya meteorolojik kuraklikla karistirilmamistir.")

    alt_baslik(pdf, "4.2 Kaynakca")
    kaynakca = [
        "Akyurek, Z., & Sorman, A. U. (2011). Investigation of the snow-cover dynamics in the Upper Euphrates Basin of Turkey using remotely sensed snow-cover products and hydrometeorological data. Hydrological Processes, 25(23), 3637-3648.",
        "Dozier, J. (1989). Spectral signature of alpine snow cover from the Landsat Thematic Mapper. Remote Sensing of Environment, 28, 9-22.",
        "Hall, D. K., Riggs, G. A., & Salomonson, V. V. (1995). Development of methods for mapping global snow cover using moderate resolution imaging spectroradiometer data. Remote Sensing of Environment, 54(2), 127-140.",
        "Harrigan, S., et al. (2020). GloFAS-ERA5 operational global river discharge reanalysis 1979-present. Earth System Science Data, 12(3), 2043-2060.",
        "Lehner, B., & Grill, G. (2013). Global river hydrography and network routing: baseline data and new approaches to study the world's large river systems (HydroSHEDS/HydroBASINS). Hydrological Processes, 27(15), 2171-2186.",
        "McKee, T. B., Doesken, N. J., & Kleist, J. (1993). The relationship of drought frequency and duration to time scales. Proceedings of the 8th Conference on Applied Climatology, 179-183.",
        "Munoz-Sabater, J., et al. (2021). ERA5-Land: a state-of-the-art global reanalysis dataset for land applications. Earth System Science Data, 13(9), 4349-4383.",
        "Nash, J. E., & Sutcliffe, J. V. (1970). River flow forecasting through conceptual models part I—A discussion of principles. Journal of Hydrology, 10(3), 282-290.",
    ]
    for i, k in enumerate(kaynakca, 1):
        pdf.set_font("Arial", "", 9)
        pdf.set_text_color(40, 40, 40)
        pdf.cell(8, 5, f"{i}.", ln=False)
        pdf.multi_cell(0, 5, k)
        pdf.ln(1)

    pdf.ln(4)
    baslik(pdf, "Sonuc", boyut=12)
    paragraf(
        pdf,
        "Sonuc olarak, uydu kaynakli kar ortusu gostergelerinin genel akis tahmin hatasini (RMSE ve NSE) tutarlı bir sekinde iyiledigini, ancak kisira zaman serilerinde sade duzgun dogrusal modellerin (Ridge B, NSE=0.901) "
        "daha karmaşik agac tabanli modellere (XGBoost B, NSE=0.886) kiyasla daha kararlı genelleme yaptigini ortaya konmustur. Karİz projesi, Yukari Firat (Karasu) Havzasi'nda kar bilgisinin akis tahminindeki "
        "katkisini nicel olarak kanitlamakta ve gelecek calismalarda DSI Akim Gozlem Yilliklarini sayisallaştirarak dogrulama onermemektedir."
    )

    pdf.output(PDF_CIKIS)
    print(f"PDF olusturuldu: {PDF_CIKIS}")
    print(f"Sayfa sayisi: {pdf.page_no()}")


if __name__ == "__main__":
    main()