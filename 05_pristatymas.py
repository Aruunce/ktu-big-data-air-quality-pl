"""Sugeneruoja komandos pristatymą pagal dėstytojo šabloną ASSIST_Big_Data_Team_RO_(slides).pptx.

Prieš tai paleiskite 04_grafikai.py. Įkėlę švieslentę į Streamlit Cloud, įrašykite nuorodą į LINK.
"""
import copy
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Emu, Pt

ROOT = Path(__file__).parent
TEMPLATE = ROOT.parent / "ASSIST_Big_Data_Team_RO_(slides).pptx"
OUT = ROOT.parent / "ASSIST_Big_Data_Team_PL_(slides).pptx"
G = ROOT / "grafikai"
LINK = "https://air-quality-poland.streamlit.app"
TEAM = "Lukas Navickas, Benas Navikas, Vaiva Šarauskytė, Arūnas Skrudupis"

NAVY, BLUE, RED, DARK = RGBColor(0x1A, 0x32, 0x60), RGBColor(0x45, 0x90, 0xB8), RGBColor(0xC0, 0x39, 0x2B), RGBColor(0x26, 0x26, 0x26)
SW, TOP, BOTTOM = 12192000, 1900000, 6300000
FONT = "Gill Sans MT"  # šablono šriftas

prs = Presentation(TEMPLATE)
L_OBJECT, L_TITLE_ONLY = prs.slide_layouts[1], prs.slide_layouts[5]
s_title, s_rq, s_sol, s_concl, s_self = list(prs.slides)


def set_keep_format(shape, text):
    """Pakeičia tekstą, išlaikydamas šablono pirmojo run'o formatavimą (spalvą, dydį)."""
    tf = shape.text_frame
    for extra in tf.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)
    runs = tf.paragraphs[0].runs
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    runs[0].text = text


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def fill_body(tf, items, sizes=(17, 15, 14)):
    """items: [(lygis, tekstas, paryškinta?)]; tekstas gali turėti ' → ' atsakymą, kuris spalvinamas."""
    tf.clear()
    for i, (lvl, text, bold) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.level = lvl
        head, _, ans = text.partition(" → ")
        r = p.add_run()
        r.text = head
        r.font.size = Pt(sizes[lvl])
        r.font.bold = bold
        if ans:
            r2 = p.add_run()
            r2.text = " → " + ans
            r2.font.size = Pt(sizes[lvl])
            r2.font.color.rgb = BLUE
        p.space_before = Pt(10 if lvl == 0 and i else 2)


def textbox(slide, x, y, w, h, items, size=15):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    for i, (text, kind) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = text
        r.font.size = Pt(size + (2 if kind == "h" else 0))
        r.font.name = FONT
        r.font.bold = kind in ("h", "b")
        r.font.color.rgb = NAVY if kind == "h" else (RED if kind == "b" else DARK)
        p.space_after = Pt(6)
    return tb


def chart_slide(title, img, bullets, note, img_w=7350000):
    s = prs.slides.add_slide(L_TITLE_ONLY)
    s.shapes.title.text = title
    pic = s.shapes.add_picture(str(G / img), 450000, TOP + 100000, width=img_w)
    if pic.top + pic.height > BOTTOM + 200000:  # aukšti grafikai - mažiname pagal aukštį
        ratio = (BOTTOM + 200000 - pic.top) / pic.height
        pic.width, pic.height = int(pic.width * ratio), int(pic.height * ratio)
    x = pic.left + pic.width + 250000
    textbox(s, x, TOP + 50000, SW - x - 400000, BOTTOM - TOP, bullets, size=15)
    notes(s, note)
    return s


# ---------- 1. Titulinė ----------
set_keep_format(s_title.shapes.title, "Big Air Quality Data Challenge: case of Poland (PL)")
set_keep_format(s_title.placeholders[1], f"Team: {TEAM}")
notes(s_title, "Komanda PL. Tema - miestų oro taršos analizė ir prognozavimas (SDG 3 ir SDG 11). "
               "Pasirinktas sudėtingesnis (2) iššūkio variantas: istorinė analizė + savaitės prognozė.")

# ---------- 2-3. Tyrimo klausimai ----------
RQ = [
    ("Essential Question #1: Kuriais metų mėnesiais oro tarša (API) didžiausia?",
     "Guided Question A: Kokios aprašomosios statistikos tinka? → vidurkis / mediana pagal mėnesį, dienų su API > 100 dalis",
     "Guided Question B: Kokia diagrama atsako į klausimą? → box-plot pagal mėnesį, šilumos žemėlapis metai × mėnuo"),
    ("Essential Question #2: Kuriomis savaitės dienomis tarša didžiausia?",
     "Guided Question A: Ar skirtumai ne atsitiktiniai? → vidurkiai su 95 % pasikliautinaisiais intervalais",
     "Guided Question B: Kuris teršalas jautriausias savaitės ritmui? → NO₂ (eismo žymuo), stulpelinė diagrama"),
    ("Essential Question #3: Kuris teršalas lemia API ir ar tai priklauso nuo sezono?",
     "Guided Question A: Kaip rasti dominuojantį teršalą? → argmax(PM10, PM2.5, NO₂, O₃, SO₂, CO) kiekvienai dienai",
     "Guided Question B: Kokia diagrama? → sudėtinė stulpelinė diagrama pagal mėnesį"),
    ("Essential Question #4: Kurie Lenkijos miestai labiausiai užteršti?",
     "Guided Question A: Kaip palyginti miestus? → vidutinis API ir „nesveikų“ dienų (API > 100) dalis",
     "Guided Question B: Kokia diagrama? → reitingo juostos ir šilumos žemėlapis miestas × mėnuo"),
    ("Essential Question #5: Kaip oro sąlygos (temperatūra, vėjas) susijusios su tarša?",
     "Guided Question A: Kokia koreliacija tinka asimetriškam API? → Spearmano rangų koreliacija",
     "Guided Question B: Kokia diagrama? → sklaidos diagrama ir API pagal temperatūros / vėjo grupes"),
    ("Essential Question #6: Ar oro kokybė per 2015–2026 m. gerėja?",
     "Guided Question A: Kaip lyginti metus, jei 2015–2018 m. yra tik I pusmetis? → lyginame sausio–birželio vidurkius",
     "Guided Question B: Kokia diagrama? → linijinė diagrama (visi miestai ir Kraków)"),
    ("Essential Question #7: Ar API galima patikimai prognozuoti savaitei į priekį?",
     "Guided Question A: Koks daugiamatis modelis? → Prophet: API + temperatūra, drėgmė, vėjas, slėgis",
     "Guided Question B: Kaip patikrinti patikimumą? → backtesting, MAE / RMSE / sMAPE, palyginimas su naiviais modeliais"),
]


def rq_items(qs):
    return [it for q, a, b in qs for it in [(0, q, True), (1, a, False), (1, b, False)]]


s_rq.shapes.title.text = "Research questions (1/2)"
fill_body(s_rq.placeholders[1].text_frame, rq_items(RQ[:4]))
notes(s_rq, "Pagrindiniai klausimai atitinka užduotį: kurie mėnesiai ir savaitės dienos taršiausi. "
            "Papildomai - kuris teršalas dominuoja ir kurie miestai blogiausi.")
s_rq2 = prs.slides.add_slide(L_OBJECT)
s_rq2.shapes.title.text = "Research questions (2/2)"
body = s_rq2.placeholders[1]
body.left, body.top, body.width, body.height = s_rq.placeholders[1].left, s_rq.placeholders[1].top, \
    s_rq.placeholders[1].width, s_rq.placeholders[1].height
body.text_frame.vertical_anchor = MSO_ANCHOR.TOP
fill_body(body.text_frame, rq_items(RQ[4:]))
notes(s_rq2, "Toliau - kodėl (orai), ar situacija gerėja ir ar galime prognozuoti savaitę į priekį.")

# ---------- 4. Duomenys ir metodika ----------
s_data = prs.slides.add_slide(L_TITLE_ONLY)
s_data.shapes.title.text = "Duomenys ir metodika: nuo 37 CSV iki API"
textbox(s_data, 450000, TOP, 6500000, BOTTOM - TOP, [
    ("Duomenys", "h"),
    ("WAQI / aqicn.org: 37 CSV failai (2015–2026), viso pasaulio miestai.", ""),
    ("Lygiagretus atsisiuntimas + filtravimas → 475 tūkst. PL eilučių, 14 miestų.", ""),
    ("API", "h"),
    ("API = MAX(PM10, PM2.5, NO₂, O₃, SO₂, CO); reikšmės jau AQI sub-indeksai (≤ 50 gera, > 100 nesveika).", ""),
    ("Duomenų spragos (veracity)", "h"),
    ("2015–2018 m. tik I pusmetis; 4 miestai beveik be PM2.5 → jų API per mažas.", "b"),
], size=16)
steps = [("1. Atsisiuntimas", "37 CSV lygiagrečiai, tik PL eilutės"),
         ("2. Paruošimas", "pivot, API, dominuojantis teršalas, AQI kategorija"),
         ("3. Analizė ir prognozė", "statistikos, Prophet, backtesting"),
         ("4. Švieslentė", "Streamlit + Plotly, bet kuris iš 14 miestų")]
bx, bw, bh, gap = 7400000, 4300000, 780000, 300000
for i, (h, t) in enumerate(steps):
    y = TOP + i * (bh + gap)
    sh = s_data.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, bx, y, bw, bh)
    sh.fill.solid()
    sh.fill.fore_color.rgb = NAVY if i % 2 == 0 else BLUE
    sh.line.fill.background()
    tf = sh.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.paragraphs[0].text = h
    tf.paragraphs[0].runs[0].font.size, tf.paragraphs[0].runs[0].font.bold = Pt(17), True
    p = tf.add_paragraph()
    p.text = t
    p.runs[0].font.size = Pt(13)
    for r in (tf.paragraphs[0].runs[0], p.runs[0]):
        r.font.name = FONT
    for p in tf.paragraphs:
        p.alignment = PP_ALIGN.CENTER
    if i < len(steps) - 1:
        a = s_data.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, bx + bw // 2 - 120000, y + bh + 30000, 240000, gap - 60000)
        a.fill.solid()
        a.fill.fore_color.rgb = RGBColor(0x96, 0x9F, 0xA7)
        a.line.fill.background()
notes(s_data, "Duomenis atsisiunčiame taip pat kaip kurso 3 temoje - lygiagrečiai. Kadangi failai viso pasaulio, "
              "filtruojame srautu ir laikome tik Lenkiją. Svarbu: reikšmės jau AQI sub-indeksai, todėl API yra jų maksimumas. "
              "Failai 25-95 MB, iš viso 6 teršalai + 5 orų kintamieji; reikšmės - dienos medianos. "
              "AQI skalė: ≤ 50 gera, 51-100 vidutinė, > 100 nesveika jautriems. Pabrėžti duomenų kokybės ribotumus: "
              "2015-2018 m. archyve tik sausis-birželis, todėl sezonams naudojami pilni 2019-2026 m.; "
              "Rybnik, Zabrze, Kielce, Płock beveik neturi PM2.5 matavimų.")

# ---------- 5. Sprendimas ----------
s_sol.shapes.title.text = "Presenting solution: "
link_run = s_sol.shapes.title.text_frame.paragraphs[0].add_run()
link_run.text = LINK
link_run.hyperlink.address = LINK
for r in s_sol.shapes.title.text_frame.paragraphs[0].runs:
    r.font.name = FONT
for sh in list(s_sol.shapes):
    if sh.shape_type == 13:  # paveikslėlis
        sh._element.getparent().remove(sh._element)
pic = s_sol.shapes.add_picture(str(G / "svieslente.png"), 0, TOP, height=BOTTOM - TOP + 150000)
pic.left = (SW - pic.width) // 2 - 1300000
textbox(s_sol, pic.left + pic.width + 200000, TOP, SW - (pic.left + pic.width + 200000) - 350000, BOTTOM - TOP, [
    ("Šoninė juosta", "h"), ("miestas (14), rodiklis (API ar bet kuris teršalas), metai, vidurkis / mediana", ""),
    ("6 skirtukai", "h"),
    ("Apžvalga · Mėnesiai ir savaitės dienos · Teršalai · Orai · Miestų palyginimas · Prognozė", ""),
    ("Diagramos", "h"), ("laiko eilutė, box-plot, šilumos žemėlapiai, sudėtinės juostos, sklaida, prognozė su intervalu", ""),
], size=13)
notes(s_sol, "Gyva demonstracija: pasirinkti Kraków, parodyti mėnesių skirtuką, tada perjungti į Gdańsk palyginimui; "
             "Prognozės skirtuke parodyti savaitės prognozę ir backtesting lentelę.")

# ---------- 6-12. Įžvalgos ----------
insight = [
    ("EQ1: Kuriais mėnesiais tarša didžiausia?", "g1_menesiai.png", [
        ("Šildymo sezonas", "h"),
        ("Didžiausias API – sausį (59) ir gruodį (58), mažiausias – liepą (33).", ""),
        ("Žiemą API ~1,8 karto didesnis nei vasarą.", "b"),
        ("11 iš 14 miestų blogiausias mėnuo – gruodis, sausis arba vasaris (kiti trys – kovas).", ""),
        ("Kraków: gruodis 89, sausis 88, liepa – 41.", ""),
    ], "Stulpeliai - visų 14 miestų vidurkis 2019-2026 m. Raudoni - gruodis-vasaris, tamsiai mėlyni - lapkritis ir kovas."),
    ("EQ2: Kuriomis savaitės dienomis tarša didžiausia?", "g2_savaites_dienos.png", [
        ("Darbo dienų vidurys", "h"),
        ("Taršiausia trečiadienis–ketvirtadienis (API 46), švariausia sekmadienis (43).", ""),
        ("NO₂ sekmadienį 35 % mažesnis nei ketvirtadienį – eismo įtaka.", "b"),
        ("PM2.5 savaitės ritmas silpnas → pagrindinis šaltinis ne eismas, o šildymas.", ""),
        ("Žiemą blogiausia diena – ketvirtadienis (58); 7 iš 14 miestų – trečiadienis.", ""),
    ], "Savaitės efektas nedidelis bendrame API, bet labai aiškus NO2 - tai eismo žymuo."),
    ("EQ3: Kuris teršalas lemia API?", "g3_tersalai.png", [
        ("Žiemą – kietosios dalelės", "h"),
        ("PM2.5 yra API šaltinis 63 % visų dienų; kartu su PM10 – ~80 % šildymo sezone.", ""),
        ("Vasarą – ozonas", "h"),
        ("Gegužę–rugpjūtį O₃ dominuoja ~35–40 % dienų (saulė + karštis).", ""),
        ("NO₂ beveik niekada nenulemia API, nors turi ryškų savaitės ritmą.", "b"),
    ], "Dominuojantis teršalas - tas, kurio sub-indeksas tą dieną didžiausias."),
    ("EQ4: Kurie miestai labiausiai užteršti?", "g4_miestai.png", [
        ("Pietų Lenkija ir Łódź", "h"),
        ("Kraków – vid. API 62, 12,5 % dienų > 100; toliau Katowice, Wrocław, Łódź (56–57).", ""),
        ("Švariausi pajūrio miestai: Gdańsk, Szczecin – 3–4 % „nesveikų“ dienų.", ""),
        ("Blogiausias miesto ir mėnesio derinys – Łódź sausį (92).", ""),
        ("Rybnik, Zabrze, Kielce, Płock žemas API – dėl trūkstamų PM2.5 matavimų, ne dėl švaraus oro.", "b"),
    ], "Šilumos žemėlapis surikiuotas pagal vidutinį API. Būtinai paminėti duomenų spragas - tai Big Data veracity pavyzdys."),
    ("EQ5: Kaip oro sąlygos susijusios su tarša?", "g5_orai.png", [
        ("Šalta ir ramu = smogas", "h"),
        ("Esant < −10 °C ir vėjui ≤ 2 m/s, vid. API 117 (nesveika jautriems).", "b"),
        ("Toje pačioje temperatūroje stiprus vėjas sumažina API ~2 kartus.", ""),
        ("Spearmano ρ: temperatūra −0,22, vėjas −0,19 (žiemą −0,30), slėgis +0,15.", ""),
        ("5 blogiausios dienos – visos sausį, esant −6…−11 °C, dominuojant PM2.5.", ""),
    ], "Šaltis didina kūrenimą, o silpnas vėjas ir aukštas slėgis (anticiklonas) neleidžia teršalams išsisklaidyti."),
    ("EQ6: Ar oro kokybė gerėja?", "g6_tendencija.png", [
        ("Taip, bet ne tolygiai", "h"),
        ("14 miestų sausio–birželio API: 68 (2017) → 41 (2023), t. y. −40 %.", "b"),
        ("Kraków: 87 → 59 – kietojo kuro kūrenimo draudimas (nuo 2019 m. rugsėjo).", ""),
        ("2020 m. karantinas: balandžio NO₂ −15 % lyginant su 2019 m.", ""),
        ("2025–2026 m. nedidelis atšokimas (šaltas 2026 m. sausis).", ""),
    ], "Lyginame tik sausio-birželio mėnesius, nes 2015-2018 m. archyve antrojo pusmečio nėra."),
]
insight_slides = [chart_slide(t, img, b, n) for t, img, b, n in insight]

s_fc = prs.slides.add_slide(L_TITLE_ONLY)
s_fc.shapes.title.text = "EQ7: Savaitės prognozė ir backtesting"
p1 = s_fc.shapes.add_picture(str(G / "g7_prognoze.png"), 350000, TOP + 50000, width=6100000)
p2 = s_fc.shapes.add_picture(str(G / "g8_backtest.png"), 6550000, TOP + 50000, width=5300000)
y = max(p1.top + p1.height, p2.top + p2.height) + 80000
textbox(s_fc, 450000, y, SW - 900000, BOTTOM + 300000 - y, [
    ("Prophet 24 % tikslesnis už naivų modelį (MAE 15,5 vs 20,3); su tikrais orais (ex-post) – dar tiksliau (14,2).", "b"),
], size=15)
notes(s_fc, "Modelis: Prophet su log(API) = trendas + metinis ir savaitinis sezoniškumas + temperatūra, drėgmė, vėjas, "
            "slėgis. Backtesting: 8 savaitės × 14 miestų (781 prognozė). Ex-ante (orai prognozuoti modeliu) MAE 15,5 - "
            "kaip vienmačio, todėl orai padeda tik turint gerą orų prognozę. "
            "Kraków prognozė gruodžio 10-16 d.: API 72-84 (vidutinė kategorija). Ex-ante - realistinis scenarijus, "
            "nes ateities orų nežinome ir juos prognozuojame atskirais modeliais. Ribotumas: Prophet nefiksuoja "
            "trumpalaikės inercijos; kitas žingsnis - naudoti meteorologinę orų prognozę.")

# ---------- 13. Išvados ----------
s_concl.shapes.title.text = "Research conclusions"
fill_body(s_concl.placeholders[1].text_frame, [
    (0, "Conclusion #1 (EQ1–EQ3): pavojingiausia – šildymo sezonas (gruodis–vasaris) ir darbo dienų vidurys; "
        "API lemia PM2.5, vasarą – O₃.", True),
    (1, "Insights for Kraków: gruodį–sausį API ~89, 12,5 % dienų nesveikos jautriems.", False),
    (1, "Insights for Gdańsk: tas pats ritmas, bet lygis ~1,3 karto mažesnis (pajūrio vėjai).", False),
    (0, "Conclusion #2 (EQ4–EQ6): taršiausia Pietų Lenkija ir Łódź; smogą lemia šaltis ir ramus oras; "
        "per 6 metus API sumažėjo ~40 %.", True),
    (1, "Insights for Kraków: kūrenimo draudimas – didžiausias pagerėjimas, API nuo 87 iki 59.", False),
    (1, "Insights for Rybnik / Zabrze: trūksta PM2.5 matavimų – išvadas reikia vertinti atsargiai.", False),
    (0, "Conclusion #3 (EQ7): savaitės prognozė 24 % tikslesnė už naivią; daugiamatis modelis pranašesnis "
        "tik turint tikrą orų prognozę.", True),
    (1, "Rekomendacija gyventojams: šaltomis bevėjėmis žiemos dienomis riboti aktyvumą lauke, "
        "sekti švieslentės prognozę.", False),
], sizes=(16, 14, 14))
notes(s_concl, "Gdańsk vid. API 48 vs Kraków 62 (~1,3 karto).")

# ---------- 14. Įsivertinimas ----------
s_self.shapes.title.text = "Self-assessment of the solution = 15/15 = 100%"
tbl = next(sh for sh in s_self.shapes if sh.has_table).table
for r in range(1, len(tbl.rows)):
    for c in range(1, len(tbl.columns)):
        for p in tbl.cell(r, c).text_frame.paragraphs:
            for run in p.runs:
                run.font.bold = (c == len(tbl.columns) - 1)
notes(s_self, "Architektūra: Streamlit nuoroda; objektai: bet kuris iš 14 miestų; apimtis: daugiamatis Prophet + "
              "backtesting; vizualizacijos: išskleidžiami sąrašai, skirtukai, šoninė juosta; 7 klausimai ir išvados.")

# ---------- Skaidrių tvarka ----------
order = [s_title, s_rq, s_rq2, s_data, s_sol, *insight_slides, s_fc, s_concl, s_self]
lst = prs.slides._sldIdLst
by_id = {int(el.get("id")): el for el in lst}
wanted = [by_id[s.slide_id] for s in order]
for el in list(lst):
    lst.remove(el)
for el in wanted:
    lst.append(el)
prs.save(OUT)
print("Išsaugota:", OUT, "skaidrių:", len(order))
