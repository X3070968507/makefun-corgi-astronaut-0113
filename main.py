#!/usr/bin/env python3
"""Corgi Astronaut Slurping Ramen in Zero Gravity.

Original procedural illustration rendered with a tiny stdlib-only
rasterizer (no third-party imaging library): shapes are scanline-filled into a 2x
supersampled RGB buffer, box-downscaled to 1024x1024, and encoded
as PNG with zlib + struct.
"""
import math
import os
import random
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
rng = random.Random(20261223)

# palette
INK = (38, 34, 64)
SUIT = (245, 247, 252)
SUIT_SH = (196, 206, 228)
ORANGE = (232, 145, 62)
ORANGE_D = (196, 104, 38)
CREAM = (255, 238, 214)
PINK = (244, 150, 160)
RED = (214, 54, 62)
GOLD = (250, 196, 84)
NOODLE = (252, 214, 120)
NOODLE_D = (232, 172, 74)

FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    " ": (".....",) * 7,
}


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    """Scanline rasterizer over an RGB bytearray."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.buf = bytearray(w * h * 3)
        self.clip = None            # optional (cx, cy, r) circular clip
        self._tables = {}

    # -- low level -------------------------------------------------
    def _alpha_tables(self, color, alpha):
        key = (color, alpha)
        tab = self._tables.get(key)
        if tab is None:
            inv = 255 - alpha
            tab = tuple(bytes((color[c] * alpha + v * inv) // 255
                              for v in range(256)) for c in range(3))
            self._tables[key] = tab
        return tab

    def span(self, y, x0, x1, color, alpha=255):
        if y < 0 or y >= self.h:
            return
        if self.clip is not None:
            cx, cy, r = self.clip
            dy = y + 0.5 - cy
            if abs(dy) >= r:
                return
            dx = math.sqrt(r * r - dy * dy)
            x0 = max(x0, int(math.ceil(cx - dx)))
            x1 = min(x1, int(math.floor(cx + dx)) + 1)
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0:
            return
        base = (y * self.w + x0) * 3
        end = base + (x1 - x0) * 3
        if alpha >= 255:
            self.buf[base:end] = bytes(color) * (x1 - x0)
        elif alpha > 0:
            tables = self._alpha_tables(color, alpha)
            for c in range(3):
                self.buf[base + c:end:3] = \
                    self.buf[base + c:end:3].translate(tables[c])

    # -- shapes ----------------------------------------------------
    def rect(self, x0, y0, x1, y1, color, alpha=255):
        for y in range(int(y0), int(y1)):
            self.span(y, int(x0), int(x1), color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255,
                outline=None, ow=6):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y + 0.5 - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self.span(y, int(cx - dx), int(cx + dx) + 1, color, alpha)
        if outline is not None:
            self.ellipse_ring(cx, cy, rx, ry, ow, outline)

    def ellipse_ring(self, cx, cy, rx, ry, ow, color, alpha=255):
        irx, iry = max(1.0, rx - ow), max(1.0, ry - ow)
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y + 0.5 - cy) / ry
            if abs(t) >= 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            x0, x1 = int(cx - dx), int(cx + dx) + 1
            ti = (y + 0.5 - cy) / iry
            if abs(ti) < 1:
                dxi = irx * math.sqrt(1 - ti * ti)
                self.span(y, x0, int(cx - dxi) + 1, color, alpha)
                self.span(y, int(cx + dxi), x1, color, alpha)
            else:
                self.span(y, x0, x1, color, alpha)

    def circle(self, cx, cy, r, color, alpha=255, outline=None, ow=6):
        self.ellipse(cx, cy, r, r, color, alpha, outline, ow)

    def _rr_extent(self, x0, y0, x1, y1, r, y):
        """Left/right x of a rounded rect on row y (None if outside)."""
        if y < y0 or y >= y1:
            return None
        r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
        if y < y0 + r:
            dy = y0 + r - (y + 0.5)
        elif y >= y1 - r:
            dy = (y + 0.5) - (y1 - r)
        else:
            return x0, x1
        dx = math.sqrt(max(0.0, r * r - dy * dy))
        return x0 + r - dx, x1 - r + dx

    def rounded_rect(self, x0, y0, x1, y1, r, color, alpha=255,
                     outline=None, ow=6):
        for y in range(int(y0), int(y1)):
            ext = self._rr_extent(x0, y0, x1, y1, r, y)
            if ext:
                self.span(y, int(ext[0]), int(ext[1]) + 1, color, alpha)
        if outline is not None:
            for y in range(int(y0), int(y1)):
                ext = self._rr_extent(x0, y0, x1, y1, r, y)
                if not ext:
                    continue
                inner = self._rr_extent(x0 + ow, y0 + ow, x1 - ow, y1 - ow,
                                        max(1, r - ow), y)
                if inner:
                    self.span(y, int(ext[0]), int(inner[0]) + 1, outline)
                    self.span(y, int(inner[1]), int(ext[1]) + 1, outline)
                else:
                    self.span(y, int(ext[0]), int(ext[1]) + 1, outline)

    def polygon(self, pts, color, alpha=255, outline=None, ow=6):
        ys = [p[1] for p in pts]
        n = len(pts)
        for y in range(int(min(ys)), int(max(ys)) + 1):
            yc = y + 0.5
            nodes = []
            for i in range(n):
                x_a, y_a = pts[i]
                x_b, y_b = pts[(i + 1) % n]
                if (y_a <= yc < y_b) or (y_b <= yc < y_a):
                    nodes.append(x_a + (yc - y_a) / (y_b - y_a) * (x_b - x_a))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(y, int(nodes[i]), int(nodes[i + 1]) + 1, color, alpha)
        if outline is not None:
            self.line(list(pts) + [pts[0]], outline, ow)

    def line(self, pts, color, width, alpha=255):
        """Thick polyline: stamp filled circles along each segment."""
        r = width / 2
        for (x_a, y_a), (x_b, y_b) in zip(pts, pts[1:]):
            steps = max(1, int(math.hypot(x_b - x_a, y_b - y_a) /
                               max(2.0, width / 5)))
            for i in range(steps + 1):
                t = i / steps
                self.circle(x_a + (x_b - x_a) * t, y_a + (y_b - y_a) * t,
                            r, color, alpha)

    def arc(self, cx, cy, rx, ry, start_deg, end_deg, color, width,
            alpha=255):
        sweep = end_deg - start_deg
        steps = max(8, int(abs(sweep) / 2))
        pts = []
        for i in range(steps + 1):
            a = math.radians(start_deg + sweep * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.line(pts, color, width, alpha)

    def text(self, cx, cy, string, size, color):
        unit = size / 7.0
        width = len(string) * 6 * unit - unit
        x_start = cx - width / 2
        y_start = cy - size / 2
        for ci, ch in enumerate(string.upper()):
            glyph = FONT.get(ch, FONT[" "])
            for row in range(7):
                for col in range(5):
                    if glyph[row][col] == "#":
                        x = x_start + (ci * 6 + col) * unit
                        y = y_start + row * unit
                        self.rect(x, y, x + unit * 1.03, y + unit * 1.03,
                                  color)


def wavy(cv, x0, y0, x1, y1, amp, waves, color, width, phase=0.0):
    pts = []
    steps = 60
    dx, dy = x1 - x0, y1 - y0
    length = max(1.0, math.hypot(dx, dy))
    nx, ny = -dy / length, dx / length
    for i in range(steps + 1):
        t = i / steps
        off = math.sin(t * waves * 2 * math.pi + phase) * amp * \
            math.sin(t * math.pi)
        pts.append((x0 + dx * t + nx * off, y0 + dy * t + ny * off))
    cv.line(pts, color, width)


def star(cv, cx, cy, r, color=(255, 244, 200)):
    pts = [(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
           (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
           (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
           (cx - r * 0.28, cy - r * 0.28)]
    cv.polygon(pts, color)


# ---------------------------------------------------------------- scene
def draw_background(cv):
    top, bottom = (24, 30, 78), (10, 14, 42)
    for y in range(H):
        cv.span(y, 0, W, lerp(top, bottom, y / H))
    # soft nebula glows: concentric translucent discs
    for cx, cy, r, col in [(420, 360, 520, (88, 70, 180)),
                           (1720, 1500, 620, (40, 110, 190)),
                           (300, 1760, 460, (170, 70, 150))]:
        for i in range(26, 0, -1):
            cv.circle(cx, cy, r * i / 26, col, alpha=7)
    # cabin wall panels
    for x in (0, 512, 1024, 1536):
        cv.line([(x, 0), (x - 160, H)], (255, 255, 255), 6, alpha=26)
    for y in (430, 1180, 1740):
        cv.line([(0, y), (W, y - 90)], (255, 255, 255), 6, alpha=20)
    for _ in range(240):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        cv.circle(x, y, rng.uniform(1.5, 4.5), (255, 255, 240),
                  alpha=rng.randint(90, 230))


def draw_window(cv):
    """Round porthole with Earth, top-right."""
    cx, cy, r = 1500, 540, 452
    cv.circle(cx + 18, cy + 26, r + 58, (0, 0, 0), alpha=90)
    cv.circle(cx, cy, r + 58, (148, 162, 196), outline=INK, ow=10)
    cv.circle(cx, cy, r + 30, (208, 218, 238), outline=INK, ow=6)
    cv.circle(cx, cy, r, (8, 16, 48))
    cv.clip = (cx, cy, r)
    for _ in range(130):
        x, y = rng.uniform(cx - r, cx + r), rng.uniform(cy - r, cy + r)
        cv.circle(x, y, rng.uniform(1.5, 4), (255, 255, 255),
                  alpha=rng.randint(120, 255))
    ex, ey, er = cx + 130, cy + 330, 470
    cv.circle(ex, ey, er + 26, (110, 190, 255), alpha=110)   # atmosphere
    cv.circle(ex, ey, er, (52, 128, 214))
    for bx, by, br in [(ex - 250, ey - 210, 150), (ex - 90, ey - 90, 110),
                       (ex + 190, ey - 260, 130), (ex + 60, ey + 60, 95),
                       (ex - 300, ey + 40, 80)]:
        for _ in range(16):
            ox = rng.uniform(-br, br) * 0.85
            oy = rng.uniform(-br, br) * 0.55
            cv.circle(bx + ox, by + oy, rng.uniform(br * 0.2, br * 0.42),
                      rng.choice([(76, 172, 104), (58, 150, 90),
                                  (104, 188, 112), (140, 196, 120)]))
    # polar cap, drifting clouds, night shading at the far limb
    cv.ellipse(ex - 30, ey - er + 30, 165, 42, (240, 248, 255), alpha=215)
    for _ in range(26):
        x = rng.uniform(ex - er * 0.85, ex + er * 0.55)
        y = rng.uniform(ey - er * 0.8, ey + er * 0.35)
        w = rng.uniform(70, 190)
        for k in range(3):
            cv.ellipse(x + k * w * 0.34, y + rng.uniform(-8, 8),
                       w * 0.3, rng.uniform(15, 27),
                       (255, 255, 255), alpha=rng.randint(95, 165))
    cv.ellipse(ex + er - 60, ey, 230, er, (6, 20, 70), alpha=105)
    cv.clip = None
    cv.ellipse_ring(cx, cy, r, r, 8, (90, 200, 255), alpha=160)
    for i in range(12):
        a = i * math.pi / 6
        bx, by = cx + math.cos(a) * (r + 44), cy + math.sin(a) * (r + 44)
        cv.circle(bx, by, 17, (110, 124, 160), outline=INK, ow=4)
        cv.circle(bx - 5, by - 5, 6, (230, 238, 250))


def draw_corgi(cv):
    # backpack / life support behind body
    cv.rounded_rect(300, 980, 560, 1560, 90, (178, 192, 220),
                    outline=INK, ow=10)
    cv.rounded_rect(340, 1040, 520, 1180, 40, (120, 200, 230),
                    outline=INK, ow=7)
    cv.circle(430, 1300, 52, RED, outline=INK, ow=7)
    cv.circle(430, 1450, 36, GOLD, outline=INK, ow=7)
    # legs + boots (dangling, zero-g)
    cv.line([(620, 1500), (540, 1680), (465, 1795)], SUIT_SH, 150)
    cv.line([(620, 1500), (540, 1680), (465, 1795)], SUIT, 118)
    cv.line([(900, 1520), (1010, 1660), (1145, 1735)], SUIT_SH, 150)
    cv.line([(900, 1520), (1010, 1660), (1145, 1735)], SUIT, 118)
    for bx, by in [(440, 1790), (1160, 1720)]:
        cv.rounded_rect(bx - 120, by - 60, bx + 120, by + 50, 55, RED,
                        outline=INK, ow=10)
        cv.rounded_rect(bx - 120, by + 20, bx + 140, by + 75, 28,
                        (120, 34, 48), outline=INK, ow=8)
        cv.rounded_rect(bx - 85, by - 42, bx + 10, by - 2, 20,
                        (255, 255, 255), alpha=190)
    # torso suit
    cv.rounded_rect(470, 1010, 1060, 1620, 210, SUIT, outline=INK, ow=12)
    cv.rounded_rect(470, 1330, 1060, 1620, 210, (226, 233, 248))
    cv.rounded_rect(470, 1010, 1060, 1620, 210, SUIT, alpha=0,
                    outline=INK, ow=12)
    cv.arc(765, 1340, 230, 260, 300, 80, SUIT_SH, 10)
    cv.line([(765, 1040), (765, 1120)], SUIT_SH, 8)
    cv.rounded_rect(620, 1372, 910, 1432, 18, (255, 246, 226),
                    outline=INK, ow=7)
    cv.text(765, 1402, "CORGI-1", 42, INK)
    # belt
    cv.rounded_rect(478, 1460, 1052, 1552, 44, (70, 92, 150),
                    outline=INK, ow=9)
    cv.rounded_rect(700, 1478, 830, 1536, 20, GOLD, outline=INK, ow=8)
    # chest control panel
    cv.rounded_rect(600, 1130, 930, 1345, 42, (52, 66, 112),
                    outline=INK, ow=9)
    cv.rounded_rect(632, 1162, 790, 1242, 18, (120, 230, 210),
                    outline=INK, ow=6)
    for i, col in enumerate([(255, 110, 110), GOLD, (130, 230, 150),
                             (140, 190, 255)]):
        cv.circle(660 + i * 74, 1296, 24, col, outline=INK, ow=6)
    cv.rounded_rect(822, 1162, 898, 1242, 16, (255, 255, 255),
                    alpha=235, outline=INK, ow=6)
    cv.text(860, 1202, "O2", 52, INK)
    # mission patch
    cv.circle(540, 1245, 52, (46, 110, 200), outline=INK, ow=8)
    star(cv, 540, 1245, 30, GOLD)
    # left arm reaching to the ramen cup
    cv.line([(1010, 1180), (1180, 1280), (1270, 1245)], SUIT_SH, 132)
    cv.line([(1010, 1180), (1180, 1280), (1270, 1245)], SUIT, 104)
    # helmet + head
    hx, hy, hr = 765, 720, 392
    cv.circle(hx, hy + 18, hr + 16, (0, 0, 0), alpha=70)
    for ex, flip in [(hx - 210, -1), (hx + 210, 1)]:
        cv.polygon([(ex - 96, hy - 118), (ex + flip * 12, hy - 308),
                    (ex + 112, hy - 96)], ORANGE, outline=INK, ow=10)
        cv.polygon([(ex - 42, hy - 140), (ex + flip * 8, hy - 248),
                    (ex + 60, hy - 122)], PINK)
    cv.ellipse(hx, hy + 7, 300, 292, ORANGE, outline=INK, ow=11)
    cv.polygon([(hx - 40, hy - 282), (hx + 40, hy - 282), (hx + 78, hy - 120),
                (hx + 150, hy + 90), (hx, hy + 300), (hx - 150, hy + 90),
                (hx - 78, hy - 120)], CREAM)
    cv.ellipse(hx, hy + 177, 185, 122, CREAM)
    cv.ellipse(hx - 218, hy + 105, 68, 45, (250, 160, 150), alpha=170)
    cv.ellipse(hx + 218, hy + 105, 68, 45, (250, 160, 150), alpha=170)
    cv.arc(hx - 150, hy - 62, 66, 44, 195, 330, ORANGE_D, 16)
    cv.arc(hx + 150, hy - 62, 66, 44, 210, 345, ORANGE_D, 16)
    for fx, fy in [(-150, 150), (-118, 178), (150, 150), (118, 178)]:
        cv.circle(hx + fx, hy + fy, 8, (190, 130, 90))
    for ex in (hx - 150, hx + 150):
        cv.ellipse(ex, hy - 30, 52, 65, (40, 30, 34))
        cv.circle(ex + 18, hy - 58, 19, (255, 255, 255))
        cv.circle(ex - 14, hy - 18, 9, (255, 255, 255), alpha=220)
    cv.ellipse(hx, hy + 128, 62, 40, (52, 36, 44))          # nose
    cv.ellipse(hx - 13, hy + 114, 21, 14, (255, 255, 255), alpha=200)
    cv.ellipse(hx, hy + 245, 88, 60, (122, 44, 52), outline=INK, ow=8)
    cv.ellipse(hx, hy + 276, 58, 28, (244, 128, 142))       # tongue
    # glass helmet dome
    cv.ellipse_ring(hx, hy, hr, hr, 16, (190, 225, 255))
    cv.ellipse_ring(hx, hy, hr, hr, 5, INK)
    cv.arc(hx, hy, hr - 52, hr - 52, 178, 262, (255, 255, 255), 30,
           alpha=200)
    cv.arc(hx, hy, hr - 118, hr - 118, 196, 256, (255, 255, 255), 15,
           alpha=140)
    # helmet base ring + lamps
    cv.rounded_rect(hx - 330, hy + 300, hx + 330, hy + 392, 46,
                    (178, 192, 220), outline=INK, ow=10)
    cv.circle(hx + 300, hy + 346, 30, GOLD, outline=INK, ow=7)
    cv.circle(hx - 300, hy + 346, 30, (130, 230, 150), outline=INK, ow=7)


def draw_ramen(cv):
    cup_x, cup_y = 1405, 1305
    mouth = (765, 945)
    lift = (1245, 905)
    for i in range(7):
        off = (i - 3) * 19
        wavy(cv, cup_x - 90 + off, cup_y - 150,
             lift[0] + off * 0.5, lift[1] + abs(off) * 0.4,
             24, 2.4, NOODLE_D if i % 2 else NOODLE, 15, phase=0.6)
    for i in range(5):
        off = (i - 2) * 17
        wavy(cv, lift[0] + off * 0.4, lift[1] + off * 0.3,
             mouth[0] + off, mouth[1] + 30,
             20, 2.0, NOODLE if i % 2 else NOODLE_D, 14, phase=0.6)
    for i, (lx, drop) in enumerate([(1160, 300), (1245, 380), (1330, 280)]):
        pts = [(lx + math.sin(t / 22.0) * 34, lift[1] + t)
               for t in range(0, drop, 14)]
        pts += [(lx + math.sin(t / 22.0 + 2.6) * 34, lift[1] + 2 * drop - t)
                for t in range(drop, 0, -14)]
        cv.line(pts, NOODLE if i % 2 else NOODLE_D, 15)
    # cup body (tapered)
    cv.polygon([(cup_x - 265, cup_y - 170), (cup_x + 265, cup_y - 170),
                (cup_x + 195, cup_y + 265), (cup_x - 195, cup_y + 265)],
               RED, outline=INK, ow=12)
    cv.polygon([(cup_x - 265, cup_y - 170), (cup_x - 60, cup_y - 170),
                (cup_x - 95, cup_y + 265), (cup_x - 195, cup_y + 265)],
               (232, 92, 96))
    cv.polygon([(cup_x - 238, cup_y - 30), (cup_x + 238, cup_y - 30),
                (cup_x + 222, cup_y + 120), (cup_x - 222, cup_y + 120)],
               (255, 246, 226), outline=INK, ow=7)
    cv.text(cup_x, cup_y + 45, "RAMEN", 92, RED)
    star(cv, cup_x - 165, cup_y + 185, 34, GOLD)
    star(cv, cup_x + 165, cup_y + 185, 34, GOLD)
    # broth surface + noodle mound
    cv.ellipse(cup_x, cup_y - 170, 265, 65, (246, 178, 92),
               outline=INK, ow=11)
    cv.ellipse(cup_x, cup_y - 170, 225, 48, (252, 200, 116))
    for i in range(14):
        x = cup_x + rng.uniform(-190, 190)
        y = cup_y - 170 + rng.uniform(-34, 34)
        cv.arc(x, y, 52, 26, rng.uniform(0, 180), rng.uniform(200, 360),
               NOODLE_D, 13)
    # raised arm with chopsticks
    cv.line([(1005, 1120), (1150, 1010), (1228, 918)], SUIT_SH, 128)
    cv.line([(1005, 1120), (1150, 1010), (1228, 918)], SUIT, 100)
    cv.line([(1062, 1032), (1118, 1092)], RED, 26)
    cv.line([(1102, 1000), (1158, 1060)], (70, 140, 220), 26)
    cv.line([(lift[0] - 6, lift[1] + 26), (lift[0] + 215, lift[1] - 235)],
            (150, 96, 52), 21)
    cv.line([(lift[0] + 34, lift[1] + 40), (lift[0] + 285, lift[1] - 160)],
            (176, 116, 64), 21)
    # paws (orange, toe beans)
    for px, py in [(1240, 925), (1188, 1196)]:
        cv.ellipse(px, py, 82, 72, ORANGE, outline=INK, ow=10)
        for tx in (-42, 0, 42):
            cv.ellipse(px + tx, py - 36, 19, 22, CREAM, outline=INK, ow=5)
        cv.ellipse(px, py + 27, 34, 25, PINK)


def draw_tether(cv):
    """Curly safety tether drifting from the backpack to the cabin wall."""
    pts = []
    for i in range(121):
        t = i / 120
        x = 360 - 300 * t + math.sin(t * 9.0) * 46 * t
        y = 1420 + 430 * t + math.cos(t * 7.0) * 34 * t
        pts.append((x, y))
    cv.line(pts, (240, 120, 70), 24)
    cv.line(pts[::2], (255, 190, 120), 9)
    cv.circle(66, 1862, 44, (178, 192, 220), outline=INK, ow=9)
    cv.circle(66, 1862, 18, GOLD, outline=INK, ow=6)


def draw_floating(cv):
    """Zero-gravity broth droplets and escaped ramen toppings."""
    for cx, cy, r in [(1085, 700, 30), (1150, 860, 20), (1560, 1010, 36),
                      (1715, 1185, 24), (1180, 1745, 30), (905, 1620, 19),
                      (1760, 1560, 42), (330, 560, 22), (250, 820, 16)]:
        cv.circle(cx, cy, r, (246, 176, 84), alpha=225,
                  outline=(196, 128, 44), ow=5)
        cv.circle(cx - r * 0.35, cy - r * 0.38, max(5, r * 0.28),
                  (255, 246, 220), alpha=240)
    # halved soft egg floating beside the helmet
    ex, ey = 255, 705
    cv.ellipse(ex, ey, 84, 108, (255, 250, 238), outline=INK, ow=9)
    cv.circle(ex, ey + 8, 52, (250, 166, 52), outline=(214, 124, 34), ow=6)
    cv.circle(ex - 18, ey - 14, 16, (255, 226, 160))
    # narutomaki fish cake with pink swirl
    nx, ny = 1785, 1300
    cv.circle(nx, ny, 78, (255, 250, 242), outline=INK, ow=9)
    pts = []
    for i in range(70):
        t = i / 69 * 4.4 * math.pi
        r = 6 + i * 0.78
        pts.append((nx + math.cos(t) * r, ny + math.sin(t) * r))
    cv.line(pts, (244, 130, 160), 17)
    # green onion rings scattered mid-air
    for cx, cy, r in [(210, 1080, 26), (1605, 820, 22), (700, 1900, 28),
                      (1830, 1740, 24), (185, 1330, 20), (1330, 1835, 26)]:
        cv.ellipse_ring(cx, cy, r, r, 15, (92, 196, 104))
        cv.ellipse_ring(cx, cy, r, r, 4, (52, 140, 70))
    # runaway noodle curls and sparkle stars
    pts = [(430 + i * 9, 1940 + math.sin(i / 4.2) * 44) for i in range(46)]
    cv.line(pts, NOODLE, 16)
    pts = [(1180 + i * 8, 1960 + math.sin(i / 3.6 + 1.0) * 36)
           for i in range(40)]
    cv.line(pts, NOODLE_D, 15)
    for cx, cy, r in [(240, 300, 42), (1120, 300, 34), (1880, 1080, 38),
                      (180, 1660, 34), (1020, 1900, 30)]:
        star(cv, cx, cy, r)


def draw_extras(cv):
    """Steam puffs, escaped seasoning packet and the slurp bubble."""
    for cx, cy, r in [(1300, 1005, 34), (1372, 945, 27), (1438, 1000, 22),
                      (1245, 955, 20)]:
        cv.circle(cx, cy, r, (255, 255, 255), alpha=110)
        cv.circle(cx + r * 0.7, cy + 8, r * 0.66, (255, 255, 255), alpha=85)
    # seasoning packet drifting bottom-right
    cv.rounded_rect(1640, 1626, 1900, 1980, 26, (250, 196, 84),
                    outline=INK, ow=10)
    cv.rect(1648, 1634, 1892, 1704, RED)
    cv.text(1770, 1816, "SOUP", 62, INK)
    cv.text(1770, 1896, "BASE", 62, INK)
    star(cv, 1770, 1952, 24, RED)
    # comic bubble: the slurp heard around the station
    bx, by = 330, 250
    cv.polygon([(bx + 150, by + 105), (bx + 330, by + 330),
                (bx + 60, by + 128)], (255, 252, 244), outline=INK, ow=9)
    cv.ellipse(bx, by, 265, 140, (255, 252, 244), outline=INK, ow=11)
    cv.text(bx, by - 4, "SLURP!", 88, RED)
    star(cv, bx - 205, by - 92, 30, GOLD)
    star(cv, bx + 205, by + 88, 30, GOLD)


# ---------------------------------------------------------------- output
def downscale(buf, w, h, factor):
    """Box-average downscale by an integer factor; returns (bytes, w, h)."""
    ow, oh = w // factor, h // factor
    out = bytearray(ow * oh * 3)
    area = factor * factor
    for y in range(oh):
        src_rows = [(y * factor + dy) * w * 3 for dy in range(factor)]
        dst = y * ow * 3
        for x in range(ow):
            sx = x * factor * 3
            for c in range(3):
                total = 0
                for row in src_rows:
                    base = row + sx + c
                    for dx in range(factor):
                        total += buf[base + dx * 3]
                out[dst + x * 3 + c] = total // area
    return bytes(out), ow, oh


def encode_png(rgb, w, h):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)                       # filter: none
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)  # 8-bit RGB
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 6)) +
            chunk(b"IEND", b""))


def main():
    cv = Canvas(W, H)
    draw_background(cv)
    draw_window(cv)
    draw_tether(cv)
    draw_corgi(cv)
    draw_ramen(cv)
    draw_floating(cv)
    draw_extras(cv)
    rgb, w, h = downscale(cv.buf, W, H, S)
    png = encode_png(rgb, w, h)
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.png", "wb") as fh:
            fh.write(png)
    except OSError:
        local = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "entry.png")
        with open(local, "wb") as fh:
            fh.write(png)


if __name__ == "__main__":
    main()
