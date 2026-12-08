"""
preview_deck.py -- rough PNG render of selected slides, for layout checking.

There is no LibreOffice in this environment, so this draws every shape at its real
position and size, with the real text wrapped by the real font metrics. DejaVu Serif
is wider than Times New Roman, so a layout that fits here fits in PowerPoint.

Run:  python scripts/preview_deck.py [first_last]
"""
from __future__ import annotations

import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.util import Emu

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "artifacts" / "deck"
DPI = 100
FONT_PATH = (ROOT / ".venv/lib/python3.12/site-packages/matplotlib/mpl-data/fonts/ttf/"
             "DejaVuSerif.ttf")
FONT_BOLD = FONT_PATH.with_name("DejaVuSerif-Bold.ttf")


def font(pt, bold=False):
    return ImageFont.truetype(str(FONT_BOLD if bold else FONT_PATH), int(pt * DPI / 72))


TIMES_RATIO = 0.82   # DejaVu Serif is ~20 % wider than Times New Roman at the same size


def wrap(draw, text, fnt, max_px):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) * TIMES_RATIO <= max_px or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def render(slide, path):
    W = int(Emu(slide.part.package.presentation_part.presentation.slide_width).inches * DPI)
    H = int(Emu(slide.part.package.presentation_part.presentation.slide_height).inches * DPI)
    img = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(img)
    overflow = []

    for sh in slide.shapes:
        x = Emu(sh.left).inches * DPI
        y = Emu(sh.top).inches * DPI
        w = Emu(sh.width).inches * DPI
        h = Emu(sh.height).inches * DPI
        # fill
        try:
            if sh.fill.type is not None and sh.fill.type == 1:
                rgb = sh.fill.fore_color.rgb
                d.rounded_rectangle([x, y, x + w, y + h], radius=min(8, h / 2),
                                    fill=(rgb[0], rgb[1], rgb[2]))
        except Exception:
            pass
        try:
            if sh.line.color and sh.line.color.rgb is not None:
                rgb = sh.line.color.rgb
                d.rounded_rectangle([x, y, x + w, y + h], radius=min(8, h / 2),
                                    outline=(rgb[0], rgb[1], rgb[2]), width=1)
        except Exception:
            pass
        if not sh.has_text_frame:
            continue
        tf = sh.text_frame
        blocks = []
        for p in tf.paragraphs:
            runs = [r for r in p.runs if r.text and r.text.strip()]
            if not runs:
                continue
            size = max((r.font.size.pt for r in runs if r.font.size), default=18)
            bold = any(bool(r.font.bold) for r in runs)
            try:
                col = runs[0].font.color.rgb
                colour = (col[0], col[1], col[2])
            except Exception:
                colour = (0x1F, 0x3B, 0x4D)
            blocks.append(("".join(r.text for r in runs), size, bold, colour, p.alignment))
        if not blocks:
            continue
        # measure
        laid = []
        total = 0
        for text, size, bold, colour, align in blocks:
            fnt = font(size, bold)
            lines = []
            for part in text.split("\n"):
                lines += wrap(d, part, fnt, max(w - 12, 20))
            lh = size * DPI / 72 * 1.22
            laid.append((lines, fnt, colour, lh, align))
            total += len(lines) * lh + 4
        if total > h + 2:
            overflow.append((sh.name, round(total / DPI, 2), round(h / DPI, 2), blocks[0][0][:40]))
        ty = y + max((h - total) / 2, 0) + 2
        for lines, fnt, colour, lh, align in laid:
            for ln in lines:
                # draw condensed by TIMES_RATIO so the picture matches the measurement
                tw = d.textlength(ln, font=fnt) * TIMES_RATIO
                tx = x + 6
                if align is not None and int(align) == 2:      # centre
                    tx = x + (w - tw) / 2
                strip_w = max(int(fnt.getlength(ln)) + 6, 4)
                strip_h = int(lh) + 4
                strip = Image.new("RGBA", (strip_w, strip_h), (0, 0, 0, 0))
                ImageDraw.Draw(strip).text((0, 0), ln, font=fnt, fill=colour)
                strip = strip.resize((max(int(strip_w * TIMES_RATIO), 1), strip_h), Image.LANCZOS)
                img.paste(strip, (int(tx), int(ty)), strip)
                ty += lh
            ty += 4
    img.save(path)
    return overflow


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    args = sys.argv[1:]
    name = "GROUP_5_revised.pptx"
    if args and args[0].endswith(".pptx"):        # e.g. preview_deck.py GROUP_5_concise.pptx
        name = args.pop(0)
    prs = Presentation(str(ROOT / name))
    idxs = range(9, 15)
    if args:
        a, b = args[0].split("_")
        idxs = range(int(a) - 1, int(b))
    all_over = {}
    for i in idxs:
        path = OUT / f"slide{i + 1:02d}.png"
        over = render(prs.slides[i], path)
        if over:
            all_over[i + 1] = over
    print(f"{name}: rendered", ", ".join(f"slide{i + 1:02d}" for i in idxs))
    if all_over:
        print("TEXT OVERFLOW (box too short for its text):")
        for sl, items in all_over.items():
            for name, need, have, snippet in items:
                print(f"  slide {sl}: {name} needs ~{need}in in {have}in :: {snippet}")
    else:
        print("no text overflow detected")


if __name__ == "__main__":
    main()
