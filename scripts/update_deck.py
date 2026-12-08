"""
update_deck.py -- rebuild slides 10-15 of GROUP_5_revised.pptx so they describe
the digital twin that was actually implemented.

Design rules for this pass
  * no content text below 16 pt (tables, notes, bands and captions included)
  * formulas are set as mathematical expressions: subscripts and superscripts as
    real baseline-shifted runs, italic serif, so  r^{(k-1)/k}  reads as a formula
    instead of "r^((k-1)/k)"
  * the deck's template is preserved: Times New Roman, #335B74 headings,
    #1581AF accents, white / #F2F6F8 cards with a left accent bar

Run:  python scripts/update_deck.py
Preview:  python scripts/preview_deck.py
"""
from __future__ import annotations

import pathlib
import re
import shutil

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "GROUP_5_revised.pptx"
BACKUP = ROOT / "GROUP_5_revised_original.pptx"

DARK = RGBColor(0x1F, 0x3B, 0x4D)
HEAD = RGBColor(0x33, 0x5B, 0x74)
ACCENT = RGBColor(0x15, 0x81, 0xAF)
MUTED = RGBColor(0x5A, 0x6B, 0x75)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT = RGBColor(0xF2, 0xF6, 0xF8)
BAND = RGBColor(0xDF, 0xE3, 0xE5)
LINE = RGBColor(0xD5, 0xDE, 0xE4)
FONT = "Times New Roman"

MIN_PT = 16
KEEP = ("Title", "Date Placeholder", "Slide Number Placeholder")


# --------------------------------------------------------------------------- helpers
def clear(slide) -> None:
    for sh in list(slide.shapes):
        if any(sh.name.startswith(k) for k in KEEP):
            continue
        sh._element.getparent().remove(sh._element)


def rect(slide, x, y, w, h, fill=None, line=None, rounded=False, lw=0.75, radius=None, shape=None):
    shp = slide.shapes.add_shape(
        shape or (MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE),
        Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        try:
            shp.adjustments[0] = radius if radius is not None else 0.10
        except Exception:
            pass
    if fill is None:
        shp.fill.background()
    else:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(lw)
    shp.shadow.inherit = False
    shp.text_frame.word_wrap = True
    return shp


def _style(run, size, bold, color, italic=False):
    f = run.font
    f.name = FONT
    f.size = Pt(size)
    f.bold = bold
    f.italic = italic
    f.color.rgb = color


# Braced markup only (_{v}, ^{1/n}) plus single digits, so channel names such as
# Motor_current or DV_electric are never mistaken for subscripts.
TOKEN = re.compile(r"(_\{[^}]*\}|\^\{[^}]*\}|_[0-9]|\^[0-9])")


def emit(p, text, size, bold, color, italic=False):
    """Append text to paragraph p, turning _{..} / ^{..} into real sub/superscripts."""
    for tok in TOKEN.split(str(text)):
        if not tok:
            continue
        if tok.startswith("_{"):
            body, base = tok[2:-1], "-25000"
        elif tok.startswith("^{"):
            body, base = tok[2:-1], "30000"
        elif tok.startswith("_"):
            body, base = tok[1:], "-25000"
        elif tok.startswith("^"):
            body, base = tok[1:], "30000"
        else:
            body, base = tok, None
        r = p.add_run()
        r.text = body
        _style(r, round(size * 0.70) if base else size, bold, color, italic or bool(base))
        if base:
            r.font._element.set("baseline", base)
    return p


def tb(slide, x, y, w, h, text, size=MIN_PT, bold=False, color=DARK, align=PP_ALIGN.LEFT,
       italic=False, anchor=MSO_ANCHOR.TOP, space=3):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = Inches(0.02)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    for i, chunk in enumerate(str(text).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space)
        p.space_before = Pt(0)
        emit(p, chunk, size, bold, color, italic)
    return box


def formula_box(slide, x, y, w, h, formula, size=18, fill=LIGHT, line=LINE):
    shp = rect(slide, x, y, w, h, fill=fill, line=line, rounded=True, radius=0.12)
    tf = shp.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = Inches(0.10)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, line in enumerate(str(formula).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        emit(p, line, size, False, DARK, italic=True)
    return shp


def shape_text(shp, text, size=MIN_PT, bold=True, color=DARK, align=PP_ALIGN.LEFT,
               anchor=MSO_ANCHOR.MIDDLE, pad=0.10):
    tf = shp.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = Inches(pad)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    for i, chunk in enumerate(str(text).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        emit(p, chunk, size, bold, color)
    return shp


def pill(slide, x, y, w, h, text, size=MIN_PT):
    shp = rect(slide, x, y, w, h, fill=ACCENT, rounded=True, radius=0.5)
    shape_text(shp, text, size=size, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
    return shp


def band(slide, x, y, w, h, text, size=MIN_PT, fill=LIGHT, accent=True):
    shp = rect(slide, x, y, w, h, fill=fill, rounded=True, radius=0.10, line=LINE)
    if accent:
        rect(slide, x, y + 0.05, 0.09, h - 0.10, fill=ACCENT)
    tf = shp.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = Inches(0.24)
    tf.margin_right = Inches(0.16)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, chunk in enumerate(str(text).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        emit(p, chunk, size, False, DARK)
    return shp


def table(slide, x, y, widths, rows, head_h=0.46, row_h=0.52, size=MIN_PT):
    cx = x
    for i, w in enumerate(widths):
        shape_text(rect(slide, cx, y, w, head_h, fill=HEAD, line=HEAD), rows[0][i],
                   size=size, bold=True, color=WHITE, pad=0.09)
        cx += w
    for ri, row in enumerate(rows[1:]):
        cy = y + head_h + ri * row_h
        cx = x
        for ci, w in enumerate(widths):
            shape_text(rect(slide, cx, cy, w, row_h, fill=WHITE if ri % 2 == 0 else LIGHT, line=LINE),
                       row[ci], size=size, bold=(ci == 0), color=DARK, pad=0.09)
            cx += w
    return y + head_h + len(rows[1:]) * row_h


def subtitle(slide, text):
    tb(slide, 0.55, 0.88, 12.23, 0.60, text, size=MIN_PT, color=HEAD)


# --------------------------------------------------------------------------- slides
def slide10(s):
    clear(s)
    subtitle(s, "All five work packages are complete — each was closed only after its validation gate was met.")
    y = 1.58
    for w, label, x in ((2.95, "Work package", 0.55), (5.50, "What has been done", 3.50),
                        (2.35, "Key output", 9.00), (1.30, "Status", 11.35)):
        shape_text(rect(s, x, y, w, 0.46, fill=HEAD, line=HEAD), label, size=MIN_PT,
                   bold=True, color=WHITE, pad=0.09)

    rows = [
        ("1 · Data pipeline", "1.52 M MetroPT-3 rows at 10 s cleaned and aggregated into 5-minute windows",
         "50,782 windows"),
        ("2 · Physics baseline", "Clearance efficiency, isentropic work and the 3-state blend, calibrated on February",
         "MAE 0.260 A"),
        ("3 · Hybrid model", "Gradient-boosted residual on the physics estimate, one model per target",
         "0.054 A · R² 0.986"),
        ("4 · Health index", "Four indicators validated on the four reported air leaks; service date projected",
         "11.6–14 days lead"),
        ("5 · Cost & dashboard", "Thermodynamic cost model, data generator, API and offline single-file build",
         "$825/yr · 1.03 kW"),
    ]
    y = 2.06
    for name, what, out in rows:
        rect(s, 0.55, y, 12.23, 0.84, fill=WHITE, line=LINE, rounded=True, radius=0.08)
        rect(s, 0.55, y + 0.06, 0.09, 0.72, fill=ACCENT)
        tb(s, 0.78, y + 0.27, 2.70, 0.34, name, size=MIN_PT, bold=True, color=HEAD)
        tb(s, 3.50, y + 0.13, 5.40, 0.60, what, size=MIN_PT, color=DARK)
        tb(s, 9.00, y + 0.27, 2.30, 0.34, out, size=MIN_PT, bold=True, color=ACCENT)
        pill(s, 11.35, y + 0.24, 1.28, 0.38, "Done")
        y += 0.94


def slide11(s):
    clear(s)
    subtitle(s, "MetroPT-3: 1.52 M real samples at 10 s from a metro train's air-production unit.")
    rows = [["Signal", "Channel", "Unit", "Range", "Used for"],
            ["Discharge pressure", "TP2", "bar(g)", "6 – 11", "p_{dis}, ratio"],
            ["Receiver pressure", "Reservoirs", "bar", "7 – 11", "mass balance"],
            ["Motor current", "Motor_current", "A", "0 – 8.5", "target, energy"],
            ["Oil temperature", "Oil_temperature", "°C", "45 – 75", "thermal model"],
            ["Load state", "DV_electric", "0 / 1", "—", "3-state blend"],
            ["Pressure switch", "Pressure_switch", "0 / 1", "—", "controller check"],
            ["Air pulses", "Caudal_impulses", "count", "—", "flow proxy"]]
    table(s, 0.55, 1.50, [2.60, 1.95, 0.80, 1.05, 1.85], rows, head_h=0.46, row_h=0.50)

    stats = [("1.52 M", "raw samples at 10 s"),
             ("50,782", "5-minute windows"),
             ("4", "reported air leaks"),
             ("15", "sensor channels")]
    y = 1.50
    for big, small in stats:
        rect(s, 8.90, y, 3.88, 0.86, fill=WHITE, line=LINE, rounded=True, radius=0.10)
        rect(s, 8.90, y + 0.06, 0.09, 0.74, fill=ACCENT)
        tb(s, 9.16, y + 0.16, 1.55, 0.52, big, size=24, bold=True, color=ACCENT)
        tb(s, 10.70, y + 0.13, 2.00, 0.62, small, size=MIN_PT, color=DARK)
        y += 0.95

    band(s, 0.55, 5.62, 12.23, 1.00,
         "Single-stage reciprocating, 400 V, 250 L receiver, 0.47 m³/min FAD at 9 bar(g), band 8.2–10.0 bar(g).\n"
         "Not logged, therefore modelled: ambient air, suction pressure, voltage, power factor.")
    tb(s, 0.55, 6.72, 12.23, 0.32,
       "Source: MetroPT-3, UCI ML Repository id 791, CC BY 4.0 (Davari et al., 2021).",
       size=MIN_PT, color=MUTED, italic=True)


def slide12(s):
    clear(s)
    subtitle(s, "One labelled window, one feature set — 17 inputs plus the physical leak signature.")
    steps = [("Raw acquisition", "1.52 M rows, 15 channels, 10 s, Feb–Sep 2020."),
             ("Clean & gate", "Drop frozen rows, clip ranges, add seasonal ambient."),
             ("Window & label", "Aggregate to 5 min; tag the four reported leaks."),
             ("Feature build", "Statistics plus the receiver-decay signature.")]
    x = 0.55
    for i, (title, body) in enumerate(steps):
        rect(s, x, 1.52, 2.83, 1.88, fill=WHITE, line=LINE, rounded=True, radius=0.08)
        shape_text(rect(s, x + 0.18, 1.64, 0.44, 0.44, fill=ACCENT, rounded=True, radius=0.5),
                   str(i + 1), size=MIN_PT, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        tb(s, x + 0.70, 1.68, 2.02, 0.42, title, size=MIN_PT, bold=True, color=HEAD)
        tb(s, x + 0.20, 2.20, 2.45, 1.10, body, size=MIN_PT, color=DARK)
        if i < 3:
            rect(s, x + 2.88, 2.33, 0.26, 0.26, fill=ACCENT, shape=MSO_SHAPE.RIGHT_ARROW)
        x += 3.15

    rect(s, 0.55, 3.60, 12.23, 1.86, fill=WHITE, line=LINE)
    shape_text(rect(s, 0.55, 3.60, 12.23, 0.46, fill=ACCENT, line=ACCENT),
               "Model inputs per window, and the leakage-safe split", size=MIN_PT, bold=True,
               color=WHITE, pad=0.14)
    tb(s, 0.72, 4.14, 11.90, 1.24,
       "• current mean, std, max · oil mean, min, max · receiver mean and min\n"
       "• discharge pressure taken while loaded, never averaged across unload\n"
       "• load and run fraction · cycles per hour · 24-h rolling duty · leak slope\n"
       "• split by time: February trains (7,135 windows), March–September tests (43,647)",
       size=MIN_PT, color=DARK, space=2)

    band(s, 0.55, 5.66, 12.23, 0.96,
         "Why 5-minute windows: the source is a 10-s SCADA log, not 1 kHz vibration. Five minutes is the honest\n"
         "resolution of this data — nothing is up-sampled to look more detailed than the log.")


def slide13(s):
    clear(s)
    subtitle(s, "One window, one physics model, one correction model — fused into the health decision.")
    band(s, 2.05, 1.40, 9.25, 0.50, "Input: one 5-minute window → 17 sensor-derived features", size=MIN_PT)
    rect(s, 6.55, 1.94, 0.28, 0.22, fill=ACCENT, shape=MSO_SHAPE.DOWN_ARROW)

    cards = [
        (0.55, "Branch A — Physics",
         "Clearance η_{v}, isentropic work, loss chain.\n"
         "Output: I_{phys}, P_{phys}, T_{2}."),
        (4.69, "Branch B — Calibration",
         "Gain fitted on loaded February windows:\n"
         "gain = 0.7833 (motor × drive × PF)."),
        (8.83, "Branch C — Residual ML",
         "400 trees, depth 5, 17 features.\n"
         "Learns y − physics: 0.054 A left."),
    ]
    for x, head, body in cards:
        rect(s, x, 2.22, 3.95, 1.84, fill=WHITE, line=LINE)
        rect(s, x, 2.22, 3.95, 0.11, fill=ACCENT)
        tb(s, x + 0.18, 2.38, 3.60, 0.34, head, size=MIN_PT, bold=True, color=HEAD)
        tb(s, x + 0.18, 2.78, 3.60, 1.20, body, size=MIN_PT, color=DARK, space=4)

    for ax in (2.40, 6.54, 10.68):
        rect(s, ax, 4.10, 0.24, 0.18, fill=ACCENT, shape=MSO_SHAPE.DOWN_ARROW)

    band(s, 0.55, 4.34, 12.23, 0.60,
         "Fusion —  I_{twin} = I_{physics} + residual(X, I_{phys});  r = |I_{meas} − I_{twin}| feeds health.",
         size=MIN_PT, fill=BAND)
    band(s, 0.55, 5.02, 12.23, 0.60,
         "Decision —  H = 100 · exp(−0.45 · Σ w_{i} z_{i})  over leak, duty, thermal and electrical terms.",
         size=MIN_PT, fill=WHITE)
    band(s, 0.55, 5.70, 12.23, 0.56,
         "Serving —  FastAPI  ·  /api/overview · /timeseries · /maintenance · /cost · /simulate  →  dashboard.",
         size=MIN_PT, accent=False)
    tb(s, 0.55, 6.40, 12.23, 0.58,
       "Physics supplies consistency, calibration removes the nameplate offset, the tree learns the rest.",
       size=MIN_PT, color=MUTED, italic=True)


def slide14(s):
    clear(s)
    subtitle(s, "Every relation below is a function in physics.py and constrains the twin.")
    cards = [
        ("Pressure ratio", "r = (p_{dis} + 1.013) / 1.013", "gauge to absolute"),
        ("Volumetric efficiency", "η_{v} = 1 − C·(r^{1/n} − 1)", "clearance re-expansion"),
        ("Mass flow", "ṁ = η_{v}·V_{d}·N/60·ρ_{1}", "swept volume 0.45 L"),
        ("Specific work", "w_{s} = k/(k−1)·R·T_{1}\n· (r^{(k−1)/k} − 1)", "isentropic reference"),
        ("Power and current", "P = ṁ·w_{s} / η_{chain}", "I = P·1000/(√3·V·PF)"),
        ("Three-state blend", "I = lf·I_{L} + (rf − lf)·I_{U}\n+ (1 − rf)·I_{off}", "loaded, idling, stopped"),
    ]
    xs, ys = (0.55, 4.72, 8.89), (1.44, 3.34)
    for i, (head, formula, note) in enumerate(cards):
        x, y = xs[i % 3], ys[i // 3]
        rect(s, x, y, 3.85, 1.82, fill=WHITE, line=LINE)
        rect(s, x, y, 0.09, 1.82, fill=ACCENT)
        tb(s, x + 0.22, y + 0.09, 3.50, 0.32, head, size=MIN_PT, bold=True, color=HEAD)
        formula_box(s, x + 0.18, y + 0.44, 3.52, 0.80, formula, size=17)
        tb(s, x + 0.22, y + 1.32, 3.50, 0.40, note, size=MIN_PT, color=MUTED)

    band(s, 0.55, 5.26, 12.23, 0.94,
         "T_{2} = T_{1}·r^{(n−1)/n}   ·   C·dT/dt = Q_{gen} − UA·(T − T_{amb})   ·   ṁ_{leak} = C_{d}·A·√(k·p·ρ)\n"
         "Health index  H = 100·exp(−0.45·Σ w_{i} z_{i}),  η_{chain} = η_{ind}·η_{mech}·η_{motor}·η_{drive}")
    tb(s, 0.55, 6.32, 12.23, 0.62,
       "p pressure · T temperature · ṁ mass flow · ρ density · C clearance · N speed · r pressure ratio · "
       "n polytropic exponent · V_{d} swept volume.",
       size=MIN_PT, color=MUTED, italic=True)


def slide15(s):
    clear(s)
    subtitle(s, "Out-of-sample accuracy, detection on the four reported leaks, and what remains.")
    rows = [["Model", "MAE", "RMSE", "R²"],
            ["Physics — current", "0.260 A", "0.394", "0.959"],
            ["ML only — current", "0.326 A", "0.863", "0.802"],
            ["Physics + ML", "0.054 A", "0.233", "0.986"],
            ["Physics — oil", "26.5 °C", "27.1", "−19.1"],
            ["ML only — oil", "9.8 °C", "11.2", "−2.4"],
            ["Physics + ML — oil", "4.1 °C", "5.5", "0.18"]]
    table(s, 0.55, 1.48, [2.62, 1.12, 0.90, 0.90], rows, head_h=0.44, row_h=0.52)

    cards = [(1.50, "Health validation",
              "93.7 healthy mean · 0 % false alarms · 95.1 % of fault windows · 11.6–14 days lead"),
             (2.86, "Cost validation",
              "1.03 kW modelled vs 1.03 kW measured · $825/yr · leak adds 66 % energy"),
             (4.22, "Next steps",
              "Transfer study complete · physical-compressor twin with 0.5–3 days of data")]
    for y, head, body in cards:
        rect(s, 6.20, y, 6.58, 1.24, fill=WHITE, line=LINE)
        rect(s, 6.20, y, 0.09, 1.24, fill=ACCENT)
        tb(s, 6.42, y + 0.10, 6.20, 0.34, head, size=MIN_PT, bold=True, color=HEAD)
        tb(s, 6.42, y + 0.50, 6.20, 0.66, body, size=MIN_PT, color=DARK)

    band(s, 0.55, 5.58, 12.23, 0.92,
         "Honest gaps: the oil loop cannot extrapolate seasons from one month; only four labelled events exist;\n"
         "voltage and power factor are nameplate assumptions.")
    tb(s, 0.55, 6.60, 12.23, 0.34,
       "The hybrid beats physics by 79 % and pure ML by 83 % on motor current; the oil loop is 4.1 °C.",
       size=MIN_PT, bold=True, color=HEAD)


def main() -> None:
    if not BACKUP.exists():
        shutil.copy(SRC, BACKUP)
        print(f"backup written: {BACKUP.name}")
    prs = Presentation(str(SRC))
    slides = list(prs.slides)
    slide10(slides[9])
    slide11(slides[10])
    slide12(slides[11])
    slide13(slides[12])
    slide14(slides[13])
    slide15(slides[14])
    prs.save(str(SRC))
    print(f"updated {SRC.name}: {len(slides)} slides, 6 rewritten at >= {MIN_PT} pt")


if __name__ == "__main__":
    main()
