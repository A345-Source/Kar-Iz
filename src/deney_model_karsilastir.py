# =============================================================================
# KarIZ — Gercek Veriye Dayali Bilimsel Deney (src/deney_model_karsilastir.py)
# =============================================================================
# Amac: Yukari Firat (Karasu) Havzasinda 2019-2024 gercek verileri uzerinde
# Model A (kar verisiz) ile Model B (Sentinel-2 NDSI kar verili) karsilastirmasi.
#
# Veri Kaynaklari:
#   - Kar Ortusu : ESA Sentinel-2 L2A (NDSI > 0.40, SCL bulut maskeli) [GEE]
#   - Meteoroloji: ECMWF ERA5-Land Daily Aggregated (T2M, P) [GEE]
#   - Akis Hedefi: Copernicus CEMS GloFAS v4 Reanaliz Akisi (Kemah) [Open-Meteo]
#   - Havza Sinir: WWF / HydroSHEDS Level-6 (HYBAS_ID 2266, 22.703,9 km2)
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
MODEL_DIZINI = os.path.join(proje_koku, 'models')
RAPOR_DIZINI = os.path.join(proje_koku, 'reports')
ISLENMIS_VERI_DIZINI = os.path.join(proje_koku, 'data', 'processed')

os.makedirs(MODEL_DIZINI, exist_ok=True)
os.makedirs(RAPOR_DIZINI, exist_ok=True)
os.makedirs(ISLENMIS_VERI_DIZINI, exist_ok=True)


def nse_hesapla(y_true, y_pred):
    """Nash-Sutcliffe Model Verimlilik Katsayisi (NSE)."""
    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    pay = np.sum((y_true - y_pred) ** 2)
    payda = np.sum((y_true - np.mean(y_true)) ** 2)
    if payda == 0:
        return 0.0
    return float(1.0 - (pay / payda))


def pbias_hesapla(y_true, y_pred):
    """Yuzde Yanlilik (PBIAS %): Pozitif deger tahminlerin gercekten dusuk kaldigini gosterir."""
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


def deney_yurut():
    print("=" * 75)
    print("KarIZ — GERCEK VERI BILIMSEL DENEYI (2019-2024 Yukari Firat / Karasu)")
    print("=" * 75)

    veri_dosyasi = os.path.join(ISLENMIS_VERI_DIZINI, 'kariz_bilimsel_deney_verisi.csv')
    if not os.path.exists(veri_dosyasi):
        raise FileNotFoundError(f"Gercek veri dosyasi bulunamadi: {veri_dosyasi}. Once src/gercek_veri_cek.py calistirin.")

    df = pd.read_csv(veri_dosyasi, encoding='utf-8-sig')
    df['tarih'] = pd.to_datetime(df['tarih'])
    df = df.sort_values('tarih').dropna(subset=['akis_lag2', 'hedef_akis_7g']).reset_index(drop=True)

    # Sentinel-2 vs ERA5-Land kar ortusu korelasyonu (bagimsiz dogrulama)
    s2_era5_corr = float(df[['kar_orani', 'era5_kar_orani']].dropna().corr().iloc[0, 1])

    # Kronolojik veri ayrimi (Veri sizintisi yok)
    # Egitim: 2019-2022 (4 yil) | Bagimsiz Test: 2023-2024 (2 yil)
    train_df = df[df['yil'] <= 2022].copy()
    test_df = df[df['yil'] >= 2023].copy()

    y_train = train_df['hedef_akis_7g'].values
    y_test = test_df['hedef_akis_7g'].values

    # 1. Referans Model (Persistence: Q_t+7 = Q_t)
    y_pred_base = test_df['akis_m3s'].values

    # Oznitelik setleri (yalnizca tahmin aninda bilinen gecmis/mevcut veriler)
    oznitelik_A = ['akis_m3s', 'akis_lag1', 'akis_lag2', 'sicaklik', 'yagis', 'sicaklik_ort7', 'yagis_toplam7']
    oznitelik_B = oznitelik_A + ['kar_alani_km2', 'kar_degisim_7g', 'kar_sicaklik_etkilesim']

    # Olcekleme (Sadece train setine fit edilir)
    scaler_A = StandardScaler()
    X_train_A = scaler_A.fit_transform(train_df[oznitelik_A])
    X_test_A = scaler_A.transform(test_df[oznitelik_A])

    scaler_B = StandardScaler()
    X_train_B = scaler_B.fit_transform(train_df[oznitelik_B])
    X_test_B = scaler_B.transform(test_df[oznitelik_B])

    # 2. Basit Dogrusal Modeller (Ridge Regresyon - karmasik modelle kiyaslamak icin)
    ridge_A = Ridge(alpha=10.0)
    ridge_A.fit(X_train_A, y_train)
    y_pred_ridge_A = np.maximum(0.0, ridge_A.predict(X_test_A))

    ridge_B = Ridge(alpha=10.0)
    ridge_B.fit(X_train_B, y_train)
    y_pred_ridge_B = np.maximum(0.0, ridge_B.predict(X_test_B))

    # 3. XGBoost Modelleri (Ayni hiperparametrelerle adil karsilastirma)
    xgb_params = dict(
        n_estimators=120,
        max_depth=3,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_lambda=5.0,
        random_state=42
    )
    model_A = XGBRegressor(**xgb_params)
    model_A.fit(X_train_A, y_train)
    y_pred_A = np.maximum(0.0, model_A.predict(X_test_A))

    model_B = XGBRegressor(**xgb_params)
    model_B.fit(X_train_B, y_train)
    y_pred_B = np.maximum(0.0, model_B.predict(X_test_B))

    # Modelleri kaydet
    joblib.dump(model_A, os.path.join(MODEL_DIZINI, 'model_A_kar_yok.joblib'))
    joblib.dump(model_B, os.path.join(MODEL_DIZINI, 'model_B_kar_var.joblib'))
    joblib.dump(scaler_A, os.path.join(MODEL_DIZINI, 'scaler_A.joblib'))
    joblib.dump(scaler_B, os.path.join(MODEL_DIZINI, 'scaler_B.joblib'))

    m_base = metrikler(y_test, y_pred_base)
    m_ridge_A = metrikler(y_test, y_pred_ridge_A)
    m_ridge_B = metrikler(y_test, y_pred_ridge_B)
    m_A = metrikler(y_test, y_pred_A)
    m_B = metrikler(y_test, y_pred_B)

    # Mevsimsel Analiz
    test_bahar = test_df['ay'].isin([3, 4, 5]).values
    test_kis = test_df['ay'].isin([12, 1, 2]).values
    test_yaz_guz = test_df['ay'].isin([6, 7, 8, 9, 10, 11]).values

    def iyilesme(y_t, p_a, p_b):
        mae_a = mean_absolute_error(y_t, p_a)
        mae_b = mean_absolute_error(y_t, p_b)
        rmse_a = np.sqrt(mean_squared_error(y_t, p_a))
        rmse_b = np.sqrt(mean_squared_error(y_t, p_b))
        return {
            'MAE_A': round(float(mae_a), 2),
            'MAE_B': round(float(mae_b), 2),
            'MAE_fark_m3s': round(float(mae_a - mae_b), 2),
            'MAE_iyilesme_yuzde': round(float(((mae_a - mae_b) / mae_a) * 100.0), 2),
            'RMSE_A': round(float(rmse_a), 2),
            'RMSE_B': round(float(rmse_b), 2),
            'RMSE_iyilesme_yuzde': round(float(((rmse_a - rmse_b) / rmse_a) * 100.0), 2),
            'n': int(len(y_t))
        }

    mevsim_bahar = iyilesme(y_test[test_bahar], y_pred_A[test_bahar], y_pred_B[test_bahar])
    mevsim_kis = iyilesme(y_test[test_kis], y_pred_A[test_kis], y_pred_B[test_kis])
    mevsim_yaz_guz = iyilesme(y_test[test_yaz_guz], y_pred_A[test_yaz_guz], y_pred_B[test_yaz_guz])
    genel_xgb_iyilesme = round(((m_A['MAE'] - m_B['MAE']) / m_A['MAE']) * 100.0, 2)
    genel_ridge_iyilesme = round(((m_ridge_A['MAE'] - m_ridge_B['MAE']) / m_ridge_A['MAE']) * 100.0, 2)

    # Test tahminlerini CSV'ye yaz
    tahmin_df = pd.DataFrame({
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
    tahmin_df.to_csv(os.path.join(ISLENMIS_VERI_DIZINI, 'test_tahmin_karsilastirma.csv'), index=False, encoding='utf-8-sig')

    ozet = {
        'veri_kaynaklari': {
            'uydu': 'ESA Sentinel-2 L2A (COPERNICUS/S2_SR_HARMONIZED) via GEE',
            'meteoroloji': 'ECMWF ERA5-Land Daily Aggregated via GEE',
            'akis': 'Copernicus CEMS GloFAS v4 Reanaliz (Kemah 39.60N, 38.90E)',
            'havza': 'WWF/HydroSHEDS Level-6 (HYBAS_ID 2266, 22703.9 km2)',
            'veri_turu': 'GERCEK UYDU VE REANALIZ VERISI (Sentetik degildir)',
            'egitim_donemi': f"{train_df['tarih'].min().strftime('%Y-%m-%d')} / {train_df['tarih'].max().strftime('%Y-%m-%d')} (n={len(train_df)})",
            'test_donemi': f"{test_df['tarih'].min().strftime('%Y-%m-%d')} / {test_df['tarih'].max().strftime('%Y-%m-%d')} (n={len(test_df)})",
            's2_era5_kar_korelasyonu': round(s2_era5_corr, 3),
            's2_gecerli_hafta_yuzdesi': round(float(df['kalite_bayragi'].mean() * 100.0), 1)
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
        'test_ornek_sayisi': int(len(y_test))
    }

    sonuc_json = os.path.join(RAPOR_DIZINI, 'bilimsel_deney_sonuclari.json')
    with open(sonuc_json, 'w', encoding='utf-8') as f:
        json.dump(ozet, f, ensure_ascii=False, indent=2)

    print(f"Sentinel-2 NDSI vs ERA5-Land Kar Korelasyonu: r = {s2_era5_corr:.3f}")
    print(f"Egitim: {len(train_df)} hafta (2019-2022) | Test: {len(test_df)} hafta (2023-2024)")
    print("-" * 75)
    print(f"{'Model':<28} | {'MAE':<8} | {'RMSE':<8} | {'R2':<7} | {'NSE':<7} | {'PBIAS%':<7}")
    print("-" * 75)
    for ad, m in [
        ('Referans (Persistence)', m_base),
        ('Ridge A (Kar Yok)', m_ridge_A),
        ('Ridge B (Kar Var)', m_ridge_B),
        ('XGBoost Model A (Kar Yok)', m_A),
        ('XGBoost Model B (Kar Var)', m_B)
    ]:
        print(f"{ad:<28} | {m['MAE']:<8.2f} | {m['RMSE']:<8.2f} | {m['R2']:<7.3f} | {m['NSE']:<7.3f} | {m['PBIAS']:<7.2f}")
    print("-" * 75)
    print(f"XGBoost Genel MAE degisimi   : %{genel_xgb_iyilesme:+.2f}")
    print(f"Ridge Genel MAE degisimi     : %{genel_ridge_iyilesme:+.2f}")
    print(f"Ilkbahar (Mar-May) MAE farki : %{mevsim_bahar['MAE_iyilesme_yuzde']:+.2f} (n={mevsim_bahar['n']})")
    print(f"Kis (Ara-Sub) MAE farki      : %{mevsim_kis['MAE_iyilesme_yuzde']:+.2f} (n={mevsim_kis['n']})")
    print(f"Yaz-Guz (Haz-Kas) MAE farki  : %{mevsim_yaz_guz['MAE_iyilesme_yuzde']:+.2f} (n={mevsim_yaz_guz['n']})")
    print("=" * 75)
    return ozet


if __name__ == '__main__':
    deney_yurut()
