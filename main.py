#!/usr/bin/env python3
"""Draw the front page of 3 December 2026 and write it to entry.png.

Stdlib only, on purpose. The grading sandbox is a bare python:3.13-slim
container launched with `python3 -P -s`: no Pillow, no third-party
module, no font file, no sibling import, no network, no clock, no
randomness. Every pixel comes from this one file: a tiny framebuffer,
a 5x7 bitmap font drawn from tables below, and a PNG encoder built on
zlib + struct. Run it twice and the bytes come out identical.

The picture: a newspaper front page, "THE WORLD — THURSDAY 3 DECEMBER
2026", with the day's biggest stories, all first reported on 3 December
2026: Kim Jong Un's first state visit to Beijing, Russian strikes on
Kyiv, the Epstein files bill reaching Trump's desk, Estonia closing its
Russia border, the UN inquiry on Lebanon, and the migrant boat tragedy
off Mauritania. A ticker along the bottom carries the chess title match,
India's delimitation bill, UNESCO status for Chinese cuisine, and the
California storm.

Output goes to $MAKEFUN_OUTPUT_DIR, or the first argument, or /output.
"""

import binascii
import os
import struct
import sys
import zlib
from pathlib import Path

WIDTH = 1024
HEIGHT = 1024
DEFAULT_OUTPUT = "/output"

# Palette.
PAPER = (247, 242, 231)
INK = (20, 20, 24)
NAVY = (20, 33, 61)
NAVY_LIGHT = (38, 58, 94)
RED = (178, 34, 24)
GOLD = (201, 162, 39)
GOLD_LIGHT = (232, 196, 90)
WHITE = (255, 255, 255)
GREY = (110, 110, 108)
LIGHT_GREY = (226, 220, 205)
ORANGE = (230, 126, 34)
YELLOW = (244, 196, 48)
SKY = (168, 196, 222)
SEA = (46, 111, 143)
DARK_RED = (139, 0, 0)

# 5x7 bitmap font. Each glyph is 7 rows of 5 bits, '#' = on.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "01110", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "*": ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
    "\u2022": ("00000", "01100", "01100", "01100", "00000", "00000", "00000"),
    "\u2014": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
}


class Canvas:
    """A flat RGB framebuffer with small drawing helpers."""

    def __init__(self, width, height, background):
        self.width = width
        self.height = height
        self.pixels = bytearray(background * (width * height))

    def set_pixel(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (y * self.width + x) * 3
            self.pixels[i:i + 3] = bytes(color)

    def fill_rect(self, x, y, w, h, color):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + w)
        y1 = min(self.height, y + h)
        row = bytes(color) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.width + x0) * 3
            self.pixels[i:i + len(row)] = row

    def hline(self, x, y, w, color):
        self.fill_rect(x, y, w, 1, color)

    def vline(self, x, y, h, color):
        self.fill_rect(x, y, 1, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set_pixel(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def fill_circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                    self.set_pixel(xx, yy, color)

    def fill_polygon(self, points, color):
        """Scanline polygon fill (points: list of (x, y))."""
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        for y in range(max(0, min(ys)), min(self.height - 1, max(ys)) + 1):
            xs = []
            n = len(points)
            for i in range(n):
                x0, y0 = points[i]
                x1, y1 = points[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                for x in range(int(xs[j]), int(xs[j + 1]) + 1):
                    self.set_pixel(x, y, color)

    def star(self, cx, cy, outer, inner, color):
        """Five-point star, one point straight up."""
        import math
        pts = []
        for k in range(10):
            r = outer if k % 2 == 0 else inner
            a = -math.pi / 2 + k * math.pi / 5
            pts.append((int(cx + r * math.cos(a)), int(cy + r * math.sin(a))))
        self.fill_polygon(pts, color)

    def burst(self, cx, cy, outer, inner, spikes, color):
        """Explosion burst: alternating radii, spikes points."""
        import math
        pts = []
        for k in range(spikes * 2):
            r = outer if k % 2 == 0 else inner
            a = -math.pi / 2 + k * math.pi / spikes
            pts.append((int(cx + r * math.cos(a)), int(cy + r * math.sin(a))))
        self.fill_polygon(pts, color)

    def text_width(self, text, scale):
        return len(text) * 6 * scale - scale

    def draw_text(self, x, y, text, scale, color):
        """Draw uppercase text; unknown chars become spaces."""
        cx = x
        for ch in text.upper():
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.fill_rect(cx + col * scale, y + row * scale,
                                       scale, scale, color)
            cx += 6 * scale
        return cx

    def draw_text_centered(self, cx, y, text, scale, color):
        w = self.text_width(text, scale)
        self.draw_text(cx - w // 2, y, text, scale, color)
        return w

    def draw_wrapped(self, x, y, text, scale, color, max_width, leading):
        """Word-wrap text; returns the y just below the last line."""
        words = text.split(" ")
        lines = []
        cur = ""
        for word in words:
            trial = (cur + " " + word).strip()
            if self.text_width(trial, scale) <= max_width or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        yy = y
        for line in lines:
            self.draw_text(x, yy, line, scale, color)
            yy += 7 * scale + leading
        return yy


def write_png(canvas, path):
    """Encode the framebuffer as a PNG (filter 0, zlib level 9)."""
    raw = bytearray()
    stride = canvas.width * 3
    for y in range(canvas.height):
        raw.append(0)
        raw += canvas.pixels[y * stride:(y + 1) * stride]
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", canvas.width, canvas.height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", compressed)
    png += chunk(b"IEND", b"")
    Path(path).write_bytes(png)
    return len(png)


# ---------------------------------------------------------------- layout

def draw_china_flag(c, x, y, w, h):
    c.fill_rect(x, y, w, h, DARK_RED)
    c.star(x + w // 5, y + h // 4, h // 5, h // 12, YELLOW)
    for sx, sy in ((w // 2, h // 6), (w * 3 // 5, h // 3),
                   (w * 3 // 5, h * 7 // 12), (w // 2, h * 3 // 4)):
        c.star(x + sx, y + sy, h // 12, h // 28, YELLOW)


def draw_nk_flag(c, x, y, w, h):
    c.fill_rect(x, y, w, h, (0, 82, 164))
    c.fill_rect(x, y + h // 6, w, h * 2 // 3, WHITE)
    c.fill_rect(x, y + h // 4, w, h // 2, (237, 28, 36))
    c.fill_circle(x + w // 4, y + h // 2, h // 4, WHITE)
    c.star(x + w // 4, y + h // 2, h // 5, h // 12, (237, 28, 36))


def draw_capitol(c, x, y, w, h):
    """A small US Capitol dome: dome, drum, columns, base."""
    cx = x + w // 2
    dome_r = w // 3
    c.fill_rect(x + w // 6, y + h // 2, w * 2 // 3, h // 2, NAVY_LIGHT)
    for i in range(6):
        col_x = x + w // 6 + 8 + i * (w * 2 // 3 - 16) // 5
        c.fill_rect(col_x, y + h // 2 + 6, 4, h // 2 - 12, WHITE)
    # Dome: filled circle clipped to its upper half by drawing over.
    c.fill_circle(cx, y + h // 2, dome_r, NAVY)
    c.fill_rect(x, y + h // 2, w, h // 2, NAVY_LIGHT)
    for i in range(6):
        col_x = x + w // 6 + 8 + i * (w * 2 // 3 - 16) // 5
        c.fill_rect(col_x, y + h // 2 + 6, 4, h // 2 - 12, WHITE)
    c.fill_rect(cx - 3, y + h // 2 - dome_r - 14, 6, 16, GOLD)
    c.fill_circle(cx, y + h // 2 - dome_r - 16, 4, GOLD)
    c.fill_rect(x, y + h - 8, w, 8, GOLD)


def draw_kyiv_panel(c, x, y, w, h):
    """Night skyline under fire: dark sky, lit windows, burst, smoke."""
    c.fill_rect(x, y, w, h, (24, 28, 44))
    # Skyline silhouettes.
    heights = [52, 84, 64, 96, 58, 78, 46]
    bw = w // len(heights)
    for i, hh in enumerate(heights):
        bx = x + i * bw + 4
        c.fill_rect(bx, y + h - hh - 30, bw - 8, hh + 30, (52, 60, 80))
        for wy in range(y + h - hh - 22, y + h - 36, 14):
            for wx in range(bx + 5, bx + bw - 12, 12):
                if (wx + wy) % 3 == 0:
                    c.fill_rect(wx, wy, 4, 5, YELLOW)
    # Explosion burst over the skyline.
    c.burst(x + w * 3 // 4, y + 58, 46, 20, 9, ORANGE)
    c.burst(x + w * 3 // 4, y + 58, 28, 12, 9, YELLOW)
    c.fill_circle(x + w * 3 // 4, y + 58, 12, WHITE)
    # Smoke columns.
    c.fill_rect(x + w // 4, y + 30, 10, 70, (120, 120, 120))
    c.fill_rect(x + w // 4 + 16, y + 44, 8, 56, (150, 150, 150))
    c.fill_rect(x, y + h - 30, w, 30, (16, 18, 28))


def draw_border_barrier(c, x, y, w, h):
    """A closed border: striped barrier arm, posts, fence."""
    c.fill_rect(x, y, w, h, LIGHT_GREY)
    for i in range(0, w, 14):
        c.fill_rect(x + i, y + h // 2 - 8, 7, 16, RED if (i // 14) % 2 == 0 else WHITE)
    c.fill_rect(x + 10, y + 10, 8, h - 20, INK)
    c.fill_rect(x + w - 18, y + 10, 8, h - 20, INK)
    c.fill_rect(x + 6, y + h - 14, 16, 14, INK)
    c.fill_rect(x + w - 22, y + h - 14, 16, 14, INK)
    # Fence lines behind.
    for fy in (y + 16, y + 26):
        c.hline(x, fy, w, GREY)


def draw_un_emblem(c, x, y, r):
    """Simplified UN emblem: globe circle, olive branches."""
    c.fill_circle(x, y, r, (0, 119, 182))
    c.fill_circle(x, y, r - 5, WHITE)
    c.fill_circle(x, y, r - 10, (0, 119, 182))
    c.vline(x, y - r + 10, 2 * r - 20, WHITE)
    c.hline(x - r + 10, y, 2 * r - 20, WHITE)
    # Olive branches: two green arcs of dots.
    for k in range(7):
        yy = y - r + 8 + k * (2 * r - 16) // 6
        c.fill_circle(x - r - 6, yy, 3, (40, 130, 60))
        c.fill_circle(x + r + 6, yy, 3, (40, 130, 60))


def draw_boat(c, x, y, w, h):
    """A capsized boat: hull heeled over on waves, figures in water."""
    c.fill_rect(x, y, w, h, SEA)
    for wy in range(y + h - 26, y + h, 9):
        for wx in range(x, x + w, 26):
            c.hline(wx, wy, 16, (140, 200, 225))
    # Heeled hull.
    c.fill_polygon([(x + 20, y + 34), (x + w - 20, y + 18),
                    (x + w - 34, y + 44), (x + 34, y + 58)], (90, 60, 40))
    c.fill_rect(x + w // 2 - 4, y + 8, 8, 16, (90, 60, 40))
    # People in the water.
    for px, py in ((x + 30, y + h - 40), (x + w // 2, y + h - 34),
                   (x + w - 44, y + h - 42)):
        c.fill_circle(px, py, 6, ORANGE)
        c.fill_rect(px - 2, py - 12, 4, 8, INK)


def panel(c, x, y, w, h):
    c.fill_rect(x, y, w, h, WHITE)
    c.fill_rect(x, y, w, 2, INK)
    c.fill_rect(x, y, 2, h, INK)
    c.fill_rect(x + w - 2, y, 2, h, INK)
    c.fill_rect(x, y + h - 2, w, 2, INK)


def kicker(c, x, y, text, scale=2):
    c.draw_text(x, y, text, scale, RED)


def build_image():
    c = Canvas(WIDTH, HEIGHT, PAPER)
    # Outer frame.
    c.fill_rect(0, 0, WIDTH, 8, NAVY)
    c.fill_rect(0, HEIGHT - 8, WIDTH, 8, NAVY)
    c.fill_rect(0, 0, 8, HEIGHT, NAVY)
    c.fill_rect(WIDTH - 8, 0, 8, HEIGHT, NAVY)

    # ---- Masthead -------------------------------------------------
    c.fill_rect(8, 8, WIDTH - 16, 118, NAVY)
    c.draw_text_centered(WIDTH // 2, 22, "THE WORLD", 9, WHITE)
    c.fill_rect(232, 96, 560, 3, GOLD)
    c.draw_text_centered(WIDTH // 2, 104, "THURSDAY 3 DECEMBER 2026", 2, GOLD_LIGHT)

    # ---- Lead story: Kim in Beijing -------------------------------
    panel(c, 16, 138, 992, 292)
    kicker(c, 32, 154, "CHINA  \u2022  NORTH KOREA")
    c.draw_text(32, 178, "KIM IN BEIJING", 6, INK)
    c.draw_text(32, 232, "FIRST STATE VISIT ABROAD", 3, NAVY_LIGHT)
    c.draw_wrapped(32, 268, "KIM JONG UN MEETS XI JINPING IN BEIJING. THE "
                   "TWO LEADERS PLEDGE CLOSER POLITICAL, ECONOMIC AND "
                   "SECURITY TIES.", 2, INK, 580, 6)
    c.draw_text(32, 398, "KIM'S FIRST STATE VISIT ABROAD.", 2, GREY)
    # The two flags, side by side.
    draw_china_flag(c, 640, 168, 168, 112)
    draw_nk_flag(c, 824, 168, 168, 112)
    c.draw_text_centered(724, 292, "CHINA", 2, INK)
    c.draw_text_centered(908, 292, "N. KOREA", 2, INK)
    c.draw_text_centered(816, 330, "BEIJING SUMMIT", 2, RED)
    c.draw_wrapped(640, 356, "XI WELCOMES KIM AND VOWS STRONGER TIES "
                   "BETWEEN THE TWO COUNTRIES.", 2, INK, 352, 4)

    # ---- Row 2: Kyiv + Epstein ------------------------------------
    panel(c, 16, 446, 484, 244)
    draw_kyiv_panel(c, 28, 462, 200, 150)
    kicker(c, 240, 462, "UKRAINE")
    c.draw_text(240, 486, "KYIV UNDER", 4, INK)
    c.draw_text(240, 522, "FIRE", 4, RED)
    c.draw_wrapped(240, 566, "RUSSIAN STRIKES KILL 24 AND DAMAGE THE "
                   "GERMAN EMBASSY.", 2, INK, 248, 4)
    c.draw_text(28, 648, "OPERA HOUSE ALSO HIT", 2, GREY)

    panel(c, 524, 446, 484, 244)
    draw_capitol(c, 524 + 300, 462, 168, 150)
    kicker(c, 540, 462, "UNITED STATES")
    c.draw_text(540, 486, "EPSTEIN FILES", 4, INK)
    c.draw_text(540, 522, "BILL", 4, RED)
    c.draw_wrapped(540, 566, "THE SENATE PASSES THE BILL TO FORCE "
                   "RELEASE OF MORE EPSTEIN FILES. IT NOW HEADS TO "
                   "TRUMP'S DESK.", 2, INK, 268, 4)
    c.draw_text(540, 664, "SURVIVORS MAY SUE FOR RELEASE", 2, GREY)

    # ---- Row 3: Estonia, UN Lebanon, Mauritania -------------------
    panel(c, 16, 706, 320, 200)
    draw_border_barrier(c, 28, 722, 296, 62)
    kicker(c, 28, 796, "EUROPE")
    c.draw_text(28, 818, "ESTONIA SHUTS", 3, INK)
    c.draw_text(28, 846, "RUSSIA BORDER", 3, RED)
    c.draw_wrapped(28, 878, "BORDER SHUT INDEFINITELY OVER SABOTAGE "
                   "FEARS.", 2, INK, 296, 2)

    panel(c, 352, 706, 320, 200)
    draw_un_emblem(c, 512, 752, 30)
    kicker(c, 364, 796, "UNITED NATIONS")
    c.draw_text(364, 818, "UN: WAR CRIMES", 3, INK)
    c.draw_text(364, 846, "IN LEBANON", 3, RED)
    c.draw_wrapped(364, 878, "A UN INQUIRY FINDS WAR CRIMES GROUNDS.",
                   2, INK, 296, 2)

    panel(c, 688, 706, 320, 200)
    draw_boat(c, 700, 722, 296, 62)
    kicker(c, 700, 796, "AFRICA")
    c.draw_text(700, 818, "50 DEAD AS BOAT", 3, INK)
    c.draw_text(700, 846, "CAPSIZES", 3, RED)
    c.draw_wrapped(700, 878, "AT LEAST 50 DIE AND DOZENS ARE MISSING.",
                   2, INK, 296, 2)

    # ---- Ticker: also today ---------------------------------------
    c.fill_rect(16, 922, 992, 56, NAVY)
    c.draw_wrapped(28, 936, "ALSO TODAY:  GUKESH DRAWS GAME 7  \u2022  "
                   "INDIA PASSES DELIMITATION BILL  \u2022  CHINESE "
                   "CUISINE WINS UNESCO STATUS  \u2022  CALIFORNIA "
                   "STORM", 2, WHITE, 968, 4)

    # ---- Footer ----------------------------------------------------
    c.draw_text_centered(WIDTH // 2, 992,
                         "3 DECEMBER 2026  \u2014  ONE DAY IN ONE IMAGE",
                         2, INK)
    return c


def pick_output_dir():
    from_env = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if from_env:
        return from_env
    if len(sys.argv) > 1:
        return sys.argv[1]
    return DEFAULT_OUTPUT


def main():
    canvas = build_image()
    out_dir = Path(pick_output_dir())
    out_dir.mkdir(parents=True, exist_ok=True)
    destination = out_dir / "entry.png"
    size = write_png(canvas, destination)
    print(f"wrote {destination} ({size} bytes, "
          f"{WIDTH}x{HEIGHT}, PNG)")


if __name__ == "__main__":
    main()
