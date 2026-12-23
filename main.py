#!/usr/bin/env python3
"""Draw a wordless cat crime scene: one very proud, very innocent cat.

A house cat sits with its chest puffed out and chin lifted beside an
overturned flowerpot. The evidence is everywhere -- spilled soil, a trail
of muddy paw prints ending at its own paw, a leaf stuck on its head, and
a crooked picture on the wall -- but the cat's face says it did nothing.

Pure standard library: shapes are rasterised on a 2x supersampled canvas
and written out as a PNG with zlib/struct.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2
CW, CH = W * SS, H * SS
canvas = bytearray(CW * CH * 3)

INK = (59, 35, 20)
WALL_TOP = (250, 233, 196)
WALL_BOT = (244, 214, 160)
FLOOR = (146, 90, 52)
FLOOR_LINE = (120, 70, 40)
RUG = (42, 140, 132)
RUG_EDGE = (32, 112, 106)
CAT = (240, 140, 44)
CAT_DARK = (205, 102, 26)
CAT_CREAM = (255, 238, 205)
PINK = (244, 130, 140)
POT = (196, 84, 52)
POT_DARK = (158, 62, 38)
SOIL = (92, 58, 34)
SOIL_DARK = (70, 42, 24)
LEAF = (62, 160, 74)
LEAF_DARK = (42, 124, 56)
GOLD = (250, 190, 60)
WHITE = (255, 252, 244)


def put(x, y, color):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        canvas[i:i + 3] = bytes(color)


def rect(x0, y0, x1, y1, color):
    x0, y0, x1, y1 = (int(v * SS) for v in (x0, y0, x1, y1))
    row = bytes(color) * max(0, x1 - x0)
    for y in range(max(0, y0), min(CH, y1)):
        i = (y * CW + x0) * 3
        canvas[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, color, rot=0.0):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    cr, sr = math.cos(rot), math.sin(rot)
    ext = math.hypot(rx, ry)
    for y in range(int(cy - ext), int(cy + ext) + 1):
        if y < 0 or y >= CH:
            continue
        dy = y - cy
        # solve the rotated-ellipse row span analytically
        a = (cr / rx) ** 2 + (sr / ry) ** 2
        b = 2 * dy * cr * sr * (1 / rx ** 2 - 1 / ry ** 2)
        c = dy * dy * ((sr / rx) ** 2 + (cr / ry) ** 2) - 1
        disc = b * b - 4 * a * c
        if disc < 0:
            continue
        root = math.sqrt(disc)
        xa = int(cx + (-b - root) / (2 * a))
        xb = int(cx + (-b + root) / (2 * a))
        xa, xb = max(0, xa), min(CW - 1, xb)
        if xb < xa:
            continue
        i = (y * CW + xa) * 3
        canvas[i:i + (xb - xa + 1) * 3] = bytes(color) * (xb - xa + 1)


def polygon(points, color):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(CH - 1, int(max(ys))) + 1):
        nodes = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for xa, xb in zip(nodes[::2], nodes[1::2]):
            xa, xb = max(0, int(xa)), min(CW - 1, int(xb))
            if xb >= xa:
                i = (y * CW + xa) * 3
                canvas[i:i + (xb - xa + 1) * 3] = bytes(color) * (xb - xa + 1)


def disc(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def stroke(points, width, color):
    """Thick polyline with round joints, points in canvas units."""
    r = width / 2
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) / 3))
        for s in range(steps + 1):
            t = s / steps
            disc(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, color)


def bezier(p0, p1, p2, p3, width, color):
    pts = []
    for s in range(41):
        t = s / 40
        u = 1 - t
        pts.append((
            u ** 3 * p0[0] + 3 * u * u * t * p1[0]
            + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1]
            + 3 * u * t * t * p2[1] + t ** 3 * p3[1],
        ))
    stroke(pts, width, color)


def arc(cx, cy, rx, ry, a0, a1, width, color):
    pts = []
    for s in range(31):
        a = a0 + (a1 - a0) * s / 30
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    stroke(pts, width, color)


def outlined_ellipse(cx, cy, rx, ry, fill, width=7, rot=0.0):
    ellipse(cx, cy, rx + width / 2, ry + width / 2, INK, rot)
    ellipse(cx, cy, rx, ry, fill, rot)


def leaf(cx, cy, length, width, angle, color=LEAF):
    """A pointed leaf: two quadratic edges meeting at the tip."""
    dx, dy = math.cos(angle), math.sin(angle)
    px, py = -dy, dx
    tip = (cx + dx * length, cy + dy * length)
    pts = []
    for s in range(21):
        t = s / 20
        w = math.sin(t * math.pi) * width
        pts.append((cx + dx * length * t + px * w,
                    cy + dy * length * t + py * w))
    for s in range(20, -1, -1):
        t = s / 20
        w = math.sin(t * math.pi) * width
        pts.append((cx + dx * length * t - px * w,
                    cy + dy * length * t - py * w))
    polygon([(x + 3, y + 3) for x, y in pts], INK)
    polygon(pts, color)
    stroke([(cx, cy), tip], 4, LEAF_DARK)


def sparkle(cx, cy, r):
    polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22),
             (cx + r, cy), (cx + r * 0.22, cy + r * 0.22),
             (cx, cy + r), (cx - r * 0.22, cy + r * 0.22),
             (cx - r, cy), (cx - r * 0.22, cy - r * 0.22)], GOLD)


def paw_print(cx, cy, angle, scale=1.0):
    ellipse(cx, cy, 13 * scale, 10 * scale, SOIL_DARK, angle)
    for da in (-0.7, -0.25, 0.25, 0.7):
        a = angle + da
        disc(cx + 17 * scale * math.cos(a), cy + 15 * scale * math.sin(a),
             5 * scale, SOIL_DARK)


def background():
    for y in range(712):
        t = y / 712
        color = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                      for i in range(3))
        rect(0, y, W, y + 1, color)
    rect(0, 712, W, H, FLOOR)
    rect(0, 700, W, 716, INK)
    for x in range(-200, 1200, 170):
        stroke([(x, 716), (x - 90, H)], 5, FLOOR_LINE)
    # rug the crime happened on
    ellipse(512, 892, 470, 118, RUG_EDGE)
    ellipse(512, 884, 452, 108, RUG)
    ellipse(512, 884, 380, 82, (52, 156, 148))


def crooked_picture():
    """A fish portrait knocked crooked -- more evidence."""
    cx, cy, ang = 822, 205, 0.21
    cr, sr = math.cos(ang), math.sin(ang)

    def rot(x, y):
        return (cx + x * cr - y * sr, cy + x * sr + y * cr)

    polygon([rot(-118, -88), rot(118, -88), rot(118, 88), rot(-118, 88)], INK)
    polygon([rot(-104, -74), rot(104, -74), rot(104, 74), rot(-104, 74)],
            (250, 240, 214))
    # little fish inside, also tilted with the frame
    body = [rot(x, y) for x, y in
            [(-62, 0), (-20, -30), (34, -26), (62, 0), (34, 26), (-20, 30)]]
    polygon(body, (240, 140, 44))
    polygon([rot(-58, 0), rot(-92, -30), rot(-92, 30)], CAT_DARK)
    ex, ey = rot(36, -8)
    disc(ex, ey, 6, INK)
    # nail and the empty spot where it used to hang straight
    disc(cx - 6, cy - 112, 7, INK)
    stroke([(cx - 6, cy - 112), rot(0, -88)], 4, INK)


def mess():
    """Overturned pot, spilled soil, sprawled plant, broken shard."""
    # soil spill spreading toward the viewer and the cat
    ellipse(742, 884, 262, 68, SOIL)
    ellipse(648, 862, 168, 48, SOIL)
    ellipse(828, 906, 170, 46, SOIL_DARK)
    ellipse(742, 876, 190, 46, (104, 68, 40))
    for x, y, r in [(596, 896, 16), (648, 918, 12), (880, 862, 14),
                    (928, 902, 18), (700, 934, 13), (560, 862, 10),
                    (958, 852, 10), (790, 940, 15)]:
        disc(x, y, r, SOIL_DARK)
    # the pot on its side, mouth facing right-down
    polygon([(648, 724), (848, 668), (892, 826), (682, 880)], INK)
    polygon([(658, 732), (842, 678), (882, 816), (692, 868)], POT)
    polygon([(700, 740), (842, 688), (864, 772), (712, 830)], POT_DARK)
    outlined_ellipse(866, 748, 38, 80, (120, 52, 32), 8, rot=0.24)
    outlined_ellipse(866, 748, 25, 64, SOIL_DARK, 5, rot=0.24)
    # base ring now up in the air on the left
    outlined_ellipse(666, 802, 22, 72, POT_DARK, 7, rot=0.24)
    # plant sprawled out of the mouth, roots first
    for x2, y2 in [(936, 720), (958, 786), (930, 848), (884, 896)]:
        bezier((866, 748), (910, 740), (x2 - 30, y2 - 16), (x2, y2),
               7, LEAF_DARK)
    leaf(922, 712, 76, 25, -0.5)
    leaf(940, 782, 78, 26, 0.15)
    leaf(924, 844, 84, 25, 0.75)
    leaf(880, 890, 72, 22, 1.25)
    leaf(896, 700, 66, 20, -1.0)
    for x, y in [(848, 742), (856, 786), (838, 764)]:
        stroke([(x, y), (x - 26, y + 14)], 4, (214, 190, 150))
    # broken shard with soil on it
    polygon([(612, 824), (668, 806), (660, 848), (606, 852)], INK)
    polygon([(616, 826), (660, 812), (654, 842), (612, 846)], POT)
    disc(638, 828, 9, SOIL_DARK)
    # muddy paw prints: from the soil, straight to the suspect
    paw_print(640, 946, 2.9, 1.15)
    paw_print(562, 968, 3.1, 1.2)
    paw_print(478, 958, 2.8, 1.25)


def cat():
    # tail curled round the front, tip pointing at the pot
    bezier((560, 800), (690, 830), (700, 920), (580, 938), 52, INK)
    bezier((560, 800), (690, 830), (700, 920), (580, 938), 40, CAT)
    for x, y in [(648, 856), (664, 898), (628, 926)]:
        stroke([(x - 16, y - 18), (x + 10, y + 16)], 13, CAT_DARK)
    # haunches and proud upright body
    outlined_ellipse(392, 776, 238, 158, CAT, 8)
    outlined_ellipse(392, 592, 186, 238, CAT, 8)
    # back stripes
    for cx, cy in [(212, 760), (572, 760), (238, 836), (546, 836)]:
        arc(cx, cy, 34, 52, -1.0, 1.0, 14, CAT_DARK)
    # puffed-out cream chest
    ellipse(392, 636, 112, 182, CAT_CREAM)
    # front legs planted neatly together, like a statue
    for x in (330, 454):
        stroke([(x, 752), (x, 866)], 76, INK)
        stroke([(x, 752), (x, 866)], 62, CAT)
    for x in (330, 454):
        outlined_ellipse(x, 882, 52, 34, CAT, 7)
        for dx in (-18, 0, 18):
            stroke([(x + dx, 866), (x + dx, 890)], 5, INK)
    # soil all over the right paw -- the smoking gun
    ellipse(454, 892, 44, 24, SOIL)
    disc(428, 878, 13, SOIL_DARK)
    disc(478, 884, 11, SOIL_DARK)
    disc(452, 902, 12, SOIL_DARK)
    # ears, tall and unbothered
    for sign in (-1, 1):
        bx = 392 + sign * 118
        polygon([(bx - sign * 66, 262), (bx + sign * 58, 250),
                 (bx + sign * 30, 116)], INK)
        polygon([(bx - sign * 52, 252), (bx + sign * 44, 242),
                 (bx + sign * 26, 140)], CAT)
        polygon([(bx - sign * 30, 240), (bx + sign * 26, 234),
                 (bx + sign * 20, 168)], PINK)
    # head held high
    outlined_ellipse(392, 330, 168, 148, CAT, 8)
    # forehead stripes
    for dx, tilt in [(-58, -0.3), (0, 0.0), (58, 0.3)]:
        stroke([(392 + dx, 196), (392 + dx + tilt * 40, 248)], 15, CAT_DARK)
    # cheek stripes
    for sign in (-1, 1):
        for dy in (0, 34):
            stroke([(392 + sign * 150, 356 + dy),
                    (392 + sign * 104, 366 + dy)], 12, CAT_DARK)
    # cream muzzle, lifted chin
    ellipse(392, 402, 92, 62, CAT_CREAM)
    ellipse(392, 452, 46, 26, CAT_CREAM)
    # closed, blissful eyes -- could not care less
    arc(318, 330, 42, 30, 0.25, math.pi - 0.25, 11, INK)
    arc(466, 330, 42, 30, 0.25, math.pi - 0.25, 11, INK)
    # raised innocent brows
    arc(318, 292, 44, 26, math.pi + 0.5, 2 * math.pi - 0.5, 8, CAT_DARK)
    arc(466, 292, 44, 26, math.pi + 0.5, 2 * math.pi - 0.5, 8, CAT_DARK)
    # nose and tiny smug mouth, off to one side
    polygon([(372, 382), (412, 382), (392, 404)], PINK)
    stroke([(392, 404), (392, 418)], 6, INK)
    arc(404, 414, 26, 16, 0.15, math.pi * 0.85, 7, INK)
    # whiskers, perfectly relaxed
    for sign in (-1, 1):
        for dy, lift in [(-16, -26), (2, 0), (20, 24)]:
            stroke([(392 + sign * 74, 396 + dy),
                    (392 + sign * 196, 396 + dy + lift)], 5, INK)
    # dirt smudge on one cheek
    disc(502, 420, 15, SOIL)
    disc(522, 402, 9, SOIL_DARK)
    disc(486, 438, 8, SOIL_DARK)
    # one leaf from the victim, stuck on its head like a hat
    leaf(452, 196, 104, 34, -0.85)
    # proud sparkles
    sparkle(150, 240, 34)
    sparkle(640, 300, 28)
    sparkle(196, 452, 24)
    sparkle(612, 140, 24)


def draw():
    background()
    crooked_picture()
    ellipse(400, 936, 300, 40, (24, 96, 90))
    ellipse(790, 930, 220, 34, (24, 96, 90))
    mess()
    cat()


def write_png(path):
    # box-downsample the supersampled canvas
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += canvas[i]
                    g += canvas[i + 1]
                    b += canvas[i + 2]
            n = SS * SS
            raw += bytes((r // n, g // n, b // n))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as handle:
        handle.write(png)


def main():
    draw()
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    write_png(out)
    os.chmod(out, 0o644)


if __name__ == "__main__":
    main()
