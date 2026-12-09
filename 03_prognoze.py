"""Savaitės (7 d.) API prognozė kiekvienam miestui ir backtesting.

Modeliai (pagal kurso 5 temą):
  * Naivus              - paskutinė žinoma reikšmė
  * Sezoninis naivus    - ta pati savaitės diena prieš savaitę
  * Prophet (1 kint.)   - tik API istorija
  * Prophet (daugiamatis, ex-post) - API + tikri ateities orai (optimistinis įvertis)
  * Prophet (daugiamatis, ex-ante) - API + orai, prognozuoti 1-kint. Prophet modeliais (realistinis)

Backtesting: slenkantis pradžios taškas (rolling origin), FOLDS langų po 7 d.
Rezultatai: data/backtest_preds.csv, data/backtest_metrics.csv, data/forecast.csv
"""
import logging
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
DATA = Path(__file__).parent / "data"
H = 7                 # prognozės horizontas (dienos)
FOLDS = 8             # backtesting langų skaičius
STEP = 14             # atstumas tarp langų (dienos)
TRAIN_YEARS = 4       # mokymo istorijos ilgis
REGRESSORS = ["temperature", "humidity", "wind-speed", "pressure"]
MODELS = ["Naivus", "Sezoninis naivus", "Prophet (1 kint.)",
          "Prophet daugiamatis (ex-post)", "Prophet daugiamatis (ex-ante)"]


def _prophet(**kw):
    logging.getLogger("cmdstanpy").disabled = True
    from prophet import Prophet
    return Prophet(yearly_seasonality=True, weekly_seasonality=True, daily_seasonality=False, **kw)


def forecast_regressors(train, future_ds):
    """Ex-ante: kiekvieną oro kintamąjį prognozuojame atskiru 1-kint. Prophet modeliu."""
    out = pd.DataFrame({"ds": future_ds})
    for r in REGRESSORS:
        m = _prophet().fit(train[["ds", r]].rename(columns={r: "y"}).dropna())
        out[r] = m.predict(out[["ds"]])["yhat"].values
    return out


def fit_predict(train, future, multivariate, interval=False):
    """Prophet su log1p transformacija (API pasiskirstymas asimetriškas)."""
    m = _prophet(interval_width=0.8) if interval else _prophet(uncertainty_samples=0)
    cols = ["ds", "y"]
    if multivariate:
        for r in REGRESSORS:
            m.add_regressor(r)
        cols += REGRESSORS
    t = train[cols].dropna(subset=["y"]).copy()
    t["y"] = np.log1p(t["y"])
    p = m.fit(t).predict(future)
    res = pd.DataFrame({"ds": future["ds"].values, "yhat": np.expm1(p["yhat"].values)})
    if interval:
        res["lo"] = np.expm1(p["yhat_lower"].values)
        res["hi"] = np.expm1(p["yhat_upper"].values)
    return res


def prepare_city(df):
    s = (df.set_index("Date")[["API"] + REGRESSORS].asfreq("D")
           .rename_axis("ds").reset_index().rename(columns={"API": "y"}))
    s[REGRESSORS] = s[REGRESSORS].interpolate(limit=7).ffill().bfill()
    return s


def run_city(args):
    city, df = args
    s = prepare_city(df)
    last = s.dropna(subset=["y"])["ds"].max()
    s = s[s["ds"] <= last]
    preds = []
    for k in range(FOLDS):
        cutoff = last - pd.Timedelta(days=H + k * STEP)
        train = s[(s["ds"] <= cutoff) & (s["ds"] > cutoff - pd.DateOffset(years=TRAIN_YEARS))]
        test = s[(s["ds"] > cutoff) & (s["ds"] <= cutoff + pd.Timedelta(days=H))]
        if train["y"].notna().sum() < 365 or test["y"].notna().sum() < 3:
            continue
        hist = train.dropna(subset=["y"])
        fut_true = test[["ds"] + REGRESSORS]
        fut_ante = forecast_regressors(train, test["ds"])
        fc = {
            "Naivus": np.repeat(hist["y"].iloc[-1], len(test)),
            "Sezoninis naivus": [train.set_index("ds")["y"].get(d - pd.Timedelta(days=7), hist["y"].iloc[-1])
                                 for d in test["ds"]],
            "Prophet (1 kint.)": fit_predict(train, test[["ds"]], False)["yhat"].values,
            "Prophet daugiamatis (ex-post)": fit_predict(train, fut_true, True)["yhat"].values,
            "Prophet daugiamatis (ex-ante)": fit_predict(train, fut_ante, True)["yhat"].values,
        }
        for model, yhat in fc.items():
            preds.append(pd.DataFrame({"City": city, "fold": k, "cutoff": cutoff, "ds": test["ds"].values,
                                       "y": test["y"].values, "model": model,
                                       "yhat": np.nan_to_num(np.asarray(yhat, float), nan=hist["y"].iloc[-1])}))

    # Galutinė prognozė savaitei į priekį (ex-ante, nes ateities orų nežinome)
    train = s[s["ds"] > last - pd.DateOffset(years=TRAIN_YEARS)]
    future_ds = pd.date_range(last + pd.Timedelta(days=1), periods=H)
    fut = forecast_regressors(train, future_ds)
    fcst = fit_predict(train, fut, True, interval=True)
    fcst["City"] = city
    for r in REGRESSORS:
        fcst[r] = fut[r].values
    print(f"{city}: baigta (paskutinė diena {last.date()})", flush=True)
    return pd.concat(preds) if preds else pd.DataFrame(), fcst


def metrics(p):
    p = p.dropna(subset=["y"])
    e = p["y"] - p["yhat"]
    return pd.Series({"MAE": e.abs().mean(), "RMSE": np.sqrt((e ** 2).mean()),
                      "sMAPE": 100 * (2 * e.abs() / (p["y"].abs() + p["yhat"].abs())).mean(), "n": len(p)})


if __name__ == "__main__":
    daily = pd.read_csv(DATA / "pl_daily.csv", parse_dates=["Date"])
    jobs = [(c, g) for c, g in daily.groupby("City")]
    with ProcessPoolExecutor() as ex:
        results = list(ex.map(run_city, jobs))
    preds = pd.concat([r[0] for r in results])
    fcst = pd.concat([r[1] for r in results])
    preds.to_csv(DATA / "backtest_preds.csv", index=False)
    fcst.to_csv(DATA / "forecast.csv", index=False)
    m_city = preds.groupby(["City", "model"]).apply(metrics).reset_index()
    m_all = preds.groupby("model").apply(metrics).reset_index().assign(City="Visi miestai")
    m = pd.concat([m_city, m_all])
    m.to_csv(DATA / "backtest_metrics.csv", index=False)
    print(m_all.set_index("model").loc[MODELS].round(2))
