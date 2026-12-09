"""
report_docx.py -- build the minor-project report as a Word document.

Front matter follows the departmental template (title page, certificate, acknowledgement,
abstract, contents, lists of figures and tables); the chapters follow the numbering of
scripts/report_text1.py and scripts/report_text2.py. Contents and the two lists are Word
fields, so they fill in and paginate with F9 (the document is set to update fields on open).

Run:  .venv/bin/python scripts/report_docx.py
"""
from __future__ import annotations

import pathlib
import re
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Mm, Pt, RGBColor

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import report_text1 as T1  # noqa: E402
import report_text2 as T2  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIG = ROOT / "artifacts" / "report"
OUT = ROOT / "Minor-Project-Report.docx"

INK = RGBColor(0x1F, 0x3B, 0x4D)
GREY = RGBColor(0x44, 0x44, 0x44)
TOKEN = re.compile(r"(_\{[^}]*\}|\^\{[^}]*\})")


# --------------------------------------------------------------------------- helpers
def add_runs(par, text, size=12, bold=False, italic=False, color=None, font="Times New Roman"):
    """Add text to a paragraph, turning _{..} / ^{..} into real sub- and superscripts."""
    for tok in TOKEN.split(str(text)):
        if not tok:
            continue
        sub = tok.startswith("_{")
        sup = tok.startswith("^{")
        body = tok[2:-1] if (sub or sup) else tok
        run = par.add_run(body)
        run.font.name = font
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic or sub or sup
        run.font.subscript = sub
        run.font.superscript = sup
        if color is not None:
            run.font.color.rgb = color


def field(par, instr, placeholder="", size=12, bold=False):
    """Insert a Word field (PAGE, TOC, ...) into a paragraph."""
    run = par.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    run._r.append(begin)

    run = par.add_run()
    instr_el = OxmlElement("w:instrText")
    instr_el.set(qn("xml:space"), "preserve")
    instr_el.text = instr
    run._r.append(instr_el)

    run = par.add_run()
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    run._r.append(sep)

    if placeholder:
        run = par.add_run(placeholder)
        run.font.size = Pt(size)
        run.font.bold = bold

    run = par.add_run()
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(end)


def page_number_footer(section, fmt="decimal", start=None):
    """Footer with a centred page number, in the requested number format."""
    sect = section._sectPr
    for old in sect.findall(qn("w:pgNumType")):
        sect.remove(old)
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:fmt"), fmt)
    if start is not None:
        pg.set(qn("w:start"), str(start))
    sect.append(pg)

    footer = section.footer
    footer.is_linked_to_previous = False
    par = footer.paragraphs[0]
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(0)
    field(par, " PAGE ", "1", size=10)


def body(doc, text, size=12, first=False, space_after=6):
    par = doc.add_paragraph()
    par.paragraph_format.line_spacing = 1.5
    par.paragraph_format.space_after = Pt(space_after)
    par.paragraph_format.space_before = Pt(0)
    par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    add_runs(par, text, size=size, color=RGBColor(0, 0, 0))
    return par


def chapter(doc, label, title):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(12)
    par.paragraph_format.space_after = Pt(2)
    add_runs(par, label.upper(), size=13, bold=True, color=INK)
    head = doc.add_paragraph(style="Heading 1")
    head.alignment = WD_ALIGN_PARAGRAPH.CENTER
    head.paragraph_format.space_before = Pt(0)
    head.paragraph_format.space_after = Pt(18)
    add_runs(head, title, size=17, bold=True, color=INK)


def section_head(doc, text):
    par = doc.add_paragraph(style="Heading 2")
    par.paragraph_format.space_before = Pt(14)
    par.paragraph_format.space_after = Pt(6)
    add_runs(par, text, size=13, bold=True, color=INK)


def bullets(doc, items):
    for i, item in enumerate(items, 1):
        par = doc.add_paragraph()
        par.paragraph_format.line_spacing = 1.3
        par.paragraph_format.space_after = Pt(5)
        par.paragraph_format.left_indent = Cm(0.95)
        par.paragraph_format.first_line_indent = Cm(-0.95)
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        add_runs(par, f"{i}.  ", size=12, bold=True)
        add_runs(par, item, size=12)


def equation(doc, text, number):
    par = doc.add_paragraph()
    par.paragraph_format.space_before = Pt(6)
    par.paragraph_format.space_after = Pt(6)
    par.paragraph_format.tab_stops.add_tab_stop(Inches(3.15), WD_TAB_ALIGNMENT.CENTER)
    par.paragraph_format.tab_stops.add_tab_stop(Inches(6.3), WD_TAB_ALIGNMENT.RIGHT)
    add_runs(par, "\t", size=12)
    add_runs(par, text, size=12, italic=True)
    add_runs(par, "\t" + number, size=12)


def figure(doc, name, caption, width, number):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(10)
    par.paragraph_format.space_after = Pt(4)
    par.add_run().add_picture(str(FIG / name), width=Inches(width))
    cap = doc.add_paragraph(style="FigCaption")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(12)
    add_runs(cap, f"Figure {number}: {caption}", size=10, italic=True, color=GREY)


def table(doc, caption, header, rows, widths, number, style="TabCaption"):
    cap = doc.add_paragraph(style=style)
    cap.paragraph_format.space_before = Pt(12)
    cap.paragraph_format.space_after = Pt(4)
    label = f"Table {number}: " if number else ""
    add_runs(cap, f"{label}{caption}", size=10, bold=True, color=GREY)

    tbl = doc.add_table(rows=1, cols=len(header))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    for i, text in enumerate(header):
        cell = tbl.rows[0].cells[i]
        cell.text = ""
        par = cell.paragraphs[0]
        par.paragraph_format.space_before = Pt(2)
        par.paragraph_format.space_after = Pt(2)
        add_runs(par, text, size=9.5, bold=True)
    for row in rows:
        cells = tbl.add_row().cells
        for i, text in enumerate(row):
            cells[i].text = ""
            par = cells[i].paragraphs[0]
            par.paragraph_format.space_before = Pt(2)
            par.paragraph_format.space_after = Pt(2)
            add_runs(par, text, size=9.5)
    for row in tbl.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = Inches(w)
    # repeat the header row when a table breaks across pages
    tr = tbl.rows[0]._tr
    trPr = tr.get_or_add_trPr()
    thr = OxmlElement("w:tblHeader")
    thr.set(qn("w:val"), "true")
    trPr.append(thr)
    return tbl


# --------------------------------------------------------------------------- front matter
def title_page(doc):
    for text, size, bold, before, after in [
            (T1.INSTITUTE.upper(), 15, True, 0, 4),
            ("(An Institute of National Importance)", 10.5, False, 0, 22),
            ("A MINOR PROJECT REPORT", 12.5, True, 0, 6),
            ("on", 12, False, 0, 20)]:
        par = doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.space_before = Pt(before)
        par.paragraph_format.space_after = Pt(after)
        add_runs(par, text, size=size, bold=bold, color=INK)

    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_after = Pt(24)
    add_runs(par, "“" + T1.TITLE + "”", size=17, bold=True, color=INK)

    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_after = Pt(18)
    add_runs(par, "Submitted in partial fulfilment of the requirements for the degree of", size=11.5)

    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_after = Pt(4)
    add_runs(par, "Bachelor of Technology", size=13, bold=True)

    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_after = Pt(26)
    add_runs(par, "by", size=11.5, italic=True)

    for name, roll in T1.STUDENTS:
        par = doc.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.space_after = Pt(2)
        add_runs(par, f"{name}  ({roll})", size=12.5, bold=True)

    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(26)
    par.paragraph_format.space_after = Pt(2)
    add_runs(par, T1.DEPARTMENT, size=12.5, bold=True)

    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_after = Pt(26)
    add_runs(par, T1.MONTH, size=12.5, bold=True)


def certificate(doc):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_after = Pt(18)
    add_runs(par, "CERTIFICATE", size=15, bold=True, color=INK)

    names = ", ".join(n for n, _ in T1.STUDENTS[:-1]) + " and " + T1.STUDENTS[-1][0]
    text = (f"This is to certify that the report entitled “{T1.TITLE}” being submitted by "
            f"{names} to the Malaviya National Institute of Technology Jaipur for the award of the "
            f"degree of Bachelor of Technology is a bonafide record of original research work "
            f"carried out by them under our supervision, in conformity with the rules and "
            f"regulations of the institute. The results contained in this report have not been "
            f"submitted, in part or in full, to any other university or institute for the award of "
            f"any degree or diploma.")
    body(doc, text, space_after=30)

    for label, name, role in (("Supervisor", T1.SUPERVISOR, "Assistant Professor"),
                              ("Co-supervisor", T1.COSUPERVISOR, "Assistant Professor")):
        par = doc.add_paragraph()
        par.paragraph_format.space_before = Pt(18)
        par.paragraph_format.space_after = Pt(0)
        add_runs(par, "____________________________", size=12)
        par = doc.add_paragraph()
        par.paragraph_format.space_after = Pt(0)
        add_runs(par, f"{name}", size=12, bold=True)
        par = doc.add_paragraph()
        par.paragraph_format.space_after = Pt(0)
        add_runs(par, f"{role}, {T1.DEPARTMENT}", size=11)
        par = doc.add_paragraph()
        par.paragraph_format.space_after = Pt(0)
        add_runs(par, f"{T1.INSTITUTE}, {T1.PLACE}", size=11)

    par = doc.add_paragraph()
    par.paragraph_format.space_before = Pt(20)
    add_runs(par, "Date: ", size=11.5, bold=True)


def front_heading(doc, text, space_after=12):
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_after = Pt(space_after)
    add_runs(par, text, size=15, bold=True, color=INK)


def toc_field(doc, instr, placeholder):
    par = doc.add_paragraph()
    par.paragraph_format.space_after = Pt(6)
    field(par, instr, placeholder, size=11)


# --------------------------------------------------------------------------- main
def main():
    doc = Document()

    # page setup and base styles
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin, sec.right_margin = Mm(30), Mm(20)
    sec.top_margin, sec.bottom_margin = Mm(25), Mm(22)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")

    for name, size, before, after in (("Heading 1", 17, 18, 12), ("Heading 2", 13, 14, 6)):
        style = doc.styles[name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = INK
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)

    for style_name in ("FigCaption", "TabCaption", "PlainCaption"):
        try:
            style = doc.styles.add_style(style_name, 1)     # paragraph style
        except ValueError:
            style = doc.styles[style_name]
        style.base_style = doc.styles["Normal"]
        style.font.size = Pt(10)
        style.font.name = "Times New Roman"

    ls = doc.styles["List Number"]
    ls.font.name = "Times New Roman"
    ls.font.size = Pt(12)

    # ---------------------------------------------------------------- front matter
    title_page(doc)

    doc.add_page_break()
    certificate(doc)

    doc.add_page_break()
    front_heading(doc, "ACKNOWLEDGEMENT")
    for para in T1.ACKNOWLEDGEMENT:
        body(doc, para)

    doc.add_page_break()
    front_heading(doc, "ABSTRACT")
    body(doc, T1.ABSTRACT)

    doc.add_page_break()
    front_heading(doc, "CONTENTS")
    toc_field(doc, r' TOC \o "1-2" \h \z \u ',
              "Right-click and choose Update Field to build the contents.")

    doc.add_page_break()
    front_heading(doc, "LIST OF FIGURES")
    toc_field(doc, r' TOC \h \z \t "FigCaption,1" ',
              "Right-click and choose Update Field to list the figures.")

    doc.add_page_break()
    front_heading(doc, "LIST OF TABLES")
    toc_field(doc, r' TOC \h \z \t "TabCaption,1" ',
              "Right-click and choose Update Field to list the tables.")

    doc.add_page_break()
    front_heading(doc, "NOMENCLATURE")
    table(doc, "Symbols used in the report.",
          ["Symbol", "Meaning", "Symbol", "Meaning"],
          [["p", "pressure", "η", "efficiency"],
           ["T", "temperature", "r", "pressure ratio"],
           ["ṁ", "mass flow", "C", "clearance ratio"],
           ["ρ", "density", "n", "polytropic exponent"],
           ["V", "volume", "I", "motor current"],
           ["N", "speed", "P", "power"],
           ["H", "health index", "w", "specific work"],
           ["z", "normalised deviation", "d, r", "duty, run fraction"]],
          [0.85, 2.10, 0.85, 2.10], None, style="PlainCaption")

    # ---------------------------------------------------------------- chapters
    doc.add_section(WD_SECTION.NEW_PAGE)
    # number the pages after both sections exist, so each sectPr gets its own settings:
    # roman in the front matter (the title page counts as i but prints no number),
    # arabic from 1 in the body
    page_number_footer(doc.sections[0], "lowerRoman", 2)
    page_number_footer(doc.sections[1], "decimal", 1)
    doc.sections[0].different_first_page_header_footer = True
    doc.sections[1].different_first_page_header_footer = False

    counters = {"fig": 0, "tab": 0}
    for chapter_text in (T1.CHAPTER1, T1.CHAPTER2, T1.CHAPTER3, T2.CHAPTER4,
                         T2.CHAPTER5, T2.CHAPTER6):
        number = None
        for block in chapter_text:
            kind = block[0]
            if kind == "h1":
                doc.add_page_break()
                counters["fig"] = counters["tab"] = 0
                number = block[1].split()[-1]
                chapter(doc, block[1], block[2])
            elif kind == "h2":
                section_head(doc, block[1])
            elif kind == "p":
                body(doc, block[1])
            elif kind == "bul":
                bullets(doc, block[1])
            elif kind == "eq":
                equation(doc, block[1], block[2])
            elif kind == "fig":
                counters["fig"] += 1
                num = f"{number}.{counters['fig']}"
                figure(doc, block[1], block[2], block[3], num)
            elif kind == "tab":
                counters["tab"] += 1
                num = f"{number}.{counters['tab']}"
                table(doc, block[1], block[2], block[3], block[4], num)

    # bibliography and appendix
    doc.add_page_break()
    chapter(doc, "", "BIBLIOGRAPHY")
    for entry in T2.BIBLIOGRAPHY:
        par = doc.add_paragraph()
        par.paragraph_format.line_spacing = 1.2
        par.paragraph_format.space_after = Pt(4)
        par.paragraph_format.left_indent = Cm(1.0)
        par.paragraph_format.first_line_indent = Cm(-1.0)
        par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        add_runs(par, entry, size=11)

    for block in T2.APPENDIX:
        kind = block[0]
        if kind == "h1":
            doc.add_page_break()
            counters["fig"] = counters["tab"] = 0
            chapter(doc, "APPENDIX A", block[2])
        elif kind == "p":
            body(doc, block[1])
        elif kind == "tab":
            counters["tab"] += 1
            table(doc, block[1], block[2], block[3], block[4], f"A.{counters['tab']}")

    # update fields (contents and the two lists) when the document is opened
    settings = doc.settings.element
    upd = OxmlElement("w:updateFields")
    upd.set(qn("w:val"), "true")
    settings.append(upd)

    doc.save(OUT)
    print("wrote", OUT.name)


if __name__ == "__main__":
    main()
