# =============================================================================
# KarİZ — 7 Bölge Gerçek Veri Toplama Modülü (src/gercek_veri_cek.py)
# =============================================================================
# Türkiye'nin 7 coğrafi bölgesinden 7 temsili HydroSHEDS Level-6 havzası için:
#   1. Havza Sınırı : WWF / HydroSHEDS v1 Basins Level-6 (GEE)
#   2. Kar Örtüsü   : ESA Sentinel-2 L2A (COPERNICUS/S2_SR_HARMONIZED) - GEE
#                     NDSI = (B3 - B11) / (B3 + B11) > 0.40, SCL bulut maskeli
#   3. Meteoroloji  : ECMWF ERA5-Land Daily Aggregated (GEE) + NASA POWER (SPI)
#   4. Akarsu Akışı : Copernicus CEMS GloFAS v4 (Open-Meteo Flood API)
# =============================================================================

import os
import sys
import json
import time
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import pandas as pd
import numpy as np
from datetime import datetime
import ee

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

proje_koku = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, proje_koku)

from config.ayarlar import (
    GEE_PROJE_ID, BOLGELER, HAM_VERI_DIZINI, ISLENMIS_VERI_DIZINI,
    BOLGE_HAM_DIZINI, BOLGE_ISLENMIS_DIZINI,
    YEDI_BOLGE_GEOJSON_DOSYA, YEDI_BOLGE_DENEY_VERISI_DOSYA,
    YEDI_BOLGE_KAR_ZAMAN_SERISI_DOSYA, KAR_ZAMAN_SERISI_DOSYA
)

os.makedirs(HAM_VERI_DIZINI, exist_ok=True)
os.makedirs(ISLENMIS_VERI_DIZINI, exist_ok=True)
os.makedirs(BOLGE_HAM_DIZINI, exist_ok=True)
os.makedirs(BOLGE_ISLENMIS_DIZINI, exist_ok=True)


def havza_siniri_getir(bolge_kod, bolge_bilgi):
    """HydroSHEDS Level-6'dan bölge havza poligonunu alır ve GeoJSON kaydeder."""
    geojson_yol = os.path.join(BOLGE_HAM_DIZINI, f'{bolge_kod}.geojson')
    hybas_id = bolge_bilgi.get('hybas_id')
    fc = ee.FeatureCollection("WWF/HydroSHEDS/v1/Basins/hybas_6")
    if hybas_id:
        havza = fc.filter(ee.Filter.eq('HYBAS_ID', hybas_id)).first()
    else:
        pt = ee.Geometry.Point([bolge_bilgi['lon'], bolge_bilgi['lat']])
        havza = fc.filterBounds(pt).first()

    bilgi = havza.getInfo()
    props = bilgi.setdefault('properties', {})
    props['bolge_kod'] = bolge_kod
    props['bolge_adi'] = bolge_bilgi['bolge_adi']
    props['havza_adi'] = bolge_bilgi['havza_adi']
    props['isim'] = bolge_bilgi['isim']
    props['kesit'] = bolge_bilgi['kesit']
    props['renk'] = bolge_bilgi['renk']

    with open(geojson_yol, 'w', encoding='utf-8') as f:
        json.dump(bilgi, f, ensure_ascii=False)

    if bolge_kod == 'dogu_anadolu':
        eski_yol = os.path.join(HAM_VERI_DIZINI, 'karasu_havza_hydrosheds.geojson')
        with open(eski_yol, 'w', encoding='utf-8') as f:
            json.dump(bilgi, f, ensure_ascii=False)

    alan_km2 = float(props.get('SUB_AREA', bolge_bilgi['alan_km2']))
    print(f"  [{bolge_kod}] GeoJSON kaydedildi: HYBAS_ID={props.get('HYBAS_ID')}, Alan={alan_km2:.1f} km2")
    return havza.geometry(), alan_km2, bilgi


def yillik_gee_veri_cek(geom, yil, parca_boyutu=4):
    """Belirli bir yıl için 7 günlük (haftalık) Sentinel-2 NDSI ve ERA5-Land verisini GEE'den çeker."""
    baslangic = pd.Timestamp(f"{yil}-01-01")
    bugun = pd.Timestamp.now().normalize()
    bitis = min(pd.Timestamp(f"{yil}-12-31"), bugun - pd.Timedelta(days=7))
    if baslangic >= bitis:
        return []

    haftalar = list(pd.date_range(start=baslangic, end=bitis, freq='7D'))

    def pencere_hesapla(tarih_str):
        d = ee.Date(tarih_str)
        d_son = d.advance(7, 'day')

        s2 = (ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
              .filterBounds(geom)
              .filterDate(d, d_son))

        def mask_ve_ndsi(img):
            scl = img.select('SCL')
            gecerli = (scl.neq(0).And(scl.neq(1)).And(scl.neq(3))
                       .And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10)))
            ndsi = img.normalizedDifference(['B3', 'B11'])
            kar = ndsi.gt(0.4).And(img.select('B3').gt(1000))
            return kar.updateMask(gecerli).rename('s2_kar_orani').addBands(gecerli.rename('s2_gecerli_oran'))

        s2_sayisi = s2.size()
        s2_ozet = ee.Algorithms.If(
            s2_sayisi.gt(0),
            s2.map(mask_ve_ndsi).mean().reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=geom,
                scale=750,
                maxPixels=1e8,
                bestEffort=True,
                tileScale=2
            ),
            ee.Dictionary({'s2_kar_orani': None, 's2_gecerli_oran': 0.0})
        )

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

    satirlar = []
    # Büyük havzalarda GEE "Too many concurrent aggregations" hatasını önlemek için küçük parçalar
    for i in range(0, len(haftalar), parca_boyutu):
        parca = haftalar[i:i + parca_boyutu]
        tarih_listesi = ee.List([d.strftime('%Y-%m-%d') for d in parca])
        fc = ee.FeatureCollection(tarih_listesi.map(pencere_hesapla))
        for deneme in range(5):
            try:
                sonuc = fc.getInfo()
                satirlar.extend([f['properties'] for f in sonuc['features']])
                break
            except Exception as e:
                if deneme < 4:
                    bekle = 5 * (deneme + 1)
                    print(f"    [UYARI] {yil} parca {i//parca_boyutu + 1} yeniden deneniyor ({bekle} sn): {e}")
                    time.sleep(bekle)
                else:
                    raise
    return satirlar


def glofas_akis_cek(bolge_kod, bolge_bilgi, baslangic="2019-01-01", bitis=None):
    """Copernicus CEMS GloFAS v4 nehir akış reanalizini Open-Meteo Flood API üzerinden çeker."""
    if bitis is None:
        bitis = datetime.now().strftime('%Y-%m-%d')
    url = (f"https://flood-api.open-meteo.com/v1/flood"
           f"?latitude={bolge_bilgi['glofas_lat']}&longitude={bolge_bilgi['glofas_lon']}"
           f"&daily=river_discharge&start_date={baslangic}&end_date={bitis}")
    r = requests.get(url, timeout=45)
    r.raise_for_status()
    veri = r.json()['daily']
    df = pd.DataFrame({
        'tarih': pd.to_datetime(veri['time']),
        'akis_m3s': veri['river_discharge']
    })
    ham_yol = os.path.join(BOLGE_HAM_DIZINI, f'{bolge_kod}_glofas_gunluk.csv')
    df.to_csv(ham_yol, index=False, encoding='utf-8-sig')
    if bolge_kod == 'dogu_anadolu':
        df.to_csv(os.path.join(HAM_VERI_DIZINI, 'karasu_glofas_gunluk_akis.csv'), index=False, encoding='utf-8-sig')
    print(f"  [{bolge_kod}] GloFAS indirildi: {len(df)} gun (ort={df['akis_m3s'].mean():.1f} m3/s)")
    return df


def bolge_verisi_isle(bolge_kod, bolge_bilgi, gee_df, glofas_df, alan_km2):
    """GEE haftalık ve GloFAS günlük verilerini veri sızıntısız 7 günlük pencerelerde birleştirir."""
    glofas_df = glofas_df.sort_values('tarih').copy()
    gee_df = gee_df.copy()
    gee_df['tarih'] = pd.to_datetime(gee_df['tarih'])

    birlesik_kayitlar = []
    for _, row in gee_df.iterrows():
        t = row['tarih']
        gecmis_akis = glofas_df[(glofas_df['tarih'] >= t - pd.Timedelta(days=6)) & (glofas_df['tarih'] <= t)]['akis_m3s'].mean()
        gelecek_akis = glofas_df[(glofas_df['tarih'] > t) & (glofas_df['tarih'] <= t + pd.Timedelta(days=7))]['akis_m3s'].mean()
        t_7_akis = glofas_df[glofas_df['tarih'] == t + pd.Timedelta(days=7)]['akis_m3s']
        hedef_noktasal = float(t_7_akis.iloc[0]) if len(t_7_akis) > 0 else np.nan

        s2_oran = row.get('s2_kar_orani')
        gecerli = row.get('s2_gecerli_oran')
        gecerli = float(gecerli) if pd.notna(gecerli) else 0.0

        birlesik_kayitlar.append({
            'bolge': bolge_kod,
            'bolge_adi': bolge_bilgi['bolge_adi'],
            'havza_adi': bolge_bilgi['havza_adi'],
            'tarih': t,
            'yil': t.year,
            'ay': t.month,
            'sicaklik': row.get('era5_sicaklik_C'),
            'yagis': row.get('era5_yagis_mm'),
            'era5_kar_orani': row.get('era5_kar_orani'),
            's2_kar_orani_ham': s2_oran,
            's2_gecerli_oran': gecerli,
            's2_goruntu_sayisi': row.get('s2_goruntu_sayisi', 0),
            'akis_m3s': gecmis_akis,
            'hedef_akis_7g_ort': gelecek_akis,
            'hedef_akis_7g': hedef_noktasal
        })

    df = pd.DataFrame(birlesik_kayitlar).sort_values('tarih').reset_index(drop=True)
    df['kalite_bayragi'] = np.where(df['s2_gecerli_oran'] >= 0.15, 1.0, 0.0)
    df['kar_orani'] = np.where(df['s2_gecerli_oran'] >= 0.15, df['s2_kar_orani_ham'], np.nan)
    df['kar_orani'] = df['kar_orani'].ffill().bfill().fillna(0.0)
    df['kar_alani_km2'] = df['kar_orani'] * alan_km2

    df['akis_lag1'] = df['akis_m3s'].shift(1)
    df['akis_lag2'] = df['akis_m3s'].shift(2)
    df['sicaklik_ort7'] = df['sicaklik'].rolling(2, min_periods=1).mean()
    df['yagis_toplam7'] = df['yagis'].rolling(2, min_periods=1).sum()
    df['kar_degisim_7g'] = df['kar_alani_km2'] - df['kar_alani_km2'].shift(1)
    df['kar_sicaklik_etkilesim'] = np.maximum(0.0, df['sicaklik']) * df['kar_alani_km2'] / 1000.0

    df_temiz = df.dropna(subset=['hedef_akis_7g', 'akis_lag1', 'akis_lag2', 'sicaklik', 'yagis', 'kar_degisim_7g']).reset_index(drop=True)
    cikti_yol = os.path.join(BOLGE_ISLENMIS_DIZINI, f'{bolge_kod}_deney_verisi.csv')
    df_temiz.to_csv(cikti_yol, index=False, encoding='utf-8-sig')

    if bolge_kod == 'dogu_anadolu':
        eski_df = df_temiz.drop(columns=['bolge', 'bolge_adi', 'havza_adi'])
        eski_df.to_csv(os.path.join(ISLENMIS_VERI_DIZINI, 'kariz_bilimsel_deney_verisi.csv'), index=False, encoding='utf-8-sig')

    print(f"  [{bolge_kod}] Islendi: {len(df_temiz)} hafta -> {cikti_yol}")
    return df_temiz


def tek_bolge_cek(bolge_kod, bolge_bilgi, force=False):
    """Tek bir bölge için tüm GEE + GloFAS verilerini çeker veya mevcut ham veriyi günceller."""
    t_bas = time.time()
    print(f"\n>>> [{bolge_kod}] {bolge_bilgi['isim']} basliyor...")
    geom, alan_km2, feature = havza_siniri_getir(bolge_kod, bolge_bilgi)

    gee_yol = os.path.join(BOLGE_HAM_DIZINI, f'{bolge_kod}_gee_haftalik.csv')
    eski_karasu_gee = os.path.join(HAM_VERI_DIZINI, 'karasu_gee_haftalik_s2_era5.csv')

    if not force and bolge_kod == 'dogu_anadolu' and os.path.exists(eski_karasu_gee):
        gee_df = pd.read_csv(eski_karasu_gee, encoding='utf-8-sig')
        gee_df['havza_alani_km2'] = alan_km2
        gee_df.to_csv(gee_yol, index=False, encoding='utf-8-sig')
        print(f"  [{bolge_kod}] Mevcut Karasu GEE verisi yeniden kullanildi ({len(gee_df)} hafta)")
    elif not force and os.path.exists(gee_yol):
        gee_df = pd.read_csv(gee_yol, encoding='utf-8-sig')
        print(f"  [{bolge_kod}] Mevcut GEE dosyasi yuklendi ({len(gee_df)} hafta)")
    else:
        tum_satirlar = []
        bitis_yil = datetime.now().year
        parca_boyutu = 2 if bolge_bilgi.get('alan_km2', 0) > 25000 else 4
        for yil in range(2019, bitis_yil + 1):
            t0 = time.time()
            satirlar = yillik_gee_veri_cek(geom, yil, parca_boyutu=parca_boyutu)
            tum_satirlar.extend(satirlar)
            print(f"  [{bolge_kod}]   {yil}: {len(satirlar)} hafta ({time.time() - t0:.1f} sn)")
        gee_df = pd.DataFrame(tum_satirlar)
        gee_df['tarih'] = pd.to_datetime(gee_df['tarih'])
        gee_df['havza_alani_km2'] = alan_km2
        gee_df.to_csv(gee_yol, index=False, encoding='utf-8-sig')
        if bolge_kod == 'dogu_anadolu':
            gee_df.to_csv(eski_karasu_gee, index=False, encoding='utf-8-sig')

    glofas_yol = os.path.join(BOLGE_HAM_DIZINI, f'{bolge_kod}_glofas_gunluk.csv')
    eski_karasu_glofas = os.path.join(HAM_VERI_DIZINI, 'karasu_glofas_gunluk_akis.csv')
    if not force and bolge_kod == 'dogu_anadolu' and os.path.exists(eski_karasu_glofas):
        glofas_df = pd.read_csv(eski_karasu_glofas, encoding='utf-8-sig')
        glofas_df['tarih'] = pd.to_datetime(glofas_df['tarih'])
        glofas_df.to_csv(glofas_yol, index=False, encoding='utf-8-sig')
    elif not force and os.path.exists(glofas_yol):
        glofas_df = pd.read_csv(glofas_yol, encoding='utf-8-sig')
        glofas_df['tarih'] = pd.to_datetime(glofas_df['tarih'])
    else:
        glofas_df = glofas_akis_cek(bolge_kod, bolge_bilgi, "2019-01-01", None)

    df_temiz = bolge_verisi_isle(bolge_kod, bolge_bilgi, gee_df, glofas_df, alan_km2)
    print(f"<<< [{bolge_kod}] Tamamlandi ({time.time() - t_bas:.1f} sn)")
    return feature, df_temiz


def birlestir_mevcut_bolgeler():
    """Diskte mevcut olan bölge GeoJSON ve CSV dosyalarından birleşik 7-bölge çıktılarını derler."""
    ozellikler = []
    tum_df_list = []
    for kod in BOLGELER:
        gj = os.path.join(BOLGE_HAM_DIZINI, f'{kod}.geojson')
        csv = os.path.join(BOLGE_ISLENMIS_DIZINI, f'{kod}_deney_verisi.csv')
        if os.path.exists(gj):
            with open(gj, 'r', encoding='utf-8') as f:
                ozellikler.append((kod, json.load(f)))
        if os.path.exists(csv):
            tum_df_list.append(pd.read_csv(csv, encoding='utf-8-sig'))

    if ozellikler:
        fc = {
            "type": "FeatureCollection",
            "features": [feat for _, feat in ozellikler]
        }
        with open(YEDI_BOLGE_GEOJSON_DOSYA, 'w', encoding='utf-8') as f:
            json.dump(fc, f, ensure_ascii=False)
        print(f"\nBirlesik GeoJSON kaydedildi ({len(ozellikler)} bolge): {YEDI_BOLGE_GEOJSON_DOSYA}")

    if tum_df_list:
        birlesik_df = pd.concat(tum_df_list, ignore_index=True)
        birlesik_df['tarih'] = pd.to_datetime(birlesik_df['tarih'])
        birlesik_df = birlesik_df.sort_values(['bolge', 'tarih']).reset_index(drop=True)
        birlesik_df.to_csv(YEDI_BOLGE_DENEY_VERISI_DOSYA, index=False, encoding='utf-8-sig')
        print(f"Birlesik deney verisi ({birlesik_df['bolge'].nunique()} bolge, {len(birlesik_df)} satir): {YEDI_BOLGE_DENEY_VERISI_DOSYA}")

        # Aylık kar zaman serisi özeti
        aylik = (birlesik_df.groupby(['bolge', 'bolge_adi', 'havza_adi', 'yil', 'ay'], as_index=False)
                 .agg({
                     'kar_orani': 'mean',
                     'era5_kar_orani': 'mean',
                     's2_goruntu_sayisi': 'sum',
                     's2_gecerli_oran': 'mean',
                     'kar_alani_km2': 'mean'
                 }))
        aylik['tarih'] = aylik['yil'].astype(str) + '-' + aylik['ay'].astype(str).str.zfill(2) + '-01'
        aylik = aylik.rename(columns={
            's2_goruntu_sayisi': 'goruntu_sayisi',
            's2_gecerli_oran': 'gecerli_piksel_orani'
        })
        aylik.to_csv(YEDI_BOLGE_KAR_ZAMAN_SERISI_DOSYA, index=False, encoding='utf-8-sig')
        print(f"Birlesik aylik seri ({len(aylik)} satir): {YEDI_BOLGE_KAR_ZAMAN_SERISI_DOSYA}")

        dogu_aylik = aylik[aylik['bolge'] == 'dogu_anadolu'][
            ['yil', 'ay', 'kar_orani', 'era5_kar_orani', 'goruntu_sayisi', 'gecerli_piksel_orani', 'kar_alani_km2', 'tarih']
        ]
        if len(dogu_aylik) > 0:
            dogu_aylik.to_csv(KAR_ZAMAN_SERISI_DOSYA, index=False, encoding='utf-8-sig')


def ana_veri_cek(force=False, max_workers=3, sadece_bolge=None):
    print("=" * 75)
    print("KarİZ — 7 BÖLGE GERÇEK UYDU VE HİDROLOJİK VERİ TOPLAMA")
    print("=" * 75)
    ee.Initialize(project=GEE_PROJE_ID)

    hedef_bolgeler = {sadece_bolge: BOLGELER[sadece_bolge]} if sadece_bolge else BOLGELER

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(tek_bolge_cek, kod, bilgi, force): kod
            for kod, bilgi in hedef_bolgeler.items()
        }
        for future in as_completed(futures):
            kod = futures[future]
            try:
                future.result()
            except Exception as e:
                print(f"[HATA] {kod} islenirken hata olustu: {e}")
                raise

    birlestir_mevcut_bolgeler()
    print("\nTAMAMLANDI!")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--force', action='store_true', help='Mevcut dosyalari bastan cek')
    parser.add_argument('--workers', type=int, default=3, help='Paralel bolge sayisi')
    parser.add_argument('--bolge', type=str, default=None, help='Sadece tek bolge kodu cek')
    parser.add_argument('--birlestir-only', action='store_true', help='Sadece mevcut bolge dosyalarini birlestir')
    args = parser.parse_args()
    if args.birlestir_only:
        birlestir_mevcut_bolgeler()
    else:
        ana_veri_cek(force=args.force, max_workers=args.workers, sadece_bolge=args.bolge)
