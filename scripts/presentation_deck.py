"""
presentation_deck.py -- build the 10-slide deck for the 10-minute viva.

The final talk is short: ten minutes including questions, so the deck has ten
content slides and no cover, no closing slide and no reference list. Slide 1
carries the title, the team, the supervisors and the date, so the audience is
introduced without spending a page on it.

The ten content slides are these, counted from the cover:

  cover     title, team, supervisors, crest and date (not counted)
  slide  1  motivation and introduction
  slide  2  methodology and project workflow
  slide  3  literature review — eight papers
  slide  4  research gap and objectives
  slide  5  progress overview — work completed
  slide  6  dataset and data preparation
  slide  7  digital twin model architecture
  slide  8  governing physics equations
  slide  9  validation of the twin
  slide 10  transfer to a second compressor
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
from extend_deck import (ACCENT, DARK, HEAD, MIN_PT, MUTED, badge, band, bullets,  # noqa: E402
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


def slide_motivation(prs):
    s = new_slide(prs, "Motivation and Introduction",
                  "Why a compressor twin is needed, and what a digital twin is.")
    # left: the critical problems
    panel(s, 0.55, 1.44, 6.00, 2.30)
    tb(s, 0.80, 1.56, 5.55, 0.34, "Critical problems in compressor operation", size=MIN_PT,
       bold=True, color=HEAD)
    rule(s, 0.80, 1.92, 5.55)
    bullets(s, 0.80, 2.04, 5.55, [
        ("Surge & instability", "pressure fluctuations and flow reversal [4]"),
        ("Rotational stall", "unstable flow at low-flow conditions [4]"),
        ("Component damage", "vibration harms impellers and bearings [5]"),
    ], gap=0.06)
    tb(s, 0.80, 3.34, 5.55, 0.34, "Notable past accidents", size=MIN_PT, bold=True, color=HEAD)
    bullets(s, 0.80, 3.68, 5.55, [
        ("Ghaziabad factory", "compressor blast, two workers killed"),
        ("Vizag steel plant", "1,600 °C liquid steel, 8 dead"),
        ("Vedanta power plant", "boiler tube blast, 16 dead, 19 injured"),
    ], gap=0.04)
    # right: definition and growth
    panel(s, 6.78, 1.44, 6.00, 2.30)
    tb(s, 7.03, 1.56, 5.55, 0.34, "What is a digital twin?", size=MIN_PT, bold=True, color=HEAD)
    rule(s, 7.03, 1.92, 5.55)
    tb(s, 7.03, 2.04, 5.55, 0.90,
       "A virtual replica of a physical system that uses real-time data to monitor, predict "
       "and optimise its performance.", size=MIN_PT, color=DARK)
    tb(s, 7.03, 3.00, 5.55, 0.34, "Growth perspective", size=MIN_PT, bold=True, color=HEAD)
    tb(s, 7.03, 3.34, 5.55, 0.34,
       "2024: USD 14.7 B  ·  2025: USD 21.5 B  ·  2032: USD 395.5 B", size=MIN_PT,
       color=DARK)
    band(s, 0.55, 3.92, 12.23, 0.74,
         "Sources: [4] Su & Chen (2025); [5] Kumar (2025); incident captions from press "
         "reports; growth from P&S Intelligence.")
    return s


def slide_methodology(prs):
    s = new_slide(prs, "Methodology and Project Workflow",
                  "A staged workflow to achieve the objectives and validate each output before "
                  "moving forward.")
    steps = [("1", "Define system & signals",
              "Select compressor boundary; identify pressure, temperature, flow and "
              "vibration/speed signals."),
             ("2", "Acquire & prepare data",
              "Collect sensor data; clean missing/noisy values, synchronise timestamps, label "
              "normal/abnormal."),
             ("3", "Build a baseline model",
              "Implement a simple physics-based or semi-mechanistic baseline and compare "
              "suitable surrogate/data-driven models."),
             ("4", "Validate & detect anomalies",
              "Compare predictions with measured values using MAE/RMSE/R²; inspect residuals "
              "and develop an abnormal-state warning."),
             ("5", "Digital-twin monitoring",
              "Connect data, model predictions and operating indicators in a repeatable "
              "monitoring pipeline/dashboard."),
             ("6", "What-if & impact estimates",
              "Compare validated baseline with feasible operating scenarios; estimate "
              "energy/emissions with assumptions stated.")]
    for i, (num, head, body) in enumerate(steps):
        x = 0.55 + (i % 3) * 4.14
        y = 1.44 + (i // 3) * 2.06
        panel(s, x, y, 3.95, 2.00)
        badge(s, x + 0.22, y + 0.18, num, 0.42)
        tb(s, x + 0.78, y + 0.20, 3.00, 0.34, head, size=MIN_PT, bold=True, color=HEAD)
        tb(s, x + 0.22, y + 0.68, 3.55, 1.20, body, size=MIN_PT, color=DARK)
    band(s, 0.55, 5.66, 12.23, 0.74,
         "Validation gates: data quality → model fidelity → anomaly performance → credible "
         "what-if estimates. Energy/GHG savings are reported only if supported.")
    return s


def slide_literature(prs):
    s = new_slide(prs, "Literature Review — Digital Twins and Surrogate Models",
                  "Eight recent papers: twins and surrogate models [1]–[4]; monitoring, health "
                  "and energy [5]–[8]. Only [4] recognises abnormal states; none reports the "
                  "data a second machine needs.")
    rows = [["Ref", "Author(s)", "Paper / contribution", "Reported result"],
            ["[1]", "Y. Lu, Y. Li, G. Fu et al.",
             "Physics-informed LSTM surrogate for a reciprocating-compressor twin",
             "Average R² 0.98 on the twin"],
            ["[2]", "Q. Yang, H. Wang, C. Yang et al.",
             "Surrogate models and optimisers built from a compressor twin",
             "Hybrid surrogate beats each single model"],
            ["[3]", "A. Serena, L. E. Bakken",
             "Compressor–system twin over a wide range of flow",
             "Predicts behaviour away from design point"],
            ["[4]", "Y. Su, X. Chen",
             "Series-compressor twin with STFT-CNN surge recognition",
             "Pressure errors 1.9 % and 0.7 %"],
            ["[5]", "A. Kumar",
             "Research overview of compressor condition monitoring",
             "Continuous learning for model adaptation"],
            ["[6]", "P. Hujare, Y. Sanap et al.",
             "Data-driven machine learning for compressor performance",
             "Verifies PV and efficiency models"],
            ["[7]", "M. Sikibi, T. J. Kunene, L. Tartibu",
             "Cognitive twin with reinforcement learning for energy",
             "Lower energy in a simulated plant"],
            ["[8]", "D. Hou, Z. Yang, X. Wang",
             "Stacking-ensemble health assessment of a compressor",
             "Health index from measured signals"]]
    table(s, 0.55, 1.44, [0.70, 2.70, 5.55, 3.28], rows, head_h=0.44, row_h=0.74)
    return s


def slide_gap(prs):
    s = new_slide(prs, "Research Gap and Objectives",
                  "Four gaps follow from the reviewed work; four objectives answer them in order.")
    panel(s, 0.55, 1.44, 6.00, 4.30)
    tb(s, 0.80, 1.56, 5.55, 0.34, "Gaps in the reviewed work", size=MIN_PT, bold=True,
       color=HEAD)
    rule(s, 0.80, 1.92, 5.55)
    bullets(s, 0.80, 2.04, 5.55, [
        ("No data budget", "accuracy stated, the data budget is not [1]–[4]"),
        ("No cross-machine test", "tuned and scored only on its own unit [3], [4]"),
        ("No shared baseline", "gain over physics-only is rarely reported"),
        ("Validation in parts", "health, energy, accuracy studied apart [5]–[8]"),
    ], gap=0.16, numbered=True)
    panel(s, 6.78, 1.44, 6.00, 4.30)
    tb(s, 7.03, 1.56, 5.55, 0.34, "Objectives of this project", size=MIN_PT, bold=True,
       color=HEAD)
    rule(s, 7.03, 1.92, 5.55)
    bullets(s, 7.03, 2.04, 5.55, [
        ("Build the data pipeline", "1.52 M samples into 5-minute windows"),
        ("Calibrate a physics baseline", "clearance, isentropic work, 3-state blend"),
        ("Add and test learning", "residual on physics, vs physics-only and ML"),
        ("Validate and transfer", "held-out months, leaks, a second machine"),
    ], gap=0.16, numbered=True)
    band(s, 0.55, 5.92, 12.23, 0.78,
         "Answer: one pipeline — calibrated physics → learned correction → held-out "
         "validation → transfer.")
    return s


def slide_progress(prs):
    s = new_slide(prs, "Progress Overview — Work Completed So Far",
                  "Five work packages, each closed only after its validation gate was met.")
    rows = [["Work package", "What was done", "Result"],
            ["1 · Data pipeline", "1.52 M rows at 10 s cleaned into 5-minute windows",
             "50,782 windows"],
            ["2 · Physics baseline", "clearance, isentropic work, 3-state blend; calibrated on February",
             "MAE 0.260 A"],
            ["3 · Hybrid model", "gradient-boosted residual on the physics estimate",
             "0.054 A · R² 0.986"],
            ["4 · Health index", "four indicators checked on the four reported leaks",
             "11.6–14 days lead"],
            ["5 · Cost & dashboard", "cost model, API and single-file offline build",
             "$825/yr · 1.03 kW"]]
    table(s, 0.55, 1.50, [2.95, 6.80, 2.48], rows, head_h=0.48, row_h=0.78)
    return s


def slide_dataset(prs):
    s = new_slide(prs, "Dataset and Data Preparation",
                  "MetroPT-3: 1.52 M real samples at 10 s from a metro train's air-production "
                  "unit [9]; one labelled window, one feature set.")
    rows = [["Signal", "Channel", "Unit", "Range", "Used for"],
            ["Discharge pressure", "TP2", "bar(g)", "6 – 11", "pressure ratio"],
            ["Receiver pressure", "Reservoirs", "bar", "7 – 11", "mass balance"],
            ["Motor current", "Motor_current", "A", "0 – 8.5", "target, energy"],
            ["Oil temperature", "Oil_temperature", "°C", "45 – 75", "thermal model"],
            ["Load state", "DV_electric", "0 / 1", "—", "3-state blend"],
            ["Pressure switch", "Pressure_switch", "0 / 1", "—", "unload detection"],
            ["Air pulses", "Caudal_impulses", "count", "—", "flow proxy"]]
    table(s, 0.55, 1.44, [2.30, 1.85, 1.00, 1.10, 2.40], rows, head_h=0.40, row_h=0.46)
    # data prep steps
    steps = [("1", "Raw acquisition", "1.52 M rows, 15 channels, 10 s, Feb–Sep 2020"),
             ("2", "Clean & gate", "drop frozen rows, clip ranges, add ambient"),
             ("3", "Window & label", "aggregate to 5 min; tag the four reported leaks"),
             ("4", "Feature build", "statistics plus the receiver-decay signature")]
    y0 = 1.44 + 0.40 + 7 * 0.46 + 0.18
    for i, (num, head, body) in enumerate(steps):
        x = 0.55 + i * 3.12
        panel(s, x, y0, 2.96, 1.32)
        badge(s, x + 0.20, y0 + 0.14, num, 0.34)
        tb(s, x + 0.66, y0 + 0.16, 2.16, 0.32, head, size=MIN_PT, bold=True, color=HEAD)
        tb(s, x + 0.16, y0 + 0.56, 2.68, 0.70, body, size=MIN_PT, color=DARK)
    band(s, 0.55, 6.56, 12.23, 0.58,
         "Why 5-minute windows: the source is a 10 s SCADA log, not 1 kHz vibration. Five "
         "minutes is the honest resolution; nothing is up-sampled.")
    return s


def slide_architecture(prs):
    s = new_slide(prs, "Digital Twin Model Architecture",
                  "One window, one physics model, one correction model — fused into the health "
                  "decision.")
    band(s, 0.55, 1.42, 12.23, 0.50, "Input: one 5-minute window → 17 sensor-derived features")
    branches = [("Branch A — Physics",
                 "Clearance ηv, isentropic work, loss chain.\nOutput: Iphys, Pphys, T2."),
                ("Branch B — Calibration",
                 "Gain fitted on loaded February windows:\ngain = 0.7833 (motor, drive, PF)."),
                ("Branch C — Residual ML",
                 "400 trees, depth 5, 17 features.\nLearns y − physics: 0.054 A left.")]
    for i, (head, body) in enumerate(branches):
        x = 0.55 + i * 4.14
        panel(s, x, 2.06, 3.95, 1.62)
        tb(s, x + 0.24, 2.20, 3.45, 0.34, head, size=MIN_PT, bold=True, color=HEAD)
        tb(s, x + 0.24, 2.58, 3.45, 1.02, body, size=MIN_PT, color=DARK)
    for i, text in enumerate([
            "Fusion —  Itwin = Iphysics + residual(X, Iphys);  |Imeas − Itwin| feeds health.",
            "Decision —  H = 100 · exp(−0.45 · Σ wi zi)  over leak, duty, thermal and electrical terms.",
            "Serving —  FastAPI · /api/overview · /timeseries · /maintenance · /cost · /simulate → dashboard."]):
        y = 3.86 + i * 0.60
        rule(s, 0.55, y - 0.06, 12.23, 0.012)
        tb(s, 0.55, y, 12.23, 0.42, text, size=MIN_PT, color=DARK)
    band(s, 0.55, 5.84, 12.23, 0.66,
         "Physics supplies consistency, calibration removes the nameplate offset, the tree "
         "learns the rest.")
    return s


def slide_physics(prs):
    s = new_slide(prs, "Governing Physics Equations",
                  "Every relation below is a function in physics.py and constrains the twin.")
    cards = [("Pressure ratio", "r = (pdis + 1.013) / 1.013", "gauge to absolute"),
             ("Volumetric efficiency", "ηv = 1 − C·(r^{1/n} − 1)", "clearance re-expansion"),
             ("Mass flow", "ṁ = ηv·Vd·N/60·ρ1", "swept volume 0.45 L"),
             ("Specific work", "ws = k/(k−1)·R·T1·(r^{(k−1)/k} − 1)", "isentropic reference"),
             ("Power and current", "P = ṁ·ws / ηchain\nI = P·1000/(√3·V·PF)", "drive and motor"),
             ("Three-state blend", "I = lf·IL + (rf − lf)·IU + (1 − rf)·Ioff", "loaded, idling, stopped")]
    for i, (head, formula, note) in enumerate(cards):
        x = 0.55 + (i % 3) * 4.14
        y = 1.44 + (i // 3) * 1.86
        panel(s, x, y, 3.95, 1.66)
        tb(s, x + 0.22, y + 0.12, 3.45, 0.32, head, size=MIN_PT, bold=True, color=HEAD)
        rule(s, x + 0.22, y + 0.48, 3.45, 0.012)
        tb(s, x + 0.22, y + 0.56, 3.55, 0.74, formula, size=16, color=DARK, italic=True)
        tb(s, x + 0.22, y + 1.30, 3.45, 0.30, note, size=MIN_PT, color=MUTED)
    tb(s, 0.55, 5.24, 12.23, 0.62,
       "T2 = T1·r^{(n−1)/n}   ·   C·dT/dt = Qgen − UA·(T − Tamb)   ·   "
       "ṁleak = Cd·A·√(k·p·ρ)", size=MIN_PT, color=DARK, italic=True)
    tb(s, 0.55, 5.94, 12.23, 0.34,
       "Health index  H = 100·exp(−0.45·Σ wi zi)   ·   ηchain = ηind·ηmech·ηmotor·ηdrive",
       size=MIN_PT, color=DARK, italic=True)
    band(s, 0.55, 6.34, 12.23, 0.60,
         "Only three constants are calibrated: the electrical gain 0.7833 and the oil time "
         "constant and heat gain. Everything else keeps its nameplate value.")
    return s


def slide_validation(prs):
    s = new_slide(prs, "Validation of the Twin",
                  "Out-of-sample accuracy and detection on the four reported leaks.")
    rows = [["Model", "MAE", "RMSE", "R²"],
            ["Physics — current", "0.260 A", "0.394", "0.959"],
            ["ML only — current", "0.326 A", "0.863", "0.802"],
            ["Physics + ML — current", "0.054 A", "0.233", "0.986"],
            ["Physics — oil", "26.5 °C", "27.1", "−19.1"],
            ["ML only — oil", "9.8 °C", "11.2", "−2.4"],
            ["Physics + ML — oil", "4.1 °C", "5.5", "0.18"]]
    table(s, 0.55, 1.44, [2.75, 1.25, 1.05, 1.05], rows, head_h=0.44, row_h=0.54)
    panel(s, 6.10, 1.44, 6.68, 3.36, bar=False)
    for i, (head, body) in enumerate([
            ("Health validation", "93.7 healthy mean · 0 % false alarms · 95.1 % of fault windows · 11.6–14 days lead"),
            ("Cost validation", "1.03 kW modelled vs 1.03 kW measured · $825/yr · a leak adds 66 % energy"),
            ("Hybrid, physics-only, ML-only", "0.26 / 0.33 / 0.054 A on current; oil 26.5 / 9.8 / 4.1 °C")]):
        y = 1.60 + i * 1.06
        tb(s, 6.32, y, 6.25, 0.32, head, size=MIN_PT, bold=True, color=HEAD)
        rule(s, 6.32, y + 0.34, 6.25, 0.012)
        tb(s, 6.32, y + 0.42, 6.25, 0.60, body, size=MIN_PT, color=DARK)
    img(s, "model_compare.png", 0.55, 4.00, 5.40)
    band(s, 0.55, 5.60, 12.23, 0.92,
         "Honest gaps: the oil loop cannot extrapolate seasons from one month; only four labelled "
         "events exist; voltage and power factor are nameplate assumptions.\n"
         "Hybrid beats physics by 79 % and pure ML by 83 % on motor current; oil error is 4.1 °C.")
    return s


def slide_transfer(prs):
    s = new_slide(prs, "Transfer to a Second Compressor",
                  "MetroPT-2: a different train, a different unit, 23,504 windows. Equal model "
                  "capacity, 15 paired replications.")
    img(s, "transfer_curve.png", 0.55, 1.40, 7.55)
    bullets(s, 8.25, 1.44, 4.55, [
        ("Zero-shot — 1.20 A", "17 % better than physics"),
        ("Half a day — 0.299 A", "vs 0.340 A scratch · p = 0.015"),
        ("Three days — 0.184 A", "vs 0.201 A · p = 0.002"),
        ("One week — 0.145 vs 0.149 A", "no difference, p = 0.23"),
    ], gap=0.10)
    band(s, 0.55, 5.00, 12.23, 1.26,
         "Dataset II: a different air-production unit on a different train; 8 analogue channels; "
         "18 % loaded. Approach: keep the physical core, re-learn only the machine-specific "
         "correction, adapt with 0.5–14 days of normal running.\n"
         "The gain is on the working machine, not the whole record: the target is 82 % stopped "
         "or idle, and there scratch wins at one and two days. 35–40 % less commissioning data.")
    tb(s, 0.55, 6.30, 12.23, 0.86,
       "Challenges solved: missing channels modelled; oil offset 72 h; 5-minute windows; "
       "xlsxwriter streaming; TP2 > 5 bar gate; day-interleaved folds; residual fine-tune. "
       "Delivered: FastAPI, dashboard, 50,782-row export, model card, 2 MB offline build. "
       "Next: mount and log 4–6 signals, zero-shot twin, commission 0.5–3 days, add voltage "
       "and flow.", size=MIN_PT, color=MUTED, italic=True)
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


BUILDERS = [slide_cover, slide_motivation, slide_methodology, slide_literature, slide_gap,
            slide_progress, slide_dataset, slide_architecture, slide_physics,
            slide_validation, slide_transfer, slide_refs, slide_thanks]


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
