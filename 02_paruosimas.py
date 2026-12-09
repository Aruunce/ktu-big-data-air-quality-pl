"""Paruošia dienos lentelę kiekvienam miestui ir apskaičiuoja oro taršos indeksą (API).

WAQI reikšmės jau yra US EPA AQI sub-indeksai (ne koncentracijos), todėl
API = MAX(PM10, PM2.5, NO2, O3, SO2, CO) - tai didžiausias iš teršalų sub-indeksų.
Naudojama dienos mediana (stulpelis "median").
"""
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"
POLLUTANTS = ["pm10", "pm25", "no2", "o3", "so2", "co"]
WEATHER = ["temperature", "humidity", "pressure", "wind-speed", "dew"]
CITY_LT = {"Warsaw": "Warszawa"}  # visi miestai - lenkiškais pavadinimais

# US EPA AQI kategorijos (WAQI skalė)
BINS = [-1, 50, 100, 150, 200, 300, 10_000]
LABELS = ["Gera", "Vidutinė", "Nesveika jautriems", "Nesveika", "Labai nesveika", "Pavojinga"]

raw = pd.read_csv(DATA / "pl_raw.csv", parse_dates=["Date"])
raw = raw[raw["Specie"].isin(POLLUTANTS + WEATHER)]
daily = (raw.pivot_table(index=["City", "Date"], columns="Specie", values="median", aggfunc="mean")
            .reset_index())
for c in POLLUTANTS + WEATHER:
    if c not in daily:
        daily[c] = pd.NA

daily["API"] = daily[POLLUTANTS].max(axis=1, skipna=True)
daily = daily.dropna(subset=["API"])
daily["dominant"] = daily[POLLUTANTS].astype(float).idxmax(axis=1).str.upper().str.replace("PM25", "PM2.5")
daily["category"] = pd.cut(daily["API"], BINS, labels=LABELS)
daily["City"] = daily["City"].replace(CITY_LT)
daily["year"] = daily["Date"].dt.year
daily["month"] = daily["Date"].dt.month
daily["weekday"] = daily["Date"].dt.dayofweek  # 0 = pirmadienis
daily = daily.sort_values(["City", "Date"])

daily.to_csv(DATA / "pl_daily.csv", index=False)
print(daily.groupby("City").agg(nuo=("Date", "min"), iki=("Date", "max"), dienu=("Date", "size"),
                                API_vid=("API", "mean")).round(1))
print("Dominuojantys teršalai:\n", daily["dominant"].value_counts(normalize=True).round(3))
