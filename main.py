#!/usr/bin/env python3
"""Corgi Astronaut Slurping Ramen in Zero Gravity.

Original procedural illustration drawn with Pillow at 2x supersampling,
then downscaled to the required 1024x1024 entry.png.
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2                      # supersample factor
W = H = 1024 * S
rng = random.Random(20261223)

# palette
INK = (38, 34, 64)
SPACE = (16, 20, 54)
WALL = (42, 52, 96)
WALL_D = (30, 38, 76)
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


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient(img, top, bottom):
    d = ImageDraw.Draw(img)
    for y in range(H):
        d.line([(0, y), (W, y)], fill=lerp(top, bottom, y / H))


def ellipse(d, box, fill, outline=None, width=1):
    d.ellipse(box, fill=fill, outline=outline, width=width)


def circle(d, cx, cy, r, fill, outline=None, width=1):
    ellipse(d, [cx - r, cy - r, cx + r, cy + r], fill, outline, width)


def thick_line(d, pts, fill, width, joint="curve"):
    d.line(pts, fill=fill, width=width, joint=joint)
    for x, y in (pts[0], pts[-1]):
        circle(d, x, y, width // 2, fill)


def wavy(d, x0, y0, x1, y1, amp, waves, fill, width, phase=0.0):
    pts = []
    steps = 90
    dx, dy = x1 - x0, y1 - y0
    length = max(1.0, math.hypot(dx, dy))
    nx, ny = -dy / length, dx / length
    for i in range(steps + 1):
        t = i / steps
        off = math.sin(t * waves * 2 * math.pi + phase) * amp * math.sin(t * math.pi)
        pts.append((x0 + dx * t + nx * off, y0 + dy * t + ny * off))
    thick_line(d, pts, fill, width)


def star(d, cx, cy, r, fill=(255, 244, 200)):
    pts = [(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
           (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
           (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
           (cx - r * 0.28, cy - r * 0.28)]
    d.polygon(pts, fill=fill)


def draw_background(img):
    gradient(img, (24, 30, 78), (10, 14, 42))
    d = ImageDraw.Draw(img, "RGBA")
    # soft nebula glows
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for cx, cy, r, col in [(420, 360, 520, (88, 70, 180, 90)),
                           (1720, 1500, 620, (40, 110, 190, 80)),
                           (300, 1760, 460, (170, 70, 150, 60))]:
        gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    img.paste(Image.alpha_composite(img.convert("RGBA"),
                                    glow.filter(ImageFilter.GaussianBlur(160))).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    # cabin wall panels
    for x in (0, 512, 1024, 1536):
        d.line([(x, 0), (x - 160, H)], fill=(255, 255, 255, 26), width=6)
    for y in (430, 1180, 1740):
        d.line([(0, y), (W, y - 90)], fill=(255, 255, 255, 20), width=6)
    for _ in range(240):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.uniform(1.5, 4.5)
        a = rng.randint(90, 230)
        circle(d, x, y, r, (255, 255, 240, a))
    return d


def draw_window(img):
    """Round porthole with Earth, top-right."""
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy, r = 1500, 540, 452
    # frame shadow + rings
    circle(d, cx + 18, cy + 26, r + 58, (0, 0, 0, 90))
    circle(d, cx, cy, r + 58, (148, 162, 196), INK, 10)
    circle(d, cx, cy, r + 30, (208, 218, 238), INK, 6)
    circle(d, cx, cy, r, (8, 16, 48))
    # clip Earth scene to the glass
    scene = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scene, "RGBA")
    for _ in range(130):
        x, y = rng.uniform(cx - r, cx + r), rng.uniform(cy - r, cy + r)
        circle(sd, x, y, rng.uniform(1.5, 4), (255, 255, 255, rng.randint(120, 255)))
    ex, ey, er = cx + 130, cy + 330, 470
    circle(sd, ex, ey, er + 26, (110, 190, 255, 110))          # atmosphere
    circle(sd, ex, ey, er, (52, 128, 214))
    # continents
    for bx, by, br in [(ex - 250, ey - 210, 150), (ex - 90, ey - 90, 110),
                       (ex + 190, ey - 260, 130), (ex + 60, ey + 60, 95),
                       (ex - 300, ey + 40, 80)]:
        for _ in range(9):
            ox, oy = rng.uniform(-br, br) * 0.8, rng.uniform(-br, br) * 0.55
            circle(sd, bx + ox, by + oy, rng.uniform(br * 0.35, br * 0.62),
                   rng.choice([(84, 186, 110), (64, 164, 96), (120, 200, 120)]))
    # polar cap + clouds
    sd.ellipse([ex - 260, ey - er - 30, ex + 260, ey - er + 130], fill=(240, 248, 255))
    for _ in range(30):
        x, y = rng.uniform(ex - er, ex + er * 0.7), rng.uniform(ey - er, ey + er * 0.4)
        w = rng.uniform(80, 210)
        for k in range(3):
            sd.ellipse([x + k * w * 0.32, y + rng.uniform(-9, 9),
                        x + k * w * 0.32 + w * 0.55, y + rng.uniform(30, 52)],
                       fill=(255, 255, 255, rng.randint(140, 215)))
    # gentle night shading only at the far limb
    sd.ellipse([ex + er - 150, ey - er, ex + er + 320, ey + er], fill=(6, 20, 70, 105))
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    img.paste(Image.composite(scene, Image.new("RGBA", (W, H), (0, 0, 0, 0)), mask), (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(90, 200, 255, 160), width=8)
    # bolts around frame
    for i in range(12):
        a = i * math.pi / 6
        bx, by = cx + math.cos(a) * (r + 44), cy + math.sin(a) * (r + 44)
        circle(d, bx, by, 17, (110, 124, 160), INK, 4)
        circle(d, bx - 5, by - 5, 6, (230, 238, 250))
    return d


def draw_corgi(img):
    d = ImageDraw.Draw(img, "RGBA")
    # --- backpack / life support behind body
    d.rounded_rectangle([300, 980, 560, 1560], 90, fill=(178, 192, 220), outline=INK, width=10)
    d.rounded_rectangle([340, 1040, 520, 1180], 40, fill=(120, 200, 230), outline=INK, width=7)
    circle(d, 430, 1300, 52, RED, INK, 7)
    circle(d, 430, 1450, 36, GOLD, INK, 7)
    # --- legs + boots (dangling, zero-g)
    thick_line(d, [(620, 1500), (540, 1680), (470, 1760)], SUIT, 150)
    thick_line(d, [(620, 1500), (540, 1680), (470, 1760)], SUIT_SH, 150)
    thick_line(d, [(620, 1500), (540, 1680), (470, 1760)], SUIT, 118)
    thick_line(d, [(900, 1520), (1010, 1660), (1120, 1700)], SUIT_SH, 150)
    thick_line(d, [(900, 1520), (1010, 1660), (1120, 1700)], SUIT, 118)
    for bx, by, ang in [(440, 1790, -0.5), (1160, 1720, 0.25)]:
        boot = Image.new("RGBA", (360, 240), (0, 0, 0, 0))
        bd = ImageDraw.Draw(boot)
        bd.rounded_rectangle([60, 60, 300, 170], 55, fill=RED, outline=INK, width=10)
        bd.rounded_rectangle([60, 140, 320, 195], 28, fill=(120, 34, 48), outline=INK, width=8)
        bd.rounded_rectangle([95, 78, 190, 118], 20, fill=(255, 255, 255, 190))
        img.paste(boot.rotate(math.degrees(ang), resample=Image.BICUBIC, expand=True),
                  (bx - 180, by - 120), boot.rotate(math.degrees(ang), resample=Image.BICUBIC, expand=True))
    d = ImageDraw.Draw(img, "RGBA")
    # --- torso suit
    d.rounded_rectangle([470, 1010, 1060, 1620], 210, fill=SUIT, outline=INK, width=12)
    d.rounded_rectangle([470, 1330, 1060, 1620], 210, fill=(226, 233, 248))
    d.rounded_rectangle([470, 1010, 1060, 1620], 210, outline=INK, width=12)
    # belly shading + seams
    d.arc([540, 1080, 1000, 1600], 300, 80, fill=SUIT_SH, width=10)
    d.line([(765, 1040), (765, 1600)], fill=SUIT_SH, width=8)
    # belt
    d.rounded_rectangle([478, 1460, 1052, 1552], 44, fill=(70, 92, 150), outline=INK, width=9)
    d.rounded_rectangle([700, 1478, 830, 1536], 20, fill=GOLD, outline=INK, width=8)
    # chest control panel
    d.rounded_rectangle([600, 1130, 930, 1345], 42, fill=(52, 66, 112), outline=INK, width=9)
    d.rounded_rectangle([632, 1162, 790, 1242], 18, fill=(120, 230, 210), outline=INK, width=6)
    for i, col in enumerate([(255, 110, 110), GOLD, (130, 230, 150), (140, 190, 255)]):
        circle(d, 660 + i * 74, 1296, 24, col, INK, 6)
    d.rounded_rectangle([822, 1162, 898, 1242], 16, fill=(255, 255, 255, 235), outline=INK, width=6)
    d.text((838, 1178), "O2", font=font(52), fill=INK)
    # mission patch
    circle(d, 968, 1085, 58, (46, 110, 200), INK, 8)
    star(d, 968, 1085, 34, GOLD)
    # --- left arm reaching to the ramen cup
    thick_line(d, [(1010, 1180), (1180, 1280), (1270, 1245)], SUIT_SH, 132)
    thick_line(d, [(1010, 1180), (1180, 1280), (1270, 1245)], SUIT, 104)
    # --- right arm raised with chopsticks (drawn later over noodles)
    # --- helmet + head
    hx, hy, hr = 765, 720, 392
    circle(d, hx, hy + 18, hr + 16, (0, 0, 0, 70))
    # ears first (inside helmet)
    for ex, flip in [(hx - 225, -1), (hx + 225, 1)]:
        d.polygon([(ex - 100, hy - 140), (ex + flip * 18, hy - 372), (ex + 122, hy - 112)],
                  fill=ORANGE, outline=INK, width=10)
        d.polygon([(ex - 44, hy - 162), (ex + flip * 14, hy - 298), (ex + 66, hy - 140)],
                  fill=PINK)
    # head
    ellipse(d, [hx - 300, hy - 285, hx + 300, hy + 300], ORANGE, INK, 11)
    ellipse(d, [hx - 300, hy - 285, hx + 300, hy + 120], (240, 164, 84))
    # cream blaze + muzzle
    d.polygon([(hx - 62, hy - 285), (hx + 62, hy - 285), (hx + 150, hy + 90),
               (hx, hy + 300), (hx - 150, hy + 90)], fill=CREAM)
    ellipse(d, [hx - 185, hy + 55, hx + 185, hy + 300], CREAM)
    # cheek blush
    ellipse(d, [hx - 285, hy + 60, hx - 150, hy + 150], (250, 160, 150, 170))
    ellipse(d, [hx + 150, hy + 60, hx + 285, hy + 150], (250, 160, 150, 170))
    # eyes: happy, looking right toward noodles
    for ex in (hx - 150, hx + 150):
        ellipse(d, [ex - 52, hy - 95, ex + 52, hy + 35], (40, 30, 34))
        circle(d, ex + 18, hy - 58, 19, (255, 255, 255))
        circle(d, ex - 14, hy - 18, 9, (255, 255, 255, 220))
    # brows raised
    d.arc([hx - 215, hy - 190, hx - 85, hy - 105], 200, 335, fill=ORANGE_D, width=16)
    d.arc([hx + 85, hy - 190, hx + 215, hy - 105], 205, 340, fill=ORANGE_D, width=16)
    # nose + open slurping mouth
    ellipse(d, [hx - 62, hy + 88, hx + 62, hy + 168], (52, 36, 44))
    ellipse(d, [hx - 34, hy + 100, hx + 8, hy + 128], (255, 255, 255, 200))
    ellipse(d, [hx - 88, hy + 185, hx + 88, hy + 305], (122, 44, 52), INK, 8)
    ellipse(d, [hx - 58, hy + 248, hx + 58, hy + 305], (244, 128, 142))  # tongue
    # freckles
    for fx, fy in [(-150, 150), (-118, 178), (150, 150), (118, 178)]:
        circle(d, hx + fx, hy + fy, 8, (190, 130, 90))
    # glass helmet dome
    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], outline=(190, 225, 255), width=16)
    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], outline=INK, width=5)
    d.arc([hx - hr + 46, hy - hr + 40, hx + hr - 150, hy + hr - 190], 130, 245,
          fill=(255, 255, 255, 235), width=30)
    d.arc([hx - hr + 110, hy - hr + 105, hx + 60, hy + 60], 150, 225,
          fill=(255, 255, 255, 160), width=16)
    # helmet base ring + lamp
    d.rounded_rectangle([hx - 330, hy + 300, hx + 330, hy + 392], 46,
                        fill=(178, 192, 220), outline=INK, width=10)
    circle(d, hx + 300, hy + 346, 30, GOLD, INK, 7)
    circle(d, hx - 300, hy + 346, 30, (130, 230, 150), INK, 7)
    return d


def draw_ramen(img):
    d = ImageDraw.Draw(img, "RGBA")
    cup_x, cup_y = 1405, 1305           # floating instant-ramen cup centre
    # noodles: cup -> chopsticks -> mouth (the slurp)
    mouth = (765, 945)
    lift = (1245, 905)                  # where chopsticks grip
    for i in range(9):
        off = (i - 4) * 17
        wavy(d, cup_x - 90 + off, cup_y - 150, lift[0] + off * 0.5, lift[1] + abs(off) * 0.4,
             34, 3.2, NOODLE_D if i % 2 else NOODLE, 17, phase=i * 0.9)
    for i in range(7):
        off = (i - 3) * 15
        wavy(d, lift[0] + off * 0.4, lift[1] + off * 0.3, mouth[0] + off, mouth[1] + 30,
             30, 2.6, NOODLE if i % 2 else NOODLE_D, 16, phase=i * 1.1)
    # dangling noodle loops below the lift
    for i, (lx, drop) in enumerate([(1160, 300), (1245, 380), (1330, 280)]):
        pts = [(lx + math.sin(t / 22.0) * 34, lift[1] + t) for t in range(0, drop, 14)]
        pts += [(lx + math.sin(t / 22.0 + 2.6) * 34, lift[1] + 2 * drop - t)
                for t in range(drop, 0, -14)]
        thick_line(d, pts, NOODLE if i % 2 else NOODLE_D, 15)
    # cup body (tapered)
    d.polygon([(cup_x - 265, cup_y - 170), (cup_x + 265, cup_y - 170),
               (cup_x + 195, cup_y + 265), (cup_x - 195, cup_y + 265)],
              fill=RED, outline=INK, width=12)
    d.polygon([(cup_x - 265, cup_y - 170), (cup_x - 60, cup_y - 170),
               (cup_x - 95, cup_y + 265), (cup_x - 195, cup_y + 265)],
              fill=(232, 92, 96))
    # label band + text
    d.polygon([(cup_x - 238, cup_y - 30), (cup_x + 238, cup_y - 30),
               (cup_x + 222, cup_y + 120), (cup_x - 222, cup_y + 120)],
              fill=(255, 246, 226), outline=INK, width=7)
    d.text((cup_x, cup_y + 45), "RAMEN", font=font(92), fill=RED, anchor="mm")
    star(d, cup_x - 165, cup_y + 185, 34, GOLD)
    star(d, cup_x + 165, cup_y + 185, 34, GOLD)
    # broth surface + noodle mound
    ellipse(d, [cup_x - 265, cup_y - 235, cup_x + 265, cup_y - 105],
            (246, 178, 92), INK, 11)
    ellipse(d, [cup_x - 225, cup_y - 218, cup_x + 225, cup_y - 122], (252, 200, 116))
    for i in range(14):
        x = cup_x + rng.uniform(-190, 190)
        y = cup_y - 170 + rng.uniform(-34, 34)
        d.arc([x - 52, y - 26, x + 52, y + 26], rng.uniform(0, 180),
              rng.uniform(200, 360), fill=NOODLE_D, width=13)
    # paw gripping cup edge + raised arm with chopsticks
    thick_line(d, [(1005, 1120), (1150, 1010), (1228, 918)], SUIT_SH, 128)
    thick_line(d, [(1005, 1120), (1150, 1010), (1228, 918)], SUIT, 100)
    # chopsticks
    thick_line(d, [(lift[0] - 6, lift[1] + 26), (lift[0] + 215, lift[1] - 235)],
               (150, 96, 52), 21)
    thick_line(d, [(lift[0] + 34, lift[1] + 40), (lift[0] + 285, lift[1] - 160)],
               (176, 116, 64), 21)
    # paws (orange, toe beans)
    for px, py in [(1240, 925), (1285, 1255)]:
        ellipse(d, [px - 82, py - 72, px + 82, py + 72], ORANGE, INK, 10)
        for tx in (-42, 0, 42):
            ellipse(d, [px + tx - 19, py - 58, px + tx + 19, py - 14], CREAM, INK, 5)
        ellipse(d, [px - 34, py + 2, px + 34, py + 52], PINK)
    return d


def draw_floating(img):
    """Zero-gravity broth droplets and escaped ramen toppings."""
    d = ImageDraw.Draw(img, "RGBA")
    # amber broth spheres with highlights, drifting away from the cup
    for cx, cy, r in [(1085, 700, 30), (985, 820, 20), (1560, 1010, 36),
                      (1715, 1185, 24), (1180, 1745, 30), (905, 1620, 19),
                      (1760, 1560, 42), (330, 560, 22), (250, 820, 16)]:
        circle(d, cx, cy, r, (246, 176, 84, 225), (196, 128, 44), 5)
        circle(d, cx - r * 0.35, cy - r * 0.38, max(5, r * 0.28), (255, 246, 220, 240))
    # halved soft egg floating top-left of the cup
    ex, ey = 1035, 520
    ellipse(d, [ex - 92, ey - 118, ex + 92, ey + 118], (255, 250, 238), INK, 9)
    circle(d, ex, ey + 8, 56, (250, 166, 52), (214, 124, 34), 6)
    circle(d, ex - 18, ey - 14, 17, (255, 226, 160))
    # narutomaki fish cake with pink swirl
    nx, ny = 1745, 1330
    circle(d, nx, ny, 78, (255, 250, 242), INK, 9)
    pts = []
    for i in range(70):
        t = i / 69 * 4.4 * math.pi
        r = 6 + i * 0.78
        pts.append((nx + math.cos(t) * r, ny + math.sin(t) * r))
    thick_line(d, pts, (244, 130, 160), 17)
    # green onion rings scattered mid-air
    for cx, cy, r in [(900, 620, 26), (1605, 820, 22), (700, 1780, 28),
                      (1830, 1740, 24), (420, 1180, 20), (1330, 1835, 26)]:
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(92, 196, 104), width=15)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(52, 140, 70), width=4)
    # a runaway noodle curl and sparkle stars
    pts = [(300 + i * 9, 1420 + math.sin(i / 4.2) * 52) for i in range(46)]
    thick_line(d, pts, NOODLE, 16)
    pts = [(1560 + i * 8, 1860 + math.sin(i / 3.6 + 1.0) * 44) for i in range(40)]
    thick_line(d, pts, NOODLE_D, 15)
    for cx, cy, r in [(240, 300, 42), (1120, 300, 34), (1880, 1080, 38),
                      (180, 1660, 34), (1020, 1900, 30)]:
        star(d, cx, cy, r)
    return d


def draw_tether(img):
    """Curly safety tether drifting from the backpack to the cabin wall."""
    d = ImageDraw.Draw(img, "RGBA")
    pts = []
    for i in range(121):
        t = i / 120
        x = 360 - 300 * t + math.sin(t * 9.0) * 46 * t
        y = 1420 + 430 * t + math.cos(t * 7.0) * 34 * t
        pts.append((x, y))
    thick_line(d, pts, (240, 120, 70), 24)
    thick_line(d, pts[::2], (255, 190, 120), 9)
    circle(d, 66, 1862, 44, (178, 192, 220), INK, 9)
    circle(d, 66, 1862, 18, GOLD, INK, 6)
    return d


def draw_extras(img):
    """Comic slurp bubble, seasoning packet, steam and suit details."""
    d = ImageDraw.Draw(img, "RGBA")
    # steam puffs curling off the cup in little spheres
    for cx, cy, r in [(1300, 1005, 34), (1372, 945, 27), (1438, 1000, 22),
                      (1245, 955, 20)]:
        circle(d, cx, cy, r, (255, 255, 255, 120))
        circle(d, cx + r * 0.7, cy + 8, r * 0.66, (255, 255, 255, 95))
    # escaped seasoning packet, tilted
    pkt = Image.new("RGBA", (300, 380), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pkt)
    pd.rounded_rectangle([26, 26, 274, 354], 26, fill=(250, 196, 84), outline=INK, width=10)
    pd.rectangle([26, 26, 274, 96], fill=RED)
    pd.text((150, 190), "SOUP", font=font(64), fill=INK, anchor="mm")
    pd.text((150, 262), "BASE", font=font(64), fill=INK, anchor="mm")
    star(pd, 150, 322, 26, RED)
    pkt = pkt.rotate(24, resample=Image.BICUBIC, expand=True)
    img.paste(pkt, (1610, 1600), pkt)
    d = ImageDraw.Draw(img, "RGBA")
    # name tag + arm stripes on the suit
    d.rounded_rectangle([512, 1052, 700, 1112], 18, fill=(255, 246, 226), outline=INK, width=7)
    d.text((606, 1083), "CORGI-1", font=font(44), fill=INK, anchor="mm")
    thick_line(d, [(1086, 1062), (1146, 1012)], RED, 26)
    thick_line(d, [(1128, 1096), (1188, 1046)], (70, 140, 220), 26)
    # comic bubble: the slurp heard around the station
    bx, by = 330, 250
    d.polygon([(bx + 150, by + 105), (bx + 330, by + 330), (bx + 60, by + 128)],
              fill=(255, 252, 244), outline=INK, width=9)
    d.ellipse([bx - 265, by - 140, bx + 265, by + 140], fill=(255, 252, 244),
              outline=INK, width=11)
    d.text((bx, by - 8), "SLURP!", font=font(118), fill=RED, anchor="mm")
    for cx, cy in [(bx - 205, by - 92), (bx + 205, by + 88)]:
        star(d, cx, cy, 30, GOLD)
    return d


def main():
    img = Image.new("RGB", (W, H), SPACE)
    draw_background(img)
    draw_window(img)
    draw_tether(img)
    draw_corgi(img)
    draw_ramen(img)
    draw_floating(img)
    draw_extras(img)
    out = img.resize((1024, 1024), Image.LANCZOS)
    try:
        os.makedirs("/output", exist_ok=True)
        out.save("/output/entry.png")
    except OSError:
        out.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png"))


if __name__ == "__main__":
    main()
