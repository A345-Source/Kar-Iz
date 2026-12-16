import os
import sys
import json
from datetime import datetime

# Windows terminal UTF-8 desteği
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

import numpy as np
import pandas as pd
import joblib
from time import monotonic
import xgboost as xgb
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
    BOLGELER, HAVZALAR, VARSAYILAN_BOLGE, GEE_PROJE_ID,
    KAR_ZAMAN_SERISI_DOSYA, METEOROLOJI_DOSYA, RAPOR_DIZINI, RAPOR_KOK_DIZINI,
    ISLENMIS_VERI_DIZINI, BOLGE_HAM_DIZINI, BOLGE_ISLENMIS_DIZINI, BOLGE_MODEL_DIZINI,
    YEDI_BOLGE_GEOJSON_DOSYA, YEDI_BOLGE_DENEY_VERISI_DOSYA,
    YEDI_BOLGE_KAR_ZAMAN_SERISI_DOSYA, YEDI_BOLGE_DENEY_SONUC_DOSYA
)

app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = FLASK_GIZLI_ANAHTAR

if has_cors:
    CORS(app)

# Global cache ve modeller
_bolge_modeller = {}
_kar_df = None
_deney_df = None
_met_df = None
_spi_df = None
_deney_7_ozet = None
_gee_tile_cache = {}
_gee_baslatildi = False


def modelleri_hazirla():
    """7 bölge için gerçek uydu/reanaliz verilerini ve eğitilmiş modelleri yükler."""
    global _bolge_modeller, _kar_df, _deney_df, _met_df, _spi_df, _deney_7_ozet

    print("[KarIZ] 7 Bolge sistemi baslatiliyor...")

    # 1. Haftalık 7 bölge deney verisi
    try:
        if os.path.exists(YEDI_BOLGE_DENEY_VERISI_DOSYA):
            _deney_df = pd.read_csv(YEDI_BOLGE_DENEY_VERISI_DOSYA, encoding='utf-8-sig', float_precision='round_trip')
        else:
            bolge_parcalari = []
            for kod in BOLGELER:
                b_csv = os.path.join(BOLGE_ISLENMIS_DIZINI, f'{kod}_deney_verisi.csv')
                if os.path.exists(b_csv):
                    bolge_parcalari.append(pd.read_csv(b_csv, encoding='utf-8-sig'))
            if bolge_parcalari:
                _deney_df = pd.concat(bolge_parcalari, ignore_index=True)
            else:
                eski_csv = os.path.join(ISLENMIS_VERI_DIZINI, 'kariz_bilimsel_deney_verisi.csv')
                _deney_df = pd.read_csv(eski_csv, encoding='utf-8-sig')
        _deney_df['tarih'] = pd.to_datetime(_deney_df['tarih'])
        if 'bolge' not in _deney_df.columns:
            _deney_df['bolge'] = 'dogu_anadolu'
        print(f"   [OK] Haftalik deney verisi yuklendi ({len(_deney_df)} satir, {_deney_df['bolge'].nunique()} bolge)")
    except Exception as e:
        print(f"   [HATA] Haftalik deney verisi yuklenemedi: {e}")

    # 2. Aylık kar zaman serisi (7 bölge)
    try:
        if os.path.exists(YEDI_BOLGE_KAR_ZAMAN_SERISI_DOSYA):
            _kar_df = pd.read_csv(YEDI_BOLGE_KAR_ZAMAN_SERISI_DOSYA, encoding='utf-8-sig')
        elif _deney_df is not None and len(_deney_df) > 0 and 'bolge_adi' in _deney_df.columns:
            aylik = (_deney_df.groupby(['bolge', 'bolge_adi', 'havza_adi', 'yil', 'ay'], as_index=False)
                     .agg({
                         'kar_orani': 'mean',
                         'era5_kar_orani': 'mean',
                         's2_goruntu_sayisi': 'sum',
                         's2_gecerli_oran': 'mean',
                         'kar_alani_km2': 'mean'
                     }))
            aylik['tarih'] = aylik['yil'].astype(str) + '-' + aylik['ay'].astype(str).str.zfill(2) + '-01'
            _kar_df = aylik.rename(columns={
                's2_goruntu_sayisi': 'goruntu_sayisi',
                's2_gecerli_oran': 'gecerli_piksel_orani'
            })
        else:
            _kar_df = pd.read_csv(KAR_ZAMAN_SERISI_DOSYA, encoding='utf-8-sig')
        _kar_df['tarih'] = pd.to_datetime(_kar_df['tarih'])
        if 'bolge' not in _kar_df.columns:
            _kar_df['bolge'] = 'dogu_anadolu'
        print(f"   [OK] Kar zaman serisi yuklendi ({_kar_df['bolge'].nunique()} bolge)")
    except Exception as e:
        print(f"   [HATA] Kar zaman serisi yuklenemedi: {e}")

    # 3. Meteoroloji ve SPI (7 bölge)
    try:
        _met_df = pd.read_csv(METEOROLOJI_DOSYA, encoding='utf-8-sig')
        print(f"   [OK] NASA POWER meteoroloji verisi yuklendi ({_met_df['havza'].nunique()} bolge)")
    except Exception as e:
        print(f"   [HATA] Meteoroloji verisi yuklenemedi: {e}")

    if _met_df is not None:
        try:
            from kuraklik_uyari import kuraklik_analizi_yap
            _spi_df = kuraklik_analizi_yap(_met_df)
            print("   [OK] SPI kuraklik indeksi hesaplandi")
        except Exception as e:
            print(f"   [UYARI] SPI hesaplanamadi: {e}")

    # 4. Her bölge için Model A & Model B yükle
    _bolge_modeller = {}
    for kod in BOLGELER:
        b_dir = os.path.join(BOLGE_MODEL_DIZINI, kod)
        try:
            _bolge_modeller[kod] = {
                'model_A': joblib.load(os.path.join(b_dir, 'model_A_kar_yok.joblib')),
                'model_B': joblib.load(os.path.join(b_dir, 'model_B_kar_var.joblib')),
                'ridge_A': joblib.load(os.path.join(b_dir, 'ridge_A_kar_yok.joblib')),
                'ridge_B': joblib.load(os.path.join(b_dir, 'ridge_B_kar_var.joblib')),
                'scaler_A': joblib.load(os.path.join(b_dir, 'scaler_A.joblib')),
                'scaler_B': joblib.load(os.path.join(b_dir, 'scaler_B.joblib')),
            }
        except Exception:
            pass

    if not _bolge_modeller:
        # Geriye dönük fallback: kök models/ altındaki Doğu Anadolu modelleri
        model_dir = os.path.join(proje_koku, 'models')
        try:
            _bolge_modeller['dogu_anadolu'] = {
                'model_A': joblib.load(os.path.join(model_dir, 'model_A_kar_yok.joblib')),
                'model_B': joblib.load(os.path.join(model_dir, 'model_B_kar_var.joblib')),
                'scaler_A': joblib.load(os.path.join(model_dir, 'scaler_A.joblib')),
                'scaler_B': joblib.load(os.path.join(model_dir, 'scaler_B.joblib')),
            }
        except Exception as e:
            print(f"   [UYARI] Modeller yuklenemedi: {e}")
    print(f"   [OK] {len(_bolge_modeller)} bolge icin Model A & B yuklendi")

    # 5. 7 Bölge deney özet JSON
    if os.path.exists(YEDI_BOLGE_DENEY_SONUC_DOSYA):
        try:
            with open(YEDI_BOLGE_DENEY_SONUC_DOSYA, 'r', encoding='utf-8') as f:
                _deney_7_ozet = json.load(f)
            print("   [OK] 7 bolge bilimsel deney sonuclari yuklendi")
        except Exception as e:
            print(f"   [UYARI] 7 bolge JSON yuklenemedi: {e}")

    print("[KarIZ] Sistem hazir.\n")


# -----------------------------------------------------------------------------
# Sayfa Rotaları
# -----------------------------------------------------------------------------

@app.route('/')
def ana_sayfa():
    """Ana sayfa — 7 Bölge özeti ve temel istatistikler."""
    istatistikler = _istatistik_hesapla()
    return render_template('index.html', istatistikler=istatistikler, bolgeler=BOLGELER, havzalar=BOLGELER)


@app.route('/harita')
def harita_sayfasi():
    """7 Bölge İnteraktif NDSI kar haritası sayfası."""
    return render_template('harita.html', bolgeler=BOLGELER, havzalar=BOLGELER)


@app.route('/tahmin')
def tahmin_sayfasi():
    """7 Bölge karşılaştırmalı su akışı tahmin paneli."""
    bolge_ozetleri = _deney_7_ozet.get('bolgeler', {}) if _deney_7_ozet else {}
    return render_template('tahmin.html', bolgeler=BOLGELER, havzalar=BOLGELER, bolge_ozetleri=bolge_ozetleri)


@app.route('/basit-tahmin')
def basit_tahmin_sayfasi():
    """7 Bölge basit tahmin sayfası — gerçek veri tarihleri (2019–2026)."""
    tarihler = {}
    if _deney_df is not None:
        for kod, grup in _deney_df.groupby('bolge'):
            tarihler[kod] = grup.tarih.sort_values(ascending=False).dt.strftime('%Y-%m-%d').tolist()
    return render_template('basit-tahmin.html', bolgeler=BOLGELER, havzalar=BOLGELER, tarihler=tarihler)


@app.route('/uyari')
def uyari_sayfasi():
    """7 Bölge SPI kuraklık erken uyarı sistemi."""
    return render_template('uyari.html', bolgeler=BOLGELER, havzalar=BOLGELER)


@app.route('/analiz')
def analiz_sayfasi():
    """7 Bölge zaman serisi analiz sayfası."""
    return render_template('analiz.html', bolgeler=BOLGELER, havzalar=BOLGELER)


@app.route('/dogrulama')
def dogrulama():
    def tablo(ad):
        yol = os.path.join(RAPOR_KOK_DIZINI, ad + '.csv')
        if not os.path.isfile(yol):
            return []
        return pd.read_csv(yol, sep=';', decimal=',').to_dict('records')

    tarihler = {}
    if _deney_df is not None:
        for kod, grup in _deney_df.groupby('bolge'):
            son = grup.tarih.max()
            uydu = grup.loc[grup.kalite_bayragi == 1, 'tarih'].max()
            tarihler[kod] = [
                uydu.strftime('%d.%m.%Y') if pd.notna(uydu) else '—',
                son.strftime('%d.%m.%Y'),
                (son + pd.Timedelta(days=7)).strftime('%d.%m.%Y')
            ]
    nasa = '—'
    if _met_df is not None:
        nasa = pd.to_datetime(dict(year=_met_df.yil, month=_met_df.ay, day=1)).max().strftime('%m.%Y')
    return render_template('dogrulama.html', bolgeler=BOLGELER, tarihler=tarihler, nasa=nasa,
                           deney=tablo('yedi_gun_dogrulama'), dsi=tablo('dsi_sonuclari'),
                           gecikme=tablo('kar_gecikme'))


@app.route('/bilimsel-deney')
def bilimsel_deney_sayfasi():
    """7 Bölge Model A (Kar Yok) vs Model B (Kar Var) Karşılaştırması."""
    return render_template('deney.html', bolgeler=BOLGELER, havzalar=BOLGELER)


# -----------------------------------------------------------------------------
# API Rotaları
# -----------------------------------------------------------------------------

@app.route('/api/bolgeler')
def api_bolgeler():
    """7 coğrafi bölgenin meta verileri ve deney özetleri."""
    sonuc = {}
    bolge_ozetleri = _deney_7_ozet.get('bolgeler', {}) if _deney_7_ozet else {}
    for kod, bilgi in BOLGELER.items():
        girdi = dict(bilgi)
        if kod in bolge_ozetleri:
            bo = bolge_ozetleri[kod]
            girdi['s2_era5_r'] = bo.get('veri_kaynaklari', {}).get('s2_era5_kar_korelasyonu')
            girdi['ridge_b_nse'] = bo.get('ridge_B_kar_var', {}).get('NSE')
            girdi['xgb_b_nse'] = bo.get('model_B_kar_var', {}).get('NSE')
            girdi['varsayilan_girdiler'] = bo.get('varsayilan_girdiler', {})
            girdi['akis_esikleri'] = bo.get('akis_esikleri', {})
        sonuc[kod] = girdi
    return jsonify(sonuc)


@app.route('/api/havzalar')
def api_havzalar():
    """Geriye dönük uyumluluk için HAVZALAR (7 bölge) listesi."""
    return jsonify(BOLGELER)


@app.route('/api/deney-sonuclari')
def api_deney_sonuclari():
    """Seçili bölge için bilimsel deney metrikleri + 7 bölge karşılaştırması."""
    bolge = request.args.get('bolge', VARSAYILAN_BOLGE)
    if bolge not in BOLGELER:
        bolge = VARSAYILAN_BOLGE

    sonuc = {'bolge': bolge, 'metrikler': {}, 'zaman_serisi': [], 'tum_bolgeler': {}}

    if _deney_7_ozet and 'bolgeler' in _deney_7_ozet:
        sonuc['tum_bolgeler'] = _deney_7_ozet['bolgeler']
        sonuc['genel_ozet'] = _deney_7_ozet.get('ozet', {})
        sonuc['metrikler'] = _deney_7_ozet['bolgeler'].get(bolge, {})
    else:
        json_yol = os.path.join(RAPOR_KOK_DIZINI, 'bilimsel_deney_sonuclari.json')
        if os.path.exists(json_yol):
            with open(json_yol, 'r', encoding='utf-8') as f:
                sonuc['metrikler'] = json.load(f)

    csv_yol = os.path.join(BOLGE_ISLENMIS_DIZINI, f'{bolge}_test_tahmin.csv')
    if not os.path.exists(csv_yol) and bolge == 'dogu_anadolu':
        csv_yol = os.path.join(ISLENMIS_VERI_DIZINI, 'test_tahmin_karsilastirma.csv')
    if os.path.exists(csv_yol):
        df_test = pd.read_csv(csv_yol, encoding='utf-8-sig')
        sonuc['zaman_serisi'] = df_test.to_dict(orient='records')

    return jsonify(sonuc)


@app.route('/api/istatistikler')
def api_istatistikler():
    """Genel proje istatistikleri (7 bölge)."""
    return jsonify(_istatistik_hesapla())


@app.route('/api/zaman-serisi')
def api_zaman_serisi():
    """Seçili bölge veya tüm 7 bölge için kar örtüsü zaman serisi verisi."""
    try:
        if _deney_df is None or len(_deney_df) == 0:
            return jsonify({'hata': 'Veri dosyası bulunamadı. Önce gercek_veri_cek.py çalıştırın.'}), 404

        bolge = request.args.get('bolge', 'tumu')
        yil_baslangic = int(request.args.get('yil_baslangic', 2015))
        yil_bitis = int(request.args.get('yil_bitis', 2026))

        df = _deney_df[(_deney_df['yil'] >= yil_baslangic) & (_deney_df['yil'] <= yil_bitis)].copy()

        if bolge != 'tumu' and bolge in BOLGELER:
            df_sec = df[df['bolge'] == bolge].sort_values('tarih')
            alan_km2 = BOLGELER[bolge]['alan_km2']
            bolge_baslik = BOLGELER[bolge]['isim']
        else:
            df = df[df.groupby('tarih').bolge.transform('nunique') == len(BOLGELER)]
            df_sec = (df.groupby(['tarih', 'yil', 'ay'], as_index=False)
                      .agg({'kar_alani_km2': 'sum', 's2_goruntu_sayisi': 'sum'})
                      .sort_values('tarih'))
            alan_km2 = round(sum(b['alan_km2'] for b in BOLGELER.values()), 1)
            bolge_baslik = "Türkiye 7 Coğrafi Bölge (Toplam)"

        sonuc = {
            'bolge': bolge,
            'bolge_baslik': bolge_baslik,
            'alan_km2': alan_km2,
            'tarihler': df_sec['tarih'].dt.strftime('%Y-%m-%d').tolist(),
            'kar_alani': df_sec['kar_alani_km2'].round(1).tolist(),
            'yillar': df_sec['yil'].tolist(),
            'aylar': df_sec['ay'].tolist()
        }

        if len(df_sec) > 0:
            yillik = df_sec.groupby('yil')['kar_alani_km2'].agg(['mean', 'max', 'min']).reset_index()
            sonuc['yillik_ort'] = yillik['mean'].round(1).tolist()
            sonuc['yillik_max'] = yillik['max'].round(1).tolist()
            sonuc['yillik_yillar'] = yillik['yil'].tolist()

            aylik = df_sec.groupby('ay')['kar_alani_km2'].mean().reset_index()
            sonuc['aylik_profil'] = aylik['kar_alani_km2'].round(1).tolist()
        else:
            sonuc['yillik_ort'] = []
            sonuc['yillik_max'] = []
            sonuc['yillik_yillar'] = []
            sonuc['aylik_profil'] = []

        # 7 Bölge karşılaştırma özeti (ortalama ve kış ortalaması kar alanı + oranı)
        bolge_ozet = []
        for kod, bilgi in BOLGELER.items():
            bdf = df[df['bolge'] == kod]
            if len(bdf) > 0:
                ort = float(bdf['kar_alani_km2'].mean())
                kis_ort = float(bdf[bdf['ay'].isin([1, 2, 3])]['kar_alani_km2'].mean())
                bolge_ozet.append({
                    'kod': kod,
                    'bolge_adi': bilgi['bolge_adi'],
                    'havza_adi': bilgi['havza_adi'],
                    'alan_km2': bilgi['alan_km2'],
                    'ort_kar_km2': round(ort, 1),
                    'ort_kar_orani': round((ort / bilgi['alan_km2']) * 100.0, 1),
                    'kis_kar_km2': round(kis_ort, 1),
                    'kis_kar_orani': round((kis_ort / bilgi['alan_km2']) * 100.0, 1),
                    'renk': bilgi['renk']
                })
        sonuc['bolge_karsilastirma'] = bolge_ozet

        return jsonify(sonuc)
    except Exception as e:
        return jsonify({'hata': str(e)}), 500


@app.route('/api/havza-geojson')
def api_havza_geojson():
    """WWF/HydroSHEDS 7 Bölge veya tekil bölge havza poligonu GeoJSON."""
    bolge = request.args.get('bolge', 'tumu')
    if bolge != 'tumu' and bolge in BOLGELER:
        yol = os.path.join(BOLGE_HAM_DIZINI, f'{bolge}.geojson')
        if os.path.exists(yol):
            with open(yol, 'r', encoding='utf-8') as f:
                return jsonify(json.load(f))

    if os.path.exists(YEDI_BOLGE_GEOJSON_DOSYA):
        with open(YEDI_BOLGE_GEOJSON_DOSYA, 'r', encoding='utf-8') as f:
            return jsonify(json.load(f))

    ozellikler = []
    for kod in BOLGELER:
        gj = os.path.join(BOLGE_HAM_DIZINI, f'{kod}.geojson')
        if os.path.exists(gj):
            with open(gj, 'r', encoding='utf-8') as f:
                ozellikler.append(json.load(f))
    if ozellikler:
        return jsonify({"type": "FeatureCollection", "features": ozellikler})

    yol = os.path.join(proje_koku, 'data', 'raw', 'karasu_havza_hydrosheds.geojson')
    if os.path.exists(yol):
        with open(yol, 'r', encoding='utf-8') as f:
            return jsonify(json.load(f))
    return jsonify({'hata': 'Havza siniri bulunamadi'}), 404


def _yerel_aylik_kar_ozeti(bolge, yil, ay):
    """Önceden işlenmiş Sentinel-2 haftalık verisinden seçili yıl/ay için bölge özeti döndürür."""
    bolge_detay = {}
    toplam_alan = sum(b['alan_km2'] for b in BOLGELER.values()) if bolge == 'tumu' else BOLGELER[bolge]['alan_km2']
    if _deney_df is None or len(_deney_df) == 0:
        return {
            'kar_alani_km2': None,
            'toplam_alan_km2': round(toplam_alan, 1),
            'kar_orani_yuzde': None,
            'goruntu_sayisi': 0,
            'bolge_detay': bolge_detay
        }

    donem_df = _deney_df[(_deney_df['yil'] == yil) & (_deney_df['ay'] == ay)]
    for kod, bilgi in BOLGELER.items():
        bdf = donem_df[donem_df['bolge'] == kod]
        if len(bdf) > 0:
            ort_kar = float(bdf['kar_alani_km2'].mean())
            b_alan = bilgi['alan_km2']
            bolge_detay[kod] = {
                'bolge_adi': bilgi['bolge_adi'],
                'havza_adi': bilgi['havza_adi'],
                'kar_alani_km2': round(ort_kar, 1),
                'kar_orani_yuzde': round((ort_kar / b_alan) * 100.0, 1) if b_alan > 0 else 0.0
            }

    if bolge == 'tumu':
        kar_alani = round(sum(v['kar_alani_km2'] for v in bolge_detay.values()), 1) if len(bolge_detay) == len(BOLGELER) else None
        goruntu_sayisi = int(donem_df['s2_goruntu_sayisi'].sum()) if len(donem_df) > 0 and 's2_goruntu_sayisi' in donem_df.columns else 0
    else:
        bdf = donem_df[donem_df['bolge'] == bolge]
        kar_alani = round(float(bdf['kar_alani_km2'].mean()), 1) if len(bdf) > 0 else None
        goruntu_sayisi = int(bdf['s2_goruntu_sayisi'].sum()) if len(bdf) > 0 and 's2_goruntu_sayisi' in bdf.columns else 0

    kar_orani_yuzde = round((kar_alani / toplam_alan) * 100.0, 1) if kar_alani is not None and toplam_alan > 0 else None
    return {
        'kar_alani_km2': kar_alani,
        'toplam_alan_km2': round(toplam_alan, 1),
        'kar_orani_yuzde': kar_orani_yuzde,
        'goruntu_sayisi': goruntu_sayisi,
        'bolge_detay': bolge_detay
    }


@app.route('/api/ndsi-tile')
def api_ndsi_tile():
    """GEE üzerinden seçili bölge(ler), yıl ve ay için gerçek Sentinel-2 NDSI karo URL'i döndürür."""
    global _gee_baslatildi
    yil = request.args.get('yil', default=2024, type=int)
    ay = request.args.get('ay', default=2, type=int)
    if not 1 <= ay <= 12 or not 2019 <= yil <= datetime.now().year:
        return jsonify(hata='Geçersiz dönem.'), 400
    bolge = request.args.get('bolge', 'tumu')
    anahtar = f"{bolge}-{yil}-{ay:02d}"
    if bolge != 'tumu' and bolge not in BOLGELER:
        return jsonify(hata='Geçersiz havza.'), 400
    if request.args.get('arsiv') == '1':
        ozet = _yerel_aylik_kar_ozeti(bolge, yil, ay)
        mesaj = 'Sentinel-2 arşivi' if ozet['kar_alani_km2'] is not None else 'Bu ay için kayıt yok'
        return jsonify(**ozet, tile_url=None, yerel_yedek=True, mesaj=mesaj)
    cached = _gee_tile_cache.get(anahtar)
    if cached and monotonic() - cached[0] < 1800:
        return jsonify(cached[1])

    yerel_ozet = _yerel_aylik_kar_ozeti(bolge, yil, ay)

    try:
        import ee
        if not _gee_baslatildi:
            ee.Initialize(project=GEE_PROJE_ID)
            _gee_baslatildi = True

        bas = f"{yil}-{ay:02d}-01"
        bit = (pd.Timestamp(bas) + pd.offsets.MonthBegin()).date().isoformat()

        hybas_fc = ee.FeatureCollection('WWF/HydroSHEDS/v1/Basins/hybas_6')

        if bolge == 'tumu':
            hybas_ids = [b['hybas_id'] for b in BOLGELER.values()]
            fc = hybas_fc.filter(ee.Filter.inList('HYBAS_ID', hybas_ids))
            geom = fc.geometry()
            toplam_alan = sum(b['alan_km2'] for b in BOLGELER.values())
            olcek = 1000
        else:
            bilgi = BOLGELER[bolge]
            fc = hybas_fc.filter(ee.Filter.eq('HYBAS_ID', bilgi['hybas_id']))
            geom = fc.first().geometry()
            toplam_alan = bilgi['alan_km2']
            olcek = 500

        s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterBounds(geom).filterDate(bas, bit)
        sayi = int(s2.size().getInfo())
        if sayi == 0:
            return jsonify({
                'tile_url': None,
                'goruntu_sayisi': 0,
                'bolge': bolge,
                'donem': anahtar,
                'kar_alani_km2': yerel_ozet['kar_alani_km2'],
                'toplam_alan_km2': yerel_ozet['toplam_alan_km2'],
                'kar_orani_yuzde': yerel_ozet['kar_orani_yuzde'],
                'bolge_detay': yerel_ozet['bolge_detay'],
                'mesaj': 'Bu dönem için Sentinel-2 görüntüsü bulunamadı'
            })

        def mask_snow(img):
            scl = img.select('SCL')
            gecerli = (scl.neq(0).And(scl.neq(1)).And(scl.neq(3))
                       .And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10)))
            ndsi = img.normalizedDifference(['B3', 'B11'])
            kar = ndsi.gt(0.4).And(img.select('B3').gt(1000))
            return kar.updateMask(gecerli)

        kar_ortalama = s2.map(mask_snow).mean()
        comp = kar_ortalama.selfMask().clipToCollection(fc) if bolge == 'tumu' else kar_ortalama.selfMask().clip(geom)
        m = comp.getMapId({'min': 0.1, 'max': 1.0, 'palette': ['#93C5FD', '#3B82F6', '#1E3A8A']})

        # Sentinel-2'den canlı kar alanı hesabı (km²) — hata olursa yerel özet kullanılır
        kar_alani_km2 = yerel_ozet['kar_alani_km2']
        bolge_detay = yerel_ozet['bolge_detay'].copy()
        try:
            kar_piksel_alan = kar_ortalama.gt(0.5).multiply(ee.Image.pixelArea().divide(1e6))
            if bolge == 'tumu':
                bolge_ozet_fc = kar_piksel_alan.reduceRegions(
                    collection=fc,
                    reducer=ee.Reducer.sum(),
                    scale=olcek,
                    tileScale=4
                ).getInfo()
                id_to_kod = {b['hybas_id']: k for k, b in BOLGELER.items()}
                toplam_kar = 0.0
                canli_detay = {}
                for feat in bolge_ozet_fc.get('features', []):
                    props = feat.get('properties', {})
                    hid = props.get('HYBAS_ID')
                    kod = id_to_kod.get(hid)
                    if props.get('sum') is None:
                        continue
                    val = float(props['sum'])
                    toplam_kar += val
                    if kod:
                        b_alan = BOLGELER[kod]['alan_km2']
                        canli_detay[kod] = {
                            'canli': True,
                            'bolge_adi': BOLGELER[kod]['bolge_adi'],
                            'havza_adi': BOLGELER[kod]['havza_adi'],
                            'kar_alani_km2': round(val, 1),
                            'kar_orani_yuzde': round((val / b_alan) * 100.0, 1)
                        }
                if len(canli_detay) == len(BOLGELER):
                    bolge_detay = canli_detay
                    kar_alani_km2 = round(toplam_kar, 1)
            else:
                alan_info = kar_piksel_alan.clip(geom).reduceRegion(
                    reducer=ee.Reducer.sum(),
                    geometry=geom,
                    scale=olcek,
                    maxPixels=1e10,
                    bestEffort=True,
                    tileScale=4
                ).getInfo()
                if alan_info:
                    values = [v for v in alan_info.values() if v is not None]
                    if values:
                        kar_alani_km2 = round(float(values[0]), 1)
                        bolge_detay[bolge] = {
                            'bolge_adi': bilgi['bolge_adi'],
                            'havza_adi': bilgi['havza_adi'],
                            'kar_alani_km2': kar_alani_km2,
                            'kar_orani_yuzde': round(kar_alani_km2 / toplam_alan * 100, 1),
                            'canli': True,
                        }
        except Exception:
            app.logger.warning('Canlı alan hesaplanamadı, arşiv özeti kullanılacak.')

        sonuc = {
            'bolge': bolge,
            'tile_url': m['tile_fetcher'].url_format,
            'goruntu_sayisi': sayi,
            'donem': anahtar,
            'kaynak': 'ESA Sentinel-2 L2A (Google Earth Engine)',
            'kar_alani_km2': kar_alani_km2,
            'toplam_alan_km2': round(toplam_alan, 1),
            'bolge_detay': bolge_detay
        }
        if kar_alani_km2 is not None and toplam_alan > 0:
            sonuc['kar_orani_yuzde'] = round((kar_alani_km2 / toplam_alan) * 100.0, 1)

        _gee_tile_cache[anahtar] = (monotonic(), sonuc)
        return jsonify(sonuc)
    except Exception as e:
        return jsonify({
            'tile_url': None,
            'bolge': bolge,
            'donem': anahtar,
            'goruntu_sayisi': yerel_ozet['goruntu_sayisi'],
            'kar_alani_km2': yerel_ozet['kar_alani_km2'],
            'toplam_alan_km2': yerel_ozet['toplam_alan_km2'],
            'kar_orani_yuzde': yerel_ozet['kar_orani_yuzde'],
            'bolge_detay': yerel_ozet['bolge_detay'],
            'yerel_yedek': True,
            'mesaj': 'Canlı bağlantı kurulamadı. Sentinel-2 arşivi gösteriliyor.'
        }), 200


def model_tahminleri(modeller, x_a, x_b):
    def olcekle(key, values):
        scaler = modeller[key]
        if hasattr(scaler, 'feature_names_in_'):
            values = pd.DataFrame(values, columns=scaler.feature_names_in_)
        return scaler.transform(values)

    a = olcekle('scaler_A', x_a)
    b = olcekle('scaler_B', x_b)
    tahmin_a = max(0, round(float(modeller['model_A'].predict(a)[0]), 2))
    model = modeller['model_B']
    tahmin_b = max(0, round(float(model.predict(b)[0]), 2))
    katkilar = model.get_booster().predict(xgb.DMatrix(b, nthread=1), pred_contribs=True)[0]
    adlar = ['Haftalık debi', 'Önceki debi', 'İki hafta önceki debi', 'Sıcaklık', 'Yağış',
             'İki hafta ortalama sıcaklık', 'İki hafta toplam yağış', 'Kar alanı',
             'Kar alanı değişimi', 'Kar ve sıcaklık etkileşimi']
    etkiler = sorted(zip(adlar, katkilar[:-1]), key=lambda item: abs(item[1]), reverse=True)
    return tahmin_a, tahmin_b, [dict(ad=k, deger=round(float(v), 2)) for k, v in etkiler]


@app.route('/api/tahmin', methods=['POST'])
def api_tahmin():
    """Seçili bölge için 7 günlük akış tahmini: Model A (Kar Yok) vs Model B (Kar Var)."""
    try:
        veri = request.get_json()
        bolge = veri.get('bolge', VARSAYILAN_BOLGE)
        if bolge not in BOLGELER:
            return jsonify(hata='Geçersiz havza.'), 400

        modeller = _bolge_modeller.get(bolge)
        if not modeller:
            return jsonify({'hata': f'{bolge} için modeller yüklenmedi. Önce deney_model_karsilastir.py çalıştırın.'}), 500

        akis_t = float(veri.get('akis_t', 45.0))
        akis_lag1 = float(veri.get('akis_lag1', 42.0))
        akis_lag2 = float(veri.get('akis_lag2', 38.0))
        sicaklik = float(veri.get('sicaklik', 4.5))
        yagis = float(veri.get('yagis', 18.0))
        sicaklik_ort7 = float(veri.get('sicaklik_ort7', sicaklik))
        yagis_toplam7 = float(veri.get('yagis_toplam7', yagis))
        kar_alani = float(veri.get('kar_alani', 5000.0))
        kar_degisim_7g = float(veri.get('kar_degisim_7g', -300.0))
        kar_sicaklik_etkilesim = max(0.0, sicaklik) * kar_alani / 1000.0

        if not np.isfinite([akis_t, akis_lag1, akis_lag2, sicaklik, yagis, sicaklik_ort7,
                            yagis_toplam7, kar_alani, kar_degisim_7g]).all():
            return jsonify(hata='Tüm sayısal alanları doldurun.'), 400
        if min(akis_t, akis_lag1, akis_lag2, yagis, kar_alani) < 0 or kar_alani > round(BOLGELER[bolge]['alan_km2']):
            return jsonify(hata='Debi, yağış ve kar alanı değerlerini kontrol edin.'), 400

        X_A = np.array([[akis_t, akis_lag1, akis_lag2, sicaklik, yagis, sicaklik_ort7, yagis_toplam7]])
        X_B = np.array([[akis_t, akis_lag1, akis_lag2, sicaklik, yagis, sicaklik_ort7, yagis_toplam7,
                         kar_alani, kar_degisim_7g, kar_sicaklik_etkilesim]])

        tahmin_A, tahmin_B, etkiler = model_tahminleri(modeller, X_A, X_B)

        esikler = {'q10': 12.0, 'q20': 22.0, 'q90': 200.0}
        if _deney_7_ozet and bolge in _deney_7_ozet.get('bolgeler', {}):
            esikler = _deney_7_ozet['bolgeler'][bolge].get('akis_esikleri', esikler)

        q10, q20, q90 = esikler.get('q10', 12.0), esikler.get('q20', 22.0), esikler.get('q90', 200.0)
        if tahmin_B < q10:
            risk_etiket = f"Yüksek Düşük-Akış Riski (Q < {q10} m³/s)"
            renk = "#991B1B"
        elif tahmin_B < q20:
            risk_etiket = f"Orta Düşük-Akış Riski ({q10} – {q20} m³/s)"
            renk = "#92400E"
        elif tahmin_B > q90:
            risk_etiket = f"Yüksek Akış / Erime Piki (> {q90} m³/s)"
            renk = "#1E40AF"
        else:
            risk_etiket = "Normal Hidrolojik Akış Rejimi"
            renk = "#166534"

        bilgi = BOLGELER[bolge]
        return jsonify({
            'bolge': bolge,
            'etkiler': etkiler,
            'tahmin_A_m3s': tahmin_A,
            'tahmin_B_m3s': tahmin_B,
            'tahmin_m3s': tahmin_B,
            'fark_m3s': round(tahmin_B - tahmin_A, 2),
            'havza': f"{bilgi['isim']} ({bilgi['kesit']})",
            'kesit': bilgi['kesit'],
            'yorum': risk_etiket,
            'renk': renk,
            'haftalik_hacim_m3': round(tahmin_B * 86400 * 7, 0)
        })
    except Exception as e:
        return jsonify({'hata': str(e)}), 400


@app.route('/api/basit-tahmin', methods=['GET', 'POST'])
def api_basit_tahmin():
    """Seçili bölge ve tarih için gerçek veri setinden otomatik tahmin üretir."""
    try:
        if request.method == 'POST':
            veri = request.get_json()
            tarih_str = veri.get('tarih')
            bolge = veri.get('bolge', VARSAYILAN_BOLGE)
        else:
            tarih_str = request.args.get('tarih')
            bolge = request.args.get('bolge', VARSAYILAN_BOLGE)

        if bolge not in BOLGELER:
            return jsonify(hata='Geçersiz havza.'), 400

        modeller = _bolge_modeller.get(bolge)
        if not modeller:
            return jsonify({'hata': f'{bolge} için modeller yüklenmedi.'}), 500

        if not tarih_str:
            return jsonify({'hata': 'Tarih parametresi gerekli (YYYY-MM-DD)'}), 400

        if _deney_df is None or len(_deney_df) == 0:
            return jsonify({'hata': 'Veri seti yüklenmedi.'}), 404

        df = _deney_df[_deney_df['bolge'] == bolge].sort_values('tarih').reset_index(drop=True)
        if len(df) == 0:
            return jsonify({'hata': f'{bolge} için veri bulunamadı.'}), 404

        try:
            secilen = pd.Timestamp(datetime.strptime(tarih_str, '%Y-%m-%d'))
        except (TypeError, ValueError):
            return jsonify(hata='Tarihi YYYY-AA-GG biçiminde girin.'), 400
        satir = df[df.tarih == secilen]
        if satir.empty:
            return jsonify(hata='Bu tarihte kayıt yok. Havzanın kayıtlı haftalarından birini seçin.',
                           son_tarih=df.tarih.max().date().isoformat()), 404
        secilen_tarih = satir['tarih'].iloc[0].strftime('%Y-%m-%d')
        satir = satir.iloc[0]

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
        gercek_7g = float(satir['hedef_akis_7g']) if pd.notna(satir.get('hedef_akis_7g')) else None

        X_A = np.array([[akis_t, akis_lag1, akis_lag2, sicaklik, yagis, sicaklik_ort7, yagis_toplam7]])
        X_B = np.array([[akis_t, akis_lag1, akis_lag2, sicaklik, yagis, sicaklik_ort7, yagis_toplam7,
                         kar_alani, kar_degisim_7g, kar_sicaklik_etkilesim]])

        tahmin_A, tahmin_B, etkiler = model_tahminleri(modeller, X_A, X_B)

        bilgi = BOLGELER[bolge]
        return jsonify({
            'bolge': bolge,
            'tarih': secilen_tarih,
            'hedef_tarihi': (secilen + pd.Timedelta(days=7)).date().isoformat(),
            'donem': 'Test' if secilen.year >= 2023 else (
                'Eğitim' if (secilen + pd.Timedelta(days=7)).year <= 2022 else 'Geçiş'),
            'etkiler': etkiler,
            'tahmin_A_m3s': tahmin_A,
            'tahmin_B_m3s': tahmin_B,
            'tahmin_m3s': tahmin_B,
            'gercek_akis_m3s': round(gercek_7g, 2) if gercek_7g is not None else None,
            'fark_m3s': round(tahmin_B - tahmin_A, 2),
            'havza': f"{bilgi['isim']} ({bilgi['kesit']})",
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
    """Tüm 7 bölge için güncel kuraklık durumu."""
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
    """Belirli bir bölgenin SPI zaman serisi."""
    if _spi_df is None:
        return jsonify({'hata': 'SPI verisi yok'}), 500

    havza_df = _spi_df[_spi_df['havza'] == havza_kod].copy()
    if len(havza_df) == 0:
        return jsonify({'hata': f'{havza_kod} bulunamadı'}), 404

    havza_df = havza_df.sort_values(['yil', 'ay'])
    tarihler = (havza_df['yil'].astype(str) + '-' + havza_df['ay'].astype(str).str.zfill(2)).tolist()

    return jsonify({
        'havza': havza_kod,
        'isim': BOLGELER.get(havza_kod, {}).get('isim', havza_kod),
        'tarihler': tarihler,
        'SPI_3': havza_df['SPI_3'].round(3).tolist(),
        'SPI_6': havza_df['SPI_6'].round(3).tolist(),
        'SPI_12': havza_df['SPI_12'].round(3).tolist(),
        'yagis': havza_df['yagis_mm'].round(1).tolist(),
        'sicaklik': havza_df['sicaklik_C'].round(1).tolist()
    })


@app.route('/api/meteoroloji/havza/<havza_kod>')
def api_meteoroloji_havza(havza_kod):
    """Belirli bölgenin meteoroloji verisi."""
    if _met_df is None:
        return jsonify({'hata': 'Meteoroloji verisi yok'}), 500

    havza_df = _met_df[_met_df['havza'] == havza_kod].sort_values(['yil', 'ay'])
    tarihler = (havza_df['yil'].astype(str) + '-' + havza_df['ay'].astype(str).str.zfill(2)).tolist()

    return jsonify({
        'tarihler': tarihler,
        'sicaklik': havza_df['sicaklik_C'].round(1).tolist(),
        'yagis': havza_df['yagis_mm'].round(1).tolist(),
        'nem': havza_df['nem_yuzde'].round(1).tolist()
    })


@app.route('/api/gorsel/<dosya_adi>')
def api_gorsel(dosya_adi):
    """Üretilmiş grafikleri servis et."""
    return send_from_directory(RAPOR_DIZINI, dosya_adi)


def _istatistik_hesapla():
    """Ana sayfa için 7 bölge gerçek veri setlerinden temel istatistikleri hesaplar."""
    toplam_alan = int(round(sum(b['alan_km2'] for b in BOLGELER.values())))
    stats = {
        'havza_alani': toplam_alan,
        'bolge_sayisi': len(BOLGELER),
        'havza_sayisi': len(BOLGELER),
        'yil_sayisi': 8,
        'goruntu_sayisi': 0,
        'ortalama_kar': 0,
        'max_kar': 0,
        'trend': 0,
        'model_r2': 0.0,
        'ridge_nse': 0.0,
        's2_era5_r': 0.0,
        'ort_xgb_nse': 0.0
    }

    if _deney_df is not None and len(_deney_df) > 0:
        try:
            stats['goruntu_sayisi'] = int(_deney_df['s2_goruntu_sayisi'].sum())
            stats['yil_sayisi'] = int(_deney_df['yil'].nunique())
            haftalik_top = _deney_df.groupby('tarih')['kar_alani_km2'].sum()
            stats['ortalama_kar'] = int(haftalik_top.mean())
            stats['max_kar'] = int(haftalik_top.max())
        except Exception:
            pass
    elif _kar_df is not None and len(_kar_df) > 0:
        try:
            stats['goruntu_sayisi'] = int(_kar_df['goruntu_sayisi'].sum())
            stats['ortalama_kar'] = int(_kar_df['kar_alani_km2'].mean())
            stats['max_kar'] = int(_kar_df['kar_alani_km2'].max())
            stats['yil_sayisi'] = int(_kar_df['yil'].nunique())
        except Exception:
            pass

    if _deney_7_ozet and 'ozet' in _deney_7_ozet:
        oz = _deney_7_ozet['ozet']
        stats['ridge_nse'] = oz.get('ort_ridge_b_nse', 0.0)
        stats['s2_era5_r'] = oz.get('ort_s2_era5_r', 0.0)
        stats['ort_xgb_nse'] = oz.get('ort_xgb_b_nse', 0.0)
        stats['model_r2'] = oz.get('ort_xgb_b_nse', 0.0)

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
