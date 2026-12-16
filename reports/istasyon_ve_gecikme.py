"""Günlük DSİ eşleştirmesi ve ilkbahar kar örtüsü–debi gecikmesi."""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

from yedi_gun_dogrulama import DATA, DAY, SNOW, prepare

OUT = Path(__file__).parent
STATIONS = {"marmara": "E03A017", "ic_anadolu": "D15A290", "akdeniz": "D18A045"}


def metrics(pair, col, station):
    observation = pair.dsi
    difference = pair[col] - observation
    return {
        "istasyon": station, "seri": col, "n": len(pair),
        "r": observation.corr(pair[col]), "mae": difference.abs().mean(),
        "rmse": np.sqrt((difference ** 2).mean()), "yanlilik": difference.mean(),
        "nse": 1 - (difference ** 2).sum() / ((observation - observation.mean()) ** 2).sum(),
    }


def predictions(path, basin, obs):
    data = prepare(path, basin)
    train = data[data.index + 7 * DAY < pd.Timestamp("2020-01-01")]
    test = data.loc["2020-01-01":"2021-09-23"]
    dates = test.index + 7 * DAY
    result = pd.DataFrame(index=dates)
    result["dsi"] = obs.reindex(dates)
    result["dsi_son"] = obs.reindex(test.index).to_numpy()
    result["glofas_son"] = test.son_gun.to_numpy()
    inputs = data.drop(columns=["hedef", "son_gun"])
    for suffix, columns in [("A", inputs.drop(columns=SNOW).columns), ("B", inputs.columns)]:
        scaler = StandardScaler()
        x = scaler.fit_transform(train[columns])
        xt = scaler.transform(test[columns])
        models = {
            "Ridge": Ridge(alpha=10),
            "XGB": XGBRegressor(
                n_estimators=120, max_depth=3, learning_rate=.05, subsample=.8,
                colsample_bytree=.8, reg_lambda=5, random_state=42, n_jobs=2,
            ),
        }
        for name, model in models.items():
            model.fit(x, train.hedef)
            result[name + "_" + suffix] = model.predict(xt).clip(0)
    result["egitim_n"] = len(train)
    return result.dropna()


def lag_analysis(basin, path, flow, rng, source="GloFAS"):
    weather = pd.read_csv(path, parse_dates=["tarih"]).set_index("tarih").sort_index()
    weather.index += 6 * DAY
    # Kar örtüsü kaybı pozitif. İki haftada da yeterli gözlem aranır.
    snow = weather.s2_kar_orani.where(weather.s2_gecerli_oran >= .15)
    weekly = flow.rolling(7).mean()
    delta = weekly.diff(7)
    frame = pd.DataFrame({"kayip": -snow.diff()})
    frame = frame[frame.index.month.isin([3, 4, 5])]
    for lag in range(5):
        frame[lag] = delta.shift(-7 * lag)
    frame = frame.dropna()
    years = frame.index.year.unique()
    # Aynı yılları birlikte yeniden örnekle, tüm gecikmelerde aynı haftaları kullan.
    samples = rng.choice(years, (4000, len(years)))
    counts = np.column_stack([(samples == year).sum(axis=1) for year in years])
    weights = counts[:, years.get_indexer(frame.index.year)]
    for lag in range(5):
        x = frame.kayip.to_numpy()
        y = frame[lag].to_numpy()
        # Yıl blokları için toplamlar üzerinden Pearson korelasyonu.
        n, sx, sy, xx, yy, xy = (weights @ v for v in (np.ones(len(x)), x, y, x*x, y*y, x*y))
        denom = np.sqrt((n*xx - sx*sx) * (n*yy - sy*sy))
        corr = np.divide(n*xy - sx*sy, denom, out=np.full_like(sx, np.nan), where=denom > 0)
        low, high = np.nanpercentile(corr, [2.5, 97.5]) if len(years) >= 5 else (np.nan, np.nan)
        yield {
            "havza": basin, "kaynak": source, "gun": 7 * lag, "n": len(frame), "yil": len(years),
            "r": frame.kayip.corr(frame[lag]), "alt95": low, "ust95": high,
        }


def main():
    obs = pd.read_csv(OUT / "dsi_gunluk.csv", parse_dates=["tarih"]).set_index("tarih")
    rng = np.random.default_rng(42)
    station_rng = np.random.default_rng(43)
    scores, lags, forecasts = [], [], []
    for path in sorted(DATA.glob("*_gee_haftalik.csv")):
        basin = path.name.removesuffix("_gee_haftalik.csv")
        flow = pd.read_csv(DATA / f"{basin}_glofas_gunluk.csv", parse_dates=["tarih"])
        flow = flow.set_index("tarih").akis_m3s.asfreq("D")
        lags.extend(lag_analysis(basin, path, flow, rng))
        if basin not in STATIONS:
            continue
        station = STATIONS[basin]
        series = obs.loc[obs.istasyon == station, "dsi"].sort_index()
        assert series.index.is_unique
        pair = pd.concat([series, flow.rename("glofas")], axis=1, sort=True).dropna()
        lags.extend(lag_analysis(basin, path, series.asfreq("D"), station_rng, station))
        matched_flow = flow.reindex(series.asfreq("D").index).where(series.asfreq("D").notna())
        lags.extend(lag_analysis(basin, path, matched_flow, station_rng, "GloFAS_" + station))
        scores.append(metrics(pair, "glofas", station))
        trial = predictions(path, basin, series)
        for col in trial.columns.drop(["dsi", "egitim_n"]):
            scores.append(metrics(trial, col, station))
        forecasts.append(trial.assign(istasyon=station).rename_axis("hedef_tarihi").reset_index())
    for name, table in [
        ("dsi_sonuclari", pd.DataFrame(scores)), ("kar_gecikme", pd.DataFrame(lags)),
        ("dsi_tahminler", pd.concat(forecasts)),
    ]:
        table.to_csv(OUT / (name + ".csv"), index=False, sep=";", decimal=",",
                     float_format="%.5f", encoding="utf-8-sig")
        if name == "dsi_tahminler":
            print(table.groupby("istasyon").egitim_n.first())
        else:
            print(table.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
