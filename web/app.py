

import os
import sys
from datetime import datetime, timedelta

# Windows terminal UTF-8 desteği
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
import json
import numpy as np
import pandas as pd
import joblib
from flask import Flask, render_template, request, jsonify, send_from_directory
try:
    from flask_cors import CORS
    has_cors = True
except ImportError:
    has_cors = False

# Proje kökünü yola ekle
proje_koku = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, proje_koku)
sys.path.insert(0, os.path.join(proje_koku, 'src'))

from config.ayarlar import (
    FLASK_HOST, FLASK_PORT, FLASK_DEBUG, FLASK_GIZLI_ANAHTAR,
    HAVZALAR, XGBOOST_MODEL_DOSYA, RF_MODEL_DOSYA, SCALER_DOSYA,
    KAR_ZAMAN_SERISI_DOSYA, METEOROLOJI_DOSYA, MODEL_VERISI_DOSYA,
    OZNITELIKLER, HEDEF_DEGISKEN, RAPOR_DIZINI, KURAKLIK_SEVIYELERI,
    ISLENMIS_VERI_DIZINI
)

# Flask uygulamasını oluştur
# __name__ → Python'a bu dosyanın adını söyler (template/static yolları için)
app = Flask(__name__, 
            template_folder='templates',
            static_folder='static')

app.secret_key = FLASK_GIZLI_ANAHTAR

# CORS: Farklı portlardan gelen API isteklerine izin ver
if has_cors:
    CORS(app)


# Modeller ve veriler
_xgb_model = None
_rf_model = None
_scaler = None
_model_A = None
_model_B = None
_scaler_A = None
_scaler_B = None
_kar_df = None
_met_df = None
_spi_df = None
_deney_ozet = None
_gee_tile_cache = {}
_gee_baslatildi = False


def modelleri_hazirla():
    """
    Gercek uydu/reanaliz verilerini ve egitilmis modelleri yukler.
    """
    global _xgb_model, _rf_model, _scaler, _model_A, _model_B, _scaler_A, _scaler_B
    global _kar_df, _met_df, _spi_df, _deney_ozet
    
    print("[KarIZ] Sistem baslatiliyor...")
    
    try:
        _kar_df = pd.read_csv(KAR_ZAMAN_SERISI_DOSYA, encoding='utf-8-sig')
        _kar_df['tarih'] = pd.to_datetime(_kar_df['tarih'])
        print("   [OK] Gercek Sentinel-2 kar zaman serisi yuklendi")
    except Exception as e:
        print(f"   [HATA] Kar verisi yuklenemedi: {e}")
    
    try:
        _met_df = pd.read_csv(METEOROLOJI_DOSYA, encoding='utf-8-sig')
        print("   [OK] Gercek NASA POWER meteoroloji verisi yuklendi")
    except Exception as e:
        print(f"   [HATA] Meteoroloji verisi yuklenemedi: {e}")

    # Gercek deney modelleri (Model A & Model B)
    model_dir = os.path.join(proje_koku, 'models')
    try:
        _model_A = joblib.load(os.path.join(model_dir, 'model_A_kar_yok.joblib'))
        _model_B = joblib.load(os.path.join(model_dir, 'model_B_kar_var.joblib'))
        _scaler_A = joblib.load(os.path.join(model_dir, 'scaler_A.joblib'))
        _scaler_B = joblib.load(os.path.join(model_dir, 'scaler_B.joblib'))
        print("   [OK] Model A & Model B (Yukari Firat gercek veri) yuklendi")
    except Exception as e:
        print(f"   [UYARI] Model A/B yuklenemedi: {e}")

    json_yol = os.path.join(RAPOR_DIZINI, 'bilimsel_deney_sonuclari.json')
    if os.path.exists(json_yol):
        try:
            with open(json_yol, 'r', encoding='utf-8') as f:
                _deney_ozet = json.load(f)
        except Exception:
            pass
    
    # SPI hesapla
    if _met_df is not None:
        try:
            from kuraklik_uyari import kuraklik_analizi_yap
            _spi_df = kuraklik_analizi_yap(_met_df)
            print("   [OK] SPI kuraklik indeksi hesaplandi")
        except Exception as e:
            print(f"   [UYARI] SPI hesaplanamadi: {e}")
    
    print("[KarIZ] Sistem hazir.\n")


@app.route('/')
def ana_sayfa():
    """Ana sayfa — Proje tanıtımı ve temel istatistikler."""
    istatistikler = _istatistik_hesapla()
    return render_template('index.html', istatistikler=istatistikler, havzalar=HAVZALAR)


@app.route('/harita')
def harita_sayfasi():
    """İnteraktif kar haritası sayfası."""
    return render_template('harita.html', havzalar=HAVZALAR)


@app.route('/tahmin')
def tahmin_sayfasi():
    """Su akışı tahmin paneli."""
    return render_template('tahmin.html', havzalar=HAVZALAR)


@app.route('/basit-tahmin')
def basit_tahmin_sayfasi():
    """Basit tahmin sayfası — sadece gerçek veri olan tarihler (2019-2024)."""
    tarihler = []
    csv_yol = os.path.join(ISLENMIS_VERI_DIZINI, 'kariz_bilimsel_deney_verisi.csv')
    if os.path.exists(csv_yol):
        df_tarih = pd.read_csv(csv_yol, encoding='utf-8-sig')
        df_tarih['tarih'] = pd.to_datetime(df_tarih['tarih'])
        df_tarih = df_tarih.sort_values('tarih')
        tarihler = df_tarih['tarih'].dt.strftime('%Y-%m-%d').tolist()
    return render_template('basit-tahmin.html', havzalar=HAVZALAR, tarihler=tarihler)


@app.route('/uyari')
def uyari_sayfasi():
    """Kuraklık erken uyarı sistemi."""
    return render_template('uyari.html', havzalar=HAVZALAR)


@app.route('/analiz')
def analiz_sayfasi():
    """Zaman serisi analiz sayfası."""
    return render_template('analiz.html', havzalar=HAVZALAR)


@app.route('/bilimsel-deney')
def bilimsel_deney_sayfasi():
    """TÜBİTAK 2204-A: Model A (Kar Yok) vs Model B (Kar Var) Karşılaştırması."""
    return render_template('deney.html', havzalar=HAVZALAR)


@app.route('/api/deney-sonuclari')
def api_deney_sonuclari():
    """Bilimsel deney metrikleri ve test tahmin zaman serisi."""
    json_yol = os.path.join(RAPOR_DIZINI, 'bilimsel_deney_sonuclari.json')
    csv_yol = os.path.join(proje_koku, 'data', 'processed', 'test_tahmin_karsilastirma.csv')
    
    sonuc = {'metrikler': {}, 'zaman_serisi': []}
    if os.path.exists(json_yol):
        with open(json_yol, 'r', encoding='utf-8') as f:
            sonuc['metrikler'] = json.load(f)
            
    if os.path.exists(csv_yol):
        df_test = pd.read_csv(csv_yol, encoding='utf-8-sig')
        sonuc['zaman_serisi'] = df_test.to_dict(orient='records')
        
    return jsonify(sonuc)


@app.route('/api/istatistikler')
def api_istatistikler():
    """Genel proje istatistikleri."""
    return jsonify(_istatistik_hesapla())


@app.route('/api/zaman-serisi')
def api_zaman_serisi():
    """Kar örtüsü zaman serisi verisi — kariz_bilimsel_deney_verisi.csv'den okunur."""
    try:
        csv_yol = os.path.join(ISLENMIS_VERI_DIZINI, 'kariz_bilimsel_deney_verisi.csv')
        if not os.path.exists(csv_yol):
            return jsonify({'hata': 'Veri dosyası bulunamadı. Önce gercek_veri_cek.py çalıştırın.'}), 404

        df = pd.read_csv(csv_yol, encoding='utf-8-sig')
        df['tarih'] = pd.to_datetime(df['tarih'])
        df = df.sort_values('tarih')

        yil_baslangic = int(request.args.get('yil_baslangic', 2015))
        yil_bitis = int(request.args.get('yil_bitis', 2026))
        df = df[((df['yil'] >= yil_baslangic) & (df['yil'] <= yil_bitis))]

        sonuc = {
            'tarihler': df['tarih'].dt.strftime('%Y-%m-%d').tolist(),
            'kar_alani': df['kar_alani_km2'].round(0).tolist(),
            'yillar': df['yil'].tolist(),
            'aylar': df['ay'].tolist()
        }

        yillik = df.groupby('yil')['kar_alani_km2'].agg(['mean', 'max', 'min']).reset_index()
        sonuc['yillik_ort'] = yillik['mean'].round(0).tolist()
        sonuc['yillik_max'] = yillik['max'].round(0).tolist()
        sonuc['yillik_yillar'] = yillik['yil'].tolist()

        aylik = df.groupby('ay')['kar_alani_km2'].mean().reset_index()
        sonuc['aylik_profil'] = aylik['kar_alani_km2'].round(0).tolist()

        return jsonify(sonuc)
    except Exception as e:
        return jsonify({'hata': str(e)}), 500


@app.route('/api/havza-geojson')
def api_havza_geojson():
    """WWF/HydroSHEDS Yukari Firat (Karasu) havza poligonu GeoJSON."""
    yol = os.path.join(proje_koku, 'data', 'raw', 'karasu_havza_hydrosheds.geojson')
    if os.path.exists(yol):
        with open(yol, 'r', encoding='utf-8') as f:
            return jsonify(json.load(f))
    return jsonify({'hata': 'Havza siniri bulunamadi'}), 404


@app.route('/api/ndsi-tile')
def api_ndsi_tile():
    """GEE uzerinden secili yil ve ay icin gercek Sentinel-2 NDSI karo (tile) URL'i dondurur."""
    global _gee_baslatildi
    yil = int(request.args.get('yil', 2024))
    ay = int(request.args.get('ay', 2))
    anahtar = f"{yil}-{ay:02d}"
    if anahtar in _gee_tile_cache:
        return jsonify(_gee_tile_cache[anahtar])

    try:
        import ee
        import calendar
        if not _gee_baslatildi:
            ee.Initialize(project='kariz-510916')
            _gee_baslatildi = True

        son_gun = calendar.monthrange(yil, ay)[1]
        bas = f"{yil}-{ay:02d}-01"
        bit = f"{yil}-{ay:02d}-{son_gun:02d}"

        geom = ee.FeatureCollection('WWF/HydroSHEDS/v1/Basins/hybas_6').filterBounds(
            ee.Geometry.Point([39.50, 39.70])
        ).first().geometry()

        s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterBounds(geom).filterDate(bas, bit)
        sayi = int(s2.size().getInfo())
        if sayi == 0:
            return jsonify({'tile_url': None, 'goruntu_sayisi': 0, 'mesaj': 'Bu donem icin Sentinel-2 goruntusu bulunamadi'})

        def mask_snow(img):
            scl = img.select('SCL')
            gecerli = (scl.neq(0).And(scl.neq(1)).And(scl.neq(3))
                       .And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10)))
            ndsi = img.normalizedDifference(['B3', 'B11'])
            kar = ndsi.gt(0.4).And(img.select('B3').gt(1000))
            return kar.updateMask(gecerli)

        comp = s2.map(mask_snow).mean().selfMask().clip(geom)
        m = comp.getMapId({'min': 0.1, 'max': 1.0, 'palette': ['#93C5FD', '#3B82F6', '#1E3A8A']})

        # Kar alani hesapla (km2) — Sentinel-2'den canli
        kar_ortalama = s2.map(mask_snow).mean().clip(geom)
        kar_piksel = kar_ortalama.gt(0.5)
        pixel_area_km2 = ee.Image.pixelArea().divide(1e6)
        alan_result = kar_piksel.multiply(pixel_area_km2).reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=geom,
            scale=500,
            maxPixels=1e10
        )
        alan_info = alan_result.getInfo()
        kar_alani_km2 = None
        if alan_info:
            values = list(alan_info.values())
            if values:
                kar_alani_km2 = round(values[0], 1)

        sonuc = {
            'tile_url': m['tile_fetcher'].url_format,
            'goruntu_sayisi': sayi,
            'donem': anahtar,
            'kaynak': 'ESA Sentinel-2 L2A (Google Earth Engine)',
            'kar_alani_km2': kar_alani_km2
        }
        if kar_alani_km2 is not None:
            sonuc['kar_orani_yuzde'] = round((kar_alani_km2 / 22703.9) * 100.0, 1)
        _gee_tile_cache[anahtar] = sonuc
        return jsonify(sonuc)
    except Exception as e:
        return jsonify({'tile_url': None, 'hata': str(e)}), 200


@app.route('/api/tahmin', methods=['POST'])
def api_tahmin():
    """
    Yukari Firat (Karasu) icin 7 gunluk akis tahmini:
    Model A (Kar verisiz) ve Model B (Sentinel-2 NDSI kar verili) karsilastirmali tahmini.
    """
    if _model_A is None or _model_B is None:
        return jsonify({'hata': 'Model A / Model B yuklenmedi. Once deney_model_karsilastir.py calistirin.'}), 500

    try:
        veri = request.get_json()
        akis_t = float(veri.get('akis_t', 45.0))
        akis_lag1 = float(veri.get('akis_lag1', 42.0))
        akis_lag2 = float(veri.get('akis_lag2', 38.0))
        sicaklik = float(veri.get('sicaklik', 4.5))
        yagis = float(veri.get('yagis', 18.0))
        sicaklik_ort7 = float(veri.get('sicaklik_ort7', sicaklik))
        yagis_toplam7 = float(veri.get('yagis_toplam7', yagis))
        kar_alani = float(veri.get('kar_alani', 12000.0))
        kar_degisim_7g = float(veri.get('kar_degisim_7g', -800.0))
        kar_sicaklik_etkilesim = max(0.0, sicaklik) * kar_alani / 1000.0

        X_A = np.array([[akis_t, akis_lag1, akis_lag2, sicaklik, yagis, sicaklik_ort7, yagis_toplam7]])
        X_B = np.array([[akis_t, akis_lag1, akis_lag2, sicaklik, yagis, sicaklik_ort7, yagis_toplam7,
                         kar_alani, kar_degisim_7g, kar_sicaklik_etkilesim]])

        tahmin_A = max(0.0, round(float(_model_A.predict(_scaler_A.transform(X_A))[0]), 2))
        tahmin_B = max(0.0, round(float(_model_B.predict(_scaler_B.transform(X_B))[0]), 2))

        # Dusuk akis riski siniflandirmasi (Karasu GloFAS 2019-2024 dagilimina gore: Q20 ~ 16 m3/s, Q10 ~ 11 m3/s)
        if tahmin_B < 12.0:
            risk_etiket = "Yuksek Dusuk-Akis Riski (Q < 12 m3/s)"
            renk = "#991B1B"
        elif tahmin_B < 22.0:
            risk_etiket = "Orta Dusuk-Akis Riski (12 - 22 m3/s)"
            renk = "#92400E"
        elif tahmin_B > 200.0:
            risk_etiket = "Yuksek Akis / Kar Erime Piki (> 200 m3/s)"
            renk = "#1E40AF"
        else:
            risk_etiket = "Normal Hidrolojik Akis Rejimi"
            renk = "#166534"

        return jsonify({
            'tahmin_A_m3s': tahmin_A,
            'tahmin_B_m3s': tahmin_B,
            'tahmin_m3s': tahmin_B,
            'fark_m3s': round(tahmin_B - tahmin_A, 2),
            'havza': 'Yukari Firat (Karasu) - HYBAS 2266',
            'yorum': risk_etiket,
            'renk': renk,
            'haftalik_hacim_m3': round(tahmin_B * 86400 * 7, 0)
        })
    except Exception as e:
        return jsonify({'hata': str(e)}), 400


@app.route('/api/basit-tahmin', methods=['GET', 'POST'])
def api_basit_tahmin():
    """
    Veri setinden otomatik veri çekip Model A (Kar Yok) ve Model B (Kar Var)
    ile tahmin üretir. Kullanıcı sadece tarih seçer.
    """
    if _model_A is None or _model_B is None:
        return jsonify({'hata': 'Modeller yüklenmedi. Önce deney_model_karsilastir.py çalıştırın.'}), 500

    try:
        if request.method == 'POST':
            veri = request.get_json()
            tarih_str = veri.get('tarih')
        else:
            tarih_str = request.args.get('tarih')

        if not tarih_str:
            return jsonify({'hata': 'Tarih parametresi gerekli (YYYY-MM-DD)'}), 400

        csv_yol = os.path.join(ISLENMIS_VERI_DIZINI, 'kariz_bilimsel_deney_verisi.csv')
        if not os.path.exists(csv_yol):
            return jsonify({'hata': 'Veri dosyası bulunamadı. Önce gercek_veri_cek.py çalıştırın.'}), 404

        df = pd.read_csv(csv_yol, encoding='utf-8-sig')
        df['tarih'] = pd.to_datetime(df['tarih'])
        df = df.sort_values('tarih').reset_index(drop=True)

        secilen = pd.Timestamp(tarih_str)
        satir = df[df['tarih'] == secilen]
        if len(satir) == 0:
            # En yakın tarihe git
            df['fark'] = (df['tarih'] - secilen).abs()
            satir = df.loc[df['fark'].idxmin()].to_frame().T
            secilen_tarih = satir['tarih'].iloc[0].strftime('%Y-%m-%d')
        else:
            secilen_tarih = tarih_str

        satir = satir.iloc[0]

        # Model A ve B için aynı özellikler (deney_model_karsilastir.py ile uyumlu)
        akis_t = float(satir['akis_m3s'])
        akis_lag1 = float(satir['akis_lag1']) if pd.notna(satir['akis_lag1']) else 0.0
        akis_lag2 = float(satir['akis_lag2']) if pd.notna(satir['akis_lag2']) else 0.0
        sicaklik = float(satir['sicaklik']) if pd.notna(satir['sicaklik']) else 0.0
        yagis = float(satir['yagis']) if pd.notna(satir['yagis']) else 0.0
        sicaklik_ort7 = float(satir['sicaklik_ort7']) if pd.notna(satir['sicaklik_ort7']) else sicaklik
        yagis_toplam7 = float(satir['yagis_toplam7']) if pd.notna(satir['yagis_toplam7']) else yagis
        kar_alani = float(satir['kar_alani_km2']) if pd.notna(satir['kar_alani_km2']) else 0.0
        kar_degisim_7g = float(satir['kar_degisim_7g']) if pd.notna(satir['kar_degisim_7g']) else 0.0
        kar_sicaklik_etkilesim = float(satir['kar_sicaklik_etkilesim']) if pd.notna(satir['kar_sicaklik_etkilesim']) else max(0.0, sicaklik) * kar_alani / 1000.0

        X_A = np.array([[akis_t, akis_lag1, akis_lag2, sicaklik, yagis, sicaklik_ort7, yagis_toplam7]])
        X_B = np.array([[akis_t, akis_lag1, akis_lag2, sicaklik, yagis, sicaklik_ort7, yagis_toplam7,
                         kar_alani, kar_degisim_7g, kar_sicaklik_etkilesim]])

        tahmin_A = max(0.0, round(float(_model_A.predict(_scaler_A.transform(X_A))[0]), 2))
        tahmin_B = max(0.0, round(float(_model_B.predict(_scaler_B.transform(X_B))[0]), 2))

        return jsonify({
            'tarih': secilen_tarih,
            'tahmin_A_m3s': tahmin_A,
            'tahmin_B_m3s': tahmin_B,
            'tahmin_m3s': tahmin_B,
            'fark_m3s': round(tahmin_B - tahmin_A, 2),
            'havza': 'Yukari Firat (Karasu) - HYBAS 2266',
            'girdiler': {
                'akis_m3s': round(akis_t, 2),
                'sicaklik_C': round(sicaklik, 2),
                'yagis_mm': round(yagis, 2),
                'kar_alani_km2': round(kar_alani, 1)
            }
        })
    except Exception as e:
        return jsonify({'hata': str(e)}), 400


@app.route('/api/kuraklik')
def api_kuraklik():
    """Tüm havzalar için güncel kuraklık durumu."""
    if _spi_df is None:
        return jsonify({'hata': 'SPI verisi hesaplanamadı'}), 500
    
    try:
        from kuraklik_uyari import guncel_kuraklik_durumu
        durum = guncel_kuraklik_durumu(_spi_df)
        return jsonify(durum)
    except Exception as e:
        return jsonify({'hata': str(e)}), 500


@app.route('/api/kuraklik/havza/<havza_kod>')
def api_kuraklik_havza(havza_kod):
    """Belirli bir havzanın SPI zaman serisi."""
    if _spi_df is None:
        return jsonify({'hata': 'SPI verisi yok'}), 500
    
    havza_df = _spi_df[_spi_df['havza'] == havza_kod].copy()
    
    if len(havza_df) == 0:
        return jsonify({'hata': f'{havza_kod} bulunamadı'}), 404
    
    havza_df = havza_df.sort_values(['yil', 'ay'])
    
    tarihler = (havza_df['yil'].astype(str) + '-' + 
                havza_df['ay'].astype(str).str.zfill(2)).tolist()
    
    return jsonify({
        'havza': havza_kod,
        'isim': HAVZALAR.get(havza_kod, {}).get('isim', havza_kod),
        'tarihler': tarihler,
        'SPI_3': havza_df['SPI_3'].round(3).tolist(),
        'SPI_6': havza_df['SPI_6'].round(3).tolist(),
        'SPI_12': havza_df['SPI_12'].round(3).tolist(),
        'yagis': havza_df['yagis_mm'].round(1).tolist(),
        'sicaklik': havza_df['sicaklik_C'].round(1).tolist()
    })


@app.route('/api/meteoroloji/havza/<havza_kod>')
def api_meteoroloji_havza(havza_kod):
    """Belirli havzanın meteoroloji verisi."""
    if _met_df is None:
        return jsonify({'hata': 'Meteoroloji verisi yok'}), 500
    
    havza_df = _met_df[_met_df['havza'] == havza_kod].sort_values(['yil', 'ay'])
    
    tarihler = (havza_df['yil'].astype(str) + '-' + 
                havza_df['ay'].astype(str).str.zfill(2)).tolist()
    
    return jsonify({
        'tarihler': tarihler,
        'sicaklik': havza_df['sicaklik_C'].round(1).tolist(),
        'yagis': havza_df['yagis_mm'].round(1).tolist(),
        'nem': havza_df['nem_yuzde'].round(1).tolist()
    })


@app.route('/api/havzalar')
def api_havzalar():
    """Tüm havzaların listesi."""
    return jsonify(HAVZALAR)


@app.route('/api/gorsel/<dosya_adi>')
def api_gorsel(dosya_adi):
    """Üretilmiş grafikleri servis et."""
    return send_from_directory(RAPOR_DIZINI, dosya_adi)

def _istatistik_hesapla():
    """Ana sayfa icin gercek veri setlerinden temel istatistikleri hesaplar."""
    stats = {
        'havza_alani': 22704,
        'havza_sayisi': len(HAVZALAR),
        'yil_sayisi': 6,
        'goruntu_sayisi': 0,
        'ortalama_kar': 0,
        'max_kar': 0,
        'trend': 0,
        'model_r2': 0.0,
        'ridge_nse': 0.0,
        's2_era5_r': 0.0
    }

    if _kar_df is not None and len(_kar_df) > 0:
        try:
            stats['goruntu_sayisi'] = int(_kar_df['goruntu_sayisi'].sum())
            stats['ortalama_kar'] = int(_kar_df['kar_alani_km2'].mean())
            stats['max_kar'] = int(_kar_df['kar_alani_km2'].max())
            stats['yil_sayisi'] = int(_kar_df['yil'].nunique())

            yillik = _kar_df.groupby('yil')['kar_alani_km2'].mean()
            if len(yillik) > 1:
                z = np.polyfit(yillik.index, yillik.values, 1)
                stats['trend'] = int(round(z[0]))
        except Exception:
            pass

    if _deney_ozet and 'model_B_kar_var' in _deney_ozet:
        stats['model_r2'] = _deney_ozet['model_B_kar_var'].get('R2', 0.0)
        stats['ridge_nse'] = _deney_ozet.get('ridge_B_kar_var', {}).get('NSE', 0.0)
        stats['s2_era5_r'] = _deney_ozet.get('veri_kaynaklari', {}).get('s2_era5_kar_korelasyonu', 0.0)

    return stats


if __name__ == '__main__':
    modelleri_hazirla()

    print(f"[KarIZ] Web arayuzu baslatiliyor: http://{FLASK_HOST}:{FLASK_PORT}")
    print("        Durdurmak icin: Ctrl+C\n")

    app.run(
        host=FLASK_HOST,
        port=FLASK_PORT,
        debug=FLASK_DEBUG,
        use_reloader=False
    )
 