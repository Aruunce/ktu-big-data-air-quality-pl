"""Atsisiunčia WAQI (aqicn.org) dienos oro kokybės duomenis ir palieka tik Lenkijos (PL) eilutes.

Šaltinis: https://aqicn.org/data-platform/covid19/  (failai pagal ketvirčius / pusmečius)
Failai yra viso pasaulio (~30-100 MB kiekvienas), todėl filtruojame srautu ir saugome tik PL.
Atsisiuntimas vyksta lygiagrečiai (kaip kurso 3 temoje), rezultatas - data/pl_raw.csv
"""
import csv
import io
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

BASE = "https://aqicn.org/data-platform/covid19/report/39374-7694ec07"
PERIODS = (["2015H1", "2016H1", "2017H1", "2018H1"]
           + [f"{y}Q{q}" for y in range(2019, 2027) for q in range(1, 5)]
           + [""])  # "" = naujausias (einamasis) failas
OUT = Path(__file__).parent / "data"
OUT.mkdir(exist_ok=True)
COUNTRY = "PL"


def download(period):
    url = f"{BASE}/{period}" if period else BASE + "/"
    rows = []
    try:
        with requests.get(url, stream=True, timeout=300, headers={"User-Agent": "Mozilla/5.0"}) as r:
            if "csv" not in r.headers.get("content-type", ""):
                return period, 0
            for line in r.iter_lines(decode_unicode=True):
                if line and f",{COUNTRY}," in line[:20]:
                    rows.append(line)
    except Exception as e:  # tinklo klaidos neturi sustabdyti kitų laikotarpių
        print(f"{period or 'latest'}: klaida {e}")
        return period, -1
    (OUT / f"pl_{period or 'latest'}.csv").write_text("\n".join(rows), encoding="utf-8")
    return period, len(rows)


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=6) as ex:
        for period, n in ex.map(download, PERIODS):
            print(f"{period or 'latest'}: {n} PL eilučių", flush=True)

    header = ["Date", "Country", "City", "Specie", "count", "min", "max", "median", "variance"]
    seen, out_rows = set(), []
    for f in sorted(OUT.glob("pl_*.csv")):
        if f.name == "pl_raw.csv":
            continue
        for row in csv.reader(io.StringIO(f.read_text(encoding="utf-8"))):
            key = tuple(row[:4])
            if len(row) == 9 and key not in seen:
                seen.add(key)
                out_rows.append(row)
    with open(OUT / "pl_raw.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(out_rows)
    print(f"Iš viso unikalių eilučių: {len(out_rows)}")
