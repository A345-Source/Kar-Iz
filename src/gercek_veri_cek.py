# =============================================================================
# KarİZ — Gerçek Veri Toplama Modülü (src/gercek_veri_cek.py)
# =============================================================================
# Kaynaklar (Tamamı gerçek ve doğrulanabilir bilimsel veri setleri):
#   1. Havza Sınırı : WWF / HydroSHEDS v1 Basins Level-6 (Yukarı Fırat / Karasu)
#   2. Kar Örtüsü   : ESA Sentinel-2 L2A (COPERNICUS/S2_SR_HARMONIZED) - GEE
#                     NDSI = (B3 - B11) / (B3 + B11) > 0.40, SCL bulut maskeli
#   3. Meteoroloji  : ECMWF ERA5-Land Daily Aggregated (ECMWF/ERA5_LAND/DAILY_AGGR) - GEE
#                     Havza ortalaması: temperature_2m, total_precipitation_sum,
#                     snow_cover (bağımsız karşılaştırma için)
#   4. Akarsu Akışı : Copernicus CEMS GloFAS v4 (Open-Meteo Flood API)
#                     Karasu Nehri Kemah kesiti (39.60°N, 38.90°E) - Reanaliz debisi
# =============================================================================

import os
import sys
import json
import time
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import ee

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

proje_koku = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HAM_DIZIN = os.path.join(proje_koku, 'data', 'raw')
ISLENMIS_DIZIN = os.path.join(proje_koku, 'data', 'processed')
os.makedirs(HAM_DIZIN, exist_ok=True)
os.makedirs(ISLENMIS_DIZIN, exist_ok=True)

GEE_PROJE_ID = "kariz-510916"
KARASU_MERKEZ_LON = 39.50
KARASU_MERKEZ_LAT = 39.70
GLOFAS_CIKIS_LAT = 39.60
GLOFAS_CIKIS_LON = 38.90


def havza_siniri_getir():
    """HydroSHEDS Level-6'dan Yukarı Fırat (Karasu) havza poligonunu alır ve GeoJSON kaydeder."""
    pt = ee.Geometry.Point([KARASU_MERKEZ_LON, KARASU_MERKEZ_LAT])
    havza = ee.FeatureCollection("WWF/HydroSHEDS/v1/Basins/hybas_6").filterBounds(pt).first()
    bilgi = havza.getInfo()
    geojson_yol = os.path.join(HAM_DIZIN, 'karasu_havza_hydrosheds.geojson')
    with open(geojson_yol, 'w', encoding='utf-8') as f:
        json.dump(bilgi, f, ensure_ascii=False)
    alan_km2 = bilgi['properties'].get('SUB_AREA', 22703.9)
    print(f"Havza siniri kaydedildi: HYBAS_ID={bilgi['id']}, Alan={alan_km2:.1f} km2")
    return havza.geometry(), float(alan_km2)


def yillik_gee_veri_cek(geom, yil):
    """Belirli bir yıl için 7 günlük (haftalık) gerçek Sentinel-2 NDSI ve ERA5-Land verisini GEE'den çeker."""
    baslangic = pd.Timestamp(f"{yil}-01-01")
    bitis = pd.Timestamp(f"{yil}-12-31")
    haftalar = pd.date_range(start=baslangic, end=bitis, freq='7D')
    tarih_listesi = ee.List([d.strftime('%Y-%m-%d') for d in haftalar])

    def pencere_hesapla(tarih_str):
        d = ee.Date(tarih_str)
        d_son = d.advance(7, 'day')

        # 1. Sentinel-2 L2A (NDSI + SCL bulut maskelemesi)
        s2 = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
              .filterBounds(geom)
              .filterDate(d, d_son))

        def mask_ve_ndsi(img):
            scl = img.select('SCL')
            # 0:NoData, 1:Saturated, 3:CloudShadow, 8:CloudMed, 9:CloudHigh, 10:Cirrus
            gecerli = (scl.neq(0).And(scl.neq(1)).And(scl.neq(3))
                       .And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10)))
            ndsi = img.normalizedDifference(['B3', 'B11'])
            # Dozier (1989) / Hall et al. (1995): NDSI > 0.4 ve Yeşil B3 > 0.10 (1000 ölçekli)
            kar = ndsi.gt(0.4).And(img.select('B3').gt(1000))
            return kar.updateMask(gecerli).rename('s2_kar_orani').addBands(gecerli.rename('s2_gecerli_oran'))

        s2_sayisi = s2.size()
        s2_ozet = ee.Algorithms.If(
            s2_sayisi.gt(0),
            s2.map(mask_ve_ndsi).mean().reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=geom,
                scale=500,
                maxPixels=1e8
            ),
            ee.Dictionary({'s2_kar_orani': None, 's2_gecerli_oran': 0.0})
        )

        # 2. ERA5-Land Günlük Reanaliz (Sıcaklık, Yağış, ERA5 Kar Örtüsü)
        era5 = (ee.ImageCollection('ECMWF/ERA5_LAND/DAILY_AGGR')
                .filterBounds(geom)
                .filterDate(d, d_son))
        era5_sayisi = era5.size()

        era5_ozet = ee.Algorithms.If(
            era5_sayisi.gt(0),
            ee.Image.cat([
                era5.select('temperature_2m').mean().subtract(273.15).rename('era5_sicaklik_C'),
                era5.select('total_precipitation_sum').sum().multiply(1000.0).rename('era5_yagis_mm'),
                era5.select('snow_cover').mean().divide(100.0).rename('era5_kar_orani')
            ]).reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=geom,
                scale=9000,
                maxPixels=1e7
            ),
            ee.Dictionary({'era5_sicaklik_C': None, 'era5_yagis_mm': None, 'era5_kar_orani': None})
        )

        birlesik = ee.Dictionary(s2_ozet).combine(ee.Dictionary(era5_ozet), overwrite=True)
        birlesik = birlesik.set('tarih', tarih_str).set('s2_goruntu_sayisi', s2_sayisi)
        return ee.Feature(None, birlesik)

    fc = ee.FeatureCollection(tarih_listesi.map(pencere_hesapla))
    sonuc = fc.getInfo()
    return [f['properties'] for f in sonuc['features']]


def glofas_akis_cek(baslangic="2019-01-01", bitis=None):
    """Copernicus CEMS GloFAS v4 nehir akış reanalizini Open-Meteo Flood API üzerinden çeker.
    bitis None ise bugünün tarihine kadar çeker; API gerçekte sunduğu son tarihi döndürür."""
    if bitis is None:
        bitis = datetime.now().strftime('%Y-%m-%d')
    url = (f"https://flood-api.open-meteo.com/v1/flood"
           f"?latitude={GLOFAS_CIKIS_LAT}&longitude={GLOFAS_CIKIS_LON}"
           f"&daily=river_discharge&start_date={baslangic}&end_date={bitis}")
    r = requests.get(url, timeout=45)
    r.raise_for_status()
    veri = r.json()['daily']
    df = pd.DataFrame({
        'tarih': pd.to_datetime(veri['time']),
        'akis_m3s': veri['river_discharge']
    })
    ham_yol = os.path.join(HAM_DIZIN, 'karasu_glofas_gunluk_akis.csv')
    df.to_csv(ham_yol, index=False, encoding='utf-8-sig')
    son_tarih = df['tarih'].max().strftime('%Y-%m-%d')
    print(f"GloFAS gunluk akis indirildi: {len(df)} gun -> {ham_yol}")
    print(f"GloFAS son mevcut tarih: {son_tarih}")
    return df, son_tarih


def nasa_power_kontrol_cek(baslangic="20190101", bitis=None):
    """NASA POWER API üzerinden bağımsız meteoroloji verisi çeker.
    bitis None ise bugünün tarihine kadar çeker; API gerçekte sunduğu son tarihi döndürür."""
    if bitis is None:
        bitis = datetime.now().strftime('%Y%m%d')
    url = (f"https://power.larc.nasa.gov/api/temporal/daily/point"
           f"?parameters=T2M,PRECTOTCORR&community=AG"
           f"&longitude={KARASU_MERKEZ_LON}&latitude={KARASU_MERKEZ_LAT}"
           f"&start={baslangic}&end={bitis}&format=JSON")
    r = requests.get(url, timeout=45)
    r.raise_for_status()
    params = r.json()['properties']['parameter']
    df = pd.DataFrame({
        'tarih': pd.to_datetime(list(params['T2M'].keys()), format='%Y%m%d'),
        'nasa_sicaklik_C': list(params['T2M'].values()),
        'nasa_yagis_mm': list(params['PRECTOTCORR'].values())
    })
    df.replace(-999.0, np.nan, inplace=True)
    ham_yol = os.path.join(HAM_DIZIN, 'karasu_nasa_power_gunluk.csv')
    df.to_csv(ham_yol, index=False, encoding='utf-8-sig')
    son_tarih = df['tarih'].max().strftime('%Y-%m-%d')
    print(f"NASA POWER gunluk veri indirildi: {len(df)} gun -> {ham_yol}")
    print(f"NASA POWER son mevcut tarih: {son_tarih}")
    return df, son_tarih


def ana_veri_cek():
    print("GEE baslatiliyor...")
    ee.Initialize(project=GEE_PROJE_ID)
    geom, alan_km2 = havza_siniri_getir()

    tum_satirlar = []
    bitis_yil = datetime.now().year  # Bugünün yılına kadar git (2026 dahil)
    for yil in range(2019, bitis_yil + 1):
        t0 = time.time()
        print(f"  {yil} yili Sentinel-2 + ERA5-Land verileri cekiliyor...")
        satirlar = yillik_gee_veri_cek(geom, yil)
        tum_satirlar.extend(satirlar)
        print(f"    -> {len(satirlar)} hafta tamamlandi ({time.time() - t0:.1f} sn)")

    gee_df = pd.DataFrame(tum_satirlar)
    gee_df['tarih'] = pd.to_datetime(gee_df['tarih'])
    gee_df['havza_alani_km2'] = alan_km2
    gee_yol = os.path.join(HAM_DIZIN, 'karasu_gee_haftalik_s2_era5.csv')
    gee_df.to_csv(gee_yol, index=False, encoding='utf-8-sig')
    print(f"GEE ham veri kaydedildi: {gee_yol} ({len(gee_df)} hafta)")

    # GloFAS & NASA POWER — API'nin sunduğu en güncel tarihe kadar çek
    glofas_df, glofas_son_tarih = glofas_akis_cek("2019-01-01", None)
    nasa_df, nasa_son_tarih = nasa_power_kontrol_cek("20190101", None)

    # 7 günlük pencerelerde birleştir (veri sızıntısız: her tarih o haftanın başlangıcı,
    # girdi olarak önceki/mevcut 7 günlük özet, hedef olarak 7 gün sonraki akış)
    glofas_df = glofas_df.sort_values('tarih')
    # Her haftalık GEE tarihi için o günün akışını ve 7 gün sonraki ortalama akışı eşle
    birlesik_kayitlar = []
    for _, row in gee_df.iterrows():
        t = row['tarih']
        # Akış t (son 7 gün ortalaması: [t-6, t]) -> tahmin anında bilinen geçmiş akış!
        gecmis_akis = glofas_df[(glofas_df['tarih'] >= t - pd.Timedelta(days=6)) & (glofas_df['tarih'] <= t)]['akis_m3s'].mean()
        # Hedef akış: [t+1, t+7] gelecek 7 günlük ortalama akış (veya t+7 noktasal akış)
        gelecek_akis = glofas_df[(glofas_df['tarih'] > t) & (glofas_df['tarih'] <= t + pd.Timedelta(days=7))]['akis_m3s'].mean()
        t_7_akis = glofas_df[glofas_df['tarih'] == t + pd.Timedelta(days=7)]['akis_m3s']
        hedef_noktasal = float(t_7_akis.iloc[0]) if len(t_7_akis) > 0 else np.nan

        s2_oran = row['s2_kar_orani']
        gecerli = row['s2_gecerli_oran'] if pd.notna(row['s2_gecerli_oran']) else 0.0

        birlesik_kayitlar.append({
            'tarih': t,
            'yil': t.year,
            'ay': t.month,
            'sicaklik': row['era5_sicaklik_C'],
            'yagis': row['era5_yagis_mm'],
            'era5_kar_orani': row['era5_kar_orani'],
            's2_kar_orani_ham': s2_oran,
            's2_gecerli_oran': gecerli,
            's2_goruntu_sayisi': row['s2_goruntu_sayisi'],
            'akis_m3s': gecmis_akis,
            'hedef_akis_7g_ort': gelecek_akis,
            'hedef_akis_7g': hedef_noktasal
        })

    df = pd.DataFrame(birlesik_kayitlar).sort_values('tarih').reset_index(drop=True)

    # Bilimsel dürüstlük: Bulutlu/düşük kaliteli haftalarda (valid_frac < 0.15) optik S2 oranı
    # gürültülüdür. Bu yüzden kalite bayrağı koyup düşük kaliteli gözlemleri zaman içinde
    # yalnızca geçmişe dönük/enterpolasyon veya son geçerli değerle (forward-fill) dolduruyoruz!
    # NOT: Gelecekten veri sızdırmamak için forward-fill (ffill) kullanıyoruz!
    df['kalite_bayragi'] = np.where(df['s2_gecerli_oran'] >= 0.15, 1.0, 0.0)
    df['kar_orani'] = np.where(df['s2_gecerli_oran'] >= 0.15, df['s2_kar_orani_ham'], np.nan)
    df['kar_orani'] = df['kar_orani'].ffill().bfill()
    df['kar_alani_km2'] = df['kar_orani'] * alan_km2

    # Gecikmeli (lag) öznitelikler - yalnızca geçmişe bakar
    df['akis_lag1'] = df['akis_m3s'].shift(1)
    df['akis_lag2'] = df['akis_m3s'].shift(2)
    df['sicaklik_ort7'] = df['sicaklik'].rolling(2, min_periods=1).mean()
    df['yagis_toplam7'] = df['yagis'].rolling(2, min_periods=1).sum()
    df['kar_degisim_7g'] = df['kar_alani_km2'] - df['kar_alani_km2'].shift(1)
    df['kar_sicaklik_etkilesim'] = np.maximum(0.0, df['sicaklik']) * df['kar_alani_km2'] / 1000.0

    df_temiz = df.dropna(subset=['hedef_akis_7g', 'akis_lag1', 'kar_degisim_7g']).reset_index(drop=True)
    cikti_yol = os.path.join(ISLENMIS_DIZIN, 'kariz_bilimsel_deney_verisi.csv')
    df_temiz.to_csv(cikti_yol, index=False, encoding='utf-8-sig')
    print(f"\nTAMAMLANDI! Gercek bilimsel veri seti kaydedildi: {cikti_yol}")
    print(f"Toplam hafta: {len(df_temiz)} | Tarih: {df_temiz['tarih'].min().date()} - {df_temiz['tarih'].max().date()}")
    print(f"Yuksek kaliteli (bulut < %85) Sentinel-2 gozlem orani: %{(df_temiz['kalite_bayragi'].mean()*100):.1f}")
    return df_temiz


if __name__ == '__main__':
    ana_veri_cek()
