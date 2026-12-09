"""
presentation_deck.py -- build the 10-slide deck for the 10-minute viva.

The final talk is short: ten minutes including questions, so the deck has ten
content slides and no cover, no closing slide and no reference list. Slide 1
carries the title, the team, the supervisors and the date, so the audience is
introduced without spending a page on it.

The ten content slides are these, counted from the cover:

  cover     title, team, supervisors, crest and date (not counted)
  slide  1  the twin in three numbers
  slide  2  the problem and the four objectives
  slide  3  the data and the windows
  slide  4  the twin architecture
  slide  5  the governing relations
  slide  6  accuracy on the held-out months
  slide  7  the health index and maintenance
  slide  8  energy and cost
  slide  9  transfer to a second compressor
  slide 10  conclusions, limits and next steps
  then      references and a closing thank-you slide (not counted)

The look comes from the group deck: the helpers in extend_deck.py supply the
white panels, the thin accent rules and Times New Roman at 16 pt. The same pass
also stamps the date 10-12-2026 and the co-supervisor name on the two longer
decks, so every shipped deck agrees.

Run:   .venv/bin/python scripts/presentation_deck.py
Check: .venv/bin/python scripts/preview_deck.py GROUP_5_presentation.pptx 1_10
"""
from __future__ import annotations

import pathlib
import sys

from PIL import Image as PILImage
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from extend_deck import (ACCENT, DARK, HEAD, MIN_PT, MUTED, band, bullets,  # noqa: E402
                         img, new_slide, panel, polish, rect, rule, set_date, stat,
                         table, tb)

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOGO = ROOT / "assets" / "mnit-logo.png"
BASE = ROOT / "GROUP_5_concise.pptx"        # theme, layouts and type only
OUT = ROOT / "GROUP_5_presentation.pptx"
DATE = "10-12-2026"
OLD_NAME = "Gunjan — Co-Supervisor"
NEW_NAME = "Dr. Gunjan Soni — Co-Supervisor"

TEAM = ("Gaurav Upadhyay (2023UME1923) · Rudraksh Pratap Singh (2023UME1925) · "
        "Adarsh Singh (2023UME1913) · Shanky Malewar (2023UME1662)")
GUIDES = ("Supervisor: Dr. Preeti Gulia, Assistant Professor · "
          "Co-supervisor: Dr. Gunjan Soni, Assistant Professor")
PLACE = "Department of Mechanical Engineering · MNIT Jaipur · " + DATE


# --------------------------------------------------------------------------- helpers
def ctb(slide, y, w, text, size=MIN_PT, bold=False, color=DARK, italic=False, h=0.34):
    """A centred line of text at the given width."""
    sh = tb(slide, (13.333 - w) / 2, y, w, h, text, size=size, bold=bold, color=color,
            italic=italic)
    for para in sh.text_frame.paragraphs:
        para.alignment = PP_ALIGN.CENTER
    return sh


def drop_all(prs) -> None:
    """Remove every slide but keep the theme, the masters and the layouts."""
    lst = prs.slides._sldIdLst
    for el in list(lst):
        prs.part.drop_rel(el.get(qn("r:id")))
        lst.remove(el)


def slide_cover(prs):
    """The cover: title, degree statement, team, supervisors, crest, institute and date."""
    s = new_slide(prs, "Digital Twin of a Reciprocating Air Compressor",
                  "A minor project report submitted in partial fulfilment of the requirements "
                  "for the degree of Bachelor of Technology")
    ctb(s, 1.42, 11.0, "by", size=MIN_PT, italic=True, color=DARK)
    ctb(s, 1.72, 11.6,
        "Gaurav Upadhyay · Rudraksh Pratap Singh · Adarsh Singh · Shanky Malewar",
        size=MIN_PT, bold=True, color=HEAD)
    ctb(s, 2.04, 11.0, "2023UME1923 · 2023UME1925 · 2023UME1913 · 2023UME1662",
        size=MIN_PT, color=MUTED)
    ctb(s, 2.52, 11.0, "Under the supervision of", size=MIN_PT, italic=True, color=DARK)
    ctb(s, 2.80, 11.0,
        "Dr. Preeti Gulia, Assistant Professor · Dr. Gunjan Soni, Assistant Professor",
        size=MIN_PT, color=DARK)
    ctb(s, 3.32, 11.0, "Department of Mechanical Engineering", size=MIN_PT, bold=True,
        color=HEAD)
    with PILImage.open(LOGO) as im:
        w = 1.05
        h = w * im.height / im.width
    s.shapes.add_picture(str(LOGO), Inches((13.333 - w) / 2), Inches(3.80), Inches(w),
                         Inches(h))
    ctb(s, 5.12, 12.0, "MALAVIYA NATIONAL INSTITUTE OF TECHNOLOGY JAIPUR",
        size=MIN_PT, bold=True, color=HEAD)
    ctb(s, 5.42, 11.0, "(An Institute of National Importance)", size=MIN_PT, color=MUTED)
    ctb(s, 5.92, 11.0, DATE, size=MIN_PT, bold=True, color=HEAD)
    return s


def slide_numbers(prs):
    s = new_slide(prs, "The Twin in Three Numbers",
                  "Condition monitoring and energy assessment of a metro train air-production "
                  "unit, built on two open field records: MetroPT-3 (source) and MetroPT-2 "
                  "(transfer target).")
    for i, (big, small) in enumerate([
            ("0.054 A", "current MAE, held-out months"),
            ("0.986", "coefficient of determination"),
            ("11.6–14 d", "warning before the leak report")]):
        stat(s, 0.55 + i * 4.14, 1.90, 3.95, big, small)

    panel(s, 0.55, 3.20, 5.95, 1.90)
    tb(s, 0.80, 3.34, 5.45, 0.34, "What the twin is", size=MIN_PT, bold=True, color=HEAD)
    rule(s, 0.80, 3.70, 5.45)
    tb(s, 0.80, 3.82, 5.45, 1.18,
       "A calibrated physical model of a single-stage reciprocating compressor, corrected by "
       "a learned residual, served as a dashboard.", size=MIN_PT, color=DARK)

    panel(s, 6.83, 3.20, 5.95, 1.90)
    tb(s, 7.08, 3.34, 5.45, 0.34, "What it is measured on", size=MIN_PT, bold=True,
       color=HEAD)
    rule(s, 7.08, 3.70, 5.45)
    tb(s, 7.08, 3.82, 5.45, 1.18,
       "Seven months of field data from one metro unit, and a second unrelated unit used only "
       "to test the transfer.", size=MIN_PT, color=DARK)

    band(s, 0.55, 5.36, 12.23, 1.10,
         "Ten minutes, ten slides: the problem, the data, the model, the results on the "
         "two machines.\n"
         "Ask for anything in the report — every number here is reproducible from the "
         "scripts in the repository.")
    return s


def slide_problem(prs):
    s = new_slide(prs, "The Problem and the Four Objectives",
                  "A metro air-production unit is a single point of failure for the brakes and "
                  "the doors; its log shows leaks and wear, but not why or how much they cost.")
    panel(s, 0.55, 1.44, 6.00, 4.30)
    tb(s, 0.80, 1.56, 5.55, 0.34, "What the operator faces", size=MIN_PT, bold=True, color=HEAD)
    rule(s, 0.80, 1.92, 5.55)
    bullets(s, 0.80, 2.04, 5.55, [
        ("Air leaks dominate", "Same delivered air needs a longer run; the most common failure."),
        ("Wear is slow", "Valve and ring wear show only in the trend of current and temperature."),
        ("Few labels", "Four operator-confirmed leaks in seven months, and no fault sensor."),
        ("Energy is unpriced", "The battery does not know what the leak costs per year."),
    ], gap=0.16, numbered=True)

    panel(s, 6.78, 1.44, 6.00, 4.30)
    tb(s, 7.03, 1.56, 5.55, 0.34, "What this project set out to do", size=MIN_PT, bold=True,
       color=HEAD)
    rule(s, 7.03, 1.92, 5.55)
    bullets(s, 7.03, 2.04, 5.55, [
        ("Build the pipeline", "1.52 M ten-second rows into 50,782 five-minute windows."),
        ("Calibrate physics", "Clearance, isentropic work and a three-state current blend."),
        ("Learn the residual", "Gradient boosting on measurement minus physics, not on the target."),
        ("Validate, then transfer", "Held-out months, four leaks, then an unrelated machine."),
    ], gap=0.16, numbered=True)

    band(s, 0.55, 5.92, 12.23, 0.78,
         "One pipeline answers all four: calibrated physics → learned correction → held-out "
         "validation → measured data budget.")
    return s


def slide_data(prs):
    s = new_slide(prs, "The Data and the Windows",
                  "MetroPT-3: 1.52 M real samples at 10 s from February to September 2020, with "
                  "four operator-reported air leaks.")
    y = img(s, "data_volume.png", 0.55, 1.42, 6.10)
    bullets(s, 6.85, 1.46, 5.60, [
        ("1,516,948 rows", "15 channels at 10 s, February to September 2020"),
        ("50,782 windows", "Five minutes each · 35.4 % loaded · 996 in a leak"),
        ("Four leaks", "18 Apr, 29–30 May, 5–7 Jun, 15 Jul 2020"),
        ("Split by time", "February trains against March–September tests"),
    ], gap=0.10)
    band(s, 0.55, max(y + 0.16, 4.86), 12.23, 0.98,
         "Why five minutes: the source is a ten-second SCADA log, not 1 kHz vibration. Five "
         "minutes is the honest\nresolution of this data, and nothing is up-sampled to look "
         "finer than the log.")
    tb(s, 0.55, 6.62, 12.23, 0.34,
       "Not logged, so modelled: ambient air, suction pressure, voltage, power factor, "
       "delivered flow.", size=MIN_PT, color=MUTED, italic=True)
    return s


def slide_architecture(prs):
    s = new_slide(prs, "The Twin: Physics, Calibration, Learning",
                  "One window, one physical core, one learned correction, one health decision.")
    band(s, 0.55, 1.42, 12.23, 0.50, "Input: one five-minute window → 17 sensor-derived features")
    for i, (head, body) in enumerate([
            ("Branch A — Physics",
             "Clearance ηv, isentropic work, loss chain.\nOutput: Iphys, Pphys, T2."),
            ("Branch B — Calibration",
             "One gain fitted on loaded February windows:\ngain = 0.7833; oil loop 3 constants."),
            ("Branch C — Residual ML",
             "400 trees, depth 5, 17 features.\nLearns y − physics: 0.054 A left.")]):
        x = 0.55 + i * 4.14
        panel(s, x, 2.06, 3.95, 1.60)
        tb(s, x + 0.24, 2.20, 3.45, 0.34, head, size=MIN_PT, bold=True, color=HEAD)
        tb(s, x + 0.24, 2.58, 3.45, 1.02, body, size=MIN_PT, color=DARK)
    for i, text in enumerate([
            "Fusion —  Itwin = Iphysics + residual(X, Iphys);  |Imeas − Itwin| feeds the health index.",
            "Decision —  H = 100 · exp(−0.45 · Σ wi zi) over leak, duty, thermal and electrical terms.",
            "Serving —  FastAPI · /api/overview · /timeseries · /maintenance · /cost · /simulate."]):
        y = 3.86 + i * 0.60
        rule(s, 0.55, y - 0.06, 12.23, 0.012)
        tb(s, 0.55, y, 12.23, 0.42, text, size=MIN_PT, color=DARK)
    band(s, 0.55, 5.84, 12.23, 0.70,
         "Physics supplies consistency, calibration removes the nameplate offset, the trees "
         "learn what neither can.")
    return s


def slide_physics(prs):
    s = new_slide(prs, "The Governing Relations",
                  "Every relation below is a function in physics.py, and every constant is "
                  "stated in the report.")
    cards = [("Pressure ratio", "r = (pdis + 1.013) / 1.013", "10.38 at 9.5 bar(g)"),
             ("Volumetric efficiency", "ηv = 1 − C·(r^{1/n} − 1)", "0.722 with C = 0.055"),
             ("Mass flow", "ṁ = ηv·Vd·N/60·ρ1", "swept volume 0.45 L/rev"),
             ("Specific work", "ws = k/(k−1)·R·T1·(r^{(k−1)/k} − 1)", "9.00 kW per m³/min"),
             ("Power and current", "P = ṁ·ws / ηchain\nI = P·1000/(√3·V·PF)", "4.10 kW loaded"),
             ("Three-state blend", "I = lf·IL + (rf − lf)·IU + (1 − rf)·Ioff", "loaded, idling, stopped")]
    for i, (head, formula, note) in enumerate(cards):
        x = 0.55 + (i % 3) * 4.14
        y = 1.44 + (i // 3) * 1.72
        panel(s, x, y, 3.95, 1.54)
        tb(s, x + 0.22, y + 0.10, 3.45, 0.30, head, size=MIN_PT, bold=True, color=HEAD)
        rule(s, x + 0.22, y + 0.44, 3.45, 0.012)
        tb(s, x + 0.22, y + 0.50, 3.55, 0.68, formula, size=15, color=DARK, italic=True)
        tb(s, x + 0.22, y + 1.18, 3.45, 0.34, note, size=MIN_PT, color=MUTED)
    tb(s, 0.55, 5.00, 12.23, 0.58,
       "T2 = T1·r^{(n−1)/n}   ·   C·dT/dt = Qgen − UA·(T − Tamb)   ·   "
       "ṁleak = Cd·A·√(k·p·ρ)",
       size=MIN_PT, color=DARK, italic=True)
    tb(s, 0.55, 5.62, 12.23, 0.34,
       "Health index  H = 100·exp(−0.45·Σ wi zi)   ·   ηchain = ηind·ηmech·ηmotor·ηdrive",
       size=MIN_PT, color=DARK, italic=True)
    band(s, 0.55, 6.06, 12.23, 0.66,
         "Only three constants are calibrated: the electrical gain 0.7833 and the oil time "
         "constant and heat gain.\nEverything else keeps its nameplate value, so the constants "
         "carry a physical reading.")
    return s


def slide_accuracy(prs):
    s = new_slide(prs, "Accuracy on the Held-Out Months",
                  "March–September 2020, 43,647 windows, one month of training data; all "
                  "variants use the same 17 inputs.")
    img(s, "model_compare.png", 0.55, 1.52, 6.55)
    rows = [["Model", "Current", "Oil"],
            ["Physics only", "0.260 A", "26.5 °C"],
            ["ML only", "0.326 A", "9.8 °C"],
            ["Physics + ML", "0.054 A", "4.12 °C"]]
    table(s, 6.90, 1.46, [1.95, 1.65, 1.55], rows, head_h=0.42, row_h=0.52)
    bullets(s, 6.90, 3.62, 5.35, [
        ("79 % below physics", "and 83 % below pure ML on motor current"),
        ("Bias +0.022 A", "the systematic underestimate is removed"),
        ("Loaded windows: 0.346 A", "honest figure for the working machine"),
        ("Oil 26.5 → 4.12 °C", "R² −19.1 → +0.18 across the seasons"),
    ], gap=0.04)
    band(s, 0.55, 5.86, 12.23, 0.84,
         "The residual model learns y − physics, so it corrects the estimate instead of "
         "rediscovering thermodynamics;\nphysics keeps the prediction on-manifold where the "
         "data are sparse.")
    return s


def slide_health(prs):
    s = new_slide(prs, "Health Index and Maintenance",
                  "Four normalised terms — leak, duty, thermal, electrical — with thresholds "
                  "at 60 (service) and 40 (critical).")
    band(s, 0.55, 1.42, 12.23, 0.52,
         "H = 100 · exp(−0.45 · Σ wi zi),   w = (0.35, 0.35, 0.18, 0.12),   "
         "zi clipped at its 95th healthy percentile")
    rows = [["Failure", "Start", "Windows", "Min. health", "Warning"],
            ["1", "18 Apr 2020", "288", "18.9", "278 h"],
            ["2", "29 May 2020", "79", "18.4", "306 h"],
            ["3", "5 Jun 2020", "574", "19.0", "336 h"],
            ["4", "15 Jul 2020", "55", "17.9", "336 h"]]
    table(s, 0.55, 2.08, [0.85, 1.75, 1.05, 1.30, 1.15], rows, head_h=0.44, row_h=0.50)
    bullets(s, 6.95, 2.06, 5.30, [
        ("Healthy month", "mean 93.7, never below 60: no false alarm"),
        ("Inside failures", "95.1 % of windows below the threshold"),
        ("11.6–14 days", "warning before the operator's report"),
        ("Leak term dominates", "so the work order is a leak survey"),
    ], gap=0.06)
    band(s, 0.55, 5.16, 12.23, 0.80,
         "The maintenance module fits an exponential to the recent index and reports the date "
         "it crosses 60 (service) and 40 (critical).\nThe projection is recomputed at every "
         "request and never extends beyond 30 days.")
    tb(s, 0.55, 6.22, 12.23, 0.34,
       "Calibrated for leakage only: the four labelled events are air leaks, so valve, ring "
       "and bearing behaviour is untested.", size=MIN_PT, color=MUTED, italic=True)
    return s


def slide_cost(prs):
    s = new_slide(prs, "Energy and Cost",
                  "The same thermodynamics prices the operating point the machine actually runs "
                  "at: default industrial scenario, stated as inputs.")
    rows = [["Quantity", "Value", "Quantity", "Value"],
            ["Pressure ratio", "10.38", "Average power", "3.56 kW"],
            ["Volumetric efficiency", "0.722", "Energy per year", "17,789 kWh"],
            ["Loaded power", "4.10 kW", "Energy cost per year", "USD 2,846"],
            ["Unloaded power", "2.05 kW", "Total cost per year", "USD 4,793"],
            ["Duty cycle", "73.8 %", "Leak waste", "USD 308/yr"],
            ["Unload loss", "USD 429/yr", "Repairing the leak", "USD 2,538/yr"]]
    table(s, 0.55, 1.44, [2.55, 1.40, 2.55, 1.40], rows, head_h=0.44, row_h=0.54)
    bullets(s, 6.90, 1.46, 5.35, [
        ("−1 bar discharge pressure", "saves about USD 199 per year at this duty"),
        ("−10 °C intake", "saves about USD 57 per year"),
        ("A leak costs 10.8 %", "of the energy bill, same order as one service visit"),
        ("Unload loss beats leak loss", "USD 429 against USD 308: a control question"),
        ("7,472 kg CO₂ per year", "from the same energy, at a stated emission factor"),
    ], gap=0.04)
    band(s, 0.55, 5.30, 12.23, 0.86,
         "The metro unit itself runs a 16.3 % duty cycle and about 1.2 kW mean: a third of the "
         "scenario.\nThe scenario is an industrial compressor because that is where leakage and "
         "unload losses matter.")
    tb(s, 0.55, 6.32, 12.23, 0.60,
       "Assumed, not metered: tariff USD 0.16/kWh, 16 h/day, 26 days/month, 9.5 bar(g), 8 % "
       "leakage, 0.30 m³/min demand.", size=MIN_PT, color=MUTED, italic=True)
    return s


def slide_transfer(prs):
    s = new_slide(prs, "Transfer to a Second Compressor",
                  "MetroPT-2: a different train, a different unit, 23,504 windows. Equal model "
                  "capacity, 15 paired replications.")
    img(s, "transfer_curve.png", 0.55, 1.40, 7.55)
    bullets(s, 8.25, 1.44, 4.55, [
        ("Zero-shot — 1.20 A", "17 % better than physics"),
        ("Half a day — 0.299 A", "vs 0.340 A scratch · p = 0.015"),
        ("Three days — 0.184 A", "vs 0.201 A · p = 0.002, 14/15"),
        ("One week — 0.145 vs 0.149 A", "no difference, p = 0.23"),
    ], gap=0.10)
    band(s, 0.55, 5.20, 12.23, 0.86,
         "The gain is on the working machine, not the whole record: the target is 82 % stopped "
         "or idle, and there\nscratch wins at one and two days. Thirty-five to forty per cent "
         "less commissioning data at equal accuracy.")
    tb(s, 0.55, 6.28, 12.23, 0.34,
       "Rejected: affine and offset layers, both worse than none. Day-interleaved folds; MAE in "
       "amperes.", size=MIN_PT, color=MUTED, italic=True)
    return s


def slide_conclusions(prs):
    s = new_slide(prs, "Conclusions, Limits and Next Steps",
                  "What the work establishes, what it does not, and the first thing to do next.")
    panel(s, 0.55, 1.44, 4.00, 3.86)
    tb(s, 0.78, 1.56, 3.60, 0.32, "What we showed", size=MIN_PT, bold=True, color=HEAD)
    rule(s, 0.78, 1.90, 3.60)
    bullets(s, 0.78, 2.00, 3.60, [
        ("Physics + residual wins", "0.054 A, R² 0.986, bias +0.02 A"),
        ("Data budget is the limit", "40 % of a month saturates the current model"),
        ("Health works on 4 leaks", "no false alarm, 11.6–14 days of warning"),
        ("Transfer is modest but real", "8–12 % below a week, none after"),
    ], gap=0.14)

    panel(s, 4.68, 1.44, 4.00, 3.86)
    tb(s, 4.91, 1.56, 3.60, 0.32, "What it does not", size=MIN_PT, bold=True, color=HEAD)
    rule(s, 4.91, 1.90, 3.60)
    bullets(s, 4.91, 2.00, 3.60, [
        ("One failure type", "leaks only; valve and bearing untested"),
        ("Nameplate electrics", "voltage, power factor assumed"),
        ("Two machines, one class", "a screw unit needs a new core"),
        ("Scenario, not a bill", "tariff and demand are inputs"),
    ], gap=0.14)

    panel(s, 8.81, 1.44, 3.97, 3.86)
    tb(s, 9.04, 1.56, 3.55, 0.32, "Next", size=MIN_PT, bold=True, color=HEAD)
    rule(s, 9.04, 1.90, 3.55)
    bullets(s, 9.04, 2.00, 3.55, [
        ("Mount and log", "4–6 signals, five-minute pipeline"),
        ("Zero-shot twin", "physics plus saved correction"),
        ("Commission 0.5–3 days", "then fine-tune the residual only"),
        ("Add voltage and flow", "removes the largest assumption"),
    ], gap=0.14)

    band(s, 0.55, 5.48, 12.23, 1.08,
         "One pipeline turns an ordinary SCADA log into a maintenance and energy tool: 0.054 A "
         "on current, 0.986 R²,\nno false alarm in normal operation, and a measured answer to "
         "the question of how much data a new machine needs.")
    return s


def slide_refs(prs):
    s = new_slide(prs, "References",
                  "Numbered in IEEE style; the bracket numbers match the citations in this deck.")
    left = [
        "[1] Y. Lu, Y. Li, G. Fu et al., “The physical information LSTM surrogate model for "
        "establishing a digital twin model of reciprocating air compressors,” Appl. Soft Comput., "
        "vol. 167, art. 112309, 2024.",
        "[2] Q. Yang, H. Wang, C. Yang et al., “Research on surrogate models and optimization "
        "algorithms of compressor characteristic based on digital twins,” J. Eng. Res., vol. 13, "
        "no. 2, pp. 962–974, 2025.",
        "[3] A. Serena and L. E. Bakken, “A compressor–system digital twin for performance "
        "prediction under a wide range of flow and operating conditions,” Chem. Eng. Trans., "
        "vol. 117, pp. 1033–1038, 2025.",
        "[4] Y. Su and X. Chen, “Real-time simulation and abnormal condition recognition of series "
        "compressor system based on digital twin,” Digit. Eng., vol. 7, art. 100059, 2025.",
        "[5] A. Kumar, “Research overview and prospect in condition monitoring of compressors,” "
        "Expert Syst. Appl., vol. 277, art. 127284, 2025.",
        "[6] P. Hujare, Y. Sanap, P. Ingle et al., “Analysis of compressor performance using "
        "data-driven machine learning techniques,” J. Eng. Appl. Sci., vol. 72, art. 170, 2025.",
    ]
    right = [
        "[7] M. Sikibi, T. J. Kunene and L. Tartibu, “AI-driven cognitive digital twin for "
        "optimizing energy efficiency in industrial air compressors,” Technologies, vol. 13, "
        "no. 11, art. 519, 2025.",
        "[8] D. Hou, Z. Yang and X. Wang, “Health state assessment of air compressor based on "
        "stacking ensemble learning,” J. Mech. Sci. Technol., vol. 39, pp. 7409–7423, 2025.",
        "[9] N. Davari, B. Veloso, R. P. Ribeiro and J. Gama, “MetroPT-3: Air production unit "
        "dataset,” UCI Machine Learning Repository, 2021, doi: 10.24432/C5CW3B.",
        "[10] N. Davari, B. Veloso, R. P. Ribeiro and J. Gama, “MetroPT-2: Air production unit "
        "dataset,” Zenodo, 2022, doi: 10.5281/zenodo.7766691.",
        "[11] S. J. Pan and Q. Yang, “A survey on transfer learning,” IEEE Trans. Knowl. Data Eng., "
        "vol. 22, no. 10, pp. 1345–1359, 2010.",
        "[12] F. Zhuang et al., “A comprehensive survey on transfer learning,” Proc. IEEE, "
        "vol. 109, no. 1, pp. 43–76, 2021.",
    ]
    for i, entry in enumerate(left):
        tb(s, 0.55, 1.40 + i * 0.94, 5.95, 0.92, entry, size=14, color=DARK, space=2)
    for i, entry in enumerate(right):
        tb(s, 6.83, 1.40 + i * 0.94, 5.95, 0.92, entry, size=14, color=DARK, space=2)
    return s


def slide_thanks(prs):
    s = new_slide(prs, "Thank You", "")
    head = s.shapes.title
    head.left, head.width = Inches(0.55), Inches(12.23)   # the closing layout is offset
    head.top, head.height = Inches(0.16), Inches(1.34)     # room for the 36 pt title
    for para in head.text_frame.paragraphs:
        for run in para.runs:
            run.font.size = Pt(36)
    ctb(s, 2.30, 11.0, "Questions welcome", size=24, bold=True, color=HEAD, h=0.60)
    ctb(s, 3.10, 11.0,
        "The report, this deck and the revision notes are in the repository; "
        "every number is reproducible from the scripts.",
        size=MIN_PT, color=DARK, h=0.90)
    band(s, 0.55, 4.60, 12.23, 1.00,
         "TwinAPU — digital twin of a reciprocating air compressor\n"
         "Gaurav Upadhyay · Rudraksh Pratap Singh · Adarsh Singh · Shanky Malewar · " + DATE)
    return s


BUILDERS = [slide_cover, slide_numbers, slide_problem, slide_data, slide_architecture,
            slide_physics, slide_accuracy, slide_health, slide_cost, slide_transfer,
            slide_conclusions, slide_refs, slide_thanks]


# --------------------------------------------------------------------------- main
def rename_and_date(prs) -> None:
    """Fix the co-supervisor's name and the date on an existing deck."""
    for slide in prs.slides:
        for sh in slide.shapes:
            if not sh.has_text_frame:
                continue
            for para in sh.text_frame.paragraphs:
                for run in para.runs:
                    if OLD_NAME in run.text:
                        run.text = run.text.replace(OLD_NAME, NEW_NAME)
    set_date(prs, DATE)


def main() -> None:
    prs = Presentation(str(BASE))
    drop_all(prs)
    for build in BUILDERS:
        build(prs)
    polish(prs)
    set_date(prs, DATE)
    prs.save(str(OUT))

    for path in (ROOT / "GROUP_5_revised.pptx", ROOT / "GROUP_5_concise.pptx"):
        old = Presentation(str(path))
        rename_and_date(old)
        old.save(str(path))

    print(f"{OUT.name}: {len(prs.slides)} slides, date {DATE}")
    for i, slide in enumerate(prs.slides, 1):
        head = slide.shapes.title
        print(f"  {i:2d}  {head.text.strip()[:70] if head is not None else '—'}")
    print("stamped date and co-supervisor on GROUP_5_revised.pptx and GROUP_5_concise.pptx")


if __name__ == "__main__":
    main()
