# Oro tarša Lenkijos miestuose: analizė ir savaitės prognozė

**Big Air Quality Data Challenge: case of Poland (PL)**

Laboratorinis darbas (LD3) – Big Data mini-iššūkis.
Kauno technologijos universitetas, modulis **T120M165 „Duomenų analitika ir vizualizavimas“**, 2026 m. ruduo.
Iššūkis parengtas Erasmus+ projekto [ASSISTANT](https://www.assistant-erasmus.eu) (Challenge-Based Learning) medžiagos pagrindu.

**Komanda PL:** Lukas Navickas, Benas Navikas, Vaiva Šarauskytė, Arūnas Skrudupis

**Švieslentė:** _nuoroda bus įrašyta po paskelbimo Streamlit Cloud_

---

## Užduotis

Tema – *Analysis and Now Casting of Urban Air Pollution* (JT darnaus vystymosi tikslai SDG 3 ir SDG 11).
Pasirinktas **sudėtingesnis (2) variantas**: istorinių taršos dėsningumų analizė ir taršos prognozė savaitei į priekį
daugiamačiu modeliu, pateikiama interaktyvioje švieslentėje pasirinktam miestui.

Vietoj temperatūros-drėgmės indekso (THI) skaičiuojamas oro taršos indeksas:

**API = MAX(PM10, PM2.5, NO2, O3, SO2, CO)**

## Tyrimo klausimai

1. Kuriais metų mėnesiais tarša didžiausia?
2. Kuriomis savaitės dienomis tarša didžiausia?
3. Kuris teršalas lemia API ir ar tai priklauso nuo sezono?
4. Kurie Lenkijos miestai labiausiai užteršti?
5. Kaip oro sąlygos (temperatūra, vėjas) susijusios su tarša?
6. Ar oro kokybė 2015–2026 m. gerėja?
7. Ar API galima patikimai prognozuoti savaitei į priekį?

## Sprendimas

- **Duomenys:** [WAQI / aqicn.org](https://aqicn.org/data-platform/covid19/) dienos matavimai, 37 CSV failai (2015–2026).
  Atsisiunčiama lygiagrečiai ir filtruojama srautu, paliekant tik Lenkiją: 14 miestų, ~475 tūkst. eilučių.
- **Analizė:** mėnesių ir savaitės dienų dėsningumai, dominuojantis teršalas, miestų palyginimas, ryšys su orais, ilgalaikė tendencija.
- **Prognozė:** Prophet modelis (API + temperatūra, drėgmė, vėjas, slėgis), 7 dienų horizontas.
  Backtesting: 8 savaitės × 14 miestų, lyginama su naiviais modeliais (MAE, RMSE, sMAPE), ex-post ir ex-ante scenarijai.
- **Švieslentė:** Streamlit + Plotly; šoninė juosta (miestas, teršalas, metai, statistika) ir 6 skirtukai.

## Failai

| Failas | Paskirtis |
|---|---|
| `app.py` | Streamlit švieslentė |
| `01_atsisiuntimas.py` | WAQI CSV atsisiuntimas lygiagrečiai, tik PL eilutės → `data/pl_raw.csv` |
| `02_paruosimas.py` | dienos lentelė, API, dominuojantis teršalas, AQI kategorija → `data/pl_daily.csv` |
| `03_prognoze.py` | backtesting ir 7 d. prognozė → `data/forecast.csv`, `data/backtest_*.csv` |
| `04_grafikai.py` | statiniai grafikai pristatymui → `grafikai/` |
| `05_pristatymas.py` | pristatymas pagal kurso šabloną |
| `INSTRUKCIJA.md` | paleidimas, įkėlimas į Streamlit Cloud, duomenų atnaujinimas |

## Paleidimas

```bash
pip install -r requirements.txt
streamlit run app.py
```

Duomenims atnaujinti paleiskite `01`–`05` skriptus iš eilės (žr. [INSTRUKCIJA.md](INSTRUKCIJA.md)).

## Duomenų šaltinis ir ribotumai

Duomenys – World Air Quality Index Project (aqicn.org), naudojami mokymosi tikslais pagal
[jų naudojimo sąlygas](https://aqicn.org/data-platform/tos/). Reikšmės yra dienos medianos, perskaičiuotos į US EPA AQI sub-indeksus.
2015–2018 m. archyve yra tik sausio–birželio duomenys; Rybnik, Zabrze, Kielce ir Płock beveik neturi PM2.5 matavimų,
todėl jų API yra sistemingai per mažas.
