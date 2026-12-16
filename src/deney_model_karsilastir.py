# =============================================================================
# KarİZ — 7 Bölge Gerçek Veriye Dayalı Bilimsel Deney (src/deney_model_karsilastir.py)
# =============================================================================
# Türkiye'nin 7 coğrafi bölgesinden 7 temsili HydroSHEDS Level-6 havzasında
# 2019–2026 gerçek verileri üzerinde Model A (kar verisiz) ile Model B
# (Sentinel-2 NDSI kar verili) modellerinin sistematik karşılaştırması.
# =============================================================================

import os
import sys
import json
import numpy as np
import pandas as pd
import joblib
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from xgboost import XGBRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

proje_koku = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, proje_koku)

from config.ayarlar import (
    BOLGELER, MODEL_DIZINI, RAPOR_KOK_DIZINI, RAPOR_DIZINI,
    ISLENMIS_VERI_DIZINI, BOLGE_ISLENMIS_DIZINI, BOLGE_MODEL_DIZINI,
    YEDI_BOLGE_DENEY_SONUC_DOSYA
)

os.makedirs(MODEL_DIZINI, exist_ok=True)
os.makedirs(RAPOR_KOK_DIZINI, exist_ok=True)
os.makedirs(RAPOR_DIZINI, exist_ok=True)
os.makedirs(ISLENMIS_VERI_DIZINI, exist_ok=True)
os.makedirs(BOLGE_MODEL_DIZINI, exist_ok=True)


def nse_hesapla(y_true, y_pred):
    """Nash-Sutcliffe Model Verimlilik Katsayısı (NSE)."""
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    pay = np.sum((y_true - y_pred) ** 2)
    payda = np.sum((y_true - np.mean(y_true)) ** 2)
    if payda == 0:
        return 0.0
    return float(1.0 - (pay / payda))


def pbias_hesapla(y_true, y_pred):
    """Yüzde Yanlılık (PBIAS %)."""
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    if np.sum(y_true) == 0:
        return 0.0
    return float(100.0 * np.sum(y_true - y_pred) / np.sum(y_true))


def metrikler(y_true, y_pred):
    return {
        'MAE': round(float(mean_absolute_error(y_true, y_pred)), 2),
        'RMSE': round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 2),
        'R2': round(float(r2_score(y_true, y_pred)), 3),
        'NSE': round(nse_hesapla(y_true, y_pred), 3),
        'PBIAS': round(pbias_hesapla(y_true, y_pred), 2)
    }


def _iyilesme_hesapla(y_t, p_a, p_b):
    if len(y_t) == 0:
        return {'MAE_A': 0.0, 'MAE_B': 0.0, 'MAE_fark_m3s': 0.0, 'MAE_iyilesme_yuzde': 0.0,
                'RMSE_A': 0.0, 'RMSE_B': 0.0, 'RMSE_iyilesme_yuzde': 0.0, 'n': 0}
    mae_a = float(mean_absolute_error(y_t, p_a))
    mae_b = float(mean_absolute_error(y_t, p_b))
    rmse_a = float(np.sqrt(mean_squared_error(y_t, p_a)))
    rmse_b = float(np.sqrt(mean_squared_error(y_t, p_b)))
    return {
        'MAE_A': round(mae_a, 2),
        'MAE_B': round(mae_b, 2),
        'MAE_fark_m3s': round(mae_a - mae_b, 2),
        'MAE_iyilesme_yuzde': round(((mae_a - mae_b) / mae_a) * 100.0, 2) if mae_a > 0 else 0.0,
        'RMSE_A': round(rmse_a, 2),
        'RMSE_B': round(rmse_b, 2),
        'RMSE_iyilesme_yuzde': round(((rmse_a - rmse_b) / rmse_a) * 100.0, 2) if rmse_a > 0 else 0.0,
        'n': int(len(y_t))
    }


def tek_bolge_deney_yurut(bolge_kod, bolge_bilgi):
    """Tek bir bölge için kronolojik eğitim/test deneyini yürütür ve modelleri kaydeder."""
    veri_dosyasi = os.path.join(BOLGE_ISLENMIS_DIZINI, f'{bolge_kod}_deney_verisi.csv')
    if not os.path.exists(veri_dosyasi):
        raise FileNotFoundError(f"Veri dosyasi bulunamadi: {veri_dosyasi}")

    df = pd.read_csv(veri_dosyasi, encoding='utf-8-sig', float_precision='round_trip')
    df['tarih'] = pd.to_datetime(df['tarih'])
    df = df.sort_values('tarih').dropna(subset=['akis_lag2', 'hedef_akis_7g']).reset_index(drop=True)

    # Sentinel-2 vs ERA5-Land kar ortusu korelasyonu
    gecerli_corr_df = df[['kar_orani', 'era5_kar_orani']].dropna()
    if len(gecerli_corr_df) > 2 and gecerli_corr_df['kar_orani'].std() > 0 and gecerli_corr_df['era5_kar_orani'].std() > 0:
        s2_era5_corr = float(gecerli_corr_df.corr().iloc[0, 1])
    else:
        s2_era5_corr = 0.0

    # Kronolojik veri ayrımı (2019-2022 eğitim, 2023+ bağımsız test)
    train_df = df[df.tarih + pd.Timedelta(days=7) < pd.Timestamp('2023-01-01')].copy()
    test_df = df[df['yil'] >= 2023].copy()

    y_train = train_df['hedef_akis_7g'].values
    y_test = test_df['hedef_akis_7g'].values
    y_pred_base = test_df['son_gun'].values

    oznitelik_A = ['akis_m3s', 'akis_lag1', 'akis_lag2', 'sicaklik', 'yagis', 'sicaklik_ort7', 'yagis_toplam7']
    oznitelik_B = oznitelik_A + ['kar_alani_km2', 'kar_degisim_7g', 'kar_sicaklik_etkilesim']

    scaler_A = StandardScaler()
    X_train_A = scaler_A.fit_transform(train_df[oznitelik_A])
    X_test_A = scaler_A.transform(test_df[oznitelik_A])

    scaler_B = StandardScaler()
    X_train_B = scaler_B.fit_transform(train_df[oznitelik_B])
    X_test_B = scaler_B.transform(test_df[oznitelik_B])

    ridge_A = Ridge(alpha=10.0)
    ridge_A.fit(X_train_A, y_train)
    y_pred_ridge_A = np.maximum(0.0, ridge_A.predict(X_test_A))

    ridge_B = Ridge(alpha=10.0)
    ridge_B.fit(X_train_B, y_train)
    y_pred_ridge_B = np.maximum(0.0, ridge_B.predict(X_test_B))

    xgb_params = dict(
        n_estimators=120,
        max_depth=3,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_lambda=5.0,
        random_state=42,
        n_jobs=2
    )
    model_A = XGBRegressor(**xgb_params)
    model_A.fit(X_train_A, y_train)
    y_pred_A = np.maximum(0.0, model_A.predict(X_test_A))

    model_B = XGBRegressor(**xgb_params)
    model_B.fit(X_train_B, y_train)
    y_pred_B = np.maximum(0.0, model_B.predict(X_test_B))

    bolge_model_dir = os.path.join(BOLGE_MODEL_DIZINI, bolge_kod)
    os.makedirs(bolge_model_dir, exist_ok=True)
    joblib.dump(model_A, os.path.join(bolge_model_dir, 'model_A_kar_yok.joblib'))
    joblib.dump(model_B, os.path.join(bolge_model_dir, 'model_B_kar_var.joblib'))
    joblib.dump(ridge_A, os.path.join(bolge_model_dir, 'ridge_A_kar_yok.joblib'))
    joblib.dump(ridge_B, os.path.join(bolge_model_dir, 'ridge_B_kar_var.joblib'))
    joblib.dump(scaler_A, os.path.join(bolge_model_dir, 'scaler_A.joblib'))
    joblib.dump(scaler_B, os.path.join(bolge_model_dir, 'scaler_B.joblib'))

    if bolge_kod == 'dogu_anadolu':
        joblib.dump(model_A, os.path.join(MODEL_DIZINI, 'model_A_kar_yok.joblib'))
        joblib.dump(model_B, os.path.join(MODEL_DIZINI, 'model_B_kar_var.joblib'))
        joblib.dump(scaler_A, os.path.join(MODEL_DIZINI, 'scaler_A.joblib'))
        joblib.dump(scaler_B, os.path.join(MODEL_DIZINI, 'scaler_B.joblib'))

    m_base = metrikler(y_test, y_pred_base)
    m_ridge_A = metrikler(y_test, y_pred_ridge_A)
    m_ridge_B = metrikler(y_test, y_pred_ridge_B)
    m_A = metrikler(y_test, y_pred_A)
    m_B = metrikler(y_test, y_pred_B)

    test_bahar = test_df['ay'].isin([3, 4, 5]).values
    test_kis = test_df['ay'].isin([12, 1, 2]).values
    test_yaz_guz = test_df['ay'].isin([6, 7, 8, 9, 10, 11]).values

    mevsim_bahar = _iyilesme_hesapla(y_test[test_bahar], y_pred_A[test_bahar], y_pred_B[test_bahar])
    mevsim_kis = _iyilesme_hesapla(y_test[test_kis], y_pred_A[test_kis], y_pred_B[test_kis])
    mevsim_yaz_guz = _iyilesme_hesapla(y_test[test_yaz_guz], y_pred_A[test_yaz_guz], y_pred_B[test_yaz_guz])

    def kazanc(tahmin_a, tahmin_b):
        hata_a = mean_absolute_error(y_test, tahmin_a)
        return round(100 * (1 - mean_absolute_error(y_test, tahmin_b) / hata_a), 2) if hata_a else 0

    genel_xgb_iyilesme = kazanc(y_pred_A, y_pred_B)
    genel_ridge_iyilesme = kazanc(y_pred_ridge_A, y_pred_ridge_B)

    tahmin_df = pd.DataFrame({
        'bolge': bolge_kod,
        'tarih': test_df['tarih'].dt.strftime('%Y-%m-%d'),
        'gozlem': np.round(y_test, 2),
        'referans': np.round(y_pred_base, 2),
        'model_A_kar_yok': np.round(y_pred_A, 2),
        'model_B_kar_var': np.round(y_pred_B, 2),
        'ridge_A': np.round(y_pred_ridge_A, 2),
        'ridge_B': np.round(y_pred_ridge_B, 2),
        'kar_alani_km2': np.round(test_df['kar_alani_km2'].values, 1),
        'kar_orani': np.round(test_df['kar_orani'].values, 3),
        'era5_kar_orani': np.round(test_df['era5_kar_orani'].values, 3),
        'sicaklik': np.round(test_df['sicaklik'].values, 2),
        'yagis': np.round(test_df['yagis'].values, 2),
        'kalite_bayragi': test_df['kalite_bayragi'].values,
        's2_gecerli_oran': np.round(test_df['s2_gecerli_oran'].values, 3)
    })
    tahmin_yol = os.path.join(BOLGE_ISLENMIS_DIZINI, f'{bolge_kod}_test_tahmin.csv')
    tahmin_df.to_csv(tahmin_yol, index=False, encoding='utf-8-sig')
    if bolge_kod == 'dogu_anadolu':
        tahmin_df.drop(columns=['bolge']).to_csv(
            os.path.join(ISLENMIS_VERI_DIZINI, 'test_tahmin_karsilastirma.csv'), index=False, encoding='utf-8-sig'
        )

    # Bölgeye özgü GloFAS akış yüzdelikleri (tahmin risk eşikleri ve varsayılan form değerleri için)
    akis_serisi = train_df['hedef_akis_7g'].dropna()
    q10 = round(float(np.percentile(akis_serisi, 10)), 1)
    q20 = round(float(np.percentile(akis_serisi, 20)), 1)
    q50 = round(float(np.percentile(akis_serisi, 50)), 1)
    q90 = round(float(np.percentile(akis_serisi, 90)), 1)

    kis_df = df[df['ay'].isin([1, 2, 3])]
    ornek_satir = kis_df.iloc[-1] if len(kis_df) > 0 else df.iloc[-1]

    ozet = {
        'bolge_kod': bolge_kod,
        'bolge_adi': bolge_bilgi['bolge_adi'],
        'havza_adi': bolge_bilgi['havza_adi'],
        'isim': bolge_bilgi['isim'],
        'kesit': bolge_bilgi['kesit'],
        'alan_km2': bolge_bilgi['alan_km2'],
        'renk': bolge_bilgi['renk'],
        'veri_kaynaklari': {
            'uydu': 'ESA Sentinel-2 L2A (COPERNICUS/S2_SR_HARMONIZED) via GEE',
            'meteoroloji': 'ECMWF ERA5-Land Daily Aggregated via GEE',
            'akis': f"Copernicus CEMS GloFAS v4 Reanaliz ({bolge_bilgi['kesit']} {bolge_bilgi['glofas_lat']}N, {bolge_bilgi['glofas_lon']}E)",
            'havza': f"WWF/HydroSHEDS Level-6 (HYBAS_ID {bolge_bilgi['hybas_id']}, {bolge_bilgi['alan_km2']} km2)",
            'veri_turu': 'GERCEK UYDU VE REANALIZ VERISI (Sentetik degildir)',
            'egitim_donemi': f"{train_df['tarih'].min().strftime('%Y-%m-%d')} / {train_df['tarih'].max().strftime('%Y-%m-%d')} (n={len(train_df)})",
            'test_donemi': f"{test_df['tarih'].min().strftime('%Y-%m-%d')} / {test_df['tarih'].max().strftime('%Y-%m-%d')} (n={len(test_df)})",
            's2_era5_kar_korelasyonu': round(s2_era5_corr, 3),
            's2_gecerli_hafta_yuzdesi': round(float(df['kalite_bayragi'].mean() * 100.0), 1),
            'toplam_goruntu_sayisi': int(df['s2_goruntu_sayisi'].sum())
        },
        'akis_esikleri': {'q10': q10, 'q20': q20, 'q50': q50, 'q90': q90},
        'varsayilan_girdiler': {
            'onceki_sicaklik': round(2 * ornek_satir.sicaklik_ort7 - ornek_satir.sicaklik, 2),
            'onceki_yagis': round(ornek_satir.yagis_toplam7 - ornek_satir.yagis, 2),
            'akis_t': round(float(ornek_satir['akis_m3s']), 1),
            'akis_lag1': round(float(ornek_satir['akis_lag1']), 1),
            'akis_lag2': round(float(ornek_satir['akis_lag2']), 1),
            'sicaklik': round(float(ornek_satir['sicaklik']), 1),
            'yagis': round(float(ornek_satir['yagis']), 1),
            'kar_alani': round(float(ornek_satir['kar_alani_km2']), 0),
            'kar_degisim_7g': round(float(ornek_satir['kar_degisim_7g']), 0)
        },
        'baseline': m_base,
        'ridge_A_kar_yok': m_ridge_A,
        'ridge_B_kar_var': m_ridge_B,
        'model_A_kar_yok': m_A,
        'model_B_kar_var': m_B,
        'iyilesme_yuzdesi_genel': genel_xgb_iyilesme,
        'iyilesme_yuzdesi_ridge': genel_ridge_iyilesme,
        'iyilesme_yuzdesi_bahar': mevsim_bahar['MAE_iyilesme_yuzde'],
        'iyilesme_yuzdesi_kis': mevsim_kis['MAE_iyilesme_yuzde'],
        'mevsimsel': {
            'ilkbahar_erime': mevsim_bahar,
            'kis_birikim': mevsim_kis,
            'yaz_sonbahar': mevsim_yaz_guz
        },
        'egitim_ornek_sayisi': int(len(train_df)),
        'test_ornek_sayisi': int(len(y_test))
    }

    print(f"[{bolge_kod:<17}] r={s2_era5_corr:.3f} | Ridge B NSE={m_ridge_B['NSE']:.3f} (MAE {m_ridge_A['MAE']}->{m_ridge_B['MAE']}, {genel_ridge_iyilesme:+.2f}%) | XGB B NSE={m_B['NSE']:.3f} ({genel_xgb_iyilesme:+.2f}%)")
    return ozet


def deney_yurut():
    print("=" * 85)
    print("KarİZ — 7 BÖLGE GERÇEK VERİ BİLİMSEL DENEYİ (2019–2026)")
    print("=" * 85)

    bolge_sonuclari = {}
    for kod, bilgi in BOLGELER.items():
        veri_dosyasi = os.path.join(BOLGE_ISLENMIS_DIZINI, f'{kod}_deney_verisi.csv')
        if not os.path.exists(veri_dosyasi):
            print(f"[UYARI] {kod} icin deney verisi henuz yok, atlaniyor: {veri_dosyasi}")
            continue
        bolge_sonuclari[kod] = tek_bolge_deney_yurut(kod, bilgi)

    if not bolge_sonuclari:
        raise FileNotFoundError("Hicbir bolge icin deney verisi bulunamadi!")

    tum_sonuc = {
        'bolgeler': bolge_sonuclari,
        'ozet': {
            'bolge_sayisi': len(bolge_sonuclari),
            'toplam_alan_km2': round(sum(BOLGELER[k]['alan_km2'] for k in bolge_sonuclari), 1),
            'toplam_goruntu': sum(v['veri_kaynaklari']['toplam_goruntu_sayisi'] for v in bolge_sonuclari.values()),
            'ort_s2_era5_r': round(float(np.mean([v['veri_kaynaklari']['s2_era5_kar_korelasyonu'] for v in bolge_sonuclari.values()])), 3),
            'ort_ridge_b_nse': round(float(np.mean([v['ridge_B_kar_var']['NSE'] for v in bolge_sonuclari.values()])), 3),
            'ort_xgb_b_nse': round(float(np.mean([v['model_B_kar_var']['NSE'] for v in bolge_sonuclari.values()])), 3),
        }
    }

    with open(YEDI_BOLGE_DENEY_SONUC_DOSYA, 'w', encoding='utf-8') as f:
        json.dump(tum_sonuc, f, ensure_ascii=False, indent=2)

    # Geriye dönük uyumluluk: Doğu Anadolu sonucunu hem reports/ hem reports/gorseller/ altına yaz
    if 'dogu_anadolu' in bolge_sonuclari:
        for yol in [
            os.path.join(RAPOR_KOK_DIZINI, 'bilimsel_deney_sonuclari.json'),
            os.path.join(RAPOR_DIZINI, 'bilimsel_deney_sonuclari.json')
        ]:
            with open(yol, 'w', encoding='utf-8') as f:
                json.dump(bolge_sonuclari['dogu_anadolu'], f, ensure_ascii=False, indent=2)

    print("=" * 85)
    print(f"Sonuc dosyasi kaydedildi ({len(bolge_sonuclari)}/{len(BOLGELER)} bolge): {YEDI_BOLGE_DENEY_SONUC_DOSYA}")
    return tum_sonuc


if __name__ == '__main__':
    deney_yurut()
