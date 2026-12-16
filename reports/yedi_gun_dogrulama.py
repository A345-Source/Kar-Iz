"""Karİz için geçmiş verilerle yedi gün ileri debi sınaması. Kayıtlı modelleri değiştirmez."""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor


DATA = Path(__file__).resolve().parents[1] / "data/raw/bolgeler"
DAY = pd.Timedelta(days=1)
SPLIT = pd.Timestamp("2023-01-01")
SNOW = ["alan", "degisim", "erime"]


def prepare(path, basin):
    weather = pd.read_csv(path, parse_dates=["tarih"]).set_index("tarih").sort_index()
    # Her yılın ilk 52 penceresi. 53. pencere sonraki yılın ilk haftasıyla çakışır.
    weather = weather[weather.index.dayofyear <= 364].copy()
    weather.index += 6 * DAY  # Tahmin tarihi, pencerenin son günüdür.
    assert weather.index.to_series().diff().dropna().min() >= 7 * DAY
    flow_file = DATA / f"{basin}_glofas_gunluk.csv"
    flow = pd.read_csv(flow_file, parse_dates=["tarih"]).set_index("tarih").akis_m3s.asfreq("D")

    features = pd.DataFrame(index=weather.index)
    for lag in (0, 7, 14):
        features[f"debi_{lag}"] = flow.rolling(7).mean().shift(lag)
    features["sicaklik"] = weather.era5_sicaklik_C
    features["yagis"] = weather.era5_yagis_mm
    features["iki_kayit_sicaklik"] = features.sicaklik.rolling(2).mean()
    features["iki_kayit_yagis"] = features.yagis.rolling(2).sum()
    snow = weather.s2_kar_orani.where(weather.s2_gecerli_oran >= 0.15).ffill()
    features["alan"] = snow * weather.havza_alani_km2
    features["degisim"] = features.alan.diff()
    features["erime"] = features.alan * features.sicaklik.clip(lower=0) / 1000
    features["hedef"] = flow.shift(-7)
    features["son_gun"] = flow
    return features.dropna()


def compare(reference, candidate, blocks):
    improvement = 100 * (1 - candidate.mean() / reference.mean())
    samples = 100 * (1 - candidate[blocks].mean(axis=1) / reference[blocks].mean(axis=1))
    low, high = np.percentile(samples, [2.5, 97.5])
    return improvement, low, high


def validate(path, rng):
    basin = path.name.removesuffix("_gee_haftalik.csv")
    data = prepare(path, basin)
    train = data[data.index + 7 * DAY < SPLIT]
    test = data[data.index >= SPLIT]
    target = test.hedef.to_numpy()
    recent = np.abs(test.son_gun.to_numpy() - target)
    weekly = np.abs(test.debi_0.to_numpy() - target)
    # Eşleştirilmiş hareketli blok bootstrap. Aralıklar keşif amaçlıdır.
    count = len(test)
    starts = rng.integers(0, count - 7, (4000, (count + 7) // 8, 1))
    blocks = (starts + np.arange(8)).reshape(4000, -1)[:, :count]
    inputs = data.drop(columns=["hedef", "son_gun"])
    models = {
        "Ridge": Ridge(alpha=10),
        "XGBoost": XGBRegressor(
            n_estimators=120, max_depth=3, learning_rate=0.05, subsample=0.8,
            colsample_bytree=0.8, reg_lambda=5, random_state=42, n_jobs=2,
        ),
    }
    for name, model in models.items():
        errors = []
        for columns in (inputs.drop(columns=SNOW).columns, inputs.columns):
            scaler = StandardScaler()
            model.fit(scaler.fit_transform(train[columns]), train.hedef)
            prediction = model.predict(scaler.transform(test[columns])).clip(0)
            errors.append(np.abs(target - prediction))
        bare, snow = errors
        row = {
            "havza_kodu": basin, "model": name, "egitim_n": len(train), "test_n": count,
            "ilk_tahmin_tarihi": test.index.min().date(),
            "son_tahmin_tarihi": test.index.max().date(),
            "MAE_son_gun": recent.mean(), "MAE_hafta": weekly.mean(),
            "MAE_A": bare.mean(), "MAE_B": snow.mean(),
        }
        for label, ref in [("A", bare), ("son_gun", recent)]:
            gain, low, high = compare(ref, snow, blocks)
            row[f"{label}_karsisinda_B_kazanc_pct"] = gain
            row[f"{label}_alt95"] = low
            row[f"{label}_ust95"] = high
        for year in test.index.year.unique():
            mask = test.index.year == year
            row[f"kar_katkisi_pct_{year}"] = 100 * (1 - snow[mask].mean() / bare[mask].mean())
        yield row


if __name__ == "__main__":
    rng = np.random.default_rng(42)
    files = sorted(DATA.glob("*_gee_haftalik.csv"))
    if len(files) != 7:
        raise ValueError("Yedi havzanın ham verileri gerekli.")
    results = pd.DataFrame(row for path in files for row in validate(path, rng))
    results.round(4).to_csv(
        Path(__file__).with_suffix(".csv"), index=False, sep=";", decimal=",", encoding="utf-8-sig"
    )
    print(results.iloc[:, [0, 1, 6, 8, 9, 10, 11, 12, 13, 14, 15]].round(2).to_string(index=False))
