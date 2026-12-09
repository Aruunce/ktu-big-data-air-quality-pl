"""Statiniai grafikai pristatymui (PNG), tie patys duomenys kaip švieslentėje."""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

ROOT = Path(__file__).parent
DATA, OUT = ROOT / "data", ROOT / "grafikai"
OUT.mkdir(exist_ok=True)
NAVY, BLUE, GREY, RED = "#1A3260", "#4590B8", "#B8BEC4", "#C0392B"
MONTHS = ["Sau", "Vas", "Kov", "Bal", "Geg", "Bir", "Lie", "Rgp", "Rgs", "Spa", "Lap", "Gru"]
WEEKDAYS = ["Pr", "An", "Tr", "Kt", "Pn", "Št", "Sk"]
LEVELS = [(0, 50, "#00e400"), (50, 100, "#ffff00"), (100, 150, "#ff7e00"), (150, 200, "#ff0000")]

daily = pd.read_csv(DATA / "pl_daily.csv", parse_dates=["Date"])
full = daily[daily["year"] >= 2019]  # pilni metai


def save(fig, name, w=1500, h=700):
    fig.update_layout(template="plotly_white", font=dict(family="Arial", size=20, color="#222"),
                      title_font=dict(size=24, color=NAVY), margin=dict(l=70, r=30, t=70, b=60))
    fig.write_image(OUT / name, width=w, height=h, scale=1.5)
    print("išsaugota", name)


# 1. Mėnesiai
m = full.groupby("month")["API"].mean()
fig = go.Figure(go.Bar(x=MONTHS, y=m.values, text=m.round(0).astype(int), textposition="outside",
                       marker_color=[RED if x in (12, 1, 2) else (NAVY if x in (11, 3) else GREY) for x in m.index]))
fig.update_layout(title="Vidutinis API pagal mėnesį (14 miestų, 2019–2026)", yaxis_title="API", yaxis_range=[0, 70])
save(fig, "g1_menesiai.png")

# 2. Savaitės dienos: API ir NO2 (eismo žymuo)
fig = make_subplots(1, 2, subplot_titles=["API (visi teršalai)", "NO₂ sub-indeksas (eismas)"], horizontal_spacing=0.1)
for i, col in enumerate(["API", "no2"], 1):
    s = full.groupby("weekday")[col].mean()
    top = s.idxmax()
    fig.add_bar(x=WEEKDAYS, y=s.values, text=s.round(1), textposition="outside", showlegend=False,
                marker_color=[RED if d == top else (BLUE if d >= 5 else GREY) for d in s.index], row=1, col=i)
fig.update_yaxes(range=[0, 52], row=1, col=1).update_yaxes(range=[0, 10.5], row=1, col=2)
fig.update_annotations(font_size=22)
save(fig, "g2_savaites_dienos.png")

# 3. Dominuojantis teršalas pagal mėnesį
dom = full.groupby("month")["dominant"].value_counts(normalize=True).unstack().fillna(0)
order = ["PM2.5", "PM10", "O3", "SO2", "NO2"]
colors = {"PM2.5": NAVY, "PM10": BLUE, "O3": "#E0A030", "SO2": "#8E9AA6", "NO2": "#5BAE7A"}
fig = go.Figure([go.Bar(x=MONTHS, y=dom[p], name=p, marker_color=colors[p]) for p in order if p in dom])
fig.update_layout(barmode="stack", title="Kuris teršalas lemia API? Dominuojančio teršalo dalis pagal mėnesį",
                  yaxis_tickformat=".0%", legend=dict(orientation="h", y=-0.12, x=0.5, xanchor="center"))
save(fig, "g3_tersalai.png")

# 4. Miestas × mėnuo
cm = full.pivot_table(index="City", columns="month", values="API", aggfunc="mean")
cm = cm.loc[cm.mean(axis=1).sort_values().index]
cm.columns = MONTHS
fig = px.imshow(cm, text_auto=".0f", color_continuous_scale="YlOrRd", aspect="auto")
fig.update_layout(title="Vidutinis API: miestas × mėnuo (2019–2026)", coloraxis_colorbar_title="API",
                  yaxis_title="", xaxis_title="")
save(fig, "g4_miestai.png", h=820)

# 5. Orai: API pagal temperatūrą ir vėją (šildymo sezonas)
w = full.dropna(subset=["temperature", "wind-speed"]).copy()
w["Temp"] = pd.cut(w["temperature"], [-30, -10, -5, 0, 5, 10, 15, 20, 25, 40],
                   labels=["< −10", "−10…−5", "−5…0", "0…5", "5…10", "10…15", "15…20", "20…25", "> 25"])
w["Vėjas"] = pd.cut(w["wind-speed"], [-1, 2, 4, 100], labels=["silpnas (≤ 2)", "vidutinis (2–4)", "stiprus (> 4)"])
g = w.groupby(["Temp", "Vėjas"], observed=True)["API"].mean().reset_index()
fig = px.line(g, x="Temp", y="API", color="Vėjas", markers=True, color_discrete_sequence=[RED, BLUE, GREY])
fig.update_traces(line_width=4, marker_size=11)
fig.update_layout(title="Šalta ir ramu = smogas: vidutinis API pagal temperatūrą ir vėjo greitį",
                  xaxis_title="Temperatūra, °C", legend=dict(orientation="h", y=1.02, x=1, xanchor="right", title=""))
save(fig, "g5_orai.png")

# 6. Ilgalaikė tendencija (sausis–birželis, nes 2015–2018 m. archyve tik I pusmetis)
h1 = daily[daily["month"] <= 6]
t_all = h1.groupby("year")["API"].mean()
t_krk = h1[h1["City"] == "Kraków"].groupby("year")["API"].mean()
fig = go.Figure()
fig.add_scatter(x=t_krk.index, y=t_krk, name="Kraków", mode="lines+markers+text", text=t_krk.round(0).astype(int),
                textposition="top center", line=dict(color=RED, width=4), marker_size=10)
fig.add_scatter(x=t_all.index, y=t_all, name="14 miestų vidurkis", mode="lines+markers+text",
                text=t_all.round(0).astype(int), textposition="bottom center", line=dict(color=NAVY, width=4), marker_size=10)
fig.update_layout(title="Ilgalaikė tendencija: sausio–birželio vidutinis API", yaxis_range=[30, 95],
                  xaxis_dtick=1, legend=dict(orientation="h", y=1.02, x=1, xanchor="right"))
save(fig, "g6_tendencija.png")

# 7. Prognozė (Kraków)
fc = pd.read_csv(DATA / "forecast.csv", parse_dates=["ds"])
f = fc[fc["City"] == "Kraków"]
hist = daily[daily["City"] == "Kraków"].set_index("Date")["API"]
hist = hist[hist.index > hist.index.max() - pd.Timedelta(days=45)]
fig = go.Figure()
for lo, hi, col in LEVELS:
    fig.add_hrect(y0=lo, y1=hi, fillcolor=col, opacity=0.08, line_width=0)
fig.add_scatter(x=pd.concat([f["ds"], f["ds"][::-1]]), y=pd.concat([f["hi"], f["lo"][::-1]]), fill="toself",
                mode="lines", fillcolor="rgba(192,57,43,0.15)", line=dict(width=0), name="80 % intervalas")
fig.add_scatter(x=hist.index, y=hist, name="Faktinis API", line=dict(color=NAVY, width=3))
fig.add_scatter(x=f["ds"], y=f["yhat"], name="Prognozė 7 d. (ex-ante)", mode="lines+markers",
                line=dict(color=RED, width=4), marker_size=9)
fig.update_layout(title="Kraków: API prognozė savaitei (daugiamatis Prophet)", yaxis_title="API", xaxis_tickformat="%m-%d",
                  legend=dict(orientation="h", y=1.02, x=1, xanchor="right"))
save(fig, "g7_prognoze.png")

# 8. Backtesting MAE (visi miestai)
mt = pd.read_csv(DATA / "backtest_metrics.csv")
order = ["Naivus", "Sezoninis naivus", "Prophet (1 kint.)", "Prophet daugiamatis (ex-ante)",
         "Prophet daugiamatis (ex-post)"]
a = mt[mt["City"] == "Visi miestai"].set_index("model").loc[order]
fig = go.Figure(go.Bar(y=order, x=a["MAE"], orientation="h", text=[f"{v:.1f}" for v in a["MAE"]],
                       textposition="outside", marker_color=[GREY, GREY, BLUE, RED, NAVY]))
fig.update_layout(title="Backtesting (14 miestų × 8 savaitės): MAE, mažiau – geriau", xaxis_range=[0, 23],
                  yaxis_autorange="reversed", xaxis_title="MAE (API vienetai)")
save(fig, "g8_backtest.png", w=1300, h=650)
