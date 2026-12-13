# Big Air Quality Data Challenge: case of Poland (PL)

Komanda: Lukas Navickas, Benas Navikas, Vaiva Šarauskytė, Arūnas Skrudupis

Lenkijos 14 miestų oro taršos indekso **API = MAX(PM10, PM2.5, NO2, O3, SO2, CO)** analizė (2015–2026)
ir savaitės prognozė daugiamačiu Prophet modeliu su backtesting.

## Failai

| Failas | Paskirtis |
|---|---|
| `01_atsisiuntimas.py` | 37 WAQI CSV failai iš aqicn.org lygiagrečiai, paliekamos tik PL eilutės → `data/pl_raw.csv` |
| `02_paruosimas.py` | dienos lentelė, API, dominuojantis teršalas, AQI kategorija → `data/pl_daily.csv` |
| `03_prognoze.py` | backtesting (8 × 7 d. × 14 miestų) ir 7 d. prognozė → `data/forecast.csv`, `data/backtest_*.csv` |
| `04_grafikai.py` | statiniai grafikai pristatymui → `grafikai/` |
| `05_pristatymas.py` | pristatymas pagal dėstytojo šabloną → `../ASSIST_Big_Data_Team_PL_(slides).pptx` |
| `app.py` | Streamlit švieslentė |

Duomenų atnaujinimui paleiskite 01 → 05 iš eilės (03 reikia `pip install prophet`, trunka ~5 min).

## Paleidimas lokaliai

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Įkėlimas į Streamlit Community Cloud (nuoroda pristatymui)

Išsamesnė instrukcija žingsnis po žingsnio – [INSTRUKCIJA.md](INSTRUKCIJA.md).

1. Sukurkite viešą GitHub repozitoriją ir įkelkite šio aplanko (`sprendimas/`) turinį
   (`.gitignore` neleis įkelti ~55 MB žalių failų; reikalingi tik `data/pl_daily.csv`, `forecast.csv`, `backtest_*.csv`).
2. https://share.streamlit.io → *Create app* → pasirinkite repozitoriją, *Main file path*: `app.py`.
3. Gautą nuorodą įrašykite į `05_pristatymas.py` kintamąjį `LINK` ir paleiskite skriptą iš naujo
   (arba pakeiskite 5 skaidrės pavadinimą ranka).
