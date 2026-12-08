"""
concise_deck.py -- derive a 21-slide version of GROUP_5_revised.pptx.

The full deck runs to 28 slides: two literature tables, separate research-gap and
objectives slides, a tuning study, a permutation-importance slide, a transfer-protocol
slide and a "why not the physical machine" slide. For a 15-20 minute presentation those
are appendix material, so this pass keeps one slide per idea:

  * literature review        two tables -> one table of the eight papers
  * research gap + objectives  two slides -> one two-column slide
  * dropped                  empty duplicate Introduction slide, tuning study,
                             input importance, transfer protocol, why-not slide
  * kept                     title, motivation, introduction, workflow, progress,
                             dataset, preparation, architecture, physics, validation,
                             hybrid comparison, MetroPT-2, transfer approach and
                             results, challenges, interface, next step, references

Titles, dates, slide numbers and the visual language come from the original deck; the
two merged slides are re-authored with the helpers in extend_deck.py, so the type,
colours and rules match the rest of the deck exactly.

Run:  .venv/bin/python scripts/concise_deck.py
Check: .venv/bin/python scripts/preview_deck.py --file GROUP_5_concise.pptx 5_6
"""
from __future__ import annotations

import pathlib
import sys

from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from extend_deck import (ACCENT, DARK, HEAD, MIN_PT, MUTED, band, bullets,  # noqa: E402
                         clear, emit, panel, polish, rule, table, tb)

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "GROUP_5_revised.pptx"
OUT = ROOT / "GROUP_5_concise.pptx"

LIT, GAP = 6, 8                    # 1-based positions in the source deck
VALIDATION = 15                    # "Validation of the Twin & Next Steps"
DROP = (4, 7, 9, 17, 18, 21, 23)


# --------------------------------------------------------------------------- helpers
def set_title(slide, text, subtitle) -> None:
    """Clear a slide back to its placeholders and give it a new title and subtitle."""
    clear(slide)
    head = slide.shapes.title
    head.text = text
    for run in head.text_frame.paragraphs[0].runs:
        run.font.name = "Times New Roman"
    tb(slide, 0.55, 0.88, 12.23, 0.60, subtitle, size=MIN_PT, color=HEAD)


def drop_slides(prs, indices) -> None:
    """Remove slides by 1-based position, dropping their relationships with them."""
    lst = prs.slides._sldIdLst
    els = list(lst)
    for i in sorted(indices, reverse=True):
        el = els[i - 1]
        prs.part.drop_rel(el.get(qn("r:id")))
        lst.remove(el)


# --------------------------------------------------------------------------- merged slides
def slide_literature(slide) -> None:
    set_title(slide,
              "Literature Review — Digital Twins, Monitoring and Energy",
              "Eight recent papers: twins and surrogate models [1]–[4]; monitoring, health and "
              "energy [5]–[8]. Only [4] recognises abnormal states, and none reports the data a "
              "second machine needs.")
    rows = [["Ref", "Author(s)", "Paper", "Reported result"],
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
    table(slide, 0.55, 1.52, [0.70, 2.55, 5.30, 3.68], rows, head_h=0.46, row_h=0.635)


def slide_gap_objectives(slide) -> None:
    set_title(slide, "Research Gap and Objectives",
              "Four gaps follow from the reviewed work; four objectives answer them in order.")

    panel(slide, 0.55, 1.44, 6.00, 4.56)
    tb(slide, 0.80, 1.56, 5.55, 0.34, "Gaps in the reviewed work", size=MIN_PT, bold=True,
       color=HEAD)
    rule(slide, 0.80, 1.92, 5.55, 0.02)
    bullets(slide, 0.80, 2.04, 5.55, [
        ("No data budget", "Accuracy stated, the data budget is not [1]–[4]."),
        ("No cross-machine test", "Tuned and scored only on its own unit [3], [4]."),
        ("No shared baseline", "Gain over physics-only is rarely reported."),
        ("Validation in parts", "Health, energy, accuracy studied apart [5]–[8]."),
    ], gap=0.30, numbered=True)

    panel(slide, 6.78, 1.44, 6.00, 4.56)
    tb(slide, 7.03, 1.56, 5.55, 0.34, "Objectives of this project", size=MIN_PT, bold=True,
       color=HEAD)
    rule(slide, 7.03, 1.92, 5.55, 0.02)
    bullets(slide, 7.03, 2.04, 5.55, [
        ("Build the data pipeline", "1.52 M samples into 5-minute windows."),
        ("Calibrate a physics baseline", "Clearance, isentropic work, 3-state blend."),
        ("Add and test learning", "Residual on physics, vs physics-only and ML."),
        ("Validate and transfer", "Held-out months, leaks, a second machine."),
    ], gap=0.30, numbered=True)

    band(slide, 0.55, 6.14, 12.23, 0.62,
         "Answer: one pipeline — calibrated physics → learned correction → held-out validation → transfer.")


def trim_validation(slide) -> None:
    """The concise deck keeps its own Next Step slide, so the third note here (transfer
    study and commissioning data) repeated it: drop that note and let the title follow."""
    head = slide.shapes.title
    head.text = "Validation of the Twin"
    for run in head.text_frame.paragraphs[0].runs:
        run.font.name = "Times New Roman"

    for sh in slide.shapes:
        if sh.has_text_frame and sh.text_frame.text.startswith("Out-of-sample accuracy"):
            tf = sh.text_frame
            tf.clear()
            emit(tf.paragraphs[0],
                 "Out-of-sample accuracy and detection on the four reported leaks.",
                 MIN_PT, False, HEAD)

    for note in [sh for sh in slide.shapes
                 if sh.has_text_frame and sh.text_frame.text.strip() == "Next steps"]:
        y = note.top
        doomed = [note]
        for sh in slide.shapes:                    # its rule and its body, both left-aligned
            if sh is note or abs(sh.left - note.left) > Inches(0.01):
                continue
            if abs(sh.top - (y + Inches(0.34))) < Inches(0.01) or \
                    abs(sh.top - (y + Inches(0.42))) < Inches(0.01):
                doomed.append(sh)
        for sh in doomed:
            sh._element.getparent().remove(sh._element)

    for sh in slide.shapes:                        # close the panel around the two notes left
        if (abs(Emu(sh.left).inches - 7.10) < 0.02 and abs(Emu(sh.top).inches - 1.44) < 0.02
                and abs(Emu(sh.width).inches - 5.68) < 0.02):
            sh.height = Inches(2.72)


# --------------------------------------------------------------------------- main
def main() -> None:
    prs = Presentation(str(SRC))
    slide_literature(prs.slides[LIT - 1])
    slide_gap_objectives(prs.slides[GAP - 1])
    trim_validation(prs.slides[VALIDATION - 1])
    drop_slides(prs, DROP)
    polish(prs)
    prs.save(str(OUT))

    print(f"{OUT.name}: {len(prs.slides)} slides ({len(DROP)} dropped, 2 merged)")
    for i, slide in enumerate(prs.slides, 1):
        head = slide.shapes.title
        print(f"  {i:2d}  {head.text.strip()[:66] if head is not None else '—'}")


if __name__ == "__main__":
    main()
