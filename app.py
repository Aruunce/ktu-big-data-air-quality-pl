"""Lenkijos miestų oro taršos (API) švieslentė: istorinė analizė + savaitės prognozė.

Paleidimas:  streamlit run app.py
Duomenys:    WAQI / aqicn.org (žr. 01_atsisiuntimas.py, 02_paruosimas.py, 03_prognoze.py)
"""
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).parent / "data"
POLLUTANTS = {"API": "API (max)", "pm25": "PM2.5", "pm10": "PM10", "no2": "NO2", "o3": "O3",
              "so2": "SO2", "co": "CO"}
MONTHS = ["Sau", "Vas", "Kov", "Bal", "Geg", "Bir", "Lie", "Rgp", "Rgs", "Spa", "Lap", "Gru"]
WEEKDAYS = ["Pr", "An", "Tr", "Kt", "Pn", "Št", "Sk"]
CATEGORIES = {"Gera": "#00e400", "Vidutinė": "#ffff00", "Nesveika jautriems": "#ff7e00",
              "Nesveika": "#ff0000", "Labai nesveika": "#8f3f97", "Pavojinga": "#7e0023"}
LEVELS = [(0, 50, "#00e400"), (50, 100, "#ffff00"), (100, 150, "#ff7e00"), (150, 200, "#ff0000"),
          (200, 300, "#8f3f97")]
MODEL_ORDER = ["Naivus", "Sezoninis naivus", "Prophet (1 kint.)",
               "Prophet daugiamatis (ex-post)", "Prophet daugiamatis (ex-ante)"]

st.set_page_config(page_title="Oro tarša Lenkijoje", page_icon="🌫️", layout="wide")


@st.cache_data
def load():
    daily = pd.read_csv(DATA / "pl_daily.csv", parse_dates=["Date"])
    fc = pd.read_csv(DATA / "forecast.csv", parse_dates=["ds"])
    bt = pd.read_csv(DATA / "backtest_preds.csv", parse_dates=["ds", "cutoff"])
    mt = pd.read_csv(DATA / "backtest_metrics.csv")
    return daily, fc, bt, mt


def add_levels(fig, ymax):
    """Fone - AQI kategorijų juostos."""
    for lo, hi, col in LEVELS:
        if lo < ymax:
            fig.add_hrect(y0=lo, y1=min(hi, ymax), fillcolor=col, opacity=0.08, line_width=0)
    return fig


daily, fc, bt, mt = load()
cities = sorted(daily["City"].unique())
# Miestai, kurių stotis nustojo teikti duomenis (> 14 d. atsilikimas) - jiems savaitės prognozė nerodoma
last_date = daily.groupby("City")["Date"].max()
stale = set(last_date[last_date < daily["Date"].max() - pd.Timedelta(days=14)].index)

# ---------- Šoninė juosta ----------
st.sidebar.title("Oro tarša Lenkijoje")
city = st.sidebar.selectbox("Miestas", cities, index=cities.index("Kraków") if "Kraków" in cities else 0,
                            format_func=lambda c: f"{c} (duomenys iki {last_date[c]:%Y-%m-%d})" if c in stale else c)
var = st.sidebar.selectbox("Rodiklis", list(POLLUTANTS), format_func=POLLUTANTS.get)
ymin, ymax = 2015, int(daily["year"].max())
years = st.sidebar.slider("Metai", ymin, ymax, (2019, ymax),
                          help="2015–2018 m. WAQI archyve yra tik sausio–birželio duomenys, todėl pagal nutylėjimą "
                               "analizuojami pilni 2019–2026 m.")
stat = st.sidebar.radio("Statistika", ["Vidurkis", "Mediana"], horizontal=True)
agg = "mean" if stat == "Vidurkis" else "median"
st.sidebar.caption("API = MAX(PM10, PM2.5, NO2, O3, SO2, CO), WAQI (US EPA AQI) skalė. "
                   "Duomenys: aqicn.org, dienos medianos.")
st.sidebar.markdown("**AQI kategorijos**")
for name, col in CATEGORIES.items():
    st.sidebar.markdown(f"<span style='color:{col}'>■</span> {name}", unsafe_allow_html=True)

df = daily[(daily["City"] == city) & daily["year"].between(*years)].dropna(subset=[var])
label = POLLUTANTS[var]

st.title(f"{city}: {label}")
st.caption(f"{df['Date'].min():%Y-%m-%d} – {df['Date'].max():%Y-%m-%d} · {len(df)} dienų su matavimais")

tabs = st.tabs(["📈 Apžvalga", "📅 Mėnesiai ir savaitės dienos", "🧪 Teršalai", "🌡️ Orai",
                "🏙️ Miestų palyginimas", "🔮 Prognozė"])

# ---------- 1. Apžvalga ----------
with tabs[0]:
    city_api = df.dropna(subset=["API"])
    k = st.columns(4)
    k[0].metric(f"{stat} {label}", f"{df[var].agg(agg):.0f}")
    k[1].metric("Dienos, kai API > 100", f"{(city_api['API'] > 100).mean():.0%}")
    worst = city_api.loc[city_api["API"].idxmax()]
    k[2].metric("Blogiausia diena", f"{worst['API']:.0f}", f"{worst['Date']:%Y-%m-%d}", delta_color="off")
    k[3].metric("Dažniausias dominuojantis", city_api["dominant"].mode().iat[0])

    ts = df.set_index("Date")[var].asfreq("D")
    fig = go.Figure()
    fig.add_scatter(x=ts.index, y=ts, mode="lines", name="Dienos reikšmė", line=dict(width=1, color="#9aa5b1"))
    fig.add_scatter(x=ts.index, y=ts.rolling(30, min_periods=10).mean(), name="30 d. slenkantis vidurkis",
                    line=dict(width=2.5, color="#1f4e8c"))
    add_levels(fig, ts.max())
    fig.update_layout(height=420, margin=dict(t=30, b=10), legend=dict(orientation="h", y=1.08),
                      yaxis_title=label)
    st.plotly_chart(fig, width="stretch")

    c1, c2 = st.columns(2)
    cat = city_api["category"].value_counts(normalize=True).reindex(CATEGORIES).fillna(0).reset_index()
    cat.columns = ["Kategorija", "Dalis"]
    c1.plotly_chart(px.bar(cat, x="Kategorija", y="Dalis", color="Kategorija", color_discrete_map=CATEGORIES,
                           title="Dienų pasiskirstymas pagal AQI kategoriją", text_auto=".0%")
                    .update_layout(showlegend=False, yaxis_tickformat=".0%", height=360), width="stretch")
    h1 = daily[(daily["City"] == city) & (daily["month"] <= 6) & daily["year"].between(2015, ymax)]
    yearly = h1.groupby("year")[var].agg(agg).reset_index()
    c2.plotly_chart(px.line(yearly, x="year", y=var, markers=True,
                            title=f"Ilgalaikė tendencija: sausio–birželio {stat.lower()}",
                            labels={"year": "Metai", var: label}).update_layout(height=360),
                    width="stretch")

# ---------- 2. Mėnesiai ir savaitės dienos ----------
with tabs[1]:
    st.markdown("**Kurie metų mėnesiai ir kurios savaitės dienos yra labiausiai užteršti?**")
    m = df.assign(Mėnuo=df["month"].map(lambda x: MONTHS[x - 1]), Diena=df["weekday"].map(lambda x: WEEKDAYS[x]))
    c1, c2 = st.columns(2)
    c1.plotly_chart(px.box(m, x="Mėnuo", y=var, category_orders={"Mėnuo": MONTHS}, points=False,
                           title="Pasiskirstymas pagal mėnesį", labels={var: label})
                    .update_traces(marker_color="#1f4e8c").update_layout(height=400), width="stretch")
    wd = m.groupby("Diena")[var].agg([agg, "sem"]).reindex(WEEKDAYS).reset_index()
    best = wd[agg].idxmax()
    c2.plotly_chart(px.bar(wd, x="Diena", y=agg, error_y=1.96 * wd["sem"], title=f"{stat} pagal savaitės dieną (95 % PI)",
                           labels={agg: label})
                    .update_traces(marker_color=["#c0392b" if i == best else "#9aa5b1" for i in range(7)])
                    .update_layout(height=400), width="stretch")
    hm = m.pivot_table(index="Diena", columns="Mėnuo", values=var, aggfunc=agg).reindex(index=WEEKDAYS, columns=MONTHS)
    st.plotly_chart(px.imshow(hm, text_auto=".0f", color_continuous_scale="YlOrRd", aspect="auto",
                              title=f"Savaitės diena × mėnuo ({stat.lower()} {label})")
                    .update_layout(height=380), width="stretch")
    ym = daily[daily["City"] == city].pivot_table(index="year", columns="month", values=var, aggfunc=agg)
    ym.columns = [MONTHS[c - 1] for c in ym.columns]
    st.plotly_chart(px.imshow(ym, text_auto=".0f", color_continuous_scale="YlOrRd", aspect="auto",
                              title="Metai × mėnuo (visas laikotarpis)", labels=dict(y="Metai"))
                    .update_layout(height=420), width="stretch")

# ---------- 3. Teršalai ----------
with tabs[2]:
    st.markdown("**Kuris teršalas lemia API ir kada?**")
    d = df.dropna(subset=["API"])
    dom = (d.groupby("month")["dominant"].value_counts(normalize=True).rename("Dalis").reset_index()
             .assign(Mėnuo=lambda x: x["month"].map(lambda v: MONTHS[v - 1])))
    st.plotly_chart(px.bar(dom, x="Mėnuo", y="Dalis", color="dominant", category_orders={"Mėnuo": MONTHS},
                           title="Dominuojantis teršalas (API šaltinis) pagal mėnesį",
                           labels={"dominant": "Teršalas"}, color_discrete_sequence=px.colors.qualitative.Set2)
                    .update_layout(yaxis_tickformat=".0%", height=420), width="stretch")
    pol = [p for p in POLLUTANTS if p != "API" and df[p].notna().any()]
    lm = df.groupby("month")[pol].agg(agg).rename(columns=POLLUTANTS).reset_index().melt("month", var_name="Teršalas")
    lm["Mėnuo"] = lm["month"].map(lambda v: MONTHS[v - 1])
    st.plotly_chart(px.line(lm, x="Mėnuo", y="value", color="Teršalas", markers=True,
                            title=f"Teršalų sub-indeksų sezoniškumas ({stat.lower()})", labels={"value": "AQI sub-indeksas"},
                            color_discrete_sequence=px.colors.qualitative.Set2)
                    .update_layout(height=420), width="stretch")

# ---------- 4. Orai ----------
with tabs[3]:
    st.markdown("**Kaip oro sąlygos susijusios su tarša?**")
    w = df.dropna(subset=["temperature", "wind-speed"])
    c1, c2 = st.columns([3, 2])
    c1.plotly_chart(px.scatter(w, x="temperature", y=var, color="wind-speed", opacity=0.6,
                               color_continuous_scale="Viridis", title=f"{label} vs temperatūra (spalva - vėjo greitis)",
                               labels={"temperature": "Temperatūra, °C", "wind-speed": "Vėjas, m/s", var: label})
                    .update_layout(height=440), width="stretch")
    wx = ["temperature", "humidity", "pressure", "wind-speed", "dew"]
    names = {"temperature": "Temperatūra", "humidity": "Drėgmė", "pressure": "Slėgis", "wind-speed": "Vėjas",
             "dew": "Rasos taškas"}
    corr = df[[var] + wx].corr(method="spearman")[var].drop(var).dropna().rename(index=names).reset_index()
    corr.columns = ["Kintamasis", "rho"]
    c2.plotly_chart(px.bar(corr, x="rho", y="Kintamasis", orientation="h", title="Spearmano koreliacija su " + label,
                           color="rho", color_continuous_scale="RdBu_r", range_color=[-1, 1])
                    .update_layout(height=440, coloraxis_showscale=False), width="stretch")

# ---------- 5. Miestų palyginimas ----------
with tabs[4]:
    st.markdown("**Kurie Lenkijos miestai labiausiai užteršti?**")
    sel = st.multiselect("Miestai", cities, default=cities)
    cc = daily[daily["City"].isin(sel) & daily["year"].between(*years)].dropna(subset=[var])
    rank = cc.groupby("City").agg(val=(var, agg), bad=("API", lambda s: (s > 100).mean())).sort_values("val")
    c1, c2 = st.columns(2)
    c1.plotly_chart(px.bar(rank, x="val", y=rank.index, orientation="h", title=f"{stat} {label}",
                           labels={"val": label, "y": ""}, color="val", color_continuous_scale="YlOrRd")
                    .update_layout(height=480, coloraxis_showscale=False), width="stretch")
    rb = rank.sort_values("bad")
    c2.plotly_chart(px.bar(rb, x="bad", y=rb.index, orientation="h", title="Dienų dalis, kai API > 100",
                           labels={"bad": "", "y": ""}, color="bad", color_continuous_scale="Reds")
                    .update_layout(height=480, coloraxis_showscale=False, xaxis_tickformat=".0%"),
                    width="stretch")
    cm = cc.pivot_table(index="City", columns="month", values=var, aggfunc=agg).reindex(rank.index[::-1])
    cm.columns = [MONTHS[c - 1] for c in cm.columns]
    st.plotly_chart(px.imshow(cm, text_auto=".0f", color_continuous_scale="YlOrRd", aspect="auto",
                              title=f"Miestas × mėnuo ({stat.lower()} {label})")
                    .update_layout(height=520), width="stretch")

# ---------- 6. Prognozė ----------
with tabs[5]:
    st.markdown("**Koks bus API ateinančią savaitę?** Daugiamatis Prophet modelis: API + temperatūra, drėgmė, "
                "vėjas, slėgis (ateities orai prognozuojami atskirais modeliais - *ex-ante*).")
    f = fc[fc["City"] == city]
    if city in stale:
        st.warning(f"{city}: WAQI stotis duomenų nebeteikia nuo {last_date[city]:%Y-%m-%d}, todėl aktualios savaitės "
                   "prognozės nėra. Žemiau pateikti backtesting rezultatai iš paskutinių turimų mėnesių.")
    else:
        hist = daily[daily["City"] == city].set_index("Date")["API"]
        hist = hist[hist.index > hist.index.max() - pd.Timedelta(days=60)]
        fig = go.Figure()
        fig.add_scatter(x=hist.index, y=hist, name="Faktinis API", line=dict(color="#1f4e8c"))
        fig.add_scatter(x=pd.concat([f["ds"], f["ds"][::-1]]), y=pd.concat([f["hi"], f["lo"][::-1]]), fill="toself",
                        fillcolor="rgba(192,57,43,0.15)", line=dict(width=0), mode="lines", name="80 % intervalas")
        fig.add_scatter(x=f["ds"], y=f["yhat"], name="Prognozė (7 d.)", line=dict(color="#c0392b", width=3),
                        mode="lines+markers")
        add_levels(fig, max(hist.max(), f["hi"].max()))
        fig.update_layout(height=420, margin=dict(t=30), legend=dict(orientation="h", y=1.1), yaxis_title="API")
        st.plotly_chart(fig, width="stretch")
        tbl = f[["ds", "yhat", "lo", "hi", "temperature", "wind-speed"]].copy()
        tbl["Kategorija"] = pd.cut(tbl["yhat"], [-1, 50, 100, 150, 200, 300, 1e4], labels=list(CATEGORIES))
        tbl["ds"] = tbl["ds"].dt.strftime("%Y-%m-%d") + tbl["ds"].dt.dayofweek.map(lambda x: f" ({WEEKDAYS[x]})")
        st.dataframe(tbl.rename(columns={"ds": "Data", "yhat": "API prognozė", "lo": "Apatinė", "hi": "Viršutinė",
                                         "temperature": "Temp. (progn.)", "wind-speed": "Vėjas (progn.)"})
                     .round(1), hide_index=True, width="stretch")

    st.subheader("Backtesting: ar prognoze galima pasitikėti?")
    st.caption("Slenkantis pradžios taškas: 8 langai po 7 dienas per paskutinius ~4 mėn. Ex-post - į modelį paduodami "
               "tikri ateities orai (optimistinis įvertis), ex-ante - prognozuoti orai (realistinis).")
    scope = st.radio("Metrikos", [city, "Visi miestai"], horizontal=True)
    mm = mt[mt["City"] == scope].set_index("model").reindex(MODEL_ORDER).reset_index()
    c1, c2 = st.columns([2, 3])
    c1.dataframe(mm[["model", "MAE", "RMSE", "sMAPE"]].rename(columns={"model": "Modelis", "sMAPE": "sMAPE, %"})
                 .round(2), hide_index=True, width="stretch")
    c1.plotly_chart(px.bar(mm, x="MAE", y="model", orientation="h", labels={"model": ""}, title="MAE (mažiau - geriau)")
                    .update_traces(marker_color=["#9aa5b1"] * 3 + ["#5d8fc9", "#c0392b"])
                    .update_layout(height=300, margin=dict(t=40)).update_yaxes(autorange="reversed"),
                    width="stretch")
    b = bt[bt["City"] == city]
    b = b[b["model"].isin(["Sezoninis naivus", "Prophet (1 kint.)", "Prophet daugiamatis (ex-ante)"])]
    fig = px.line(b.sort_values("ds"), x="ds", y="yhat", color="model", line_group=b["fold"].astype(str) + b["model"],
                  labels={"ds": "", "yhat": "API", "model": "Modelis"},
                  color_discrete_sequence=["#9aa5b1", "#5d8fc9", "#c0392b"], title="Backtesting langai: prognozė vs faktas")
    act = b.drop_duplicates("ds").sort_values("ds")
    fig.add_scatter(x=act["ds"], y=act["y"], mode="markers", name="Faktas", marker=dict(color="black", size=5))
    c2.plotly_chart(fig.update_layout(height=520, legend=dict(orientation="h", y=-0.15)), width="stretch")
