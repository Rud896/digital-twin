"""
extend_deck.py -- rebuild the analysis half of GROUP_5_revised.pptx.

Slides 1-4 and 9 (title, motivation, introduction, workflow) are the deck the group
already has and are never re-authored. Everything else is generated here in that same
visual language: white panels, 0.75 pt blue-grey outlines, a 3 pt #1581AF rule on the
left, no filled banners and Times New Roman at 16 pt.

What this pass changes
  * slide 1   co-supervisor added
  * slide 2   numbered citations on the problem statements
  * slides 2-8  literature review as a six-column table, research gap and objectives as
                short ordered points, numbered to the reference list
  * slides 10-15  re-authored in the plain style (they still carried filled blue headers)
  * one challenges slide instead of two, so the deck is 28 slides instead of 29
  * references numbered [1]-[12] in IEEE style, matching every in-text citation

Run:  .venv/bin/python scripts/extend_deck.py
Check: .venv/bin/python scripts/preview_deck.py
"""
from __future__ import annotations

import math
import pathlib
import sys

from PIL import Image
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE, PP_PLACEHOLDER
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from update_deck import (ACCENT, DARK, FONT, HEAD, LINE, MIN_PT, MUTED, WHITE,  # noqa: E402
                         clear, emit, rect, shape_text, tb)

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "GROUP_5_revised.pptx"
FIG = ROOT / "artifacts" / "deck"
SHOT = ROOT / "artifacts"
DATE = "04-12-2026"          # deck date, dd-mm-yyyy like the template
# the base holds only the slides that are kept: 1-4, the workflow slide and the closing
# slide, renumbered slide1..slide6 so that python-pptx's positional part naming
# (slide = len(sldIdLst) + 1) cannot collide with a part name already in the package
BASE = FIG / "base6.pptx"


# --------------------------------------------------------------------------- helpers
def img(slide, name, x, y, w):
    """Place a figure by width; its own aspect ratio sets the height."""
    path = FIG / name
    with Image.open(path) as im:
        h = w * im.height / im.width
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    return y + h


def shot(slide, name, x, y, w):
    path = SHOT / name
    with Image.open(path) as im:
        h = w * im.height / im.width
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    rect(slide, x, y, w, h, fill=None, line=LINE)
    return y + h


def rule(slide, x, y, w, h=0.02):
    """A thin accent rule -- the deck's only decorative element."""
    return rect(slide, x, y, w, h, fill=ACCENT)


def panel(slide, x, y, w, h, bar=True, rounded=False):
    """White panel with the template's hairline outline and 3 pt left accent rule."""
    shp = rect(slide, x, y, w, h, fill=WHITE, line=LINE, rounded=rounded,
               radius=0.06 if rounded else None)
    if bar:
        rect(slide, x, y, 0.045, h, fill=ACCENT)
    return shp


def badge(slide, x, y, text, size=0.42):
    shp = rect(slide, x, y, size, size, fill=ACCENT, rounded=True, radius=0.16)
    shape_text(shp, text, size=MIN_PT, bold=True, color=WHITE, align=PP_ALIGN.CENTER, pad=0)
    return shp


def bullets(slide, x, y, w, items, gap=0.10, numbered=False):
    """Points with a bold lead-in and a short body, no boxes."""
    for i, (head, body) in enumerate(items):
        mark = f"{i + 1}." if numbered else "•"
        tb(slide, x, y, 0.34, 0.32, mark, size=MIN_PT, bold=True, color=ACCENT)
        tb(slide, x + 0.34, y - 0.03, w - 0.34, 0.34, head, size=MIN_PT, bold=True, color=HEAD)
        if body:
            per_line = max(20, int((w - 0.34) / 0.095))
            lines = max(1, math.ceil(len(body) / per_line))
            tb(slide, x + 0.34, y + 0.30, w - 0.34, 0.30 * lines + 0.06, body,
               size=MIN_PT, color=DARK)
            y += 0.33 + 0.29 * lines
        else:
            y += 0.42
        y += gap
    return y


def table(slide, x, y, widths, rows, head_h=0.48, row_h=0.56, size=MIN_PT, bold_first=True):
    """Plain table: white cells, accent-ruled header, hairline row separators."""
    total = sum(widths)
    cx = x
    for i, w in enumerate(widths):
        shape_text(rect(slide, cx, y, w, head_h, fill=WHITE, line=None), rows[0][i],
                   size=size, bold=True, color=HEAD, pad=0.10)
        cx += w
    rule(slide, x, y + head_h - 0.03, total, 0.03)
    for ri, row in enumerate(rows[1:]):
        cy = y + head_h + ri * row_h
        cx = x
        for ci, w in enumerate(widths):
            shape_text(rect(slide, cx, cy, w, row_h, fill=WHITE, line=None), row[ci],
                       size=size, bold=(ci == 0 and bold_first), color=DARK, pad=0.10)
            cx += w
        line = rect(slide, x, cy + row_h - 0.01, total, 0.01, fill=LINE)
        line.name = "Row rule"
    return y + head_h + len(rows[1:]) * row_h


def band(slide, x, y, w, h, text, size=MIN_PT, accent=True):
    """Quiet call-out: no fill, only the left accent rule and the text."""
    shp = rect(slide, x, y, w, h, fill=WHITE, line=None)
    if accent:
        rect(slide, x, y + 0.02, 0.045, h - 0.04, fill=ACCENT)
    tf = shp.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = Inches(0.24)
    tf.margin_right = Inches(0.14)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, chunk in enumerate(str(text).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_after = Pt(2)
        emit(p, chunk, size, False, DARK)
    return shp


def stat(slide, x, y, w, big, small):
    panel(slide, x, y, w, 1.00, bar=False)
    rect(slide, x, y, w, 0.03, fill=ACCENT)
    tb(slide, x + 0.22, y + 0.12, w - 0.40, 0.40, big, size=20, bold=True, color=ACCENT)
    tb(slide, x + 0.22, y + 0.52, w - 0.40, 0.42, small, size=MIN_PT, color=DARK)


def place(shape, x, y, w, h):
    shape.left, shape.top = Inches(x), Inches(y)
    shape.width, shape.height = Inches(w), Inches(h)


def chrome(s) -> None:
    """Add the date and slide-number placeholders the template slides carry."""
    have = {sh.placeholder_format.idx for sh in s.shapes if sh.is_placeholder}
    for ph in s.slide_layout.placeholders:
        kind = ph.placeholder_format.type
        if kind not in (PP_PLACEHOLDER.DATE, PP_PLACEHOLDER.SLIDE_NUMBER):
            continue
        if ph.placeholder_format.idx in have:
            continue
        seen = {sh.shape_id for sh in s.shapes}
        s.shapes.clone_placeholder(ph)          # returns None; pick the new shape up below
        for sh in [x for x in s.shapes if x.shape_id not in seen]:
            if kind == PP_PLACEHOLDER.DATE:
                place(sh, 0.011, 7.13, 3.00, 0.30)
            else:
                place(sh, 10.138, 7.207, 3.00, 0.26)


def new_slide(prs, heading, subtitle):
    s = prs.slides.add_slide(prs.slide_layouts[1])
    clear(s)
    chrome(s)
    s.shapes.title.text = heading
    para = s.shapes.title.text_frame.paragraphs[0]
    para.alignment = PP_ALIGN.CENTER
    for run in para.runs:
        run.font.name = FONT
    tb(s, 0.55, 0.88, 12.23, 0.60, subtitle, size=MIN_PT, color=HEAD)
    return s


def set_date(prs, date=DATE) -> None:
    """Date every slide with one string, at 16 pt Times New Roman like the body text."""
    for slide in prs.slides:
        for sh in slide.shapes:
            if not (sh.is_placeholder and sh.placeholder_format.type == PP_PLACEHOLDER.DATE):
                continue
            place(sh, 0.011, 7.13, 3.00, 0.30)
            tf = sh.text_frame
            tf.word_wrap = False
            tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
            tf.clear()          # also removes a date *field*, which is not a run
            run = tf.paragraphs[0].add_run()
            run.text = date
            run.font.name = FONT
            run.font.size = Pt(MIN_PT)


def number_slides(prs) -> None:
    for i, slide in enumerate(prs.slides, 1):
        for sh in slide.shapes:
            if not (sh.is_placeholder and sh.placeholder_format.type == PP_PLACEHOLDER.SLIDE_NUMBER):
                continue
            para = sh.text_frame.paragraphs[0]
            runs = list(para.runs)
            if runs:
                runs[0].text = str(i)
            else:
                run = para.add_run()
                run.text = str(i)
                run.font.name = "Georgia"
                run.font.size = Pt(9)
                run.font.color.rgb = WHITE


def fix_closing(prs) -> None:
    """The closing slide still carries the theme's Cambria title and eight empty subtitle
    paragraphs; bring it onto the deck's type and remove the empty placeholder."""
    for slide in prs.slides:
        head = slide.shapes.title
        if head is None or head.text.strip() != "Thank You":
            continue
        for sh in list(slide.shapes):
            if sh.is_placeholder and sh.placeholder_format.type == PP_PLACEHOLDER.SUBTITLE:
                sh._element.getparent().remove(sh._element)
        for para in head.text_frame.paragraphs:
            para.alignment = PP_ALIGN.CENTER
            for run in para.runs:
                run.font.name = FONT
                run.font.size = Pt(36)
        for sh in slide.shapes:
            if sh.is_placeholder and sh.placeholder_format.type == PP_PLACEHOLDER.SLIDE_NUMBER:
                place(sh, 10.138, 7.207, 3.00, 0.26)
                for para in sh.text_frame.paragraphs:
                    for run in para.runs:
                        run.font.name = "Georgia"     # the 9 pt white number of every slide
                        run.font.size = Pt(9)
                        run.font.color.rgb = WHITE


def polish(prs) -> None:
    fix_closing(prs)
    set_date(prs)
    number_slides(prs)


# --------------------------------------------------------------------------- edits to the kept slides
def add_cosupervisor(slide) -> None:
    """Slide 1: Gunjan is added as co-supervisor beside Dr. Preeti Gulia."""
    for sh in slide.shapes:
        if not (sh.has_text_frame and "Preeti Gulia" in sh.text_frame.text):
            continue
        place(sh, 2.40, 5.30, 8.30, 1.70)
        tf = sh.text_frame
        tf.word_wrap = True
        tf.auto_size = MSO_AUTO_SIZE.NONE
        tf.clear()
        lines = [("Dr. Preeti Gulia — Supervisor", True),
                 ("Gunjan — Co-Supervisor", True),
                 ("Assistant Professor", False),
                 ("Malaviya National Institute of Technology, Jaipur", False)]
        for i, (text, bold) in enumerate(lines):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.CENTER
            p.space_after = Pt(0)
            run = p.add_run()
            run.text = text
            run.font.name = FONT
            run.font.size = Pt(20)
            run.font.bold = bold


def fix_intro(slide) -> None:
    """Slide 3: the definition wrapped to two lines inside a 0.40 in box and ran into the
    diagram placeholder below it. At 16 pt -- the deck's body size -- it holds one line."""
    for sh in slide.shapes:
        if not (sh.has_text_frame and sh.text_frame.text.startswith("A virtual replica")):
            continue
        place(sh, 0.44, 1.74, 11.80, 0.40)
        tf = sh.text_frame
        tf.word_wrap = True
        tf.auto_size = MSO_AUTO_SIZE.NONE
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        for para in tf.paragraphs:
            for run in para.runs:
                run.font.name = FONT
                run.font.size = Pt(MIN_PT)


def add_motivation_cites(slide) -> None:
    """Slide 2: number the three problem statements to the reference list and add the
    source line. The incident captions are photographs from press reports."""
    lines = [("Surge", "Surge & instability — pressure fluctuations and flow reversal [4]."),
             ("Rotational Stall", "Rotational stall — unstable flow at low-flow conditions (Fig 1) [4]."),
             ("Component Damage", "Component damage — vibration harms impellers, bearings (Fig 2) [5].")]
    y = 1.88
    for lead, text in lines:
        for sh in slide.shapes:
            if sh.has_text_frame and sh.text_frame.text.startswith(lead):
                place(sh, 0.58, y, 8.30, 0.40)
                tf = sh.text_frame
                tf.word_wrap = True
                tf.auto_size = MSO_AUTO_SIZE.NONE
                tf.clear()
                emit(tf.paragraphs[0], text, 18, True, DARK)
        y += 0.56
    src = ("Sources: [4] Su & Chen (2025); [5] Kumar (2025); incident captions from press reports.")
    box = tb(slide, 3.30, 7.02, 6.30, 0.38, src, size=11, color=MUTED, italic=True)
    box.name = "Citation sources"


# --------------------------------------------------------------------------- kept-slide index
def slide_lit_a(prs):
    s = new_slide(prs, "Literature Review — Digital Twins and Surrogate Models",
                  "Peer-reviewed work on compressor twins, surrogates and optimisation; numbering matches the reference list.")
    rows = [["Sr. No.", "Author(s)", "Journal", "Year", "Paper title", "Contribution"],
            ["[1]", "Y. Lu, Y. Li, G. Fu et al.", "Applied Soft Computing", "2024",
             "The physical information LSTM surrogate model for establishing a digital twin model of reciprocating air compressors",
             "Physics-informed LSTM surrogate; average R² 0.98 on a reciprocating-compressor twin."],
            ["[2]", "Q. Yang, H. Wang, C. Yang et al.", "Journal of Engineering Research", "2025",
             "Research on surrogate models and optimization algorithms of compressor characteristic based on digital twins",
             "Benchmarks surrogate models with optimisers; the hybrid surrogate beats each single model."],
            ["[3]", "A. Serena, L. E. Bakken", "Chemical Engineering Transactions", "2025",
             "A compressor–system digital twin for performance prediction under a wide range of flow and operating conditions",
             "A coupled compressor–system twin predicts performance away from the design point."],
            ["[4]", "Y. Su, X. Chen", "Digital Engineering", "2025",
             "Real-time simulation and abnormal condition recognition of series compressor system based on digital twin",
             "MDSG twin with STFT-CNN surge recognition; pressure errors 1.9 % and 0.7 %."]]
    table(s, 0.55, 1.44, [0.92, 2.18, 2.15, 0.70, 3.15, 3.13], rows, head_h=0.50, row_h=1.26)


def slide_lit_b(prs):
    s = new_slide(prs, "Literature Review — Monitoring, Health and Energy",
                  "Condition monitoring, health assessment and energy optimisation reported for air compressors.")
    rows = [["Sr. No.", "Author(s)", "Journal", "Year", "Paper title", "Contribution"],
            ["[5]", "A. Kumar", "Expert Systems with Applications", "2025",
             "Research overview and prospect in condition monitoring of compressors",
             "Review of compressor monitoring; proposes continuous learning for model adaptation."],
            ["[6]", "P. Hujare, Y. Sanap, P. Ingle et al.", "Journal of Engineering and Applied Science", "2025",
             "Analysis of compressor performance using data-driven machine learning techniques",
             "Machine learning verifies single- and multistage compressor PV and efficiency models."],
            ["[7]", "M. Sikibi, T. J. Kunene, L. Tartibu", "Technologies", "2025",
             "AI-driven cognitive digital twin for optimizing energy efficiency in industrial air compressors",
             "Reinforcement learning on a digital twin reduces compressor energy in a simulated plant."],
            ["[8]", "D. Hou, Z. Yang, X. Wang", "Journal of Mechanical Science and Technology", "2025",
             "Health state assessment of air compressor based on stacking ensemble learning",
             "Stacking-ensemble health index built from measured compressor signals."]]
    table(s, 0.55, 1.44, [0.92, 2.18, 2.15, 0.70, 3.15, 3.13], rows, head_h=0.50, row_h=1.12)
    band(s, 0.55, 6.42, 12.23, 0.58,
         "Only [4] reports abnormal-state recognition; none of [1]–[8] quantifies the data a second machine needs.")


def slide_gap(prs):
    s = new_slide(prs, "Research Gap",
                  "Four gaps follow from the reviewed work; each is addressed in this project.")
    bullets(s, 0.55, 1.50, 12.23, [
        ("No data budget is reported",
         "Published twins state their accuracy but not how many days of data a new machine needs [1]–[4]."),
        ("No cross-machine validation",
         "Each twin is tuned and tested on its own unit, so reuse on another compressor is unproven [3], [4]."),
        ("No shared baseline",
         "The gain over a physics-only model is rarely reported, which makes published comparisons unclear [1], [2]."),
        ("Health, energy and accuracy are validated apart",
         "Monitoring, health and cost are separate studies rather than one validated pipeline [5]–[8]."),
    ], gap=0.18, numbered=True)
    band(s, 0.55, 5.60, 12.23, 0.96,
         "This work answers them with one pipeline: calibrated physics baseline → learned correction →\n"
         "held-out validation → transfer to an unrelated machine, with the data budget measured.")


def slide_objectives(prs):
    s = new_slide(prs, "Objectives",
                  "Four objectives, listed in the order they are executed.")
    items = [("Build the data pipeline",
              "Turn 1.52 M MetroPT-3 samples into labelled 5-minute windows [9]."),
             ("Calibrate a physics baseline",
              "Clearance, isentropic work and the 3-state blend, fitted on loaded February data."),
             ("Add and test the learning layer",
              "Residual model on the physics estimate, compared with physics-only and ML-only [1], [2]."),
             ("Validate and transfer",
              "Held-out months, four labelled leaks and an unrelated MetroPT-2 unit [10].")]
    for i, (head, body) in enumerate(items):
        x = 0.55 + (i % 2) * 6.22
        y = 1.48 + (i // 2) * 2.10
        panel(s, x, y, 6.00, 1.88)
        badge(s, x + 0.26, y + 0.24, str(i + 1), 0.52)
        tb(s, x + 0.96, y + 0.26, 4.80, 0.46, head, size=MIN_PT, bold=True, color=HEAD)
        tb(s, x + 0.96, y + 0.78, 4.80, 0.94, body, size=MIN_PT, color=DARK)
    band(s, 0.55, 5.85, 12.23, 0.76,
         "Deliverable: an API and dashboard reporting current, oil temperature, health index and energy\n"
         "cost, with every assumption stated.")


def slide_progress(prs):
    s = new_slide(prs, "Progress Overview — Work Completed So Far",
                  "Five work packages, each closed only after its validation gate was met.")
    rows = [["Work package", "What was done", "Result"],
            ["1 · Data pipeline", "1.52 M rows at 10 s cleaned into 5-minute windows", "50,782 windows"],
            ["2 · Physics baseline", "Clearance, isentropic work, 3-state blend; calibrated on February", "MAE 0.260 A"],
            ["3 · Hybrid model", "Gradient-boosted residual on the physics estimate", "0.054 A · R² 0.986"],
            ["4 · Health index", "Four indicators checked on the four reported leaks", "11.6–14 days lead"],
            ["5 · Cost & dashboard", "Cost model, API and single-file offline build", "$825/yr · 1.03 kW"]]
    table(s, 0.55, 1.50, [2.95, 6.80, 2.48], rows, head_h=0.48, row_h=0.78)


def slide_dataset(prs):
    s = new_slide(prs, "Dataset — Compressor Operating Data",
                  "MetroPT-3: 1.52 M real samples at 10 s from a metro train's air-production unit [9].")
    rows = [["Signal", "Channel", "Unit", "Range", "Used for"],
            ["Discharge pressure", "TP2", "bar(g)", "6 – 11", "pressure ratio"],
            ["Receiver pressure", "Reservoirs", "bar", "7 – 11", "mass balance"],
            ["Motor current", "Motor_current", "A", "0 – 8.5", "target, energy"],
            ["Oil temperature", "Oil_temperature", "°C", "45 – 75", "thermal model"],
            ["Load state", "DV_electric", "0 / 1", "—", "3-state blend"],
            ["Pressure switch", "Pressure_switch", "0 / 1", "—", "unload detection"],
            ["Air pulses", "Caudal_impulses", "count", "—", "flow proxy"]]
    table(s, 0.55, 1.44, [3.10, 2.30, 1.10, 1.30, 4.43], rows, head_h=0.46, row_h=0.54)
    band(s, 0.55, 5.70, 12.23, 0.92,
         "Single-stage reciprocating machine: 400 V, 250 L receiver, 0.47 m³/min FAD at 9 bar(g).\n"
         "Not logged, therefore modelled: ambient air, suction pressure, voltage, power factor.")
    tb(s, 0.55, 6.72, 12.23, 0.34,
       "Source: MetroPT-3, UCI Machine Learning Repository id 791, CC BY 4.0 [9].",
       size=MIN_PT, color=MUTED, italic=True)


def slide_prep(prs):
    s = new_slide(prs, "Data Preparation & Feature Engineering",
                  "One labelled window, one feature set — 17 inputs plus the physical leak signature.")
    steps = [("1", "Raw acquisition", "1.52 M rows, 15 channels, 10 s, Feb–Sep 2020."),
             ("2", "Clean & gate", "Drop frozen rows, clip ranges, add seasonal ambient."),
             ("3", "Window & label", "Aggregate to 5 min; tag the four reported leaks."),
             ("4", "Feature build", "Statistics plus the receiver-decay signature.")]
    for i, (num, head, body) in enumerate(steps):
        x = 0.55 + i * 3.06
        panel(s, x, 1.46, 2.90, 1.52)
        badge(s, x + 0.30, 1.60, num, 0.40)
        tb(s, x + 0.82, 1.62, 1.92, 0.32, head, size=MIN_PT, bold=True, color=HEAD)
        tb(s, x + 0.22, 2.08, 2.50, 0.90, body, size=MIN_PT, color=DARK)
    bullets(s, 0.55, 3.22, 12.23, [
        ("Model inputs per window",
         "current mean, std, max · oil mean, min, max · receiver mean and min"),
        ("Load-corrected pressure",
         "discharge pressure read while loaded, never averaged across unload"),
        ("Duty and leak features",
         "load and run fraction · cycles per hour · 24-h duty · leak slope"),
        ("Time-based split",
         "February trains (7,135 windows), March–September tests (43,647)"),
    ], gap=0.02)
    band(s, 0.55, 5.86, 12.23, 0.90,
         "Why 5-minute windows: the source is a 10 s SCADA log, not 1 kHz vibration. Five minutes is the\n"
         "honest resolution of this data, and nothing is up-sampled to look more detailed than the log.")


def slide_architecture(prs):
    s = new_slide(prs, "Digital Twin Model Architecture",
                  "One window, one physics model, one correction model — fused into the health decision.")
    band(s, 0.55, 1.42, 12.23, 0.52, "Input: one 5-minute window → 17 sensor-derived features")
    branches = [("Branch A — Physics",
                 "Clearance ηv, isentropic work, loss chain.\nOutput: Iphys, Pphys, T2."),
                ("Branch B — Calibration",
                 "Gain fitted on loaded February windows:\ngain = 0.7833 (motor, drive, PF)."),
                ("Branch C — Residual ML",
                 "400 trees, depth 5, 17 features.\nLearns y − physics: 0.054 A left.")]
    for i, (head, body) in enumerate(branches):
        x = 0.55 + i * 4.14
        panel(s, x, 2.10, 3.95, 1.66)
        tb(s, x + 0.24, 2.24, 3.45, 0.34, head, size=MIN_PT, bold=True, color=HEAD)
        tb(s, x + 0.24, 2.62, 3.45, 1.10, body, size=MIN_PT, color=DARK)
    for i, text in enumerate([
            "Fusion —  Itwin = Iphysics + residual(X, Iphys);  |Imeas − Itwin| feeds health.",
            "Decision —  H = 100 · exp(−0.45 · Σ wi zi)  over leak, duty, thermal and electrical terms.",
            "Serving —  FastAPI · /api/overview · /timeseries · /maintenance · /cost · /simulate → dashboard."]):
        y = 3.92 + i * 0.62
        rule(s, 0.55, y - 0.06, 12.23, 0.012)
        tb(s, 0.55, y, 12.23, 0.42, text, size=MIN_PT, color=DARK)
    band(s, 0.55, 5.96, 12.23, 0.72,
         "Physics supplies consistency, calibration removes the nameplate offset, the tree learns the rest.")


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
       "T2 = T1·r^{(n−1)/n}   ·   C·dT/dt = Qgen − UA·(T − Tamb)   ·   ṁleak = Cd·A·√(k·p·ρ)",
       size=MIN_PT, color=DARK, italic=True)
    tb(s, 0.55, 5.94, 12.23, 0.34,
       "Health index  H = 100·exp(−0.45·Σ wi zi)   ·   ηchain = ηind·ηmech·ηmotor·ηdrive",
       size=MIN_PT, color=DARK, italic=True)
    tb(s, 0.55, 6.44, 12.23, 0.64,
       "p pressure · T temperature · ṁ mass flow · ρ density · C clearance · N speed · r pressure ratio · "
       "n polytropic exponent · Vd swept volume.",
       size=MIN_PT, color=MUTED)


def slide_validation(prs):
    s = new_slide(prs, "Validation of the Twin & Next Steps",
                  "Out-of-sample accuracy, detection on the four reported leaks, and what remains.")
    rows = [["Model", "MAE", "RMSE", "R²"],
            ["Physics — current", "0.260 A", "0.394", "0.959"],
            ["ML only — current", "0.326 A", "0.863", "0.802"],
            ["Physics + ML — current", "0.054 A", "0.233", "0.986"],
            ["Physics — oil", "26.5 °C", "27.1", "−19.1"],
            ["ML only — oil", "9.8 °C", "11.2", "−2.4"],
            ["Physics + ML — oil", "4.1 °C", "5.5", "0.18"]]
    table(s, 0.55, 1.44, [2.75, 1.25, 1.05, 1.05], rows, head_h=0.44, row_h=0.54)

    panel(s, 7.10, 1.44, 5.68, 3.62, bar=False)
    for i, (head, body) in enumerate([
            ("Health validation", "93.7 healthy mean · 0 % false alarms · 95.1 % of fault windows · 11.6–14 days lead"),
            ("Cost validation", "1.03 kW modelled vs 1.03 kW measured · $825/yr · a leak adds 66 % energy"),
            ("Next steps", "Transfer study complete · a 12 % running-window gain from half a data day, level beyond a week")]):
        y = 1.60 + i * 1.12
        tb(s, 7.32, y, 5.25, 0.32, head, size=MIN_PT, bold=True, color=HEAD)
        rule(s, 7.32, y + 0.34, 5.25, 0.012)
        tb(s, 7.32, y + 0.42, 5.25, 0.64, body, size=MIN_PT, color=DARK)

    band(s, 0.55, 5.28, 12.23, 1.02,
         "Honest gaps: the oil loop cannot extrapolate seasons from one month; only four labelled events\n"
         "exist; voltage and power factor are nameplate assumptions.")
    tb(s, 0.55, 6.44, 12.23, 0.40,
       "Hybrid beats physics by 79 % and pure ML by 83 % on motor current; oil error is 4.1 °C.",
       size=MIN_PT, color=MUTED, italic=True)


# --------------------------------------------------------------------------- analysis slides
def slide_hybrid(prs):
    s = new_slide(prs, "Hybrid, Physics-Only and ML-Only Models Compared",
                  "A calibrated physics core with a learned correction outperforms either component alone.")
    img(s, "model_compare.png", 0.55, 1.45, 6.45)
    bullets(s, 7.30, 1.48, 5.45, [
        ("Physics only — 0.26 A · R² 0.96", "Right functional form, wrong offset: nameplate losses differ"),
        ("ML only — 0.33 A · R² 0.80", "Fits observed behaviour, ignores thermodynamics"),
        ("Physics + ML — 0.054 A · R² 0.986", "79 % lower error than physics, 83 % than pure ML"),
        ("Oil loop — 26.5 → 9.8 → 4.1 °C", "R² −19.1 → −2.4 → +0.18, same held-out months"),
    ], gap=0.06)
    band(s, 0.55, 5.62, 12.23, 0.96,
         "The residual model learns y − physics, so it corrects the estimate instead of rediscovering\n"
         "thermodynamics; the physics core keeps predictions consistent where data are sparse.")
    tb(s, 0.55, 6.70, 12.23, 0.34,
       "Held-out March–September 2020 (43,647 windows); all variants use the same inputs.",
       size=MIN_PT, color=MUTED, italic=True)


def slide_factors(prs):
    s = new_slide(prs, "Input Importance — What Drives the Prediction",
                  "Each input is scored twice: its effect on the output, and the accuracy lost when permuted.")
    img(s, "factors.png", 0.55, 1.42, 7.45)
    bullets(s, 8.25, 1.45, 4.55, [
        ("Current variation dominates", "0.040 A lost when permuted — mechanical texture"),
        ("Duty cycle, then pressure switch", "load and cycling drive most of the residual"),
        ("Discharge pressure adds < 0.001 A", "already captured by the physics core"),
        ("Oil is driven by usage", "duty, receiver pressure and pulse count"),
    ], gap=0.06)
    band(s, 0.55, 5.32, 12.23, 0.96,
         "Eleven of the seventeen inputs move the prediction by less than 0.002 A, so the feature set is\n"
         "sized to the data rather than to channel availability.")
    tb(s, 0.55, 6.38, 12.23, 0.34,
       "Permutation importance on the held-out months, in the target's own units.",
       size=MIN_PT, color=MUTED, italic=True)


def slide_tuning(prs):
    s = new_slide(prs, "Model Tuning Study",
                  "One hyperparameter at a time — about ninety refits, every variant scored on the same months.")
    img(s, "tuning_grid.png", 0.55, 1.40, 7.55)
    bullets(s, 8.30, 1.45, 4.50, [
        ("Current is insensitive", "0.042–0.061 A across depth, rate, iterations and L2"),
        ("Split date dominates oil", "2.2–8.3 °C depending on the season tested"),
        ("A third of February suffices", "current error is flat beyond 30 % of the month"),
        ("More trees overfit oil", "optimum at 50, not 900, on time-based folds"),
    ], gap=0.06)
    band(s, 0.55, 5.62, 12.23, 0.96,
         "A fixed-split sweep scores seasonal extrapolation, not generalisation; validate_oil_iters.py\n"
         "re-checks candidates on expanding-origin folds and the first unseen week.")


def slide_dataset2(prs):
    s = new_slide(prs, "Dataset II — MetroPT-2 as a Transfer Target",
                  "A different air-production unit on a different train, used to test whether the twin transfers [10].")
    rows = [["Attribute", "MetroPT-3  (source twin)", "MetroPT-2  (transfer target)"],
            ["Unit", "Metro train APU, Porto", "Different APU and train, same city"],
            ["Logged", "Feb – Sep 2020 · 10 s · 1.52 M rows", "Apr – Jul 2022 · 1 Hz · 1.2 GB"],
            ["Channels", "15, including oil temperature and current", "8 analogue, comparable sensor set"],
            ["Windows", "50,782 × 5 min", "23,504 × 5 min · 18 % loaded"],
            ["Role", "Train and validate the twin", "Test transfer to an unseen machine"]]
    table(s, 0.55, 1.45, [2.30, 4.90, 5.03], rows, head_h=0.50, row_h=0.64)
    band(s, 0.55, 5.58, 12.23, 0.92,
         "Both records are field data from different machines: a result that holds across two units is\n"
         "evidence that the pipeline can be reused on a third.")


def slide_transfer_idea(prs):
    s = new_slide(prs, "Transfer Learning — Approach",
                  "Keep the physical core, re-learn only the machine-specific correction, adapt with little data.")
    steps = [("TwinAPU", "trained on MetroPT-3\n1.52 M samples"),
             ("Keep physics", "clearance, work\nand loss chain + constants"),
             ("Adapt with k days", "0.5 – 14 days of the\nnew machine, normal running"),
             ("Re-fit residual", "only the learned\ncorrection layer"),
             ("Target twin", "held-out days of\nthe new unit")]
    x = 0.55
    for i, (head, body) in enumerate(steps):
        panel(s, x, 1.45, 2.20, 1.74)
        tb(s, x + 0.18, 1.62, 1.90, 0.40, head, size=MIN_PT, bold=True, color=HEAD)
        tb(s, x + 0.18, 2.04, 1.90, 1.08, body, size=MIN_PT, color=DARK)
        if i < 4:
            rect(s, x + 2.26, 2.10, 0.22, 0.22, fill=ACCENT, shape=MSO_SHAPE.RIGHT_ARROW)
        x += 2.55

    tb(s, 0.55, 3.28, 5.90, 0.34, "Why it can work", size=MIN_PT, bold=True, color=HEAD)
    rule(s, 0.55, 3.62, 5.90, 0.02)
    bullets(s, 0.55, 3.74, 5.90, [
        ("Same machine class", "reciprocating, same pressure band, same sensors"),
        ("Same thermodynamic structure", "only efficiency and standing losses differ"),
        ("Only the offset moves", "so the correction layer, not the physics, needs data"),
    ], gap=0.04)
    tb(s, 6.75, 3.28, 6.00, 0.34, "What it provides", size=MIN_PT, bold=True, color=HEAD)
    rule(s, 6.75, 3.62, 6.00, 0.02)
    bullets(s, 6.75, 3.74, 6.00, [
        ("A measured data budget", "half a day to three days; a week from scratch"),
        ("No fault labels required", "normal operation is enough to adapt"),
        ("Physics remains anchored", "sparse data cannot push the model off-manifold"),
    ], gap=0.04)
    tb(s, 0.55, 6.30, 12.23, 0.68,
       "Transfer learning starts from a model that already represents the machine class, then adapts it with\n"
       "data from the new instance [11], [12].",
       size=MIN_PT, color=MUTED, italic=True)


def slide_transfer_protocol(prs):
    s = new_slide(prs, "Transfer Learning — Validation Method",
                  "Four controls ensure that no result could come from an unfair comparison.")
    cards = [("1 · Four variants, equal data",
              "physics only · zero-shot twin · trained from scratch · twin with fine-tuning"),
             ("2 · Fifteen replications",
              "0.5, 1, 2, 3, 7 and 14 days · 3 day-interleaved folds × 5 seeds per point"),
             ("3 · Honest holdout",
              "every third calendar day held out; no day appears in both fit and score"),
             ("4 · One scorer",
              "MAE on identical windows; running-only windows (18 %) reported separately")]
    for i, (head, body) in enumerate(cards):
        x = 0.55 + (i % 2) * 6.22
        y = 1.42 + (i // 2) * 1.72
        panel(s, x, y, 6.00, 1.55)
        tb(s, x + 0.24, y + 0.14, 5.55, 0.36, head, size=MIN_PT, bold=True, color=HEAD)
        tb(s, x + 0.24, y + 0.58, 5.55, 0.86, body, size=MIN_PT, color=DARK)

    band(s, 0.55, 5.00, 12.23, 1.00,
         "Rejected during the study: an affine layer (1.19 A) and a single offset layer (1.13 A) were both\n"
         "worse than no adaptation, because the target idles at 0.04 A and runs at 4 A.")
    band(s, 0.55, 6.16, 12.23, 0.78,
         "A chronological 70/30 split was also rejected: early months are idle and later ones are not, so it\n"
         "measured seasonal drift rather than data efficiency.")


def slide_transfer_results(prs):
    s = new_slide(prs, "Transfer Learning — Results",
                  "At equal capacity the transferred twin is 8–12 % better on running windows below a week; the gap closes by seven days.")
    img(s, "transfer_curve.png", 0.55, 1.40, 7.70)
    bullets(s, 8.40, 1.45, 4.40, [
        ("Zero-shot — 1.20 A", "17 % better than physics on running windows"),
        ("Half a day — 0.299 ± 0.056 A", "vs 0.340 ± 0.074 A scratch · 12 % lower, p = 0.015"),
        ("Three days — 0.184 ± 0.027 A", "vs 0.201 ± 0.037 A · 8 % lower, p = 0.002"),
        ("One week — 0.145 vs 0.149 A", "no significant difference, p = 0.23"),
    ], gap=0.04)
    band(s, 0.55, 5.50, 12.23, 0.96,
         "15 paired replications (3 folds × 5 seeds). The gain is on the running windows; the overall record is\n"
         "82 % stopped or idle and there scratch is better at 1–2 days. Transfer buys the working machine, not flat windows.")
    tb(s, 0.55, 6.62, 12.23, 0.34,
       "23,504 windows of MetroPT-2, day-interleaved folds; mean ± 1 s.d.; MAE in amperes of motor current; both arms at equal capacity.",
       size=MIN_PT, color=MUTED, italic=True)


def slide_why_not(prs):
    s = new_slide(prs, "Why the Physical Compressor Was Not the Starting Point",
                  "No instrumented machine and no operating history were available when the project began.")
    items = [("No instrumented machine", "no running compressor with logged sensors was available"),
             ("No operating history", "a baseline needs months of normal running, not test runs"),
             ("No labelled faults", "leak and wear events are rare and usually undocumented"),
             ("Semester-scale timeline", "the logging harness alone would have consumed the project")]
    y = 1.44
    for head, body in items:
        panel(s, 0.55, y, 6.10, 1.12)
        tb(s, 0.78, y + 0.10, 5.55, 0.34, head, size=MIN_PT, bold=True, color=HEAD)
        tb(s, 0.78, y + 0.46, 5.55, 0.62, body, size=MIN_PT, color=DARK)
        y += 1.18

    panel(s, 6.90, 1.44, 5.88, 4.60, bar=False)
    tb(s, 7.12, 1.60, 5.45, 0.36, "How the risk was managed instead", size=MIN_PT,
       bold=True, color=HEAD)
    rule(s, 7.12, 1.98, 5.45, 0.02)
    tb(s, 7.12, 2.14, 5.45, 3.76,
       "• Two real machines from open data through one pipeline\n"
       "• Sensor map parameterised, so a new unit is a configuration change\n"
       "• Physics core is not machine-specific and carries over unchanged\n"
       "• Transfer study quantifies the data a new machine needs before hardware work\n"
       "• Every result reproducible from the scripts in the repository",
       size=MIN_PT, color=DARK, space=10)

    band(s, 0.55, 6.24, 12.23, 0.72,
         "The pipeline is therefore calibrated and validated on real compressor data and ready for an\n"
         "installation, rather than a reduced-scope prototype.")


def slide_challenges(prs):
    s = new_slide(prs, "Challenges and Solutions",
                  "Eight problems, each fixed in the pipeline; two of them invalidated earlier results.")
    rows = [["Challenge", "What we observed", "Solution"],
            ["Missing channels", "No ambient, suction pressure, voltage or power factor", "Modelled; stated on every result"],
            ["Oil cannot extrapolate", "One training month cannot represent a season", "72 h online offset: 4.41 → 4.12 °C"],
            ["Resolution limits", "10 s SCADA log, not 1 kHz vibration data", "5-minute windows, no up-sampling"],
            ["Export cost", "pandas: 42 s workbook, rows dropped", "xlsxwriter streaming: 15 s, 9.6 MB"],
            ["Wrong pressure channel", "TP2 reads near zero while unloaded", "Loading from TP2 > 5 bar"],
            ["Misleading split", "Chronological 70/30 made transfer look useless", "Every third day held out"],
            ["Adaptation layers failed", "Affine 1.19 A, offset 1.13 A — worse than none", "Fine-tune the residual instead"],
            ["Conflicting tuning advice", "50 trees or 900, depending on the split", "Expanding-origin folds: 50 chosen"]]
    table(s, 0.55, 1.44, [2.85, 5.55, 3.83], rows, head_h=0.46, row_h=0.64)


def slide_interface(prs):
    s = new_slide(prs, "Delivered System — Interface and Packaging",
                  "A working twin: FastAPI service, dashboard, workbook export and a single-file offline build.")
    h1 = shot(s, "ui-overview.png", 0.55, 1.40, 5.69)
    h2 = shot(s, "ui-transfer.png", 7.13, 1.40, 5.17)
    tb(s, 0.55, h1 + 0.08, 5.69, 0.34, "Overview — live state, health index and energy cost",
       size=MIN_PT, bold=True, color=HEAD)
    tb(s, 7.13, h2 + 0.08, 5.17, 0.34, "Transfer — the reuse study in the product",
       size=MIN_PT, bold=True, color=HEAD)
    band(s, 0.55, 6.34, 12.23, 0.70,
         "Also delivered: a 50,782-row Excel export, a model card at /api/model, a persistent light/dark\n"
         "theme and a 2 MB single-file build that runs without a server.")


def slide_next(prs):
    s = new_slide(prs, "Next Step — Deployment on the Physical Compressor",
                  "Same pipeline, new machine: half a day of logged operation is enough to start, and a week matches the scratch twin.")
    steps = [("Mount & log", "5-minute pipeline on 4–6 logged signals"),
             ("Zero-shot twin", "physics plus saved correction, no target data"),
             ("Commission", "0.5 – 3 days of normal operation"),
             ("Fine-tune", "residual layer only; validate on held-out days"),
             ("Monitor", "health, alarms, cost per m³, weekly re-check")]
    x = 0.55
    for i, (head, body) in enumerate(steps):
        panel(s, x, 1.44, 2.20, 2.20)
        badge(s, x + 0.30, 1.58, str(i + 1), 0.40)
        tb(s, x + 0.18, 2.10, 1.92, 0.40, head, size=MIN_PT, bold=True, color=HEAD)
        tb(s, x + 0.18, 2.52, 1.92, 1.02, body, size=MIN_PT, color=DARK)
        if i < 4:
            rect(s, x + 2.26, 2.38, 0.22, 0.22, fill=ACCENT, shape=MSO_SHAPE.RIGHT_ARROW)
        x += 2.55

    stat(s, 0.55, 3.86, 3.90, "0.299 A", "transfer, half a day · running")
    stat(s, 4.72, 3.86, 3.90, "0.340 A", "same half day, from scratch")
    stat(s, 8.89, 3.86, 3.89, "12 %", "lower error at half a day")

    band(s, 0.55, 5.10, 12.23, 0.92,
         "Measured on a real second machine, 15 paired runs. Transfer shortens the data budget for the working\n"
         "machine by 35–40 %; it is not a whole-record shortcut, and beyond a week the arms level.")
    tb(s, 0.55, 6.22, 12.23, 0.34,
       "Open question for hardware work: how much of the gain survives a machine with different clearances.",
       size=MIN_PT, color=MUTED, italic=True)


def slide_refs(prs):
    s = new_slide(prs, "References",
                  "Numbered in IEEE style; the bracket numbers match the citations in this deck.")
    left = [
        "[1] Y. Lu, Y. Li, G. Fu et al., “The physical information LSTM surrogate model for establishing a "
        "digital twin model of reciprocating air compressors,” Appl. Soft Comput., vol. 167, art. 112309, 2024.",
        "[2] Q. Yang, H. Wang, C. Yang et al., “Research on surrogate models and optimization algorithms of "
        "compressor characteristic based on digital twins,” J. Eng. Res., vol. 13, no. 2, pp. 962–974, 2025.",
        "[3] A. Serena and L. E. Bakken, “A compressor–system digital twin for performance prediction under a "
        "wide range of flow and operating conditions,” Chem. Eng. Trans., vol. 117, pp. 1033–1038, 2025.",
        "[4] Y. Su and X. Chen, “Real-time simulation and abnormal condition recognition of series compressor "
        "system based on digital twin,” Digit. Eng., vol. 7, art. 100059, 2025.",
        "[5] A. Kumar, “Research overview and prospect in condition monitoring of compressors,” Expert Syst. "
        "Appl., vol. 277, art. 127284, 2025.",
        "[6] P. Hujare, Y. Sanap, P. Ingle et al., “Analysis of compressor performance using data-driven machine "
        "learning techniques,” J. Eng. Appl. Sci., vol. 72, art. 170, 2025.",
    ]
    right = [
        "[7] M. Sikibi, T. J. Kunene and L. Tartibu, “AI-driven cognitive digital twin for optimizing energy "
        "efficiency in industrial air compressors,” Technologies, vol. 13, no. 11, art. 519, 2025.",
        "[8] D. Hou, Z. Yang and X. Wang, “Health state assessment of air compressor based on stacking ensemble "
        "learning,” J. Mech. Sci. Technol., vol. 39, pp. 7409–7423, 2025.",
        "[9] N. Davari, B. Veloso, R. P. Ribeiro and J. Gama, “MetroPT-3: Air production unit dataset,” UCI "
        "Machine Learning Repository, 2021, doi: 10.24432/C5CW3B.",
        "[10] N. Davari, B. Veloso, R. P. Ribeiro and J. Gama, “MetroPT-2: Air production unit dataset,” Zenodo, "
        "2022, doi: 10.5281/zenodo.7766691.",
        "[11] S. J. Pan and Q. Yang, “A survey on transfer learning,” IEEE Trans. Knowl. Data Eng., vol. 22, "
        "no. 10, pp. 1345–1359, 2010.",
        "[12] F. Zhuang et al., “A comprehensive survey on transfer learning,” Proc. IEEE, vol. 109, no. 1, "
        "pp. 43–76, 2021.",
    ]
    for i, entry in enumerate(left):
        tb(s, 0.55, 1.40 + i * 0.94, 5.95, 0.92, entry, size=14, color=DARK, space=2)
    for i, entry in enumerate(right):
        tb(s, 6.83, 1.40 + i * 0.94, 5.95, 0.92, entry, size=14, color=DARK, space=2)


# --------------------------------------------------------------------------- main
NEW_TITLES = [
    "Literature Review — Digital Twins and Surrogate Models",
    "Literature Review — Monitoring, Health and Energy",
    "Research Gap",
    "Objectives",
    "Progress Overview — Work Completed So Far",
    "Dataset — Compressor Operating Data",
    "Data Preparation & Feature Engineering",
    "Digital Twin Model Architecture",
    "Governing Physics Equations",
    "Validation of the Twin & Next Steps",
    "Hybrid, Physics-Only and ML-Only Models Compared",
    "Input Importance — What Drives the Prediction",
    "Model Tuning Study",
    "Dataset II — MetroPT-2 as a Transfer Target",
    "Transfer Learning — Approach",
    "Transfer Learning — Validation Method",
    "Transfer Learning — Results",
    "Why the Physical Compressor Was Not the Starting Point",
    "Challenges and Solutions",
    "Delivered System — Interface and Packaging",
    "Next Step — Deployment on the Physical Compressor",
    "References",
]

BUILDERS = [slide_lit_a, slide_lit_b, slide_gap, slide_objectives,
            slide_progress, slide_dataset, slide_prep, slide_architecture, slide_physics,
            slide_validation, slide_hybrid, slide_factors, slide_tuning, slide_dataset2,
            slide_transfer_idea, slide_transfer_protocol, slide_transfer_results,
            slide_why_not, slide_challenges, slide_interface, slide_next, slide_refs]

KEEP = [0, 1, 2, 3, 4]   # slides 1-4 and the workflow slide; the closing slide follows


def main() -> None:
    if not BASE.exists():
        raise SystemExit(f"{BASE} missing: it holds slides 1-9 of the untouched deck.")
    prs = Presentation(str(BASE))
    slides = list(prs.slides)
    add_cosupervisor(slides[0])
    add_motivation_cites(slides[1])
    fix_intro(slides[2])

    lst = prs.slides._sldIdLst
    els = list(lst)
    closing = None
    for el, slide in zip(els, slides):
        head = slide.shapes.title
        if head is not None and head.text.strip() == "Thank You":
            closing = el
            break
    if closing is None:
        raise SystemExit("closing slide not found in the base deck")

    for build in BUILDERS:
        build(prs)

    kept = [els[i] for i in KEEP]
    added = [el for el in list(lst) if el not in els]
    order = kept + added[:-1] + [closing, added[-1]]   # closing before references
    for el in list(lst):
        lst.remove(el)
    for el in order:
        lst.append(el)

    polish(prs)
    prs.save(str(SRC))
    print(f"{SRC.name}: {len(order)} slides "
          f"({len(kept)} kept, {len(added)} new, closing {order.index(closing) + 1}, "
          f"references {len(order)})")


if __name__ == "__main__":
    main()
