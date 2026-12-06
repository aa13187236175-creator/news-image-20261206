#!/usr/bin/env python3
"""Draw headlines.json as a 1024x1024 newspaper front page (entry.png).

Local build tool only. The competition entrypoint is main.py, which
copies the finished image into the output directory. Rendering is
deterministic: the same JSON and the same fonts produce the same
bytes. Requires Pillow locally; run with `python3 render.py`.

Layout flows top to bottom: masthead, lead story with a drawn globe
emblem, a 2x2 grid for stories 2-5, a full-width band for story 6,
an "also" strip and a sources footer.
"""

import json
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W = H = 1024
MARGIN = 44
CONTENT = W - 2 * MARGIN

INK = (22, 22, 20)
PAPER = (250, 247, 239)
RED = (172, 32, 32)
GREY = (96, 94, 88)
RULE = (45, 45, 42)
FAINT = (196, 191, 178)
GLOBE_BLUE = (38, 84, 124)

SERIF_B = "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/noto/NotoSerif-Regular.ttf"
SERIF_I = "/usr/share/fonts/truetype/noto/NotoSerif-Italic.ttf"
SANS_B = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
SANS = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"

_probe = ImageDraw.Draw(Image.new("RGB", (4, 4)))


def fnt(path, size):
    return ImageFont.truetype(path, size)


def width(text, font):
    return _probe.textlength(text, font=font)


def wrap(text, font, max_w):
    """Greedy word wrap; returns a list of lines."""
    lines, cur = [], ""
    for word in text.split():
        trial = word if not cur else cur + " " + word
        if width(trial, font) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit(path, text, start, max_w, floor=18):
    """Largest size (stepping down by 2) at which text fits max_w."""
    size = start
    while size > floor:
        candidate = fnt(path, size)
        if width(text, candidate) <= max_w:
            return candidate
        size -= 2
    return fnt(path, floor)


def centered(d, y, text, font, fill=INK):
    d.text((W // 2, y), text, font=font, fill=fill, anchor="ma")


def hline(d, y, x0, x1, fill=RULE, w=2):
    d.line([(x0, y), (x1, y)], fill=fill, width=w)


def draw_kicker(d, x, y, text):
    d.text((x, y), text, font=fnt(SANS_B, 20), fill=RED)


def draw_headline(d, x, y, text, max_w, size=34, max_lines=2):
    font = fit(SERIF_B, text, size, max_w)
    lines = wrap(text, font, max_w)[:max_lines]
    for line in lines:
        d.text((x, y), line, font=font, fill=INK)
        y += int(size * 1.12)
    return y


def draw_body(d, x, y, text, max_w, size=21, max_lines=3):
    font = fnt(SANS, size)
    lines = wrap(text, font, max_w)[:max_lines]
    for line in lines:
        d.text((x, y), line, font=font, fill=(52, 52, 48))
        y += int(size * 1.32)
    return y


def draw_source(d, x, y, source):
    d.text((x, y), "— " + source, font=fnt(SERIF_I, 19), fill=GREY)


def draw_globe(d, cx, cy, r):
    """Wireframe globe emblem for the lead story art."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=GLOBE_BLUE, width=4)
    for dy_frac in (-0.55, 0.0, 0.55):
        dy = int(r * dy_frac)
        hw = int(r * math.sqrt(max(0.0, 1 - dy_frac * dy_frac)))
        hh = max(6, int(hw * 0.22))
        d.ellipse([cx - hw, cy + dy - hh, cx + hw, cy + dy + hh],
                  outline=GLOBE_BLUE, width=2)
    for frac in (0.45, 0.8):
        w = int(r * frac)
        h = int(r * math.sqrt(max(0.0, 1 - frac * frac)))
        d.ellipse([cx - w, cy - h, cx + w, cy + h],
                  outline=GLOBE_BLUE, width=2)
    d.line([(cx - r, cy), (cx + r, cy)], fill=GLOBE_BLUE, width=2)
    d.line([(cx, cy - r), (cx, cy + r)], fill=GLOBE_BLUE, width=2)
    # Orbit ring + marker dot for the day's dateline.
    d.ellipse([cx - r - 16, cy - r - 16, cx + r + 16, cy + r + 16],
              outline=RED, width=2)
    d.ellipse([cx + r - 4, cy - r - 22, cx + r + 12, cy - r - 6],
              fill=RED)


def story_cell(d, x, y, w, story):
    draw_kicker(d, x, y, story["kicker"])
    y = draw_headline(d, x, y + 28, story["headline"], w, size=28)
    y = draw_body(d, x, y + 4, story["body"], w, size=18)
    draw_source(d, x, y + 6, story["source"])


def main():
    with open(os.path.join(HERE, "headlines.json")) as fh:
        data = json.load(fh)
    stories = data["stories"]

    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # Outer double border.
    d.rectangle([10, 10, W - 11, H - 11], outline=RULE, width=2)
    d.rectangle([18, 18, W - 19, H - 19], outline=FAINT, width=1)

    # Masthead.
    centered(d, 28, "THE WORLD TODAY", fnt(SERIF_B, 76))
    hline(d, 116, MARGIN, W - MARGIN, fill=RED, w=4)
    centered(d, 130, "SUNDAY, 6 DECEMBER 2026  ·  THE DAY IN SIX STORIES",
             fnt(SANS_B, 21))
    hline(d, 162, MARGIN, W - MARGIN, fill=RULE, w=2)

    # Lead story: text left, globe emblem right.
    lead = stories[0]
    y = 176
    text_w = 600
    draw_kicker(d, MARGIN, y, lead["kicker"])
    y = draw_headline(d, MARGIN, y + 30, lead["headline"], text_w,
                      size=48, max_lines=2)
    y = draw_body(d, MARGIN, y + 8, lead["body"], text_w, size=22,
                  max_lines=3)
    draw_source(d, MARGIN, y + 8, lead["source"])
    draw_globe(d, 838, 290, 88)
    d.text((838, 398), "FORT HOOD, TEXAS", font=fnt(SANS_B, 17),
           fill=GREY, anchor="ma")
    d.text((838, 422), "FIRST IN 65 YEARS", font=fnt(SANS_B, 17),
           fill=RED, anchor="ma")

    y = 448
    hline(d, y, MARGIN, W - MARGIN, fill=RULE, w=2)

    # Stories 2-5 in a 2x2 grid.
    cell_w = (CONTENT - 36) // 2
    row1 = 464
    story_cell(d, MARGIN, row1, cell_w, stories[1])
    story_cell(d, MARGIN + cell_w + 36, row1, cell_w, stories[2])
    hline(d, 662, MARGIN, W - MARGIN, fill=FAINT, w=1)
    row2 = 678
    story_cell(d, MARGIN, row2, cell_w, stories[3])
    story_cell(d, MARGIN + cell_w + 36, row2, cell_w, stories[4])

    # Story 6 as a full-width band.
    y = 842
    hline(d, y, MARGIN, W - MARGIN, fill=RULE, w=2)
    draw_kicker(d, MARGIN, y + 12, stories[5]["kicker"])
    y = draw_headline(d, MARGIN, y + 40, stories[5]["headline"],
                      CONTENT, size=32, max_lines=1)
    y = draw_body(d, MARGIN, y + 4, stories[5]["body"], CONTENT,
                  size=18, max_lines=1)
    draw_source(d, MARGIN, y + 4, stories[5]["source"])
    d.text((W - MARGIN, y + 4),
           "Sources: NBC News · AP · Reuters · Kyiv Independent · TASS · TRT World",
           font=fnt(SANS, 14), fill=GREY, anchor="ra")

    # "Also" strip: one line, then the page ends.
    y = 976
    hline(d, y, MARGIN, W - MARGIN, fill=FAINT, w=1)
    also = "Also: " + "  ·  ".join(data["also"])
    d.text((MARGIN, y + 8), also, font=fnt(SERIF_I, 16), fill=GREY)

    out = os.path.join(HERE, "entry.png")
    img.save(out, optimize=True)
    print("wrote", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
