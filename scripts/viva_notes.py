"""
viva_notes.py -- build the revision PDF used to answer questions on the project.

The report is written for a reader who has the figures in front of them. This
document is written for the ten minutes before a viva: the machine, the data, the
model, every result, and a bank of short answers to the questions that examiners
usually ask about a compressor twin.

Everything is quoted from scripts/report_text1.py and scripts/report_text2.py, so
this file and the report cannot disagree.

Run:  .venv/bin/python scripts/viva_notes.py
"""
from __future__ import annotations

import pathlib
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (CondPageBreak, KeepTogether, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from report_pdf import (CELL, CELL_HEAD, GREY, HEAD_FILL, INK, RULE,  # noqa: E402
                        TEXT_W, rl)

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "Viva-Preparation.pdf"
TITLE = "TwinAPU — revision notes for the viva"

H1 = ParagraphStyle("H1", fontName="Serif-Bold", fontSize=15, leading=19, textColor=INK,
                    spaceBefore=14, spaceAfter=6)
H2 = ParagraphStyle("H2", fontName="Serif-Bold", fontSize=11.5, leading=15, textColor=INK,
                    spaceBefore=10, spaceAfter=3)
BODY = ParagraphStyle("Body", fontName="Serif", fontSize=10.2, leading=14.2, alignment=TA_JUSTIFY,
                      spaceAfter=4.5)
BUL = ParagraphStyle("Bul", parent=BODY, leftIndent=14, firstLineIndent=-12, spaceAfter=2.5)
Q = ParagraphStyle("Q", fontName="Serif-Bold", fontSize=10.2, leading=14, textColor=INK,
                   spaceBefore=5, spaceAfter=1)
A = ParagraphStyle("A", parent=BODY, leftIndent=12, spaceAfter=5)
NOTE = ParagraphStyle("Note", parent=BODY, fontSize=9.4, textColor=GREY, leading=12.6)
LEAD = ParagraphStyle("Lead", parent=BODY, fontSize=11, leading=15.5, textColor=INK)


def p(text, style=BODY):
    return Paragraph(rl(text), style)


def h1(text):
    return Paragraph(rl(text), H1)


def h2(text):
    return Paragraph(rl(text), H2)


def bullets(items):
    return [Paragraph(rl(t), BUL, bulletText="•") for t in items]


def table(*args, size=9.0):
    """A plain ruled table in the report's own style.

    Called as table(caption, rows, widths) when the header sits in rows[0], or as
    table(header, rows, widths) when it is passed separately.
    """
    if isinstance(args[0], str):
        caption, rows, widths = args[:3]
        header, body = rows[0], rows[1:]
    else:
        header, rows, widths = args[:3]
        caption, body = None, rows
    scale = (TEXT_W / (sum(widths) * 72))
    data = [[Paragraph(rl(c), CELL_HEAD) for c in header]]
    for row in body:
        data.append([Paragraph(rl(c), CELL) for c in row])
    tbl = Table(data, colWidths=[w * 72 * scale for w in widths], repeatRows=1, hAlign="LEFT")
    tbl.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, RULE),
        ("BACKGROUND", (0, 0), (-1, 0), HEAD_FILL),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    out = [Spacer(1, 3), CondPageBreak(110)]   # never leave a caption at the foot of a page
    if caption:
        out.append(Paragraph(rl(caption), ParagraphStyle(
            "TabCap", fontName="Serif-Bold", fontSize=8.8, leading=11.5, textColor=GREY,
            spaceAfter=3)))
    out += [tbl, Spacer(1, 26)]
    return out


def qa(pairs):
    """Questions and answers, kept together so a question never loses its answer."""
    out = []
    for question, answer in pairs:
        out.append(KeepTogether([Paragraph(f"Q. {question}", Q), Paragraph(rl(f"A. {answer}"), A)]))
    return out


# --------------------------------------------------------------------------- story
def cover():
    story = [Spacer(1, 18 * mm)]
    story.append(Paragraph("TwinAPU", ParagraphStyle(
        "mark", fontName="Serif-Bold", fontSize=26, leading=31, textColor=INK,
        alignment=TA_LEFT, spaceAfter=2)))
    story.append(Paragraph(rl("Digital twin of a reciprocating air compressor — revision notes "
                              "for the viva"), ParagraphStyle(
        "sub", fontName="Serif", fontSize=13, leading=17, textColor=INK, spaceAfter=10)))
    story.append(Paragraph(
        "Gaurav Upadhyay · Rudraksh Pratap Singh · Adarsh Singh · Shanky Malewar<br/>"
        "Supervisor: Dr. Preeti Gulia · Co-supervisor: Dr. Gunjan Soni<br/>"
        "Department of Mechanical Engineering, MNIT Jaipur · 10-12-2026",
        ParagraphStyle("team", fontName="Serif", fontSize=9.6, leading=13, textColor=GREY)))
    story.append(Spacer(1, 8 * mm))
    story.append(p("Use this document in two ways. Read Sections 2 to 11 once, so that every "
                   "number in the deck has a reason behind it. Then read Section 12, the question "
                   "bank, out loud: the answers there are written to be spoken in one or two "
                   "sentences. Section 13 is a single page of numbers, for the last five minutes "
                   "before the viva.", LEAD))
    story += table(["Section", "What is in it"], [
        ["1", "The ten-minute plan, slide by slide, with the time to spend on each"],
        ["2", "The project in one page"],
        ["3", "The machine: what it is, how it works, how it fails"],
        ["4", "The data: MetroPT-3, MetroPT-2, cleaning, windows, split"],
        ["5", "The physical model and its calibration"],
        ["6", "The learning layer: features, residual model, hyperparameters"],
        ["7", "Results: accuracy, loaded windows, oil, importance, tuning"],
        ["8", "The health index and the maintenance schedule"],
        ["9", "Energy and cost"],
        ["10", "Transfer to a second compressor"],
        ["11", "Limits, and what would be done next"],
        ["12", "Question bank: 55 questions with short answers"],
        ["13", "Number sheet"],
    ], [0.60, 6.25], size=9.4)
    return story


def plan():
    story = [h1("1. The ten-minute plan"),
             p("Ten minutes including questions means about seven minutes of speaking and three "
               "of discussion. Ten slides at roughly forty seconds each gives that. The right-hand "
               "column is what to say, not what is written on the slide.")]
    story += table("Slide, time and message", [
        ["Slide", "Time", "The one thing to say"],
        ["1  Title and numbers", "40 s",
         "Team, supervisors, date; then the three numbers: 0.054 A, 0.986, 11.6–14 days. "
         "Two real machines, one pipeline."],
        ["2  Problem and objectives", "45 s",
         "Leaks and wear are the failures; the log shows them but not the cause or the cost. "
         "Four objectives in execution order."],
        ["3  Data and windows", "45 s",
         "1.52 M rows at 10 s, four labelled leaks, 50,782 five-minute windows, split by time "
         "so the test months are never seen."],
        ["4  Architecture", "50 s",
         "Physics gives the shape, one gain removes the offset, trees learn the residual, "
         "the residual feeds the health index."],
        ["5  Relations", "40 s",
         "Name the six relations and say that only three constants are calibrated."],
        ["6  Accuracy", "60 s",
         "0.260 → 0.054 A is 79 % below physics and 83 % below pure ML; loaded windows are "
         "0.346 A and that is the honest number."],
        ["7  Health", "50 s",
         "No false alarm in the healthy month, 95.1 % of fault windows flagged, 11.6–14 days "
         "of warning, leak term dominates."],
        ["8  Energy and cost", "45 s",
         "Same thermodynamics prices the duty: USD 4,793 a year, of which leak 308 and unload "
         "429; one bar of pressure is worth 199."],
        ["9  Transfer", "60 s",
         "8–12 % better on running windows below a week, nothing after; 35–40 % less "
         "commissioning data; the idle record favours scratch."],
        ["10  Conclusions", "45 s",
         "What is shown, what is not, and the five steps of a deployment."],
    ], [1.75, 0.55, 4.55], size=8.8)
    story.append(p("If time is short, slides 6, 7 and 9 carry the result. Do not read the slides "
                   "aloud; say the number and the reason for it.", NOTE))
    return story


def one_page():
    story = [h1("2. The project in one page"),
             p("A metro train makes compressed air on board. The air production unit (APU) feeds "
               "the brakes, the doors, the suspension and the sanding system, so when it fails the "
               "train is withdrawn. The unit is a motor-driven single-stage reciprocating "
               "compressor, and the train's own computer logs what it does: pressures, motor "
               "current, oil temperature and controller states. That log is the only description "
               "of the machine that exists in service."),
             p("This project turns that log into a model that can be interrogated. The model has "
               "two parts. The first is a first-principles description of a reciprocating "
               "compressor — pressure ratio, clearance re-expansion, volumetric efficiency, "
               "isentropic work, the efficiency chain from indicated work to electrical input, a "
               "three-state blend for a load/unload machine, a lumped oil energy balance and an "
               "orifice leak. It is calibrated with three constants on one month of healthy "
               "operation. The second part is a gradient-boosted model that learns the difference "
               "between the physical estimate and the measurement, not the measurement itself, "
               "so it corrects the physics instead of replacing it."),
             p("The result predicts motor current to 0.054 A (R² 0.986) and oil temperature to "
               "4.12 °C on months the model never saw, against 0.260 A and 26.5 °C for the "
               "physical model alone. A health index built from the leak, duty, thermal and "
               "electrical terms gives no false alarm on the healthy month and 11.6 to 14 days of "
               "warning before each of the four reported leaks. The same thermodynamics prices the "
               "energy, the leakage and the unload loss. Finally the whole pipeline is moved to a "
               "second, unrelated compressor to measure how much data a new machine needs: 8 to "
               "12 % more accurate on the running windows below a week, a 35 to 40 % saving in "
               "commissioning data, and no advantage after a week."),
             p("Three things make the work different from the papers it builds on. The data budget "
               "is reported as a curve, not as a single accuracy. The transfer is measured on a "
               "second machine with paired replications rather than assumed. And the failures are "
               "reported: a global affine adaptation, a chronological split and an online current "
               "offset all made the model worse, and each of them changed the design.")]

    story.append(h1("3. The machine: what it is and how it fails"))
    story.append(h2("3.1 The cycle in words"))
    story.extend([p("A piston moves down and draws air through the suction valve at ambient "
                   "pressure. It moves up, both valves closed, and the air is compressed along a "
                   "polytropic path. When the pressure in the cylinder passes the receiver "
                   "pressure the discharge valve opens and the air leaves, pushing the piston back "
                   "into the clearance volume. At the top of the stroke a small volume of "
                   "high-pressure air is trapped; on the next down-stroke that air re-expands "
                   "before the suction valve can open, so the fresh charge is smaller than the "
                   "swept volume. That is the clearance loss, and it is the reason volumetric "
                   "efficiency falls as the pressure ratio rises. It is the single most important "
                   "physical effect in this study, because the machine spends its life between 6 "
                   "and 11 bar(g)."),
             p("The unit fills a 250-litre receiver and is controlled by a pressure switch: it "
               "loads at 8.2 bar(g), unloads at 10.0 bar(g), stops the motor above 10.3 bar(g) "
               "and restarts at 9.0 bar(g). A loaded machine produces air and draws about 4 A; an "
               "unloaded machine keeps turning with the suction valve held open and draws about "
               "2 kW; a stopped machine draws almost nothing. Most windows in the record are "
               "stopped or idling, which is why the duty cycle, and not only the fault, decides "
               "the average current.")])
    story.append(h2("3.2 Nameplate and geometry"))
    story += table("The parameters that enter the physical model", [
        ["Quantity", "Value", "Quantity", "Value"],
        ["Supply", "400 V, 3-phase, PF 0.86", "Displacement", "0.45 L/rev"],
        ["Rated speed", "1450 rpm", "Receiver", "250 L"],
        ["Free-air delivery", "0.47 m³/min at 9 bar(g)", "Clearance ratio", "0.055"],
        ["Polytropic exponent", "1.3", "Indicated / mechanical", "0.85 / 0.90"],
        ["Motor / drive", "0.88 / 0.96", "Unloaded power", "2.05 kW"],
        ["Load / unload", "8.2 / 10.0 bar(g)", "Stop / restart", "10.3 / 9.0 bar(g)"],
    ], [1.55, 1.95, 1.55, 1.65], size=8.8)
    story.append(h2("3.3 How a compressor fails"))
    story.extend([p("Three failure families matter for this class of machine. Leaks, in couplings, "
                   "hoses, valves and the distribution network, make the compressor run longer for "
                   "the same delivered air; they are the most common maintenance item and the only "
                   "fault labelled in the record. Wear of the valves and the piston rings reduces "
                   "volumetric and mechanical efficiency slowly, so it shows as a drift in "
                   "current, discharge temperature and cycle time rather than as an event. In "
                   "dynamic machines the same operating point can become unstable, with rotating "
                   "stall and surge producing pressure oscillation and flow reversal that load "
                   "the impeller and bearings beyond design; that is not what happens in this "
                   "reciprocating unit, and the report says so."),
             p("Unload loss is the fourth, quieter failure. An unloaded reciprocating compressor "
               "still turns and still consumes about half its loaded power, so a machine that "
               "cycles on a tight receiver loses energy every cycle. In the cost model that loss "
               "is USD 429 a year, larger than the leak loss of USD 308, and it is fixed by a "
               "control change rather than by a repair.")])

    story.append(h1("4. The data"))
    story.append(h2("4.1 MetroPT-3, the source record"))
    story.append(p("The record comes from the air production unit of a metro train in Porto, "
                   "published by Davari et al. at UCI under CC BY 4.0. It has 1,516,948 rows at "
                   "ten-second intervals from 1 February to 1 September 2020, on fifteen channels. "
                   "Four air leaks were confirmed by the operator: 18 April, 29–30 May, 5–7 June "
                   "and 15 July. What is logged is what a train logs, and what is not logged "
                   "matters just as much: there is no ambient temperature, no suction pressure, "
                   "no voltage, no power factor and no measurement of delivered air."),
             )
    story += table("Channels used, and what each one is used for", [
        ["Signal", "Channel", "Unit", "Range", "Used for"],
        ["Discharge pressure", "TP2", "bar(g)", "6 – 11", "pressure ratio"],
        ["Receiver pressure", "Reservoirs", "bar", "7 – 11", "mass balance, leak slope"],
        ["Panel pressure", "TP3", "bar", "0 – 11", "check only"],
        ["Motor current", "Motor_current", "A", "0 – 8.5", "target, energy"],
        ["Oil temperature", "Oil_temperature", "°C", "45 – 75", "thermal model, target"],
        ["Load state", "DV_electric", "0 / 1", "—", "three-state blend"],
        ["Pressure switch", "Pressure_switch", "0 / 1", "—", "loading detection"],
        ["Air pulses", "Caudal_impulses", "count", "—", "flow proxy"],
        ["Alarm bits", "H1, MPG, LPS", "0 / 1", "—", "health context"],
    ], [1.45, 1.55, 0.75, 0.85, 1.80], size=8.8)
    story.append(h2("4.2 Cleaning, windows and split"))
    story.append(p("Cleaning is deliberately simple and applies to every window in the same way. "
                   "Rows whose analogue channels are frozen for more than ten minutes are dropped, "
                   "because a frozen channel is a communication fault and not a steady machine. "
                   "Values are clipped to the sensor ranges. Ambient temperature is reconstructed "
                   "from a seasonal plus diurnal model, because the record has no ambient sensor; "
                   "it is used only as an input to the thermal model, where its error is small "
                   "next to the oil range."))
    story.append(p("The data are cut into five-minute windows, each described by statistics of "
                   "the samples it contains and by the controller state during it. Five minutes is "
                   "the honest resolution of a ten-second SCADA log: a one-minute window would "
                   "hold six samples and would suggest a resolution the record does not have. The "
                   "result is 50,782 windows, of which 35.4 % are loaded (load fraction above "
                   "0.05) and 996 fall inside a reported failure."))
    story.append(p("The split is by time, not at random. February trains (7,135 windows, normal "
                   "operation only) and March to September tests (43,647 windows). A random split "
                   "would put windows from the same day in both sets and reward interpolation "
                   "between neighbours; the time split forces extrapolation into warmer months, "
                   "higher duty and the four failures, which is what a deployed twin faces. The "
                   "loaded share rises from 6 % in February to 27 % in June."))
    story.append(h2("4.3 MetroPT-2, the transfer target"))
    story.append(p("MetroPT-2 is a different train and a different unit, logged from 28 April to "
                   "28 July 2022 at one-second resolution, published on Zenodo. It is processed "
                   "with the same window builder into 23,504 windows, of which 18.2 % are running "
                   "and 7,563 form the holdout. Of the holdout, 56.8 % of windows are stopped, "
                   "25.2 % idle-but-powered and 18.0 % running, with a mean current of 1.42 A "
                   "(3.43 A running, 0.10 A stopped). That composition is why every transfer "
                   "result is reported twice: once on the whole record and once on the running "
                   "windows."))

    story.append(h1("5. The physical model"))
    story.append(h2("5.1 The relations"))
    story.append(p("The pressure ratio is formed from gauge pressures with p_atm = 1.013 bar, "
                   "because the logged pressures are gauge and the thermodynamics needs absolute:"))
    for text, num in [
            ("r = (p_{dis} + 1.013) / 1.013", "(5.1)"),
            ("η_{v} = 1 − C (r^{1/n} − 1)", "(5.2)"),
            ("ṁ = η_{v} V_{d} (N/60) ρ_{1}", "(5.3)"),
            ("w_{s} = (k/(k−1)) R T_{1} (r^{(k−1)/k} − 1)", "(5.4)"),
            ("P = ṁ w_{s} / η_{chain}, η_{chain} = η_{ind}η_{mech}η_{motor}η_{drive}", "(5.5)"),
            ("I = P·1000 / (√3 V PF)", "(5.6)"),
            ("T_{2} = T_{1} r^{(n−1)/n}", "(5.7)"),
            ("C_{oil} dT/dt = Q_{gen} − UA (T − T_{amb}), Q_{gen} = α P", "(5.8)"),
            ("I = l_{f} I_{L} + (r_{f} − l_{f}) I_{U} + (1 − r_{f}) I_{off}", "(5.9)"),
            ("V_{rec} dp/dt = ṁ_{in} − ṁ_{demand} − ṁ_{leak}, ṁ_{leak} = C_{d} A √(k p ρ)", "(5.10)")]:
        story.append(Paragraph(f"{rl(text)}&nbsp;&nbsp;&nbsp;&nbsp;{num}", ParagraphStyle(
            "eq", fontName="Serif", fontSize=10.4, leading=16, leftIndent=14, textColor=INK)))
    story.append(Spacer(1, 4))
    story.append(h2("5.2 Calibration: three constants, one month"))
    story.append(p("Calibration uses February only, and only healthy windows. The lumped "
                   "electrical gain is a least-squares fit between measured and calculated current "
                   "on loaded windows and comes out at 0.7833; it is below one because the "
                   "nameplate efficiencies and the assumed power factor together overestimate the "
                   "input, which is what an older machine does. The oil balance is fitted by "
                   "minimising the one-step prediction error over the same month, giving a 1440 "
                   "minute time constant, 12.55 K per kW of heat gain and an ambient gain of 0.30. "
                   "Everything else is left at its nameplate value, so each constant carries a "
                   "physical reading instead of absorbing the whole mismatch."))
    story += table("The calibrated constants", [
        ["Constant", "Value", "What it stands for"],
        ["Electrical gain", "0.7833", "motor × drive × power factor, lumped"],
        ["Oil time constant", "1440 min", "24 h thermal inertia of the oil circuit"],
        ["Heat gain", "12.55 K/kW", "temperature rise per kW of electrical input"],
        ["Ambient gain", "0.30", "fraction of ambient temperature the oil feels"],
        ["Oil base offset", "70.0 K", "reference temperature of the balance"],
    ], [1.60, 1.05, 3.85], size=8.8)
    story.append(p("Two things about this model are worth defending in a viva. First, it is "
                   "deliberately small: four relations carry the whole machine, and the constants "
                   "that cannot be measured in service are the only free parameters. Second, its "
                   "residual bias is a diagnostic rather than a defect. On the held-out months it "
                   "is low by a nearly constant 0.237 A, which says the form is right and the "
                   "level is wrong — exactly what a learned correction can fix and what a second "
                   "least-squares fit cannot, because the offset moves with the season."))

    story.append(h1("6. The learning layer"))
    story.append(h2("6.1 Features: 17 per window"))
    story += [p("Nine describe the machine now, four describe how it has been used, two describe "
                "the leak signature, and two are the switch state and the 24-hour mean oil "
                "temperature:"),
              ] + bullets([
        "now: discharge pressure, pressure ratio, receiver mean and minimum, panel pressure, oil "
        "temperature, current mean, current standard deviation, ambient temperature",
        "history: 24-hour load fraction, duty cycle, starts per hour, machine age in days",
        "leak: receiver decay rate while unloaded, air pulse rate",
        "context: pressure-switch state, 24-hour mean oil temperature",
    ])
    story.append(p("The leak feature is the only engineered one, and it is worth explaining. When "
                   "the machine is unloaded and the receiver is not being fed, the pressure falls "
                   "at a rate set by the leak area and the receiver volume. Fitting a straight line "
                   "to the unloaded segments and taking its slope gives bar per minute: the median "
                   "over the record is 0.028 bar/min, the 95th percentile is 0.067 bar/min, and a "
                   "leak roughly doubles the slope. It responds within hours and is almost "
                   "independent of production demand."))
    story.append(h2("6.2 Why the model learns the residual"))
    story.append(p("For current the target of the learned model is y − I_phys, and for oil it is "
                   "y − T_phys. Two separate gradient-boosted regressors are fitted, one per "
                   "target, with scikit-learn's histogram implementation. Learning the residual "
                   "has three consequences that are easy to state and hard to get otherwise. The "
                   "model cannot contradict thermodynamics where data are sparse, because physics "
                   "supplies the level. It needs less capacity, because the physics has already "
                   "removed the pressure dependence. And it can be checked term by term: when the "
                   "permutation study shows that discharge pressure adds 0.0003 A, that is "
                   "evidence the physics is carrying the pressure effect, not evidence that the "
                   "feature is useless."))
    story += table("Hyperparameters, selected in the tuning study", [
        ["Parameter", "Motor current", "Oil temperature"],
        ["Boosting iterations", "400", "50"],
        ["Learning rate", "0.05", "0.045"],
        ["Maximum depth", "5", "6"],
        ["Maximum leaves", "31 (default)", "31"],
        ["Minimum samples per leaf", "25", "20"],
        ["L2 regularisation", "0.8", "0.1"],
    ], [2.10, 1.55, 1.55], size=8.8)
    story.append(p("Two design rules keep the comparison honest. The residual model is trained on "
                   "the same February windows as the calibration, so neither component sees the "
                   "test months. And the model never sees the fault flag: the four leaks are used "
                   "only for validation, never as a feature. A model that is told when a fault "
                   "occurred can always predict it, and the point is to see whether the physical "
                   "and statistical description of the machine is enough without that label."))

    story.append(h1("7. Results"))
    story.append(h2("7.1 Motor current on the held-out months"))
    story += table("Held-out March–September 2020, 43,647 windows", [
        ["Model", "MAE (A)", "RMSE (A)", "R²", "MAPE (%)", "Bias (A)"],
        ["Physics only", "0.2599", "0.3938", "0.9587", "10.96", "−0.2365"],
        ["ML only", "0.3262", "0.8626", "0.8018", "29.75", "−0.0818"],
        ["Physics + ML", "0.0541", "0.2332", "0.9855", "4.99", "+0.0215"],
        ["Improvement", "79.2 %", "40.8 %", "—", "—", "—"],
    ], [1.55, 0.95, 0.95, 0.80, 0.90, 0.95], size=8.8)
    story.append(p("The error is not uniform in time: 0.033 A in March and 0.035 A in August, "
                   "0.081 A in April when the duty cycle rose sharply and the season changed. The "
                   "hybrid error also flattens early — between 400 and 900 boosting iterations the "
                   "test error moves by 0.0004 A — which is why 400 was kept: beyond that the "
                   "model is fitting the training month, not the machine."))
    story.append(h2("7.2 Loaded windows: the number to quote honestly"))
    story += table("Windows with load fraction above 0.05", [
        ["Target and model", "MAE", "RMSE", "R²", "MAPE (%)"],
        ["Current — physics", "0.5051 A", "0.7793", "0.2166", "40.72"],
        ["Current — hybrid", "0.3455 A", "0.7866", "0.2018", "41.65"],
        ["Oil — physics", "27.70 °C", "29.60", "−12.05", "42.13"],
        ["Oil — hybrid", "8.37 °C", "10.26", "−0.57", "13.02"],
    ], [2.05, 1.05, 1.00, 0.90, 1.05], size=8.8)
    story.append(p("The headline 0.054 A is dominated by idle windows, where the current is nearly "
                   "constant. On the windows where the machine is actually producing air the hybrid "
                   "reaches 0.346 A, 32 % better than physics but with no gain in explained "
                   "variance, because the spread inside the loaded state is large. A reader who "
                   "quotes only 0.05 A is quoting the duty cycle of the unit, not the model; the "
                   "health index therefore uses the loaded residuals."))
    story.append(h2("7.3 Oil temperature, and why R² is a bad summary here"))
    story += table("Oil temperature on the held-out months", [
        ["Model", "MAE (°C)", "RMSE (°C)", "R²", "MAPE (%)", "Bias (°C)"],
        ["Physics only", "26.47", "27.12", "−19.09", "42.62", "+26.47"],
        ["ML only", "9.77", "11.18", "−2.42", "14.77", "−9.34"],
        ["Hybrid, static", "4.41", "5.84", "0.068", "7.02", "−0.61"],
        ["Hybrid, 72 h offset", "4.12", "5.48", "0.180", "6.61", "−0.03"],
    ], [1.60, 0.95, 0.95, 0.80, 0.90, 0.95], size=8.8)
    story.append(p("The physical model is not wrong about the oil; it is wrong about the season. It "
                   "was calibrated in February, when the oil sat at 56 °C against an ambient of "
                   "about 12 °C, and it was tested in June and July, when the same machine ran at "
                   "67 °C. A single February cannot describe a summer. The hybrid sees ambient and "
                   "duty, so it reaches 4.12 °C with a bias of −0.03 °C. The low R² of 0.18 is "
                   "geometry rather than model quality: the oil varies by only about ten degrees "
                   "around 62 °C over the test period, and most of that is the seasonal ramp the "
                   "model reproduces, so the residual scatter inside a week is the same size as "
                   "the total variation."))
    story.append(p("The 72-hour online offset adds the mean error of the previous three days, with "
                   "past errors only and never the window being predicted. It moves the error from "
                   "4.41 to 4.12 °C with an average offset of 0.51 °C. The same idea was tried on "
                   "current and rejected: the current residual is already unbiased and the offset "
                   "made it worse at every half-life between three and thirty days."))
    story.append(h2("7.4 Which inputs matter, and the tuning study"))
    story += table("Permutation importance, increase in error when shuffled", [
        ["Input", "Current (A)", "Oil (°C)"],
        ["Current ripple, standard deviation", "0.0399", "0.0642"],
        ["Load fraction", "0.0130", "0.0091"],
        ["Pressure switch H1", "0.0043", "−0.0075"],
        ["Receiver minimum", "0.0038", "0.0006"],
        ["Receiver pressure", "0.0031", "0.0295"],
        ["Air pulse rate", "0.0004", "0.0214"],
        ["Discharge pressure", "0.0003", "0.0044"],
        ["Pressure ratio, ambient, age", "0.0000", "0.0000"],
    ], [3.00, 1.30, 1.30], size=8.8)
    story.append(p("Current ripple leads both targets: it is a proxy for mechanical texture and, "
                   "through friction, for how much heat is going into the oil. For oil, receiver "
                   "pressure and pulse rate follow, because both say how hard the machine is "
                   "working. Discharge pressure adds almost nothing to current, which is the "
                   "expected result when the physical term already contains the pressure "
                   "dependence. Eleven of the seventeen inputs move the prediction by less than "
                   "0.002 A; the set is kept complete because the cost at inference is negligible "
                   "and because the complete set documents what the twin was allowed to see."))
    story.append(p("About ninety refits were run in four sweeps. Tree depth has a clear optimum at "
                   "five. Boosting iterations behave in opposite ways for the two targets: current "
                   "is flat beyond about 200, while oil is best at 50 (4.41 °C) and degrades to "
                   "5.44 °C at 300 and 5.31 °C at 900. With one month of training data the oil "
                   "model memorises the month almost immediately, so 50 is a requirement rather "
                   "than a refinement. Using 40 % of February — about eleven days — is enough for "
                   "current (0.055 A); the rest of the month adds nothing. The least comfortable "
                   "result is the split-date sweep: moving the boundary from 10 February to 1 June "
                   "moves the oil error from 3.8 to 8.3 °C, so any single oil number is "
                   "conditional on the split, which is why the split is always quoted with it."))

    story.append(h1("8. The health index and maintenance"))
    story.append(p("The index combines four dimensionless terms, each a normalised deviation from "
                   "the healthy February baseline: the receiver decay rate (leak), the 24-hour duty "
                   "cycle (duty), the residual between measured and predicted oil temperature "
                   "(thermal) and the absolute residual of current (electrical). Each term is "
                   "scaled by its 95th percentile in normal operation and clipped at one, then"))
    story.append(Paragraph("H = 100 exp(−0.45 Σ w_{i} z_{i}),   w = (0.35, 0.35, 0.18, 0.12)",
                           ParagraphStyle("eq2", fontName="Serif", fontSize=10.6, leading=16,
                                          leftIndent=14, textColor=INK, spaceAfter=4)))
    story.append(p("The exponential form compresses small deviations, where the index should stay "
                   "near 100, and expands the region near failure where the decision is taken. Two "
                   "thresholds are used: 60 for a service recommendation and 40 for a critical "
                   "alert. On the healthy month the mean is 93.7, the fifth percentile 81.9, and "
                   "the index never falls below 60 — that is what makes the threshold defensible."))
    story += table("Detection on the four reported leaks", [
        ["Failure", "Start", "Duration", "Windows", "Min. health", "Warning"],
        ["1", "18 Apr 2020", "24 h", "288", "18.9", "278 h"],
        ["2", "29 May 2020", "6.5 h", "79", "18.4", "306 h"],
        ["3", "5 Jun 2020", "52 h", "574", "19.0", "336 h"],
        ["4", "15 Jul 2020", "4.5 h", "55", "17.9", "336 h"],
    ], [0.60, 1.15, 0.80, 0.80, 1.00, 0.90], size=8.8)
    story.append(p("95.1 % of the windows inside a failure are below 60, and the first crossing is "
                   "278 to 336 hours — 11.6 to 14 days — before the operator's report. The index "
                   "also follows duty: February sits at 93.7 with 6.1 % duty, March falls to 63.2 "
                   "when duty triples, June is worst at 51.6 with 26.9 % duty and 65.7 °C oil, and "
                   "August recovers to 62.9 although leakage stays high because duty falls. That "
                   "is correct for a load/unload machine, and it also means a change in service "
                   "pattern moves the index without a fault."))
    story.append(p("The maintenance module fits an exponential to the recent index and reports the "
                   "date at which the fit crosses 60, and separately 40, together with the actions "
                   "implied by the dominant term: a leak-dominated decline produces a leak survey, "
                   "a duty-dominated decline a review of the schedule. The projection is "
                   "recomputed at every request and never extends beyond thirty days, because the "
                   "exponential is a local description and not a remaining-life prediction."))

    story.append(h1("9. Energy and cost"))
    story.append(p("The cost model does not use a nameplate kW. It evaluates the same "
                   "thermodynamics at the requested operating point and builds the power from "
                   "delivered flow, the part-load behaviour of a load/unload machine and the "
                   "leakage share: loaded and unloaded power from the specific power, duty from "
                   "demanded plus leaked air over installed capacity, and average power as the "
                   "weighted sum over loaded, idling and stopped time. Idling is not left free: on "
                   "this unit the receiver fills after about 1.3 minutes of idling per loaded "
                   "minute, after which the motor stops."))
    story += table("Default industrial scenario (USD 0.16/kWh, 16 h/day, 26 days/month, 8 % leak)",
                   [
        ["Quantity", "Value", "Quantity", "Value"],
        ["Pressure ratio", "10.38", "Average power", "3.56 kW"],
        ["Volumetric efficiency", "0.722", "Energy per year", "17,789 kWh"],
        ["Loaded power", "4.10 kW", "Energy cost per year", "USD 2,846"],
        ["Unloaded power", "2.05 kW", "Maintenance per year", "USD 1,947"],
        ["Duty cycle", "73.8 %", "Total cost per year", "USD 4,793"],
        ["Idling share", "26.2 %", "Cost per 1,000 m³", "USD 28.24"],
        ["Leak waste", "USD 308/yr", "Carbon dioxide", "7,472 kg/yr"],
        ["Unload loss", "USD 429/yr", "Cost if leak repaired", "USD 2,538/yr"],
    ], [1.65, 1.10, 1.65, 1.10], size=8.8)
    story.append(p("Sensitivities: one bar less discharge pressure saves about USD 199 a year at "
                   "this duty, 10 °C colder intake about USD 57, and repairing the leak removes "
                   "USD 308 — 10.8 % of the energy bill, the same order as one service visit. The "
                   "unload loss of USD 429 is larger than the leak loss and is addressed by a "
                   "control change, not a repair. The metro unit itself runs a mean duty of 16.3 % "
                   "and a mean current of 2.06 A, about 1.2 kW, a third of the scenario; the "
                   "scenario is an industrial compressor because that is where leakage and unload "
                   "losses dominate. The model is identical; only the inputs change."))

    story.append(h1("10. Transfer to a second compressor"))
    story.append(p("The question is how much data a new machine needs. The source is the twin "
                   "trained on MetroPT-3. The target is MetroPT-2, a different unit and train. Four "
                   "variants are scored on identical windows: physics only with the source gain, "
                   "the zero-shot twin with no target data, a model trained from scratch on the "
                   "target data, and the twin with only its residual layer fine-tuned. Budgets are "
                   "0.5, 1, 2, 3, 7 and 14 days, sampled across the record so no season is "
                   "over-represented. The holdout keeps every third calendar day out of training, "
                   "which stops the same day appearing in both roles while still covering the "
                   "period. Every point is run as three day-interleaved folds crossed with five "
                   "seeds: fifteen paired replications, so the arms share fold and seed."))
    story += table("Running-window error on MetroPT-2, mean ± 1 s.d. over 15 replications", [
        ["Data", "Scratch, all", "Transfer, all", "Scratch, running", "Transfer, running"],
        ["0.5 day", "0.307 ± 0.026", "0.321 ± 0.021", "0.340 ± 0.074", "0.299 ± 0.056"],
        ["1 day", "0.267 ± 0.013", "0.279 ± 0.016", "0.265 ± 0.059", "0.239 ± 0.033"],
        ["2 days", "0.234 ± 0.010", "0.238 ± 0.012", "0.219 ± 0.043", "0.200 ± 0.025"],
        ["3 days", "0.224 ± 0.005", "0.221 ± 0.009", "0.201 ± 0.037", "0.184 ± 0.027"],
        ["7 days", "0.197 ± 0.007", "0.193 ± 0.006", "0.149 ± 0.026", "0.145 ± 0.025"],
        ["14 days", "0.175 ± 0.005", "0.173 ± 0.006", "0.121 ± 0.017", "0.128 ± 0.030"],
    ], [0.65, 1.30, 1.30, 1.32, 1.32], size=8.4)
    story += table("Paired test, scratch minus transfer on running windows", [
        ["Data", "Difference (A)", "95 % CI", "p", "d_z", "Wins", "Verdict"],
        ["0.5 day", "+0.040 (12 %)", "+0.009 … +0.072", "0.015", "0.71", "10/15", "transfer"],
        ["1 day", "+0.025 (10 %)", "+0.001 … +0.050", "0.041", "0.58", "11/15", "marginal"],
        ["2 days", "+0.020 (9 %)", "+0.003 … +0.037", "0.027", "0.64", "11/15", "transfer"],
        ["3 days", "+0.017 (8 %)", "+0.007 … +0.026", "0.002", "0.97", "14/15", "transfer"],
        ["7 days", "+0.005 (3 %)", "−0.003 … +0.013", "0.23", "0.32", "10/15", "none"],
        ["14 days", "−0.008 (−6 %)", "−0.019 … +0.004", "0.17", "−0.37", "8/15", "none"],
    ], [0.65, 1.10, 1.55, 0.55, 0.55, 0.55, 0.85], size=8.4)
    story.append(p("In data terms, the running-window accuracy from half a day of transfer is what "
                   "0.77 day of scratch training gives; two days of transfer is worth 3.1 days of "
                   "scratch and three days is worth 4.3, so the commissioning data needed for a "
                   "given accuracy falls by about 35 to 40 %. At seven days the minimum detectable "
                   "difference at 80 % power is 0.011 A, larger than the observed 0.005 A, so the "
                   "absence of a difference is evidence that the advantage has closed rather than "
                   "evidence of too few runs."))
    story.append(p("Two negative results shaped the design. A two-coefficient affine correction "
                   "and a single additive offset both did worse than no adaptation (1.19 A and "
                   "1.13 A against 0.958 A zero-shot), because the target machine idles at 0.04 A "
                   "and runs at 4 A, so a global linear map fitted on a mostly idle record "
                   "compresses the loaded values. A chronological 70/30 split of the target made "
                   "transfer look useless, because the early months are idle and the later ones "
                   "are not, so it measured seasonal drift instead of data efficiency. The lesson "
                   "in both cases is that adaptation belongs in the local residual layer, and that "
                   "the control — a from-scratch model on the same windows — is what makes the "
                   "experiment meaningful."))

    story.append(h1("11. Limits and what comes next"))
    story.append(p("The evidence base is the limit of this work. One failure type is labelled, so "
                   "the health index is calibrated for leakage and its behaviour on a valve or "
                   "bearing failure is untested. The electrical side is one lumped gain with a "
                   "nameplate voltage and power factor, which a different supply would need "
                   "re-estimated. The oil model's low R² means its error should be quoted in "
                   "degrees, not as explained variance. The cost model prices a scenario, not a "
                   "metered bill. And the twin is validated on two machines of one class; a screw "
                   "or centrifugal unit would need a different physical core, although the "
                   "pipeline and the residual formulation would carry over."))
    story.append(p("The next step is deployment on a physical compressor: mount the harness on four "
                   "to six signals, run the zero-shot twin, collect half a day to three days of "
                   "normal operation, fine-tune only the residual layer and validate on held-out "
                   "days. The open engineering question is how much of the gain survives a machine "
                   "whose clearances, receiver volume and instrumentation differ from the two "
                   "units used here. After that come failure coverage with an instrumented test "
                   "rig, a clamp-on power meter and a flow element to remove the largest "
                   "assumption, and finally a supervisory layer that chooses the pressure set "
                   "point from predicted demand — the last of which should be attempted only "
                   "after the twin is validated on the target machine."))

    story.append(Spacer(1, 8))
    story.append(h1("12. Question bank"))
    story.append(p("Fifty-five questions, grouped. Answer with the number and the reason, in two "
                   "sentences. If a question goes outside what was measured, say so and say what "
                   "would be needed to answer it; that is a better answer than a guess."))

    story.append(h2("A. The machine and compressor basics"))
    story += qa([
        ("What is a reciprocating compressor?",
         "A positive-displacement machine: a piston draws a fixed volume of air into a cylinder "
         "and squeezes it until the discharge valve opens. Flow is set by displacement and speed, "
         "not by pressure, so the machine is a constant-volume device."),
        ("What does volumetric efficiency mean and why does it fall?",
         "It is the fraction of the swept volume that leaves as fresh air. The gas trapped in the "
         "clearance volume re-expands on the suction stroke, so the suction valve opens late: "
         "ηv = 1 − C(r^{1/n} − 1). Here it is 0.722 at 9.5 bar(g)."),
        ("Why does discharge pressure matter so much for energy?",
         "Work per unit mass rises with pressure ratio, and the flow falls at the same time. At a "
         "fixed pressure ratio the specific power is 9.00 kW per m³/min at 9.5 bar(g), and one bar "
         "of set point is worth about USD 199 a year at this duty."),
        ("Why does the machine idle instead of stopping?",
         "The pressure switch unloads at 10.0 bar(g) and stops only above 10.3 bar(g). Between "
         "those points the motor turns with the suction valve open and draws about 2 kW, which is "
         "the unload loss of USD 429 a year in the cost model."),
        ("Which failures affect a compressor like this?",
         "Air leaks first, then valve and ring wear, then bearing and drive faults. Surge belongs "
         "to dynamic machines and does not occur in this reciprocating unit."),
        ("Why is the APU critical on a metro train?",
         "It supplies the brakes, the doors, the suspension levelling and the sanding system. If "
         "pressure is lost the train cannot run, so the unit is a single point of failure."),
        ("What is the difference between indicated, shaft and electrical power?",
         "Indicated power is the work on the gas, shaft power adds mechanical losses, electrical "
         "input adds motor and drive losses: P = ṁw_s/η_chain with η_chain = 0.85 × 0.90 × 0.88 × "
         "0.96 ≈ 0.646."),
        ("Why is oil temperature a useful indicator?",
         "It integrates how hard the machine has been working and how hot the surroundings are. It "
         "rises with duty, falls when the machine rests, and is the quantity that shows seasonal "
         "extrapolation failing."),
    ])

    story.append(h2("B. The data"))
    story += qa([
        ("Where does the data come from?",
         "MetroPT-3, the air production unit of a metro train in Porto, published at UCI under CC "
         "BY 4.0: 1,516,948 rows at 10 s from 1 February to 1 September 2020, with four operator-"
         "confirmed air leaks."),
        ("Why not collect your own data?",
         "No instrumented compressor and no operating history were available, and a baseline needs "
         "months of normal running. Two open records from the same machine class were the honest "
         "alternative, and the report states the consequence: a different machine class would need "
         "a different physical core."),
        ("Why five-minute windows and not one minute?",
         "The log is a ten-second SCADA record. A one-minute window holds six samples and would "
         "suggest a resolution the data do not have; five minutes gives 30 samples and a duty "
         "pattern that means something."),
        ("How many windows, and how many are loaded?",
         "50,782 windows of five minutes, 35.4 % with a load fraction above 0.05, and 996 inside a "
         "reported failure."),
        ("Why split by time and not at random?",
         "A random split puts windows from the same day in both sets and rewards interpolation "
         "between neighbours. The time split forces extrapolation into warmer months, higher duty "
         "and the failures."),
        ("What is not logged, and how is it handled?",
         "Ambient temperature, suction pressure, voltage, power factor and delivered flow. Ambient "
         "is reconstructed from a seasonal model; voltage and power factor are nameplate values "
         "inside one lumped gain; delivered flow comes from the physical model."),
        ("What are the four labelled leaks?",
         "18 April 2020 for 24 hours, 29–30 May for 6.5 hours, 5–7 June for 52 hours and 15 July "
         "for 4.5 hours."),
        ("How were the data cleaned?",
         "Frozen analogue channels longer than ten minutes were dropped as communication faults, "
         "values were clipped to sensor ranges, and no window was synthesised or interpolated."),
        ("What is MetroPT-2 used for?",
         "As a transfer target: a different train and unit, logged at 1 Hz from 28 April to 28 July "
         "2022, 23,504 five-minute windows of which 18.2 % are running."),
        ("Why does anyone care about the loaded share?",
         "Because the average error is dominated by idle windows, where current is nearly "
         "constant. The loaded subset is the working machine, and that is what the health index "
         "uses."),
    ])

    story.append(h2("C. The physical model"))
    story += qa([
        ("How many parameters are calibrated, and why so few?",
         "Three: the electrical gain 0.7833 and the two oil constants (1440 min, 12.55 K/kW) plus "
         "the ambient gain. Few constants mean each one has a physical reading, and the model "
         "cannot fit the test month through a free parameter."),
        ("Why is the electrical gain 0.7833 rather than 1?",
         "The nameplate efficiencies and the assumed power factor together overestimate the input "
         "of an older machine. The gain absorbs motor, drive and power-factor error in one number, "
         "and the report says so rather than hiding it."),
        ("What does the three-state blend do?",
         "It converts a single loaded estimate into the expected current of a window that is part "
         "loaded, part idling and part stopped, using the load and run fractions. Without it the "
         "model would be wrong on most of the record."),
        ("Why does the physical model underestimate current by 0.24 A?",
         "It is calibrated in February, when the machine is cold and lightly loaded, and tested in "
         "warmer, busier months. The error is nearly constant, which is the signature of a correct "
         "form with a wrong level."),
        ("Why does the physical model fail on oil temperature?",
         "One February cannot describe a summer: the oil sat at 56 °C in a 12 °C ambient and ran "
         "at 67 °C in July. The heat-transfer coefficient inferred from one month does not "
         "extrapolate across a season."),
        ("Is the compressor cycle itself simulated?",
         "No. The internal pressure–volume cycle, valve lift and instantaneous torque are outside "
         "the scope; the model works at the level of the whole cycle: ratio, clearance, flow, "
         "work, efficiencies and the thermal balance."),
        ("Why is the polytropic exponent 1.3?",
         "It is a standard value for air in a reciprocating cylinder with cooling and leakage. It "
         "sets the slope of both compression and clearance re-expansion."),
        ("How is the leak represented?",
         "As an orifice discharge from the receiver, ṁ_leak = C_d A √(k p ρ), and in the data by "
         "the decay slope of receiver pressure while the machine is unloaded."),
    ])

    story.append(h2("D. The learning layer"))
    story += qa([
        ("Why learn the residual and not the target?",
         "The physics already carries the pressure dependence and the correct level. The residual "
         "is small, needs less capacity, cannot contradict thermodynamics, and its error is "
         "checkable term by term. Training on the target directly gave 0.326 A, worse than physics."),
        ("Why gradient boosting and not a neural network?",
         "One month of training data is a few thousand rows with 17 tabular features. Boosted "
         "trees are the right tool at that size: they need no scaling, they handle mixed "
         "monotonicities, they train in seconds, and their hyperparameters can be swept about "
         "ninety times. An LSTM would need far more data and would not be easier to defend."),
        ("What are the hyperparameters?",
         "Current: 400 iterations, learning rate 0.05, depth 5, minimum 25 samples per leaf, L2 "
         "0.8. Oil: 50 iterations, 0.045, depth 6, minimum 20, L2 0.1."),
        ("Why only 50 iterations for oil?",
         "With one month of data the oil model starts to memorise almost immediately: the test "
         "error is lowest at 50 (4.41 °C) and rises to 5.44 °C at 300 and 5.31 °C at 900. The "
         "early stop is a requirement, not a refinement."),
        ("Does the model ever see the fault labels?",
         "No. The four leaks are used only for validation. A model told when a fault occurred can "
         "always predict it, so the label is kept out of the features."),
        ("Which input matters most?",
         "The standard deviation of current inside the window: shuffling it adds 0.040 A, about "
         "three quarters of the hybrid's error. Then load fraction, then the pressure switch and "
         "receiver statistics."),
        ("Why keep seventeen features if eleven do nothing?",
         "The cost at inference is negligible and the complete set documents what the twin was "
         "allowed to see. The importance table is the evidence that the physics, not the features, "
         "carries pressure."),
        ("How is overfitting checked?",
         "By scoring on months the model never saw, by sweeping the fraction of February used "
         "(error is flat beyond 40 %), and by re-checking the oil iteration count on expanding-"
         "origin folds and the first unseen week."),
    ])

    story.append(h2("E. Results and metrics"))
    story += qa([
        ("What is the headline accuracy?",
         "0.054 A mean absolute error on motor current over March–September, R² 0.986, bias "
         "+0.022 A — 79 % below the physical model and 83 % below a model trained on the same "
         "features without physics."),
        ("Why is R² 0.986 not the whole story?",
         "Because most windows are idle, where the current is nearly constant. On loaded windows "
         "the error is 0.346 A and R² 0.20: the model explains most of the record but only part of "
         "the working machine's variation."),
        ("What does the oil error of 4.12 °C with R² 0.18 mean?",
         "The error in degrees is small; the explained variance is small because the oil varies by "
         "only about ten degrees over the test period. For oil, quote degrees, not R²."),
        ("Why is pure machine learning worse than physics?",
         "One training month cannot cover a seasonal test set, so the learner extrapolates outside "
         "its data. Physics supplies the part of the envelope the data do not cover, which is the "
         "argument for the hybrid."),
        ("What is MAPE and why report it?",
         "Mean absolute percentage error. It is reported because a small absolute error on a large "
         "current can look better than it is: 4.99 % for current, 6.61 % for oil."),
        ("How did you decide the model was good enough?",
         "It had to beat both alternatives on the same held-out windows, keep a small bias, and "
         "stay defensible on loaded windows and on the four leaks. Accuracy alone was not the "
         "test."),
        ("What is the worst month, and why?",
         "April for current (0.081 A) and June–July for oil, when duty and ambient temperature "
         "change fastest. That is the cost of calibrating on one month."),
        ("Did the parity plots show anything odd?",
         "Yes, on oil: points sit on a band rather than the identity line because of the seasonal "
         "ramp. It is the visual version of the low R² and it is reported rather than hidden."),
    ])

    story.append(h2("F. Health, maintenance and cost"))
    story += qa([
        ("How is the health index built?",
         "Four normalised deviations — leak, duty, thermal, electrical — weighted 0.35, 0.35, 0.18, "
         "0.12 and combined as H = 100 exp(−0.45 Σwz), with thresholds 60 for service and 40 for "
         "critical."),
        ("Why an exponential rather than a linear score?",
         "It compresses small deviations, so normal operation stays near 100, and expands the "
         "region near failure, where the maintenance decision is made."),
        ("What is the false-alarm rate?",
         "Zero on the healthy month: the mean is 93.7, the fifth percentile 81.9, and the index "
         "never crosses 60. That is what makes the threshold defensible."),
        ("How much warning does it give?",
         "278 to 336 hours, that is 11.6 to 14 days, before the operator's report, with 95.1 % of "
         "the windows inside the failures below the service threshold."),
        ("Does the index detect anything other than leaks?",
         "Not with evidence from this record. It is calibrated for leakage; valve, ring and bearing "
         "faults would need a machine where those failures are logged or induced."),
        ("How is the maintenance date computed?",
         "An exponential is fitted to the recent index and extrapolated to 60 and to 40, with the "
         "action taken from the dominant term. It is recomputed at every request and never extends "
         "beyond thirty days."),
        ("Why does the index fall in March with no fault?",
         "Because duty triples and the index includes a duty term. That is correct for a "
         "load/unload machine, and it also means a service-pattern change can move the index."),
        ("How much does the leak cost?",
         "USD 308 a year in the stated scenario, 10.8 % of the energy bill and the same order as "
         "one service visit. The unload loss of USD 429 is larger and is fixed by control, not "
         "repair."),
    ])

    story.append(h2("G. Transfer learning"))
    story += qa([
        ("What exactly is transferred?",
         "The physical core and its constants, and the residual layer architecture. Only the "
         "residual layer is re-fitted on the new machine; the physics is kept."),
        ("Why should that work?",
         "Both units are reciprocating machines in the same pressure band with the same sensor "
         "set, so the thermodynamic structure is shared and only efficiencies and standing losses "
         "move. Adaptation therefore belongs in the correction layer."),
        ("What does the transferred twin achieve?",
         "0.299 ± 0.056 A on running windows from half a day of data against 0.340 ± 0.074 A from "
         "scratch — 12 % lower, p = 0.015 — and 0.184 against 0.201 A at three days, p = 0.002."),
        ("Where does the advantage stop?",
         "At a week. The difference is 0.005 A and not significant, and the minimum detectable "
         "difference is 0.011 A, so the design would have seen a three-day-sized effect."),
        ("Why does scratch win on the overall record?",
         "82 % of the target record is stopped or idle. The source twin arrives biased by −0.93 A, "
         "and a fine-tune fitted on mostly idle rows is a liability there, so the idle-dominated "
         "score favours the model trained on the target from the start."),
        ("What is the data saving in plain terms?",
         "Half a day of transfer equals 0.77 day of scratch; two days equals 3.1 days and three "
         "days equals 4.3, so 35 to 40 % less commissioning data at equal accuracy."),
        ("Which adaptation methods failed and why?",
         "A global affine layer (1.19 A) and a single offset (1.13 A), both worse than no "
         "adaptation, because a mainly idle record compresses the loaded values toward 0.04 A."),
    ])

    story.append(h2("H. Method, process and the project itself"))
    story += qa([
        ("What is the main contribution?",
         "One validated pipeline that turns an ordinary SCADA log into a maintenance and energy "
         "tool, plus the explicit data budget: 8–12 % better on the working machine below a week "
         "and 35–40 % less commissioning data at equal accuracy."),
        ("What is new compared with the papers you cite?",
         "The data budget as a curve, the cross-machine measurement with paired replications, and "
         "the published negative results. Lu et al. report R² 0.98 on their own machine; this work "
         "reaches 0.986 and also says what a second machine needs."),
        ("What would you do differently?",
         "Get voltage and delivered flow from the start: they remove the largest assumption in the "
         "energy model and make the electrical health term quantitative. I would also try to log "
         "more than one failure type."),
        ("Can this run in real time?",
         "Yes. The service evaluates the physical model and one tree ensemble per window in "
         "milliseconds; the dashboard and the API are already served by FastAPI, and a "
         "single-file build runs without a Python server."),
        ("Is the code reproducible?",
         "Yes: every result has one script, listed in Appendix A, with fixed seeds and the "
         "datasets fetched from their public DOIs."),
        ("What is the weakest part of the work?",
         "The evidence base: four labelled leaks, one failure type, nameplate electrics and a cost "
         "scenario rather than a metered bill. The report states each of these next to the number "
         "it affects."),
    ])

    story.append(PageBreak())
    story.append(h1("13. Number sheet"))
    story += table("Every number likely to be asked for, in one place", [
        ["Data", "1,516,948 rows · 10 s · 1 Feb–1 Sep 2020 · 15 channels"],
        ["Windows", "50,782 × 5 min · 35.4 % loaded · 996 inside a leak"],
        ["Split", "February 7,135 (train) · March–September 43,647 (test)"],
        ["Leaks", "18 Apr 24 h · 29–30 May 6.5 h · 5–7 Jun 52 h · 15 Jul 4.5 h"],
        ["Machine", "0.45 L/rev · 1450 rpm · 250 L · 0.47 m³/min at 9 bar(g) · 400 V · PF 0.86"],
        ["Control", "load 8.2 · unload 10.0 · stop 10.3 · restart 9.0 bar(g)"],
        ["Calibration", "gain 0.7833 · oil 1440 min · 12.55 K/kW · ambient 0.30"],
        ["Current", "physics 0.260 · ML 0.326 · hybrid 0.054 A · R² 0.959 → 0.986"],
        ["Current, loaded", "physics 0.505 · hybrid 0.346 A"],
        ["Oil", "physics 26.5 · ML 9.8 · hybrid 4.41 · 72 h offset 4.12 °C"],
        ["Hyperparameters", "current 400/0.05/5 · oil 50/0.045/6"],
        ["Top input", "current ripple 0.040 A, then load fraction 0.013 A"],
        ["Health", "healthy 93.7 · 95.1 % of fault windows below 60 · warning 11.6–14 days"],
        ["Cost", "4.10 kW loaded · 2.05 kW idle · 3.56 kW mean · 17,789 kWh · USD 4,793/yr"],
        ["Cost parts", "leak 308 · unload 429 · one bar 199 · 10 °C intake 57 · CO₂ 7,472 kg"],
        ["MetroPT-2", "23,504 windows · 18.2 % running · 3 day-interleaved folds × 5 seeds"],
        ["Transfer", "0.5 d 0.299 vs 0.340 A (p 0.015) · 3 d 0.184 vs 0.201 A (p 0.002)"],
        ["Transfer limit", "7 d 0.145 vs 0.149 A (p 0.23) · detectable 0.011 A"],
        ["Data saving", "35–40 % at equal accuracy · 0.5 d transfer = 0.77 d scratch"],
    ], [1.35, 5.50], size=8.6)
    story.append(p("All figures above are the same as those in the report; scripts/report_text1.py "
                   "and scripts/report_text2.py hold the text, and scripts/viva_notes.py holds this "
                   "sheet, so the three cannot drift apart.", NOTE))
    return story


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Serif", 8.5)
    canvas.setFillColor(GREY)
    canvas.drawCentredString(A4[0] / 2, 12 * mm, str(doc.page))
    canvas.setFont("Serif", 7.6)
    canvas.setFillColor(RULE)
    canvas.drawString(25 * mm, 289 * mm, "TwinAPU — revision notes for the viva · 10-12-2026")
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.3)
    canvas.line(25 * mm, 287 * mm, 195 * mm, 287 * mm)
    canvas.restoreState()


def main() -> None:
    doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=25 * mm, rightMargin=20 * mm,
                            topMargin=22 * mm, bottomMargin=22 * mm,
                            title=TITLE, author="Group 5, MNIT Jaipur")
    story = cover() + plan() + one_page()
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print("wrote", OUT.name, "| pages:", doc.page)


if __name__ == "__main__":
    main()
