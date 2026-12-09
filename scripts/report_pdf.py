"""
report_pdf.py -- typeset the same report as a PDF, for checking the layout and for
submission when an editable file is not required.

The text is taken from scripts/report_text1.py and scripts/report_text2.py, so the PDF and
the DOCX always agree. Front-matter pages are numbered in lower-case roman, the chapters in
arabic; contents and the two lists are built from the captions during the pass itself.

Run:  .venv/bin/python scripts/report_pdf.py
"""
from __future__ import annotations

import pathlib
import re
import sys

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether,
                               NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer,
                               Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import report_text1 as T1  # noqa: E402
import report_text2 as T2  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIG = ROOT / "artifacts" / "report"
LOGO = ROOT / "assets" / "mnit-logo.png"
OUT = ROOT / "Minor-Project-Report.pdf"

FONTS = ROOT / ".venv/lib/python3.12/site-packages/matplotlib/mpl-data/fonts/ttf"
pdfmetrics.registerFont(TTFont("Serif", str(FONTS / "DejaVuSerif.ttf")))
pdfmetrics.registerFont(TTFont("Serif-Bold", str(FONTS / "DejaVuSerif-Bold.ttf")))
pdfmetrics.registerFont(TTFont("Serif-Italic", str(FONTS / "DejaVuSerif-Italic.ttf")))
pdfmetrics.registerFont(TTFont("Serif-BoldItalic", str(FONTS / "DejaVuSerif-BoldItalic.ttf")))
pdfmetrics.registerFontFamily("Serif", normal="Serif", bold="Serif-Bold",
                              italic="Serif-Italic", boldItalic="Serif-BoldItalic")

INK = colors.HexColor("#000000")
GREY = colors.HexColor("#2B2B2B")
RULE = colors.HexColor("#8C8C8C")
HEAD_FILL = colors.HexColor("#EFEFEF")

TEXT_W = 160 * mm
BODY = ParagraphStyle("Body", fontName="Serif", fontSize=11.5, leading=16.2,
                      alignment=TA_JUSTIFY, spaceAfter=4.0, textColor=colors.black,
                      allowWidows=0, allowOrphans=0)
BODY_FIRST = ParagraphStyle("BodyFirst", parent=BODY)
BULLET = ParagraphStyle("Bullet", parent=BODY, leftIndent=14, firstLineIndent=-14,
                        spaceAfter=4, leading=17)
CHAPTER_LABEL = ParagraphStyle("ChapterLabel", fontName="Serif-Bold", fontSize=13,
                               alignment=TA_CENTER, textColor=INK, spaceAfter=2)
CHAPTER_TITLE = ParagraphStyle("ChapterTitle", fontName="Serif-Bold", fontSize=17,
                               alignment=TA_CENTER, textColor=INK, spaceAfter=14, leading=22)
SECTION = ParagraphStyle("Section", fontName="Serif-Bold", fontSize=12.5, textColor=INK,
                         spaceBefore=14, spaceAfter=5, leading=17)
CAPTION = ParagraphStyle("Caption", fontName="Serif-Italic", fontSize=9.5, leading=13,
                         alignment=TA_CENTER, textColor=GREY, spaceBefore=5, spaceAfter=10)
TAB_CAPTION = ParagraphStyle("TabCaption", fontName="Serif-Bold", fontSize=9.5, leading=13,
                             textColor=GREY, spaceBefore=12, spaceAfter=5)
CELL = ParagraphStyle("Cell", fontName="Serif", fontSize=8.6, leading=11.4)
CELL_HEAD = ParagraphStyle("CellHead", parent=CELL, fontName="Serif-Bold")
EQ = ParagraphStyle("Eq", fontName="Serif-Italic", fontSize=11.5, leading=16, alignment=TA_CENTER)
EQ_NUM = ParagraphStyle("EqNum", fontName="Serif", fontSize=11, leading=16,
                        alignment=2, rightIndent=0)
FRONT_HEAD = ParagraphStyle("FrontHead", fontName="Serif-Bold", fontSize=14, alignment=TA_CENTER,
                            textColor=INK, spaceAfter=16)
BIB = ParagraphStyle("Bib", parent=BODY, fontSize=10, leading=12.0, leftIndent=22,
                     firstLineIndent=-22, spaceAfter=2.6)
CENTER = ParagraphStyle("Center", parent=BODY, alignment=TA_CENTER, spaceAfter=4)

TOKEN = re.compile(r"(_\{[^}]*\}|\^\{[^}]*\})")


def rl(text):
    """Convert _{..} / ^{..} markup to reportlab sub/superscript markup, escaping XML."""
    out = []
    for tok in TOKEN.split(str(text)):
        if not tok:
            continue
        if tok.startswith("_{"):
            out.append(f"<sub>{tok[2:-1]}</sub>")
        elif tok.startswith("^{"):
            out.append(f"<super>{tok[2:-1]}</super>")
        else:
            out.append(tok.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
    return "".join(out)


class ListTOC(TableOfContents):
    """A table of contents that listens to one notification kind only."""

    def __init__(self, kind):
        TableOfContents.__init__(self)
        self.kind = kind

    def notify(self, kind, stuff):
        if kind == self.kind:
            self.addEntry(*stuff)


class Report(BaseDocTemplate):
    """A4 report with a three-part table of contents and roman front matter."""

    def __init__(self, filename, **kw):
        BaseDocTemplate.__init__(self, filename, pagesize=A4, **kw)
        frame_front = Frame(30 * mm, 22 * mm, TEXT_W, 250 * mm, id="front",
                            leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        frame_main = Frame(30 * mm, 22 * mm, TEXT_W, 250 * mm, id="main",
                           leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([
            PageTemplate(id="front", frames=[frame_front], onPage=self.on_front),
            PageTemplate(id="main", frames=[frame_main], onPage=self.on_main),
        ])
        self.toc = ListTOC("TOCEntry")
        self.toc.levelStyles = [
            ParagraphStyle("TOC1", fontName="Serif-Bold", fontSize=10.5, leading=13,
                           textColor=INK, spaceBefore=3),
            ParagraphStyle("TOC2", fontName="Serif", fontSize=9.5, leading=12, leftIndent=16),
        ]
        self.toc.dotsMinLevel = 0
        self.toc.formatter = lambda p: roman(-p) if p < 0 else str(p)
        self.lof = ListTOC("LOFEntry")
        self.lof.levelStyles = [ParagraphStyle("LOF", fontName="Serif", fontSize=9.5, leading=13,
                                               rightIndent=30)]
        self.lof.dotsMinLevel = 0
        self.lot = ListTOC("LOTEntry")
        self.lot.levelStyles = [ParagraphStyle("LOT", fontName="Serif", fontSize=9.5, leading=13,
                                               rightIndent=30)]
        self.lot.dotsMinLevel = 0
        self.front_pages = 0
        self.seen_chapter = False

    # page furniture -------------------------------------------------------
    def on_front(self, canvas, doc):
        # the title page is counted as i but carries no printed number
        if doc.page == 1:
            return
        canvas.saveState()
        canvas.setFont("Serif", 9)
        canvas.setFillColor(GREY)
        canvas.drawCentredString(A4[0] / 2, 12 * mm, roman(doc.page))
        canvas.restoreState()

    def on_main(self, canvas, doc):
        number = doc.page - self.front_pages
        canvas.saveState()
        canvas.setFont("Serif", 9)
        canvas.setFillColor(GREY)
        canvas.drawCentredString(A4[0] / 2, 12 * mm, str(number))
        canvas.setFont("Serif", 8)
        canvas.setFillColor(RULE)
        canvas.drawString(30 * mm, 289 * mm, "TwinAPU — digital twin of a reciprocating air compressor")
        canvas.setStrokeColor(RULE)
        canvas.setLineWidth(0.3)
        canvas.line(30 * mm, 287 * mm, 190 * mm, 287 * mm)
        canvas.restoreState()

    # bookkeeping ----------------------------------------------------------
    def shown(self, page):
        """Page label used in the contents: arabic for the chapters, roman before them."""
        return max(1, page - self.front_pages)

    def toc_page(self, page):
        """Contents entry page number: a negative page marks a roman front-matter page."""
        if self.front_pages and page <= self.front_pages:
            return -page
        return max(1, page - self.front_pages)

    def afterFlowable(self, flowable):
        style = getattr(flowable, "style", None)
        name = getattr(style, "name", "")
        text = getattr(flowable, "text", "") if hasattr(flowable, "text") else ""
        if name == "FrontHead":
            entry = getattr(flowable, "toc_text", None)
            if entry:
                self.notify("TOCEntry", (0, entry, self.toc_page(self.page)))
        elif name == "ChapterTitle":
            if not self.seen_chapter:
                self.first_chapter_page = self.page
            self.seen_chapter = True
            entry = getattr(flowable, "toc_text", flowable.text)
            self.notify("TOCEntry", (0, entry, self.shown(self.page)))
        elif name == "Section":
            self.notify("TOCEntry", (1, flowable.text, self.shown(self.page)))
        elif name == "Caption":
            label = flowable.text.split(":")[0].replace("<i>", "").replace("</i>", "")
            self.notify("LOFEntry", (0, f"{label} — {flowable.text.split(': ', 1)[-1]}",
                                     self.shown(self.page)))
        elif name == "TabCaption":
            label = flowable.text.split(":")[0].replace("<b>", "").replace("</b>", "")
            self.notify("LOTEntry", (0, f"{label} — {flowable.text.split(': ', 1)[-1]}",
                                     self.shown(self.page)))


def roman(n):
    vals = [(10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    out = ""
    for value, sym in vals:
        while n >= value:
            out += sym
            n -= value
    return out


# --------------------------------------------------------------------------- flowables
def figure(name, caption, width_in, number):
    path = FIG / name
    with PILImage.open(path) as im:
        w, h = im.size
    width = width_in * 72
    img = Image(str(path), width=width, height=width * h / w)
    cap = Paragraph(f"Figure {number}: {rl(caption)}", CAPTION)
    cap.style = CAPTION.clone("Caption")
    cap.style.name = "Caption"
    return [KeepTogether([Spacer(1, 6), img, cap])]


def table(caption, header, rows, widths, number):
    cap = Paragraph(f"Table {number}: {rl(caption)}", TAB_CAPTION)
    cap.style = TAB_CAPTION.clone("TabCaption")
    cap.style.name = "TabCaption"
    data = [[Paragraph(rl(c), CELL_HEAD) for c in header]]
    for row in rows:
        data.append([Paragraph(rl(c), CELL) for c in row])
    scale = TEXT_W / (sum(widths) * 72)
    tbl = Table(data, colWidths=[w * 72 * scale for w in widths], repeatRows=1, hAlign="CENTER")
    tbl.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, RULE),
        ("BACKGROUND", (0, 0), (-1, 0), HEAD_FILL),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    return [CondPageBreak(70), cap, tbl, Spacer(1, 8)]


def plain_table(caption, header, rows, widths):
    """A table with a caption but no number, for the front matter."""
    cap = Paragraph(f"<b>{rl(caption)}</b>",
                    ParagraphStyle("PlainCaption", parent=TAB_CAPTION, textColor=GREY))
    data = [[Paragraph(rl(c), CELL_HEAD) for c in header]]
    for row in rows:
        data.append([Paragraph(rl(c), CELL) for c in row])
    scale = TEXT_W / (sum(widths) * 72)
    tbl = Table(data, colWidths=[w * 72 * scale for w in widths], hAlign="CENTER")
    tbl.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, RULE),
        ("BACKGROUND", (0, 0), (-1, 0), HEAD_FILL),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    return [cap, tbl, Spacer(1, 8)]


def equation(text, number):
    tbl = Table([[Paragraph(rl(text), EQ), Paragraph(number, EQ_NUM)]],
                colWidths=[TEXT_W - 52, 52])
    tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                             ("TOPPADDING", (0, 0), (-1, -1), 4),
                             ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return [tbl]


def heading(level, label, title, toc_title=None):
    par = Paragraph(label, CHAPTER_LABEL)
    par.style = CHAPTER_LABEL.clone("ChapterLabel")
    par.style.name = "ChapterLabel"
    head = Paragraph(rl(title), CHAPTER_TITLE)
    head.style = CHAPTER_TITLE.clone("ChapterTitle")
    head.style.name = "ChapterTitle"
    head.toc_text = toc_title or title
    return [par, head]


def section(text):
    par = Paragraph(rl(text), SECTION)
    par.style = SECTION.clone("Section")
    par.style.name = "Section"
    # a heading within four lines of the page foot starts the next page instead, so a
    # subsection never leaves a nearly empty page behind it
    return [CondPageBreak(78), par]


# --------------------------------------------------------------------------- story
def front_head(text, toc_title=None):
    """A centred front-matter heading, listed in the contents when a title is given."""
    par = Paragraph(text, FRONT_HEAD)
    if toc_title:
        par.toc_text = toc_title
    return par


def logo(width_mm=30):
    """The institute crest, centred, at the given printed width."""
    with PILImage.open(LOGO) as im:
        w, h = im.size
    img = Image(str(LOGO), width=width_mm * mm, height=width_mm * mm * h / w)
    img.hAlign = "CENTER"
    return img


def front_matter():
    """Cover page in the order of the departmental template, then the numbered front matter."""
    story = []
    story.append(Spacer(1, 22 * mm))
    story.append(Paragraph(rl(T1.TITLE),
                           ParagraphStyle("t", parent=CENTER, fontName="Serif-Bold", fontSize=17,
                                          leading=23, textColor=INK, spaceAfter=14)))
    story.append(Paragraph("A minor project report submitted in partial fulfilment of the requirements "
                           "for the degree of Bachelor of Technology",
                           ParagraphStyle("s", parent=CENTER, fontSize=10.5, leading=14, spaceAfter=20)))
    story.append(Paragraph("by", ParagraphStyle("by", parent=CENTER, fontName="Serif-Italic",
                                                fontSize=11, spaceAfter=10)))
    for name, roll in T1.STUDENTS:
        story.append(Paragraph(f"{rl(name)}  ({roll})",
                               ParagraphStyle("n", parent=CENTER, fontName="Serif-Bold",
                                              fontSize=11.5, spaceAfter=2)))
    story.append(Spacer(1, 20 * mm))
    story.append(Paragraph(T1.DEPARTMENT,
                           ParagraphStyle("d", parent=CENTER, fontName="Serif-Bold", fontSize=12,
                                          spaceAfter=18)))
    story.append(Paragraph("Submitted to",
                           ParagraphStyle("st", parent=CENTER, fontSize=10.5, spaceAfter=8)))
    story.append(logo(34))
    story.append(Spacer(1, 5 * mm))
    story.append(Paragraph(T1.INSTITUTE.upper(),
                           ParagraphStyle("i", parent=CENTER, fontName="Serif-Bold", fontSize=13,
                                          leading=17, textColor=INK, spaceAfter=2)))
    story.append(Paragraph("(An Institute of National Importance)",
                           ParagraphStyle("a", parent=CENTER, fontSize=9.5, spaceAfter=24)))
    story.append(Spacer(1, 22 * mm))
    story.append(Paragraph(T1.MONTH.upper(),
                           ParagraphStyle("m", parent=CENTER, fontName="Serif-Bold", fontSize=12,
                                          textColor=INK)))
    story.append(PageBreak())

    story.append(front_head("CERTIFICATE", "Certificate"))
    names = ", ".join(n for n, _ in T1.STUDENTS[:-1]) + " and " + T1.STUDENTS[-1][0]
    story.append(Paragraph(rl(
        f"This is to certify that the report entitled “{T1.TITLE}” being submitted by {names} to "
        f"the Malaviya National Institute of Technology Jaipur for the award of the degree of "
        f"Bachelor of Technology is a bonafide record of original research work carried out by them "
        f"under our supervision, in conformity with the rules and regulations of the institute. The "
        f"results contained in this report have not been submitted, in part or in full, to any other "
        f"university or institute for the award of any degree or diploma."), BODY))
    story.append(Spacer(1, 16))
    for name, role in ((T1.SUPERVISOR, "Supervisor, Assistant Professor"),
                        (T1.COSUPERVISOR, "Co-supervisor, Assistant Professor")):
        story.append(Paragraph("____________________________",
                               ParagraphStyle("sig", parent=CENTER, fontSize=11, spaceBefore=14)))
        story.append(Paragraph(rl(name), ParagraphStyle("nm", parent=CENTER,
                                                        fontName="Serif-Bold", fontSize=11)))
        story.append(Paragraph(f"{role}, {T1.DEPARTMENT}",
                               ParagraphStyle("rl", parent=CENTER, fontSize=9.5)))
        story.append(Paragraph(f"{T1.INSTITUTE}, {T1.PLACE}",
                               ParagraphStyle("pl", parent=CENTER, fontSize=9.5, spaceAfter=8)))
    story.append(Spacer(1, 14))
    story.append(Paragraph("<b>Date:</b>", BODY))
    story.append(PageBreak())

    story.append(front_head("ACKNOWLEDGEMENT", "Acknowledgement"))
    for para in T1.ACKNOWLEDGEMENT:
        story.append(Paragraph(rl(para), BODY))
    story.append(PageBreak())

    story.append(front_head("ABSTRACT", "Abstract"))
    story.append(Paragraph(rl(T1.ABSTRACT), BODY))
    story.append(PageBreak())
    return story


def build(front_pages, path):
    doc = Report(str(path), leftMargin=30 * mm, rightMargin=20 * mm,
                 topMargin=25 * mm, bottomMargin=22 * mm,
                 title=T1.TITLE, author=", ".join(n for n, _ in T1.STUDENTS))
    doc.front_pages = front_pages
    doc.first_chapter_page = None
    story = front_matter()

    story.append(Paragraph("CONTENTS", FRONT_HEAD))
    story.append(doc.toc)
    story.append(PageBreak())
    story.append(front_head("LIST OF FIGURES", "List of Figures"))
    story.append(doc.lof)
    story.append(PageBreak())
    story.append(front_head("LIST OF TABLES", "List of Tables"))
    story.append(doc.lot)
    story.append(PageBreak())
    story.append(Paragraph("NOMENCLATURE", FRONT_HEAD))
    story += plain_table("Symbols used in the report.",
                   ["Symbol", "Meaning", "Symbol", "Meaning"],
                   [["p", "pressure", "η", "efficiency"],
                    ["T", "temperature", "r", "pressure ratio"],
                    ["ṁ", "mass flow", "C", "clearance ratio"],
                    ["ρ", "density", "n", "polytropic exponent"],
                    ["V", "volume", "I", "motor current"],
                    ["N", "speed", "P", "power"],
                    ["H", "health index", "w", "specific work"],
                    ["z", "normalised deviation", "d, r", "duty, run fraction"]],
                   [0.85, 2.10, 0.85, 2.10])

    story.append(NextPageTemplate("main"))
    story.append(PageBreak())
    seen_any = False
    for chapter_text in (T1.CHAPTER1, T1.CHAPTER2, T1.CHAPTER3, T2.CHAPTER4,
                         T2.CHAPTER5, T2.CHAPTER6):
        first = True
        number = None
        counters = {"fig": 0, "tab": 0}
        for block in chapter_text:
            kind = block[0]
            if kind == "h1":
                if seen_any:
                    story.append(PageBreak())
                seen_any = True
                first = False
                counters = {"fig": 0, "tab": 0}
                number = block[1].split()[-1]
                shown_title = f"{number}. {block[2]}" if block[1].startswith("Chapter") else block[2]
                story += heading(0, block[1].upper(), block[2], shown_title)
            elif kind == "h2":
                story += section(block[1])
            elif kind == "p":
                story.append(Paragraph(rl(block[1]), BODY))
            elif kind == "bul":
                for i, item in enumerate(block[1], 1):
                    story.append(Paragraph(rl(item), BULLET, bulletText=f"{i}."))
                story.append(Spacer(1, 4))
            elif kind == "eq":
                story += equation(block[1], block[2])
            elif kind == "fig":
                counters["fig"] += 1
                story += figure(block[1], block[2], block[3], f"{number}.{counters['fig']}")
            elif kind == "tab":
                counters["tab"] += 1
                story += table(block[1], block[2], block[3], block[4],
                               f"{number}.{counters['tab']}")

    story.append(PageBreak())
    story += heading(0, "", "BIBLIOGRAPHY", "Bibliography")
    for entry in T2.BIBLIOGRAPHY:
        story.append(Paragraph(rl(entry), BIB))

    for block in T2.APPENDIX:
        if block[0] == "h1":
            story.append(PageBreak())
            story += heading(0, "APPENDIX A", block[2], f"Appendix A: {block[2]}")
        elif block[0] == "p":
            story.append(Paragraph(rl(block[1]), BODY))
        elif block[0] == "tab":
            story += table(block[1], block[2], block[3], block[4], "A.1")

    doc.multiBuild(story)
    return doc


def main():
    front = 0
    doc = None
    for _ in range(4):
        doc = build(front, OUT.with_suffix(".tmp.pdf"))
        found = doc.first_chapter_page or 9
        if found == front:
            break
        front = found
    doc = build(front, OUT)
    OUT.with_suffix(".tmp.pdf").unlink(missing_ok=True)
    print("wrote", OUT.name, "| pages:", doc.page, "| front matter:", front)


if __name__ == "__main__":
    main()
