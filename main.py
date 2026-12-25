#!/usr/bin/env python3
"""GRAVITY REPAIR CO. No. 78 - a shopfront drawn with the standard library.

The shop patches gravity leaks, so the building itself is the advertisement:
its roof panel drifts up on a cyan leak, the right corner of the foundation
has lifted off the pavement, chains run from the eaves to 1G anchor weights,
and inside the warm window an armchair, a lamp, books and the shop cat all
float on tethers. Even the Y of the sign is trying to leave.
"""
import math
import os
import struct
import zlib

W, H, S = 600, 800, 2            # logical size, supersample factor
PW, PH = W * S, H * S
px = bytearray(PW * PH * 3)


def _set(x, y, c):
    i = (y * PW + x) * 3
    px[i:i + 3] = bytes(c)


def _span(y, x0, x1, c, a=255):
    if y < 0 or y >= PH:
        return
    x0 = max(0, x0)
    x1 = min(PW - 1, x1)
    if x1 < x0:
        return
    i = (y * PW + x0) * 3
    n = x1 - x0 + 1
    if a >= 255:
        px[i:i + n * 3] = bytes(c) * n
    else:
        ia = 255 - a
        for k in range(i, i + n * 3, 3):
            px[k] = (px[k] * ia + c[0] * a) // 255
            px[k + 1] = (px[k + 1] * ia + c[1] * a) // 255
            px[k + 2] = (px[k + 2] * ia + c[2] * a) // 255


def rect(x, y, w, h, c, a=255):
    for yy in range(int(y * S), int((y + h) * S)):
        _span(yy, int(x * S), int((x + w) * S) - 1, c, a)


def poly(pts, c, a=255):
    P = [(x * S, y * S) for x, y in pts]
    ys = [p[1] for p in P]
    for yy in range(max(0, int(min(ys))), min(PH - 1, int(max(ys)))):
        yc = yy + 0.5
        xs = []
        for i in range(len(P)):
            x0, y0 = P[i]
            x1, y1 = P[(i + 1) % len(P)]
            if (y0 <= yc < y1) or (y1 <= yc < y0):
                xs.append(x0 + (yc - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, int(xs[i]), int(xs[i + 1]), c, a)


def ellipse(cx, cy, rx, ry, c, a=255):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = ((yy / S - cy) / ry) ** 2
        if t >= 1:
            continue
        dx = rx * math.sqrt(1 - t)
        _span(yy, int((cx - dx) * S), int((cx + dx) * S), c, a)


def circle(cx, cy, r, c, a=255):
    ellipse(cx, cy, r, r, c, a)


def ring(cx, cy, r, wdt, c, a=255, a0=0.0, a1=6.2832):
    steps = max(24, int(r * S * 1.2))
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        circle(cx + r * math.cos(t), cy + r * math.sin(t), wdt / 2, c, a)


def line(x0, y0, x1, y1, wdt, c, a=255):
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * wdt / 2, dx / ln * wdt / 2
    poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
          (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], c, a)
    circle(x0, y0, wdt / 2, c, a)
    circle(x1, y1, wdt / 2, c, a)


def rrect(x, y, w, h, r, c, a=255):
    rect(x + r, y, w - 2 * r, h, c, a)
    rect(x, y + r, w, h - 2 * r, c, a)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, c, a)


def grad(y0, y1, top, bot, x0=0, x1=W):
    for yy in range(int(y0 * S), int(y1 * S)):
        t = (yy / S - y0) / max(1.0, y1 - y0)
        c = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        _span(yy, int(x0 * S), int(x1 * S) - 1, c)


# --------------------------------------------------------------- stroke font
def _arc(cx, cy, rx, ry, a0, a1, n=14):
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n),
             cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


GLYPH = {
    'A': [[(0, 1), (.35, 0), (.7, 1)], [(.15, .64), (.55, .64)]],
    'C': [_arc(.37, .5, .34, .5, -0.9, -5.4)],
    'D': [[(0, 0), (0, 1)], [(0, 0), (.4, .06), (.64, .3), (.64, .7),
                               (.4, .94), (0, 1)]],
    'E': [[(.62, 0), (0, 0), (0, 1), (.62, 1)], [(0, .5), (.5, .5)]],
    'F': [[(.62, 0), (0, 0), (0, 1)], [(0, .48), (.5, .48)]],
    'X': [[(0, 0), (.68, 1)], [(.68, 0), (0, 1)]],
    'G': [_arc(.37, .5, .34, .5, -0.9, -5.0) + [(.7, .58), (.42, .58)]],
    'I': [[(.35, 0), (.35, 1)], [(.08, 0), (.62, 0)], [(.08, 1), (.62, 1)]],
    'K': [[(0, 0), (0, 1)], [(.64, 0), (.04, .54)], [(.2, .4), (.66, 1)]],
    'L': [[(0, 0), (0, 1), (.62, 1)]],
    'O': [_arc(.35, .5, .34, .5, 0, 6.2832, 20)],
    'P': [[(0, 1), (0, 0), (.46, 0), (.66, .16), (.66, .4), (.46, .56),
           (0, .56)]],
    'R': [[(0, 1), (0, 0), (.46, 0), (.66, .16), (.66, .4), (.46, .56),
           (0, .56)], [(.4, .56), (.68, 1)]],
    'S': [[(.62, .16), (.42, .02), (.18, .08), (.1, .3), (.3, .48),
           (.56, .58), (.62, .8), (.42, .98), (.14, .92), (.06, .8)]],
    'T': [[(0, 0), (.7, 0)], [(.35, 0), (.35, 1)]],
    'V': [[(0, 0), (.35, 1), (.7, 0)]],
    'Y': [[(0, 0), (.35, .46), (.7, 0)], [(.35, .46), (.35, 1)]],
    '.': [[(.32, .96), (.38, .96)]],
    '1': [[(.14, .2), (.4, 0), (.4, 1)], [(.12, 1), (.66, 1)]],
    '7': [[(.02, 0), (.68, 0), (.3, 1)]],
    '8': [_arc(.35, .26, .26, .26, 0, 6.2832, 16),
          _arc(.35, .73, .31, .27, 0, 6.2832, 16)],
    ' ': [],
}
ADV = 0.82


def text_width(s, size, spacing=0.0):
    return (len(s) * ADV - 0.12) * size + spacing * max(0, len(s) - 1)


def text(cx, y, s, size, c, wdt, spacing=0.0, lift=None):
    """Draw centred stroke text; lift maps index -> (dx, dy) for runaways."""
    x = cx - text_width(s, size, spacing) / 2
    for i, ch in enumerate(s):
        dx, dy = (lift or {}).get(i, (0, 0))
        for stroke in GLYPH.get(ch, []):
            for j in range(len(stroke) - 1):
                line(x + dx + stroke[j][0] * size, y + dy + stroke[j][1] * size,
                     x + dx + stroke[j + 1][0] * size,
                     y + dy + stroke[j + 1][1] * size, wdt, c)
        x += ADV * size + spacing


# ------------------------------------------------------------------- palette
INK = (38, 32, 54)
NAVY = (24, 34, 72)
CREAM = (252, 240, 214)
AMBER = (255, 184, 64)
TERRA = (196, 84, 52)
TERRA_D = (150, 58, 40)
TEAL = (18, 110, 116)
TEAL_D = (12, 78, 88)
CYAN = (110, 235, 255)
WALL = (246, 226, 190)
WALL_D = (226, 198, 152)
STONE = (92, 84, 104)
GOLD = (232, 170, 60)


def chain(x0, y0, x1, y1):
    n = int(math.hypot(x1 - x0, y1 - y0) / 11)
    for i in range(n + 1):
        t = i / max(1, n)
        cx, cy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        ring(cx, cy, 5.2, 2.6, (70, 66, 88))
        circle(cx - 1.6, cy - 1.6, 1.1, (190, 196, 214))


def weight(cx, cy, label=True):
    poly([(cx - 20, cy), (cx + 20, cy), (cx + 14, cy - 26), (cx - 14, cy - 26)],
         (52, 50, 70))
    poly([(cx - 20, cy), (cx + 20, cy), (cx + 18, cy - 6), (cx - 18, cy - 6)],
         (38, 36, 54))
    ring(cx, cy - 31, 6, 3.4, (70, 66, 88))
    if label:
        text(cx, cy - 21, "1G", 15, CREAM, 3.2)


def balloon(cx, cy, r, c, tx, ty):
    line(cx, cy + r, tx, ty, 1.6, (40, 38, 60))
    ellipse(cx, cy, r * 0.86, r, c)
    ellipse(cx - r * 0.3, cy - r * 0.36, r * 0.26, r * 0.4,
             tuple(min(255, v + 70) for v in c), 170)
    poly([(cx - 4, cy + r - 2), (cx + 4, cy + r - 2), (cx, cy + r + 6)], c)


def draw():
    # sky, stars, moon, neighbours
    grad(0, 430, (26, 30, 78), (64, 110, 160))
    grad(430, 692, (64, 110, 160), (238, 146, 96))
    seed = 987654321
    for _ in range(130):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        sx, sy = seed % W, (seed >> 8) % 300
        circle(sx, sy, 1.3 if seed % 5 else 2.0, (255, 250, 220), 150)
    circle(66, 74, 30, (250, 238, 196))
    circle(82, 64, 26, (34, 40, 92))
    poly([(0, 692), (0, 520), (34, 492), (70, 520), (70, 692)], (44, 44, 82), 210)
    poly([(530, 692), (530, 536), (566, 506), (600, 536), (600, 692)],
         (44, 44, 82), 210)
    for wx, wy in ((22, 560), (48, 596), (556, 572), (578, 610)):
        rect(wx, wy, 13, 18, (255, 196, 92), 200)

    # pavement
    grad(692, 800, (216, 178, 140), (168, 132, 104))
    for x in range(0, W + 1, 86):
        line(x, 692, x - 26, 800, 2.4, (150, 116, 88))
    line(0, 734, W, 734, 2.4, (150, 116, 88))
    rect(0, 766, W, 34, (96, 90, 112))
    for x in range(-20, W, 52):
        rrect(x + 4, 772, 44, 20, 9, (116, 110, 132))
    ellipse(300, 700, 252, 17, (70, 48, 60), 90)          # building shadow

    # balloons escaping right, reeled to a winch weight
    balloon(522, 128, 27, (226, 62, 74), 556, 664)
    balloon(562, 104, 25, (255, 184, 64), 556, 664)
    balloon(548, 164, 23, (32, 178, 170), 556, 664)

    # ---- building body (lifted right corner: base tilts, glow in the gap)
    ellipse(486, 674, 62, 11, CYAN, 90)
    ellipse(486, 670, 38, 7, (210, 250, 255), 110)
    rect(92, 404, 416, 244, WALL)
    rect(92, 404, 26, 244, WALL_D)
    rect(482, 404, 26, 244, WALL_D)
    for i in range(9):                                     # plaster courses
        line(92, 432 + i * 26, 508, 432 + i * 26, 1.4, (232, 206, 164))
    poly([(82, 646), (518, 614), (518, 654), (82, 690)], STONE)
    poly([(82, 646), (518, 614), (518, 628), (82, 660)], (116, 106, 128))
    for x in range(104, 510, 46):
        line(x, 648 - (x - 82) * 0.046, x, 686 - (x - 82) * 0.06, 2.2,
             (70, 64, 84))
    for i, (gx, gy, gr) in enumerate(((452, 676, 5), (486, 664, 4),
                                       (512, 650, 3.4), (428, 684, 3))):
        circle(gx, gy, gr, (150, 140, 150))                # floating grit
        circle(gx, gy - 14 - i * 4, 2.2, CYAN, 200)

    # ---- roof: mansard, right panel drifting up on a cyan leak
    poly([(66, 306), (116, 198), (484, 198), (534, 306)], TERRA)
    for i in range(5):
        y = 222 + i * 19
        xl = 116 - (y - 198) * 0.46
        xr = 484 + (y - 198) * 0.46
        line(xl, y, xr, y, 3.4, TERRA_D)
        for x in range(int(xl) + 12 + (i % 2) * 14, int(xr) - 6, 28):
            line(x, y - 16, x, y, 2.2, TERRA_D)
    rect(108, 188, 384, 15, (120, 52, 44))
    for x in range(118, 492, 26):
        circle(x, 195, 8, TERRA)
    poly([(388, 302), (464, 196), (548, 222), (488, 322)], (120, 240, 255), 96)
    poly([(396, 282), (462, 184), (548, 210), (496, 298)], (214, 96, 58))
    for i in range(4):
        line(412 + i * 4, 260 - i * 19, 514 - i * 2, 278 - i * 19, 3.2, TERRA_D)
    line(396, 282, 496, 298, 5, (120, 52, 44))
    line(430, 300, 446, 262, 2.2, (240, 220, 180))
    line(486, 306, 500, 268, 2.2, (240, 220, 180))
    line(404, 292, 500, 308, 7, CYAN, 150)
    for tx, ty, ta in ((428, 284, 0.4), (474, 292, -0.3), (388, 294, 0.2)):
        poly([(tx - 13, ty), (tx + 13, ty - 5), (tx + 11, ty + 7),
              (tx - 11, ty + 11)], TERRA)                  # floating tiles
    for i in range(16):
        circle(430 + (i * 37) % 92, 330 - (i * 23) % 74, 2.4, CYAN, 190)
    rect(140, 140, 40, 66, (150, 96, 84))                  # chimney
    rect(134, 132, 52, 14, (110, 66, 60))
    for i, (sx, sy, sr) in enumerate(((160, 118, 13), (146, 142, 16),
                                      (132, 170, 19), (122, 202, 22))):
        circle(sx, sy, sr, (238, 232, 240), 120 - i * 16)  # smoke falls down

    # ---- sign board; the Y is leaving on a string
    rrect(62, 300, 476, 112, 16, INK)
    rrect(68, 306, 464, 100, 13, NAVY)
    rrect(68, 306, 464, 100, 13, GOLD, 0)
    for rx, ry in ((82, 320), (518, 320), (82, 392), (518, 392)):
        circle(rx, ry, 4.4, GOLD)
    text(300, 318, "GRAVITY", 54, CREAM, 10.5, spacing=3, lift={6: (8, -19)})
    line(486, 352, 494, 322, 2.0, (240, 220, 180))         # Y's string
    circle(486, 356, 6, GOLD)
    text(300, 376, "REPAIR CO.", 27, AMBER, 6.4, spacing=5)
    for ax in (104, 496):                                  # down emblems
        line(ax, 330, ax, 356, 5, AMBER)
        poly([(ax - 9, 354), (ax + 9, 354), (ax, 370)], AMBER)

    # ---- arched window, warm inside, everything afloat
    rrect(100, 424, 254, 214, 60, TEAL_D)
    rrect(110, 434, 234, 194, 52, (84, 44, 52))
    grad(434, 628, (122, 62, 58), (66, 36, 48), 110, 344)
    rect(110, 586, 234, 42, (52, 30, 40))
    for x in range(126, 344, 36):
        line(x, 586, x - 10, 628, 2.0, (70, 44, 52))
    ellipse(228, 610, 96, 13, (30, 18, 30), 110)
    ellipse(232, 528, 104, 78, (255, 190, 110), 52)
    rect(126, 470, 92, 7, (92, 56, 44))                    # shelf of jarred g
    for jx, jc in ((140, CYAN), (168, (255, 150, 90)), (196, (150, 255, 190))):
        rrect(jx - 11, 438, 22, 32, 6, jc, 210)
        rect(jx - 8, 432, 16, 7, GOLD)
        circle(jx, 454, 5, (255, 255, 255), 200)
    # floating armchair, tethered
    line(238, 566, 238, 606, 2.0, (240, 220, 180))
    weight(238, 622, label=False)
    rrect(196, 492, 86, 66, 16, (206, 66, 62))
    rrect(206, 502, 66, 46, 12, (226, 92, 80))
    rrect(186, 530, 30, 44, 13, (188, 54, 54))
    rrect(262, 530, 30, 44, 13, (188, 54, 54))
    rrect(200, 546, 78, 24, 10, (232, 110, 92))
    rect(222, 516, 34, 26, (255, 196, 92))                 # cushion patch
    line(222, 516, 256, 542, 2.4, INK)
    line(256, 516, 222, 542, 2.4, INK)
    # floating lamp, tilted, and books
    line(150, 560, 146, 604, 2.0, (240, 220, 180))
    weight(146, 620, label=False)
    poly([(128, 512), (172, 500), (180, 534), (136, 546)], (255, 214, 120))
    line(154, 540, 150, 562, 4.4, GOLD)
    circle(154, 528, 17, (255, 226, 150), 90)
    for bx, by, bc, ba in ((306, 478, (64, 150, 200), 0.3),
                           (322, 516, (240, 160, 60), -0.2),
                           (300, 552, (120, 200, 130), 0.15)):
        ca, sa = math.cos(ba), math.sin(ba)
        pts = [(bx + dx * ca - dy * sa, by + dx * sa + dy * ca)
               for dx, dy in ((-17, -6), (17, -6), (17, 6), (-17, 6))]
        poly(pts, bc)
        poly(pts[:2] + [(pts[1][0], pts[1][1] + 3), (pts[0][0], pts[0][1] + 3)],
             CREAM)
    # the shop cat, sitting on nothing
    line(318, 592, 318, 612, 1.8, (240, 220, 180))
    ellipse(318, 572, 17, 21, (40, 34, 56))
    circle(318, 544, 13, (40, 34, 56))
    poly([(307, 536), (309, 522), (317, 532)], (40, 34, 56))
    poly([(329, 536), (327, 522), (319, 532)], (40, 34, 56))
    ring(338, 584, 12, 5.4, (40, 34, 56), 255, -1.2, 2.2)
    circle(313, 543, 2.2, (255, 214, 120))
    circle(323, 543, 2.2, (255, 214, 120))
    line(227, 434, 227, 628, 7, TEAL_D)                    # mullions
    line(110, 520, 344, 520, 7, TEAL_D)
    poly([(128, 628), (196, 434), (232, 434), (164, 628)], (255, 255, 255), 34)
    rrect(116, 598, 222, 28, 8, CREAM)                     # window banner
    text(227, 604, "LEAKS FIXED DAILY", 15, NAVY, 3.6, spacing=1)

    # ---- door with the number
    rrect(374, 424, 128, 226, 56, TEAL_D)
    rrect(384, 434, 108, 216, 48, TEAL)
    rrect(384, 434, 108, 216, 48, (255, 255, 255), 0)
    circle(438, 560, 27, GOLD)
    circle(438, 560, 22, (255, 214, 140))
    line(438, 538, 438, 582, 4, TEAL_D)
    line(416, 560, 460, 560, 4, TEAL_D)
    circle(450, 548, 5, (255, 255, 255), 170)
    rrect(398, 600, 80, 40, 8, TEAL_D)
    rrect(404, 606, 68, 28, 6, TEAL)
    circle(398, 586, 7, GOLD)
    circle(398, 586, 3, (160, 110, 30))
    rrect(392, 446, 92, 58, 10, NAVY)                      # number plaque
    rrect(396, 450, 84, 50, 8, GOLD, 0)
    text(438, 454, "78", 42, CREAM, 9.5, spacing=4)
    poly([(368, 650), (508, 640), (518, 662), (358, 672)], (150, 138, 150))
    rrect(404, 656, 68, 14, 5, (170, 70, 60))              # mat

    # ---- chains to anchor weights, floating stool, plant
    chain(84, 306, 50, 668)
    chain(516, 306, 556, 660)
    weight(50, 700)
    weight(556, 692)
    line(56, 548, 50, 664, 2.0, (40, 38, 60))              # stool tether
    ellipse(56, 700, 30, 6, (70, 48, 60), 80)
    rrect(28, 522, 56, 13, 6, (170, 104, 62))
    for lx, tilt in ((36, -6), (76, 6)):
        line(lx, 535, lx + tilt, 566, 6, (140, 82, 48))
    line(34, 556, 80, 556, 4, (140, 82, 48))
    line(512, 612, 520, 664, 2.0, (40, 38, 60))            # floating plant
    poly([(492, 584), (532, 584), (524, 616), (500, 616)], TERRA)
    rect(488, 574, 48, 13, TERRA_D)
    for ang in (-0.9, -0.45, 0.0, 0.45, 0.9):
        ex = 512 + 34 * math.sin(ang)
        ey = 574 - 40 * math.cos(ang)
        line(512, 578, ex, ey, 4.6, (52, 150, 84))
        ellipse(ex, ey, 9, 6, (74, 184, 104))

    # speckle + vignette for a printed, painterly finish
    seed = 424242
    for _ in range(2600):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        sx, sy = seed % PW, (seed >> 9) % PH
        i = (sy * PW + sx) * 3
        d = 7 if seed % 2 else -7
        for k in range(3):
            px[i + k] = max(0, min(255, px[i + k] + d))
    for yy in range(PH):
        for xx in (0, PW - 1):
            pass
    edge = 46 * S
    for yy in range(PH):
        t = min(yy, PH - 1 - yy) / edge
        if t < 1:
            a = int(70 * (1 - t))
            _span(yy, 0, PW - 1, (16, 14, 34), a // 3)
    for xx in range(edge):
        a = int(46 * (1 - xx / edge))
        for yy in range(0, PH, 2):
            i = (yy * PW + xx) * 3
            j = (yy * PW + PW - 1 - xx) * 3
            for k in (i, j):
                px[k] = px[k] * (255 - a) // 255
                px[k + 1] = px[k + 1] * (255 - a) // 255
                px[k + 2] = px[k + 2] * (255 - a) // 255


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        row0 = (2 * y) * PW * 3
        row1 = (2 * y + 1) * PW * 3
        for x in range(W):
            i = row0 + 6 * x
            j = row1 + 6 * x
            raw += bytes(((px[i] + px[i + 3] + px[j] + px[j + 3]) // 4,
                          (px[i + 1] + px[i + 4] + px[j + 1] + px[j + 4]) // 4,
                          (px[i + 2] + px[i + 5] + px[j + 2] + px[j + 5]) // 4))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    draw()
    out = "/output/entry.png" if os.path.isdir("/output") else "entry.png"
    write_png(out)


if __name__ == "__main__":
    main()
