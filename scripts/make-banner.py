#!/usr/bin/env python3
"""Draw tba_banner.png (the README banner) from code: no AI imagery, no third-party fonts.

The mark is The Block Academy's five-cube "A" drawn as isometric cubes; the lettering is a 5x7 pixel
font defined below, extruded like stacked blocks. Colours follow the website (navy background,
orange accent).

    py -3 scripts/make-banner.py [--out tba_banner.png]
"""
from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
W, H = 1600, 520
SS = 2  # supersample, downscaled at the end

BG_TOP, BG_BOTTOM = (10, 22, 38), (6, 13, 24)
NAVY, ORANGE, GOLD = (43, 58, 103), (232, 134, 38), (247, 176, 52)
WHITE, MUTED = (236, 241, 247), (150, 168, 190)

GLYPHS = {  # 5 wide x 7 tall
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10011", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "·": ["00000", "00000", "00000", "01100", "01100", "00000", "00000"],
    " ": ["00000"] * 7,
}


def shade(c, f):
    return tuple(max(0, min(255, round(v * f))) for v in c)


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def cube(d: ImageDraw.ImageDraw, cx, cy, s, color, outline=None):
    """Isometric cube; (cx, cy) is the top face's front corner."""
    k = s * math.sqrt(3) / 2
    top = [(cx, cy - s), (cx + k, cy - s / 2), (cx, cy), (cx - k, cy - s / 2)]
    left = [(cx - k, cy - s / 2), (cx, cy), (cx, cy + s), (cx - k, cy + s / 2)]
    right = [(cx, cy), (cx + k, cy - s / 2), (cx + k, cy + s / 2), (cx, cy + s)]
    d.polygon(left, fill=shade(color, 0.82), outline=outline)
    d.polygon(right, fill=shade(color, 0.62), outline=outline)
    d.polygon(top, fill=shade(color, 1.18), outline=outline)


def text_width(text, px, gap):
    return len(text) * (5 * px + gap) - gap


def pixel_text(d, x, y, text, px, color, gap=None, depth=0):
    """Draw text in the pixel font. depth > 0 extrudes it down-right like stacked blocks."""
    gap = px if gap is None else gap

    def cells():
        cx = x
        for ch in text:
            for r, row in enumerate(GLYPHS[ch]):
                for c, bit in enumerate(row):
                    if bit == "1":
                        yield cx + c * px, y + r * px
            cx += 5 * px + gap

    for i in range(depth, 0, -1):  # extrusion, darkest at the back
        side = shade(color, 0.30 + 0.25 * (1 - i / depth))
        for x0, y0 in cells():
            d.rectangle([x0 + i, y0 + i, x0 + i + px - 1, y0 + i + px - 1], fill=side)
    for x0, y0 in cells():
        d.rectangle([x0, y0, x0 + px - 1, y0 + px - 1], fill=color)


def background(w, h):
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        d.line([(0, y), (w, y)], fill=mix(BG_TOP, BG_BOTTOM, y / h))
    # faint isometric block field on the right, fading toward the text
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    rng = random.Random(15)
    s = 34 * SS
    k = s * math.sqrt(3) / 2
    for row in range(-1, int(h / (s * 1.5)) + 3):
        for col in range(-1, int(w / (2 * k)) + 3):
            cx = col * 2 * k + (k if row % 2 else 0)
            cy = row * s * 1.5
            fade = max(0.0, (cx / w - 0.55) / 0.45)
            if fade <= 0 or rng.random() > 0.55 * fade + 0.1:
                continue
            a = int(26 * fade + rng.random() * 14 * fade)
            col_c = mix(NAVY, ORANGE, rng.random() * 0.35)
            cube(ld, cx, cy, s, col_c + (a,))
    img.paste(layer, (0, 0), layer)
    return img


def mark(d, ox, oy, size):
    """The five-cube A: navy on the left leg, orange to gold on the right, joined by rods."""
    # cube positions on the 800px logo, scaled to `size`
    pts = {"top": (403, 195), "ml": (247, 425), "mr": (552, 425), "bl": (132, 620), "br": (667, 620)}
    p = {n: (ox + x * size / 800, oy + y * size / 800) for n, (x, y) in pts.items()}
    rods = [("top", "ml"), ("top", "mr"), ("ml", "mr"), ("ml", "bl"), ("mr", "br")]
    colors = {"top": mix(NAVY, ORANGE, 0.7), "ml": NAVY, "bl": shade(NAVY, 0.9), "mr": ORANGE, "br": GOLD}
    for a, b in rods:
        (x1, y1), (x2, y2) = p[a], p[b]
        steps = 40
        for i in range(steps):  # gradient rod
            t0, t1 = i / steps, (i + 1) / steps
            c = mix(shade(colors[a], 1.1), shade(colors[b], 1.1), (t0 + t1) / 2)
            d.line([(x1 + (x2 - x1) * t0, y1 + (y2 - y1) * t0), (x1 + (x2 - x1) * t1, y1 + (y2 - y1) * t1)],
                   fill=c, width=int(size * 0.022))
    s = size * 0.095
    for n in ("top", "ml", "mr", "bl", "br"):
        x, y = p[n]
        cube(d, x, y, s, colors[n])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "tba_banner.png")
    a = ap.parse_args()

    w, h = W * SS, H * SS
    img = background(w, h)

    # soft glow behind the mark
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gx, gy, gr = 330 * SS, 262 * SS, 210 * SS
    gd.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], fill=ORANGE + (40,))
    glow = glow.filter(ImageFilter.GaussianBlur(90 * SS))
    img.paste(glow, (0, 0), glow)

    d = ImageDraw.Draw(img)
    mark(d, 120 * SS, 52 * SS, 420 * SS)

    tx = 570 * SS
    big, big_gap = 12 * SS, 7 * SS
    pixel_text(d, tx, 118 * SS, "THE", 6 * SS, MUTED, gap=4 * SS, depth=3 * SS)
    pixel_text(d, tx, 172 * SS, "BLOCK ACADEMY", big, WHITE, gap=big_gap, depth=6 * SS)
    # orange rule under the wordmark
    rule_w = text_width("BLOCK ACADEMY", big, big_gap)
    d.rectangle([tx, 282 * SS, tx + rule_w, 287 * SS], fill=ORANGE)
    pixel_text(d, tx, 312 * SS, "TBA 2 · NEOFORGE 1.21.1 · CREATE", 4 * SS, GOLD, gap=4 * SS)
    pixel_text(d, tx, 358 * SS, "A CREATIVE BUILDING MODPACK", 4 * SS, MUTED, gap=4 * SS)

    img = img.resize((W, H), Image.LANCZOS)
    img.save(a.out, optimize=True)
    print(f"{a.out}: {W}x{H}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
