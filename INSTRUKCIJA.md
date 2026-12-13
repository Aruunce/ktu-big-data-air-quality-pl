# Instrukcija: švieslentės paleidimas ir įkėlimas

Visos komandos vykdomos aplanke `sprendimas/`:

```bash
cd "C:/Users/Arunce/Documents/Unikas/MA 3/T120M165 Duomenų analitika ir vizualizavimas/LD3/sprendimas"
```

---

## A. Paleisti švieslentę savo kompiuteryje (testavimui)

```bash
pip install -r requirements.txt
streamlit run app.py
```

Naršyklėje atsidarys `http://localhost:8501`. Sustabdyti: `Ctrl+C` terminale.

---

## B. Įkelti į GitHub (vienkartinai)

Vietinė git repozitorija su commit'ais jau paruošta, reikia tik ją „prijungti“ prie GitHub.

1. Prisijunkite prie https://github.com.
2. Viršuje dešinėje **+** → **New repository**.
   - *Repository name*: pvz. `oro-tarsa-pl`
   - **Public** (nemokamam Streamlit Cloud ir kad kitos komandos galėtų atidaryti nuorodą)
   - **Nepažymėkite** „Add a README“, „.gitignore“ ar licencijos – repozitorija turi būti tuščia.
   - **Create repository**.
3. Terminale (vietoj `<vartotojas>` – jūsų GitHub vardas):

   ```bash
   git remote add origin https://github.com/<vartotojas>/oro-tarsa-pl.git
   git push -u origin main
   ```

   Pirmą kartą atsidarys **Git Credential Manager** langas → *Sign in with your browser* → patvirtinkite GitHub'e.
4. Atnaujinkite GitHub puslapį – turėtumėte matyti `app.py`, `data/`, `requirements.txt` ir kt.

---

## C. Paskelbti Streamlit Community Cloud

1. Eikite į https://share.streamlit.io → **Continue with GitHub** → leiskite Streamlit prieigą prie repozitorijų.
2. **Create app** → **Deploy a public app from GitHub**.
3. Užpildykite:
   - *Repository*: `<vartotojas>/oro-tarsa-pl`
   - *Branch*: `main`
   - *Main file path*: `app.py`
   - *App URL*: pvz. `oro-tarsa-pl` → nuoroda bus `https://oro-tarsa-pl.streamlit.app`
4. **Deploy**. Pirmas paleidimas trunka 2–5 min. (diegiami paketai).
5. Patikrinkite: pasirinkite kelis miestus, peržiūrėkite visus 6 skirtukus.

> Pastaba: nemokamos programos „užmiega“ po kelių dienų be lankytojų. Prieš pristatymą atidarykite nuorodą
> ir, jei reikia, paspauskite **Yes, get this app back up!** (pabudimas ~1 min.).

---

## D. Įrašyti nuorodą į pristatymą

1. Faile `05_pristatymas.py` pakeiskite eilutę:

   ```python
   LINK = "https://oro-tarsa-pl.streamlit.app"
   ```

2. Sugeneruokite pristatymą iš naujo:

   ```bash
   python 05_pristatymas.py
   ```

   Bus perrašytas `../ASSIST_Big_Data_Team_PL_(slides).pptx`.
3. PDF: atidarykite .pptx PowerPoint'e → **File → Save As → PDF** (perrašykite seną PDF).

*Alternatyva:* tiesiog PowerPoint'e pakeiskite 5 skaidrės pavadinimą ir išsaugokite .pptx bei PDF.

---

## E. (Neprivaloma) Atnaujinti duomenis prieš pristatymą

Kad prognozė apimtų pristatymo dieną, 12.14–12.15 paleiskite visą seką (~10 min.):

```bash
pip install requests prophet kaleido python-pptx
python 01_atsisiuntimas.py
python 02_paruosimas.py
python 03_prognoze.py
python 04_grafikai.py
python 05_pristatymas.py
```

Tada įkelkite naujus duomenis į GitHub – Streamlit Cloud programą atnaujins automatiškai:

```bash
git add -A
git commit -m "Duomenų atnaujinimas"
git push
```

Įvykdę `04_grafikai.py`, peržiūrėkite skaidres: skaičiai įžvalgų tekstuose (`05_pristatymas.py`) įrašyti ranka
ir naujais duomenimis gali šiek tiek pasikeisti. PDF vėl eksportuokite iš PowerPoint (žr. D.3).
