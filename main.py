#!/usr/bin/env python3
"""Wordless comedy: a tiny hamster hauls a giant croissant across a kitchen counter.
Pure stdlib raster drawing (own PNG encoder), deterministic, 1024x1024.
No letters, captions or sound-effect text anywhere in the picture.
"""
import math
import os
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)


def blend(x, y, color, a=1.0):
    if 0 <= x < W and 0 <= y < H and a > 0:
        i = (y * W + x) * 3
        if a >= 1.0:
            px[i], px[i + 1], px[i + 2] = color
        else:
            px[i] = int(px[i] + (color[0] - px[i]) * a)
            px[i + 1] = int(px[i + 1] + (color[1] - px[i + 1]) * a)
            px[i + 2] = int(px[i + 2] + (color[2] - px[i + 2]) * a)


def lerp(c1, c2, t):
    return tuple(int(c1[k] + (c2[k] - c1[k]) * t) for k in range(3))


def vgrad(y0, y1, c1, c2, x0=0, x1=W):
    for y in range(max(0, y0), min(H, y1)):
        c = lerp(c1, c2, (y - y0) / max(1, y1 - y0))
        row = (y * W + x0) * 3
        seg = bytes(c) * (x1 - x0)
        px[row:row + len(seg)] = seg


def ellipse(cx, cy, rx, ry, color, rot=0.0, alpha=1.0):
    """Filled rotated ellipse with a soft 1px edge."""
    cr, sr = math.cos(rot), math.sin(rot)
    ext = int(math.hypot(rx, ry)) + 2
    for y in range(max(0, int(cy - ext)), min(H, int(cy + ext) + 1)):
        dy = y - cy
        for x in range(max(0, int(cx - ext)), min(W, int(cx + ext) + 1)):
            dx = x - cx
            u = (dx * cr + dy * sr) / rx
            v = (-dx * sr + dy * cr) / ry
            d = u * u + v * v
            if d < 1.0:
                edge = min(1.0, (1.0 - math.sqrt(d)) * min(rx, ry) * 0.9 + 0.5)
                blend(x, y, color, alpha * edge)


def capsule(x1, y1, x2, y2, r, color, alpha=1.0):
    """Thick round-capped line segment."""
    minx = max(0, int(min(x1, x2) - r - 2)); maxx = min(W - 1, int(max(x1, x2) + r + 2))
    miny = max(0, int(min(y1, y2) - r - 2)); maxy = min(H - 1, int(max(y1, y2) + r + 2))
    vx, vy = x2 - x1, y2 - y1
    L2 = vx * vx + vy * vy or 1.0
    for y in range(miny, maxy + 1):
        for x in range(minx, maxx + 1):
            t = max(0.0, min(1.0, ((x - x1) * vx + (y - y1) * vy) / L2))
            d = math.hypot(x - (x1 + t * vx), y - (y1 + t * vy))
            if d < r + 0.5:
                blend(x, y, color, alpha * min(1.0, r + 0.5 - d))


def poly(points, color, alpha=1.0):
    """Scanline polygon fill."""
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]; x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)):
                blend(x, y, color, alpha)


def rrect(x0, y0, x1, y1, r, color, alpha=1.0):
    poly([(x0 + r, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1 - r),
          (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r)], color, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, color, alpha=alpha)


def arc(cx, cy, rx, ry, a0, a1, r, color, alpha=1.0, rot=0.0):
    """Elliptical arc stroke (angles in radians, screen coords)."""
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) / 3))
    cr, sr = math.cos(rot), math.sin(rot)
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        u, v = rx * math.cos(a), ry * math.sin(a)
        pt = (cx + u * cr - v * sr, cy + u * sr + v * cr)
        if prev:
            capsule(prev[0], prev[1], pt[0], pt[1], r, color, alpha)
        prev = pt


def outlined_ellipse(cx, cy, rx, ry, fill, outline, rot=0.0, ow=5):
    ellipse(cx, cy, rx + ow, ry + ow, outline, rot)
    ellipse(cx, cy, rx, ry, fill, rot)


# palette
INK = (92, 52, 32)          # warm brown outline
WALL_T = (250, 231, 199)
WALL_B = (243, 205, 158)
TILE = (238, 214, 178)
TILE_LN = (222, 188, 142)
WOOD_T = (206, 150, 96)
WOOD_B = (176, 116, 66)
CABINET = (146, 96, 58)


def background():
    vgrad(0, 712, WALL_T, WALL_B)
    # backsplash tiles
    for row in range(6):
        y = 470 + row * 42
        for col in range(13):
            x = col * 84 + (42 if row % 2 else 0) - 42
            rrect(x + 3, y + 3, x + 81, y + 39, 6, TILE, 0.55)
    for y in range(470, 723, 42):
        capsule(0, y, W, y, 1.6, TILE_LN, 0.7)

    # window, upper left, morning light
    rrect(66, 58, 392, 420, 26, INK)
    rrect(80, 72, 378, 406, 18, (188, 226, 232))
    vgrad(72, 406, (205, 238, 240), (166, 214, 226), 80, 378)
    ellipse(150, 150, 46, 46, (255, 214, 110))            # sun
    ellipse(150, 150, 60, 60, (255, 226, 150), alpha=0.35)
    for cx, cy, s in ((268, 140, 1.0), (320, 205, 0.7), (150, 262, 0.6)):
        for dx, dy, r in ((-34, 4, 26), (0, -10, 34), (36, 6, 27), (2, 10, 30)):
            ellipse(cx + dx * s, cy + dy * s, r * s, r * 0.62 * s, (252, 252, 248), alpha=0.95)
    ellipse(172, 412, 92, 50, (150, 196, 140))            # hills, clipped by frame
    ellipse(302, 416, 76, 54, (128, 182, 122))
    capsule(229, 72, 229, 406, 7, INK)
    capsule(80, 240, 378, 240, 7, INK)
    rrect(52, 404, 406, 434, 8, (196, 138, 86))           # sill
    capsule(52, 404, 406, 404, 3, INK, 0.8)
    # curtains
    for side, x0 in ((0, 66), (1, 392)):
        sgn = 1 if side == 0 else -1
        pts = [(x0, 52), (x0 + sgn * 66, 52), (x0 + sgn * 44, 210),
               (x0 + sgn * 58, 330), (x0 + sgn * 30, 400), (x0, 400)]
        poly(pts, (224, 122, 96))
        for i in range(3):
            capsule(x0 + sgn * (16 + i * 16), 70, x0 + sgn * (10 + i * 13), 380, 3, (196, 94, 70), 0.8)
    capsule(48, 48, 410, 48, 6, INK)
    ellipse(48, 48, 11, 11, INK); ellipse(410, 48, 11, 11, INK)
    # plant on the sill
    poly([(318, 404), (372, 404), (362, 356), (328, 356)], (198, 102, 66))
    capsule(318, 356, 372, 356, 6, (172, 82, 50))
    for a, ln in ((-2.4, 58), (-1.9, 76), (-1.35, 84), (-0.8, 70), (-0.35, 52)):
        ex, ey = 345 + ln * math.cos(a), 352 + ln * math.sin(a)
        capsule(345, 352, ex, ey, 4, (84, 148, 84))
        ellipse(ex, ey, 20, 11, (104, 172, 96), rot=a)
        ellipse(ex, ey, 13, 6, (132, 196, 116), rot=a)

    # shelf with jars, upper right (blank jars, no labels)
    rrect(640, 196, 972, 220, 6, (196, 138, 86))
    capsule(640, 196, 972, 196, 3, INK, 0.7)
    for x, w, h, body, lid in ((664, 62, 92, (244, 196, 120), (176, 84, 60)),
                               (742, 54, 74, (250, 240, 220), (90, 150, 140)),
                               (812, 68, 104, (232, 160, 110), (120, 80, 140)),
                               (896, 56, 82, (226, 196, 150), (198, 102, 66))):
        rrect(x, 196 - h, x + w, 196, 10, body)
        rrect(x + 6, 196 - h + 12, x + 16, 188, 5, (255, 255, 255), 0.45)
        rrect(x - 3, 196 - h - 16, x + w + 3, 196 - h + 2, 6, lid)
    # hanging mug + ladle under shelf
    capsule(700, 220, 700, 252, 3, INK)
    arc(700, 252, 16, 14, math.pi, 2 * math.pi, 4, INK)
    rrect(672, 252, 728, 306, 10, (90, 150, 140))
    arc(732, 279, 16, 18, -1.2, 1.2, 5, (70, 124, 116))
    capsule(880, 220, 880, 300, 5, (160, 110, 70))
    ellipse(880, 322, 26, 22, (196, 150, 96))
    ellipse(880, 318, 18, 14, (220, 180, 128))

    # light shaft from window across the counter
    poly([(120, 436), (380, 436), (760, 820), (300, 860)], (255, 240, 190), 0.16)
    poly([(200, 436), (330, 436), (640, 800), (420, 830)], (255, 244, 205), 0.14)

    # counter: top surface + front
    vgrad(700, 884, WOOD_T, WOOD_B)
    for i, y in enumerate(range(728, 884, 34)):
        capsule(0, y, W, y + (6 if i % 2 else -4), 2.2, (158, 102, 58), 0.55)
    for x, y, ln in ((90, 760, 150), (430, 806, 190), (760, 748, 160), (240, 848, 170), (640, 856, 200)):
        capsule(x, y, x + ln, y + 3, 2, (222, 172, 116), 0.6)
    capsule(0, 700, W, 700, 4, (232, 182, 128))
    vgrad(884, 1024, CABINET, (122, 78, 46))
    capsule(0, 884, W, 884, 5, INK, 0.85)
    for x0 in (60, 386, 712):
        rrect(x0, 910, x0 + 252, 1000, 10, (132, 86, 52))
        capsule(x0 + 96, 936, x0 + 156, 936, 6, (232, 196, 140))


def shadow(cx, cy, rx, ry, a=0.28):
    ellipse(cx, cy, rx, ry, (90, 50, 26), alpha=a)


def props_back():
    # jam jar, left foreground
    shadow(96, 856, 58, 14)
    rrect(52, 742, 140, 852, 16, (196, 52, 62))
    rrect(62, 756, 80, 838, 8, (255, 255, 255), 0.35)
    for cx, cy in ((96, 792), (116, 820), (82, 826)):
        ellipse(cx, cy, 13, 13, (164, 34, 48))
        ellipse(cx - 4, cy - 5, 4, 4, (255, 190, 190), alpha=0.8)
    rrect(46, 716, 146, 748, 8, (90, 150, 140))
    for x in range(58, 142, 14):
        capsule(x, 720, x, 744, 2.5, (70, 124, 116), 0.8)
    # spoon resting by the jar, a smear of jam
    capsule(150, 850, 216, 824, 6, (196, 200, 206))
    ellipse(228, 820, 22, 13, (210, 210, 216), rot=-0.35)
    ellipse(228, 818, 14, 8, (196, 52, 62), rot=-0.35)

    # steaming mug, right foreground
    shadow(936, 866, 66, 15)
    rrect(884, 762, 986, 862, 16, (224, 122, 96))
    rrect(884, 762, 986, 790, 12, (240, 150, 120))
    ellipse(935, 766, 46, 12, (122, 72, 44))
    ellipse(928, 764, 30, 7, (156, 98, 60))
    arc(992, 812, 26, 30, -1.25, 1.25, 9, (196, 94, 70))
    for x, ph in ((912, 0.0), (946, 1.6)):
        pts = [(x + 9 * math.sin(ph + t * 2.2), 748 - t * 42) for t in
               (i / 10 for i in range(11))]
        for i in range(len(pts) - 1):
            capsule(*pts[i], *pts[i + 1], 4.5, (255, 252, 244), 0.5)


# croissant: tapered segments along a crescent arc, biggest in the middle
SEGMENTS = [
    # cx, cy, rx, ry, rot -- shallow crescent, segments heavily overlapped
    (478, 528, 62, 38, -0.72),
    (552, 592, 88, 64, -0.42),
    (648, 632, 108, 84, -0.16),
    (754, 640, 118, 92, 0.04),
    (852, 612, 100, 78, 0.30),
    (922, 552, 74, 54, 0.62),
    (958, 486, 46, 30, 0.95),
]
CRUST = (222, 144, 58)
CRUST_D = (186, 106, 38)
CRUST_L = (250, 196, 104)


def croissant():
    # plate it is being dragged off, tilted, crumbs trailing behind (to the right)
    shadow(724, 786, 262, 32, 0.30)
    outlined_ellipse(724, 764, 252, 44, (250, 246, 236), INK, ow=4)
    ellipse(724, 758, 206, 32, (238, 226, 206))
    ellipse(724, 756, 168, 24, (248, 240, 224))
    arc(724, 764, 252, 44, 0.15, math.pi - 0.15, 4, (210, 196, 172))
    # a few crumbs left on the plate
    for cx, cy, r in ((560, 748, 9), (900, 742, 11), (950, 758, 8), (640, 766, 7)):
        ellipse(cx, cy, r, r * 0.7, CRUST)
        ellipse(cx - r * 0.3, cy - r * 0.3, r * 0.45, r * 0.3, CRUST_L)

    # pass 1: every segment's outline, pass 2: fills cover inner outlines,
    # so only the outer silhouette stays inked (not a row of separate buns)
    for cx, cy, rx, ry, rot in SEGMENTS:
        ellipse(cx, cy, rx + 5, ry + 5, INK, rot=rot)
    for cx, cy, rx, ry, rot in SEGMENTS:
        ellipse(cx, cy, rx, ry, CRUST, rot=rot)
        # baked shading: dark belly, golden top, bright flaky highlight
        ellipse(cx, cy + ry * 0.42, rx * 0.82, ry * 0.52, CRUST_D, rot=rot, alpha=0.75)
        ellipse(cx - rx * 0.10, cy - ry * 0.34, rx * 0.78, ry * 0.55, (238, 168, 76), rot=rot)
        ellipse(cx - rx * 0.22, cy - ry * 0.52, rx * 0.52, ry * 0.30, CRUST_L, rot=rot, alpha=0.95)
        ellipse(cx - rx * 0.34, cy - ry * 0.62, rx * 0.26, ry * 0.13, (255, 226, 160), rot=rot)
        # flaky layer arcs across the segment
        for f in (-0.38, 0.38):
            arc(cx + f * rx * math.cos(rot), cy + f * rx * math.sin(rot),
                rx * 0.26, ry * 0.80, -1.15, 1.15, 4, CRUST_D, alpha=0.5, rot=rot + math.pi / 2)
        # toasted speckles (fixed pseudo-random offsets, deterministic)
        for i in range(7):
            a = (i * 2.399 + cx * 0.01) % (2 * math.pi)
            rr = 0.35 + 0.5 * ((i * 37 + int(cx)) % 10) / 10
            sx = cx + rx * rr * math.cos(a) * 0.9
            sy = cy + ry * rr * math.sin(a) * 0.9 - ry * 0.15
            ellipse(sx, sy, 5, 3.4, (168, 92, 34), rot=a, alpha=0.7)
    # groove seams between segments, drawn over the fills
    for cx, cy, rx, ry, rot in SEGMENTS[1:-1]:
        arc(cx - rx * 0.52 * math.cos(rot), cy - rx * 0.52 * math.sin(rot),
            rx * 0.34, ry * 0.92, -1.2, 1.2, 5, CRUST_D, alpha=0.75, rot=rot + math.pi / 2)

    # crumb trail + skid smear showing where it has been dragged from
    for cx, cy, r in ((430, 800, 10), (520, 822, 8), (618, 806, 12), (700, 832, 8),
                      (812, 820, 10), (902, 806, 8), (474, 846, 7), (768, 852, 7)):
        shadow(cx, cy + r * 0.7, r * 1.2, r * 0.4, 0.25)
        ellipse(cx, cy, r, r * 0.72, CRUST)
        ellipse(cx - r * 0.3, cy - r * 0.35, r * 0.5, r * 0.32, CRUST_L)
    # short speed ticks trailing the pastry (pure shapes, no lettering)
    for y, x0 in ((588, 978), (640, 986), (692, 978)):
        capsule(x0, y, x0 + 34, y, 6, (255, 250, 238), 0.75)


FUR = (242, 178, 110)
FUR_D = (214, 140, 78)
CREAM = (255, 240, 218)
PINK = (244, 150, 150)
TEAL = (42, 157, 143)
TEAL_D = (30, 120, 110)
ROPE = (168, 120, 74)


def rope():
    # wrap cinched across the croissant's left segments (front band only)
    arc(580, 606, 74, 96, 2.35, 4.05, 11, ROPE)
    arc(580, 606, 74, 96, 2.35, 4.05, 5, (196, 152, 100))
    # two taut lines to the hamster's paws, with a slight vibration ghost
    for (x2, y2) in ((522, 532), (556, 688)):
        capsule(398, 596, x2, y2, 10, ROPE)
        capsule(398, 596, x2, y2, 4.5, (202, 160, 108))
        capsule(398, 578, x2, y2 - 16, 3, (255, 250, 238), 0.6)
    # rope twist ticks
    for t in (0.2, 0.42, 0.64, 0.86):
        x = 398 + (522 - 398) * t; y = 596 + (532 - 596) * t
        capsule(x - 6, y + 7, x + 6, y - 7, 3, (128, 88, 50), 0.85)
        x = 398 + (556 - 398) * t; y = 596 + (688 - 596) * t
        capsule(x - 6, y - 7, x + 6, y + 7, 3, (128, 88, 50), 0.85)
    # knot at the paws
    ellipse(398, 596, 24, 20, ROPE)
    ellipse(398, 596, 24, 20, (0, 0, 0), alpha=0.0)
    arc(398, 596, 17, 13, 0, 2 * math.pi, 4, (128, 88, 50), alpha=0.9)


def hamster():
    shadow(292, 812, 168, 26, 0.32)
    # skid marks + dust puffs at braced feet
    for x0, y0 in ((150, 818), (330, 812)):
        capsule(x0, y0, x0 + 120, y0 + 6, 5, (120, 76, 44), 0.5)
        capsule(x0 + 16, y0 + 14, x0 + 104, y0 + 18, 4, (120, 76, 44), 0.4)
    for cx, cy, r in ((392, 796, 26), (428, 812, 20), (366, 818, 17)):
        ellipse(cx, cy, r, r * 0.62, (252, 240, 220), alpha=0.85)

    # tail puff
    outlined_ellipse(408, 716, 34, 30, CREAM, INK, ow=4)
    # braced legs: front leg dug in ahead, back leg driving
    capsule(268, 712, 206, 788, 34, FUR_D)
    capsule(352, 716, 392, 786, 34, FUR_D)
    outlined_ellipse(192, 798, 40, 19, PINK, INK, rot=-0.12, ow=4)
    outlined_ellipse(406, 796, 40, 19, PINK, INK, rot=0.10, ow=4)
    for fx in (162, 182, 202):
        capsule(fx, 788, fx - 4, 806, 3.5, (196, 104, 104), 0.9)
    for fx in (386, 406, 426):
        capsule(fx, 786, fx + 4, 804, 3.5, (196, 104, 104), 0.9)

    # body leaning hard into the pull (top tipped toward travel, to the left)
    outlined_ellipse(302, 648, 104, 128, FUR, INK, rot=-0.34, ow=6)
    ellipse(282, 682, 72, 94, CREAM, rot=-0.34)                    # belly
    ellipse(330, 566, 58, 74, (250, 200, 138), rot=-0.34, alpha=0.8)  # back light
    for i in range(5):  # fur tufts on the back
        a = -0.5 + i * 0.34
        x, y = 302 + 104 * math.sin(a + 0.9), 648 - 118 * math.cos(a + 0.9)
        capsule(x, y, x + 16 * math.sin(a + 1.2), y - 18, 5, FUR_D, 0.9)

    # small neckerchief knot at the throat, tails streaming with the effort
    poly([(322, 600), (420, 648), (398, 676), (330, 646)], TEAL)
    poly([(330, 646), (398, 676), (376, 706), (322, 672)], TEAL_D)

    # head, cheeks puffed with effort
    outlined_ellipse(232, 522, 104, 92, FUR, INK, rot=-0.14, ow=6)
    # ears
    for cx, cy, rot in ((162, 446, -0.3), (292, 438, 0.3)):
        outlined_ellipse(cx, cy, 38, 40, FUR, INK, rot=rot, ow=5)
        ellipse(cx, cy + 4, 21, 24, PINK, rot=rot)
        ellipse(cx, cy + 8, 12, 14, (248, 182, 182), rot=rot)
    ellipse(214, 470, 66, 40, (250, 200, 138), rot=-0.14, alpha=0.85)  # crown light
    # cheek pouches
    outlined_ellipse(156, 566, 46, 42, CREAM, INK, ow=4)
    outlined_ellipse(306, 560, 44, 40, CREAM, INK, ow=4)
    ellipse(146, 578, 24, 15, (250, 168, 150), alpha=0.85)   # blush
    ellipse(316, 572, 22, 14, (250, 168, 150), alpha=0.85)
    # muzzle
    ellipse(232, 578, 52, 38, CREAM)
    # squeezed-shut determined eyes (tight > < shapes) + angled brows
    for sgn, cx in ((-1, 188), (1, 276)):
        capsule(cx - sgn * 22, 512, cx + sgn * 14, 528, 7, INK)
        capsule(cx + sgn * 14, 528, cx - sgn * 22, 544, 7, INK)
        capsule(cx - sgn * 26, 484, cx + sgn * 20, 500, 9, INK)
    # nose + gritted teeth grimace
    ellipse(232, 556, 15, 11, (232, 110, 120))
    ellipse(227, 552, 5, 3.5, (255, 200, 200))
    capsule(232, 566, 232, 578, 4, INK)
    rrect(196, 580, 268, 616, 10, (255, 255, 252))
    arc(232, 598, 38, 20, 0, 2 * math.pi, 4, INK)
    capsule(196, 598, 268, 598, 3.5, INK)
    for x in (214, 232, 250):
        capsule(x, 582, x, 614, 3.5, INK)
    # whiskers swept back
    for sgn in (-1, 1):
        for dy, ln in ((-8, 74), (6, 84), (20, 68)):
            capsule(232 + sgn * 44, 566 + dy, 232 + sgn * (44 + ln), 558 + dy * 2.1,
                    3, (150, 104, 72), 0.9)
    # headband knot of effort: teal band across the crown
    arc(232, 512, 100, 88, math.pi * 1.08, math.pi * 1.92, 15, TEAL)
    arc(232, 512, 100, 88, math.pi * 1.08, math.pi * 1.92, 6, TEAL_D, alpha=0.6)
    ellipse(330, 470, 16, 13, TEAL_D)

    # arms hauling the rope over one shoulder, paws clamped on the knot
    capsule(330, 612, 398, 596, 24, FUR)
    capsule(318, 668, 392, 622, 22, FUR_D)
    outlined_ellipse(400, 592, 27, 23, CREAM, INK, rot=-0.3, ow=4)
    outlined_ellipse(392, 626, 25, 21, CREAM, INK, rot=0.3, ow=4)
    for dx in (-12, 0, 12):
        capsule(400 + dx, 578, 400 + dx, 596, 3.5, (196, 150, 110))
        capsule(392 + dx, 614, 392 + dx, 630, 3.5, (196, 150, 110))

    # sweat drops flying off + strain ticks (pure shapes, no lettering)
    for cx, cy, s, rot in ((98, 478, 1.0, -0.7), (116, 416, 0.8, -0.4),
                           (360, 428, 0.9, 0.6), (394, 492, 0.7, 0.9)):
        poly([(cx, cy - 26 * s), (cx + 15 * s, cy + 10 * s), (cx - 15 * s, cy + 10 * s)],
             (120, 196, 232))
        ellipse(cx, cy + 10 * s, 15 * s, 13 * s, (120, 196, 232))
        ellipse(cx - 5 * s, cy + 4 * s, 5 * s, 7 * s, (220, 244, 252))
    for x, y, dx, dy in ((96, 540, -34, -12), (104, 606, -36, 8), (368, 330, 22, -26)):
        capsule(x, y, x + dx, y + dy, 6, (255, 250, 238), 0.85)


def vignette():
    for y in range(H):
        for x in range(0, W, 2):
            d = math.hypot(x - 512, y - 500) / 760.0
            if d > 0.78:
                a = min(0.20, (d - 0.78) * 0.55)
                blend(x, y, (96, 54, 30), a)
                blend(x + 1, y, (96, 54, 30), a)


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += px[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    background()
    croissant()
    props_back()
    rope()
    hamster()
    vignette()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"))


if __name__ == "__main__":
    main()
