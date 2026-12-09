# =============================================================================
# KarİZ — Proje Ayarları (config/ayarlar.py)
# =============================================================================
# Bu dosya projenin TÜM sabit değerlerini tek yerden yönetir.
# Bir şeyi değiştirmek istediğinizde sadece bu dosyaya bakmanız yeterli.
# =============================================================================

import os

# -----------------------------------------------------------------------------
# Google Earth Engine Ayarları
# -----------------------------------------------------------------------------

# GEE proje kimliği — Google Cloud Console'dan alınan ID
GEE_PROJE_ID = "kariz-510916"

# Sentinel-2 Surface Reflectance Harmonized koleksiyonu
# SR = Surface Reflectance (yüzey yansıması), gerçek zemin değerleri
# Harmonized = farklı uydu nesilleri (2A, 2B) arasında tutarlılık
SENTINEL2_KOLEKSIYON = "COPERNICUS/S2_SR_HARMONIZED"

# Türkiye sınırları veri seti — FAO GAUL (Global Administrative Unit Layers)
TURKIYE_SINIR_VERI = "FAO/GAUL/2015/level0"

# -----------------------------------------------------------------------------
# Analiz Parametreleri
# -----------------------------------------------------------------------------

# Bulut filtresi: Piksel başına maksimum bulut yüzdesi
# 30 → görüntünün %30'undan fazlası bulutluysa o görüntüyü atla
MAX_BULUT_YUZDESI = 30

# NDSI eşiği: Bu değerin üzerindeki pikseller kar sayılır
# Bilimsel literatürde standart değer 0.4'tür
# Kaynak: Hall, D.K. & Riggs, G.A. (2011) Remote Sensing of Environment
NDSI_ESIGI = 0.4

# Görsel üretim ölçeği (metre cinsinden piksel boyutu)
# 1000m = 1km → hızlı hesaplama için
# 500m veya 250m → daha hassas ama yavaş
HESAP_OLCEGI = 1000       # Hızlı hesaplama için
GORSEL_OLCEGI = 500       # Görseller için biraz daha hassas

# Harita görseli boyutu (piksel)
HARITA_BOYUTU = 2000

# -----------------------------------------------------------------------------
# Zaman Aralığı
# -----------------------------------------------------------------------------

# Analiz başlangıç yılı
BASLANGIC_YILI = 2015

# Analiz bitiş yılı (2026 = bu yıl dahil)
BITIS_YILI = 2026

# Kar sezonunu oluşturan aylar (Aralık dahil etmek için 12 de eklenebilir)
# Türkiye için kar ağırlıklı sezon: Aralık–Mart
KAR_AYLARI = [1, 2, 3, 12]  # Ocak, Şubat, Mart, Aralık

# Tüm yıl analizi için aylar
TUM_AYLAR = list(range(1, 13))

# -----------------------------------------------------------------------------
# Türkiye'nin 7 Coğrafi Bölgesinden 7 Temsili HydroSHEDS Havzası
# -----------------------------------------------------------------------------
# Her bölge için WWF/HydroSHEDS Level-6 havza sınırı, merkez koordinatı
# ve Copernicus GloFAS v4 akarsu çıkış (debi) noktası tanımlıdır.

BOLGELER = {
    "dogu_anadolu": {
        "kod": "dogu_anadolu",
        "bolge_adi": "Doğu Anadolu",
        "havza_adi": "Yukarı Fırat (Karasu)",
        "isim": "Doğu Anadolu — Yukarı Fırat (Karasu)",
        "kesit": "Kemah",
        "hybas_id": 2060668190,
        "lat": 39.70,
        "lon": 39.50,
        "glofas_lat": 39.60,
        "glofas_lon": 38.90,
        "alan_km2": 22703.9,
        "il": "Erzincan / Erzurum",
        "renk": "#1B4965"
    },
    "ic_anadolu": {
        "kod": "ic_anadolu",
        "bolge_adi": "İç Anadolu",
        "havza_adi": "Yukarı Kızılırmak",
        "isim": "İç Anadolu — Yukarı Kızılırmak",
        "kesit": "Sivas / Yamula",
        "hybas_id": 2060636260,
        "lat": 39.65,
        "lon": 36.80,
        "glofas_lat": 39.73,
        "glofas_lon": 37.02,
        "alan_km2": 34175.7,
        "il": "Sivas / Kayseri",
        "renk": "#B45309"
    },
    "karadeniz": {
        "kod": "karadeniz",
        "bolge_adi": "Karadeniz",
        "havza_adi": "Çoruh Havzası",
        "isim": "Karadeniz — Çoruh",
        "kesit": "Artvin / Borçka",
        "hybas_id": 2060005120,
        "lat": 40.65,
        "lon": 41.50,
        "glofas_lat": 41.18,
        "glofas_lon": 41.82,
        "alan_km2": 22011.6,
        "il": "Artvin / Bayburt",
        "renk": "#157F73"
    },
    "akdeniz": {
        "kod": "akdeniz",
        "bolge_adi": "Akdeniz",
        "havza_adi": "Seyhan Havzası",
        "isim": "Akdeniz — Seyhan",
        "kesit": "Adana / Çatalan",
        "hybas_id": 2060001450,
        "lat": 37.80,
        "lon": 35.50,
        "glofas_lat": 36.95,
        "glofas_lon": 35.25,
        "alan_km2": 20750.5,
        "il": "Adana / Kayseri",
        "renk": "#D97706"
    },
    "ege": {
        "kod": "ege",
        "bolge_adi": "Ege",
        "havza_adi": "Gediz Havzası",
        "isim": "Ege — Gediz",
        "kesit": "Manisa / Salihli",
        "hybas_id": 2060002830,
        "lat": 38.65,
        "lon": 28.40,
        "glofas_lat": 38.58,
        "glofas_lon": 27.95,
        "alan_km2": 16758.9,
        "il": "Manisa / İzmir",
        "renk": "#7C3AED"
    },
    "marmara": {
        "kod": "marmara",
        "bolge_adi": "Marmara",
        "havza_adi": "Susurluk Havzası",
        "isim": "Marmara — Susurluk",
        "kesit": "Bursa / M.Kemalpaşa",
        "hybas_id": 2060003240,
        "lat": 39.95,
        "lon": 28.50,
        "glofas_lat": 40.25,
        "glofas_lon": 28.35,
        "alan_km2": 23745.5,
        "il": "Bursa / Balıkesir",
        "renk": "#0284C7"
    },
    "guneydogu_anadolu": {
        "kod": "guneydogu_anadolu",
        "bolge_adi": "Güneydoğu Anadolu",
        "havza_adi": "Yukarı Dicle",
        "isim": "Güneydoğu Anadolu — Yukarı Dicle",
        "kesit": "Diyarbakır",
        "hybas_id": 2060690740,
        "lat": 37.85,
        "lon": 40.35,
        "glofas_lat": 37.85,
        "glofas_lon": 40.35,
        "alan_km2": 14656.1,
        "il": "Diyarbakır / Batman",
        "renk": "#BE123C"
    }
}

# Geriye dönük uyumluluk: SPI ve meteoroloji modülleri HAVZALAR sözlüğünü kullanır
HAVZALAR = BOLGELER

# Varsayılan bölge
VARSAYILAN_BOLGE = "dogu_anadolu"
VARSAYILAN_HAVZA = "dogu_anadolu"

# -----------------------------------------------------------------------------
# NASA POWER API Ayarları
# -----------------------------------------------------------------------------

# NASA POWER API temel URL
NASA_POWER_URL = "https://power.larc.nasa.gov/api/temporal/monthly/point"

# Çekilecek parametreler
# T2M   = 2m yükseklikteki hava sıcaklığı (°C)
# PRECTOTCORR = Toplam yağış (mm/gün)
# RH2M  = 2m yükseklikteki bağıl nem (%)
# WS10M = 10m yükseklikteki rüzgar hızı (m/s)
NASA_PARAMETRELER = ["T2M", "PRECTOTCORR", "RH2M", "WS10M"]

# Topluluk: RE = yenilenebilir enerji (geniş değişken seti içerir)
NASA_TOPLULUK = "RE"

# -----------------------------------------------------------------------------
# Makine Öğrenmesi Ayarları
# -----------------------------------------------------------------------------

# Eğitim/test ayrımı oranı
TEST_ORANI = 0.2  # %20 test, %80 eğitim

# XGBoost hiperparametreleri
# n_estimators: kaç ağaç öğrenilecek
# max_depth: her ağacın maksimum derinliği
# learning_rate: her adımda ne kadar öğrenilecek (küçük = stabil ama yavaş)
# subsample: her ağaç için kullanılacak veri oranı (overfitting önler)
XGBOOST_PARAMS = {
    "n_estimators": 200,
    "max_depth": 6,
    "learning_rate": 0.05,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "random_state": 42
}

# Random Forest hiperparametreleri
RF_PARAMS = {
    "n_estimators": 200,
    "max_depth": 10,
    "min_samples_split": 5,
    "random_state": 42
}

# Hedef değişken (tahmin edilecek)
# Akış birimi: m³/s (metre küp/saniye)
HEDEF_DEGISKEN = "akis_m3s"

# Model öznitelikleri (feature'lar)
OZNITELIKLER = [
    "kar_alani_km2",       # Havza kar örtüsü alanı (km²)
    "kar_alani_lag1",      # Önceki ay kar alanı (lag feature)
    "kar_alani_lag2",      # 2 ay önceki kar alanı
    "sicaklik_C",          # Ortalama sıcaklık (°C)
    "yagis_mm",            # Aylık toplam yağış (mm)
    "nem_yuzde",           # Bağıl nem (%)
    "ay",                  # Ay (1-12, mevsimsellik için)
    "yil",                 # Yıl (trend için)
    "sicaklik_kar_etkilesim"  # Sıcaklık × Kar (etkileşim özniteliği)
]

# -----------------------------------------------------------------------------
# Kuraklık Sınıflandırması (SPI — Standardized Precipitation Index)
# -----------------------------------------------------------------------------
# SPI: Yağışın istatistiksel anormalliğini ölçer
# Kaynak: McKee et al. (1993)

KURAKLIK_SEVIYELERI = {
    "asiri_nemli":    {"esik":  2.00, "etiket": "Aşırı Nemli",    "renk": "#0000FF", "icon": "💧"},
    "cok_nemli":      {"esik":  1.50, "etiket": "Çok Nemli",       "renk": "#4169E1", "icon": "🌧️"},
    "orta_nemli":     {"esik":  1.00, "etiket": "Orta Nemli",      "renk": "#6495ED", "icon": "🌦️"},
    "hafif_nemli":    {"esik":  0.50, "etiket": "Hafif Nemli",     "renk": "#87CEEB", "icon": "☁️"},
    "normal":         {"esik": -0.50, "etiket": "Normal",          "renk": "#90EE90", "icon": "✅"},
    "hafif_kuraklik": {"esik": -1.00, "etiket": "Hafif Kuraklık",  "renk": "#FFD700", "icon": "⚠️"},
    "orta_kuraklik":  {"esik": -1.50, "etiket": "Orta Kuraklık",   "renk": "#FFA500", "icon": "🔶"},
    "siddetli_kuraklik": {"esik": -2.00, "etiket": "Şiddetli Kuraklık", "renk": "#FF4500", "icon": "🔴"},
    "asiri_kuraklik": {"esik": -9.99, "etiket": "Aşırı Kuraklık", "renk": "#8B0000", "icon": "🚨"}
}

# -----------------------------------------------------------------------------
# Dosya Yolları
# -----------------------------------------------------------------------------

# Proje kök dizini (bu dosyanın iki üst klasörü)
PROJE_DIZINI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Veri dizinleri
HAM_VERI_DIZINI = os.path.join(PROJE_DIZINI, "data", "raw")
ISLENMIS_VERI_DIZINI = os.path.join(PROJE_DIZINI, "data", "processed")

# Model dizini
MODEL_DIZINI = os.path.join(PROJE_DIZINI, "models")

# Rapor ve görsel dizini
RAPOR_KOK_DIZINI = os.path.join(PROJE_DIZINI, "reports")
RAPOR_DIZINI = os.path.join(RAPOR_KOK_DIZINI, "gorseller")

# 7 Bölge alt dizinleri
BOLGE_HAM_DIZINI = os.path.join(HAM_VERI_DIZINI, "bolgeler")
BOLGE_ISLENMIS_DIZINI = os.path.join(ISLENMIS_VERI_DIZINI, "bolgeler")
BOLGE_MODEL_DIZINI = os.path.join(MODEL_DIZINI, "bolgeler")
YEDI_BOLGE_GEOJSON_DOSYA = os.path.join(HAM_VERI_DIZINI, "turkiye_7_bolge_hydrosheds.geojson")
YEDI_BOLGE_DENEY_VERISI_DOSYA = os.path.join(ISLENMIS_VERI_DIZINI, "kariz_7_bolge_deney_verisi.csv")
YEDI_BOLGE_KAR_ZAMAN_SERISI_DOSYA = os.path.join(ISLENMIS_VERI_DIZINI, "kar_zaman_serisi_7_bolge.csv")
YEDI_BOLGE_DENEY_SONUC_DOSYA = os.path.join(RAPOR_KOK_DIZINI, "bilimsel_deney_7_bolge.json")

# Önemli CSV dosyaları
KAR_ZAMAN_SERISI_DOSYA = os.path.join(ISLENMIS_VERI_DIZINI, "kar_zaman_serisi.csv")
METEOROLOJI_DOSYA      = os.path.join(ISLENMIS_VERI_DIZINI, "meteoroloji.csv")
MODEL_VERISI_DOSYA     = os.path.join(ISLENMIS_VERI_DIZINI, "model_verisi.csv")

# Model dosyaları
XGBOOST_MODEL_DOSYA = os.path.join(MODEL_DIZINI, "xgboost_model.pkl")
RF_MODEL_DOSYA      = os.path.join(MODEL_DIZINI, "rf_model.pkl")
SCALER_DOSYA        = os.path.join(MODEL_DIZINI, "scaler.pkl")

# -----------------------------------------------------------------------------
# Flask Web Ayarları
# -----------------------------------------------------------------------------

FLASK_HOST = "127.0.0.1"
FLASK_PORT = 5000
FLASK_DEBUG = True

# Gizli anahtar (session güvenliği için)
FLASK_GIZLI_ANAHTAR = "kariz-tubitak-2204A-gizli-anahtar-2025"

# -----------------------------------------------------------------------------
# Görsel Stil Ayarları (matplotlib)
# -----------------------------------------------------------------------------

GRAFIK_STILI = "dark_background"
GRAFIK_RENKLERI = ["#00D4FF", "#FF6B6B", "#4ECDC4", "#FFE66D", "#A8E6CF"]
GRAFIK_DPI = 150
GRAFIK_BOYUTU = (12, 6)
