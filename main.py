#!/usr/bin/env python3
"""Sleepy owl barista pouring a crooked-heart latte.

A cozy storybook scene drawn entirely with the standard library.
The picture is painted at four times its final size and then
area-averaged down to 1024x1024, which gives smooth edges
without any external imaging package.
"""
import math
import os
import struct
import sys
import zlib

SS = 4                 # supersampling factor
OUT = 1024             # final image is OUT x OUT
W = OUT * SS           # internal painting size


def hexcol(text):
    """'#rrggbb' -> (r, g, b)."""
    return (int(text[1:3], 16), int(text[3:5], 16), int(text[5:7], 16))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    """A tiny RGB raster with scanline shape filling.

    All coordinates given to the drawing methods are in the
    1024x1024 design space; they are scaled up internally.
    """

    def __init__(self):
        self.buf = bytearray(W * W * 3)

    # -- low level -------------------------------------------------
    def _span(self, y, x0, x1, col):
        if y < 0 or y >= W:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        row = y * W * 3
        self.buf[row + x0 * 3: row + (x1 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

    def _blend_span(self, y, x0, x1, col, alpha):
        if y < 0 or y >= W:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        row = y * W * 3
        buf = self.buf
        ia = 1.0 - alpha
        for x in range(x0, x1 + 1):
            i = row + x * 3
            buf[i] = int(buf[i] * ia + col[0] * alpha)
            buf[i + 1] = int(buf[i + 1] * ia + col[1] * alpha)
            buf[i + 2] = int(buf[i + 2] * ia + col[2] * alpha)

    # -- shapes ----------------------------------------------------
    def gradient(self, top, bottom, y0=0.0, y1=1024.0):
        ya, yb = int(y0 * SS), int(y1 * SS)
        for y in range(max(0, ya), min(W, yb)):
            t = (y - ya) / max(1, yb - ya)
            self._span(y, 0, W - 1, mix(top, bottom, t))

    def rect(self, x0, y0, x1, y1, col, alpha=1.0):
        for y in range(int(y0 * SS), int(y1 * SS)):
            if alpha >= 1.0:
                self._span(y, int(x0 * SS), int(x1 * SS), col)
            else:
                self._blend_span(y, int(x0 * SS), int(x1 * SS), col, alpha)

    def ellipse(self, cx, cy, rx, ry, col, alpha=1.0, rot=0.0):
        if rot == 0.0:
            for yi in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
                dy = (yi / SS - cy) / ry
                if abs(dy) >= 1.0:
                    continue
                half = rx * math.sqrt(1.0 - dy * dy)
                if alpha >= 1.0:
                    self._span(yi, int((cx - half) * SS), int((cx + half) * SS), col)
                else:
                    self._blend_span(yi, int((cx - half) * SS),
                                     int((cx + half) * SS), col, alpha)
            return
        # rotated ellipse: walk its outline into a polygon
        pts = []
        ca, sa = math.cos(rot), math.sin(rot)
        for i in range(72):
            a = 2.0 * math.pi * i / 72
            ex, ey = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        self.polygon(pts, col, alpha)

    def polygon(self, pts, col, alpha=1.0):
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y_lo = max(0, int(min(ys) * SS))
        y_hi = min(W - 1, int(max(ys) * SS))
        n = len(pts)
        for yi in range(y_lo, y_hi + 1):
            y = yi / SS
            nodes = []
            for i in range(n):
                x1, yy1 = pts[i]
                x2, yy2 = pts[(i + 1) % n]
                if (yy1 <= y < yy2) or (yy2 <= y < yy1):
                    nodes.append(x1 + (y - yy1) / (yy2 - yy1) * (x2 - x1))
            nodes.sort()
            for k in range(0, len(nodes) - 1, 2):
                if alpha >= 1.0:
                    self._span(yi, int(nodes[k] * SS), int(nodes[k + 1] * SS), col)
                else:
                    self._blend_span(yi, int(nodes[k] * SS),
                                     int(nodes[k + 1] * SS), col, alpha)

    def circle(self, cx, cy, r, col, alpha=1.0):
        self.ellipse(cx, cy, r, r, col, alpha)

    def line(self, pts, width, col, alpha=1.0):
        """Thick polyline with round joints, stamped as discs."""
        r = width / 2.0
        for i in range(len(pts) - 1):
            x1, y1 = pts[i]
            x2, y2 = pts[i + 1]
            dist = math.hypot(x2 - x1, y2 - y1)
            steps = max(1, int(dist / max(1.0, r * 0.45)))
            for s in range(steps + 1):
                t = s / steps
                self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, col, alpha)

    def curve(self, p0, p1, p2, p3, width, col, alpha=1.0):
        pts = []
        for i in range(41):
            t = i / 40.0
            u = 1.0 - t
            x = (u ** 3 * p0[0] + 3 * u * u * t * p1[0]
                 + 3 * u * t * t * p2[0] + t ** 3 * p3[0])
            y = (u ** 3 * p0[1] + 3 * u * u * t * p1[1]
                 + 3 * u * t * t * p2[1] + t ** 3 * p3[1])
            pts.append((x, y))
        self.line(pts, width, col, alpha)

    def arc(self, cx, cy, rx, ry, a0, a1, width, col, alpha=1.0):
        pts = []
        steps = 48
        for i in range(steps + 1):
            a = a0 + (a1 - a0) * i / steps
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.line(pts, width, col, alpha)

    def ring(self, cx, cy, rx, ry, width, col, alpha=1.0):
        self.arc(cx, cy, rx, ry, 0.0, 2.0 * math.pi, width, col, alpha)

    # -- output ----------------------------------------------------
    def downscale_png(self):
        """Area-average SSxSS blocks and encode a PNG."""
        raw = bytearray()
        buf = self.buf
        block = SS * SS
        for oy in range(OUT):
            raw.append(0)  # filter: none
            base_y = oy * SS
            for ox in range(OUT):
                r = g = b = 0
                base_x = ox * SS
                for dy in range(SS):
                    i = ((base_y + dy) * W + base_x) * 3
                    for _ in range(SS):
                        r += buf[i]
                        g += buf[i + 1]
                        b += buf[i + 2]
                        i += 3
                raw += bytes((r // block, g // block, b // block))

        def chunk(kind, data):
            body = kind + data
            return (struct.pack(">I", len(data)) + body
                    + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

        ihdr = struct.pack(">IIBBBBB", OUT, OUT, 8, 2, 0, 0, 0)
        return (b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", ihdr)
                + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
                + chunk(b"IEND", b""))


# Palette: warm morning cafe, storybook flat colour.
CREAM = hexcol("#f7e3c2")
PEACH = hexcol("#f2c99b")
WALL = hexcol("#f6d9ae")
WOOD = hexcol("#a96a3f")
WOOD_D = hexcol("#7e4a28")
INK = hexcol("#4a2c1a")
OWL = hexcol("#9a6a44")
OWL_D = hexcol("#6f4527")
OWL_L = hexcol("#c08b58")
FACE = hexcol("#f3ddba")
APRON = hexcol("#3e7d74")
APRON_D = hexcol("#2c5c55")
APRON_L = hexcol("#5da297")
MUG = hexcol("#c6503f")
MUG_D = hexcol("#9c372a")
MUG_L = hexcol("#e07a63")
LATTE = hexcol("#8a5527")
LATTE_D = hexcol("#6e3f1c")
FOAM = hexcol("#fff3dd")
MILK = hexcol("#fffaf0")
STEEL = hexcol("#c9ced4")
STEEL_D = hexcol("#8d949e")
STEEL_L = hexcol("#eef1f4")
PINK = hexcol("#eda08c")
ORANGE = hexcol("#e88a2e")
SUN = hexcol("#ffd97a")
SKY = hexcol("#bfe0e8")
LEAF = hexcol("#6d9a5b")
WHITE = hexcol("#ffffff")
BLACK = hexcol("#2b1a10")


def paint_background(c):
    c.gradient(hexcol("#f9e7c8"), hexcol("#eebd8d"))
    # arched morning window, upper left
    c.polygon([(70, 470), (70, 210), (120, 110), (220, 62), (320, 110),
               (370, 210), (370, 470)], hexcol("#8a5a34"))
    c.polygon([(92, 448), (92, 218), (136, 132), (220, 88), (304, 132),
               (348, 218), (348, 448)], SKY)
    c.circle(150, 190, 52, SUN)
    c.circle(150, 190, 66, SUN, alpha=0.35)
    c.ellipse(272, 205, 62, 24, WHITE, alpha=0.85)
    c.ellipse(238, 192, 42, 20, WHITE, alpha=0.85)
    c.ellipse(205, 428, 118, 40, hexcol("#a8c69a"))
    c.ellipse(300, 442, 72, 30, hexcol("#8fb583"))
    c.line([(220, 92), (220, 448)], 14, hexcol("#8a5a34"))
    c.line([(92, 300), (348, 300)], 14, hexcol("#8a5a34"))
    # redraw the frame edges over the hills and sun glow
    c.line([(81, 448), (81, 214)], 20, hexcol("#8a5a34"))
    c.line([(359, 448), (359, 214)], 20, hexcol("#8a5a34"))
    c.line([(70, 459), (370, 459)], 20, hexcol("#8a5a34"))
    # shelf with cups, upper right (kept quiet)
    c.rect(742, 238, 982, 256, WOOD)
    c.rect(742, 256, 982, 264, WOOD_D)
    for i, col in enumerate((hexcol("#7fa8b8"), hexcol("#d98a6a"),
                             hexcol("#8fae7c"))):
        x = 782 + i * 78
        c.polygon([(x - 24, 238), (x - 20, 196), (x + 20, 196), (x + 24, 238)], col)
        c.arc(x + 28, 216, 13, 15, -1.2, 1.2, 7, col)
    # hanging lamp glow, top right corner
    c.line([(905, 0), (905, 74)], 7, INK)
    c.polygon([(848, 128), (962, 128), (928, 72), (882, 72)], hexcol("#d9764f"))
    c.circle(905, 140, 17, SUN)
    c.circle(905, 150, 90, SUN, alpha=0.16)
    # bunting across the top, small and soft
    cols = [hexcol("#d98a6a"), hexcol("#7fae9c"), hexcol("#e3b45c"),
            hexcol("#9db8d2"), hexcol("#d98a6a"), hexcol("#7fae9c")]
    for i, col in enumerate(cols):
        x = 430 + i * 62
        y = 36 + 14 * math.sin(i * 0.9)
        c.polygon([(x, y), (x + 46, y + 4), (x + 23, y + 52)], col, alpha=0.9)
    c.curve((420, 30), (580, 74), (720, 74), (820, 34), 5, hexcol("#8a5a34"),
            alpha=0.7)


def paint_counter(c):
    # wooden cafe counter the mug sits on
    c.rect(0, 806, 1024, 1024, WOOD)
    c.rect(0, 806, 1024, 834, hexcol("#c07f4e"))
    for y in (884, 950):
        c.line([(0, y), (1024, y)], 6, WOOD_D, alpha=0.55)
    for x in (140, 420, 700, 920):
        c.line([(x, 838), (x - 26, 1024)], 5, WOOD_D, alpha=0.35)
    c.ellipse(512, 1010, 560, 60, WOOD_D, alpha=0.25)


def feather_spike(c, x, y, dx, dy, length, width, col):
    """One ruffled feather: a tapered spike pointing along (dx, dy)."""
    n = math.hypot(dx, dy)
    dx, dy = dx / n, dy / n
    px, py = -dy, dx
    tip = (x + dx * length, y + dy * length)
    c.polygon([(x + px * width, y + py * width),
               (x - px * width, y - py * width), tip], col)


def paint_owl(c):
    """The tiny sleepy barista, left of centre, leaning toward the mug."""
    cx, cy = 392, 512          # body centre
    # soft shadow behind the owl
    c.ellipse(cx + 14, cy + 30, 244, 290, hexcol("#d9a86f"), alpha=0.32)
    # ear tufts: soft, rounded, one flopping sleepily sideways
    c.ellipse(252, 272, 30, 74, OWL_D, rot=0.42)
    c.ellipse(540, 268, 28, 70, OWL_D, rot=-0.68)
    c.ellipse(276, 282, 26, 58, OWL, rot=0.3)
    c.ellipse(516, 278, 26, 54, OWL, rot=-0.4)
    # round body, reaching down to the counter top
    c.ellipse(cx, cy + 16, 238, 300, OWL)
    c.ellipse(cx - 52, cy - 54, 190, 228, OWL_L, alpha=0.55)
    # ruffled feathers: a few short, untidy tufts (not spikes)
    feather_spike(c, 206, 438, -1.0, -0.3, 46, 17, OWL_D)
    feather_spike(c, 198, 528, -1.0, 0.2, 42, 16, OWL)
    feather_spike(c, 586, 428, 1.0, -0.4, 44, 16, OWL_D)
    feather_spike(c, 352, 244, -0.45, -1.0, 40, 16, OWL_D)
    feather_spike(c, 404, 236, 0.15, -1.0, 48, 17, OWL)
    feather_spike(c, 448, 248, 0.6, -1.0, 36, 15, OWL_D)
    # speckled breast feathers at the sides of the apron
    for (x, y) in ((212, 620), (238, 688), (206, 700), (574, 640), (556, 706)):
        c.arc(x, y, 26, 18, 0.15 * math.pi, 0.85 * math.pi, 7, OWL_D, alpha=0.7)
    # heart-shaped face disc (two lobes), tilted sleepily
    c.ellipse(316, 404, 118, 128, FACE)
    c.ellipse(478, 392, 118, 128, FACE)
    c.polygon([(232, 430), (562, 416), (470, 586), (398, 616), (322, 580)], FACE)
    c.ellipse(397, 470, 168, 150, FACE)
    # brow feathers: one raised, one drooping with the sleepy eye
    c.curve((238, 330), (292, 302), (348, 306), (378, 338), 17, OWL_D)
    c.curve((428, 344), (478, 318), (534, 330), (556, 366), 17, OWL_D)
    # cheeks
    c.ellipse(258, 506, 44, 27, PINK, alpha=0.75)
    c.ellipse(540, 492, 44, 27, PINK, alpha=0.75)
    # --- eyes: left wide awake-ish, right half-shut ---------------
    # open eye (viewer left), pupil looking down toward the mug
    c.ellipse(314, 428, 56, 62, WHITE)
    c.ring(314, 428, 56, 62, 9, INK)
    c.circle(330, 448, 31, hexcol("#5a3a1e"))
    c.circle(330, 448, 17, BLACK)
    c.circle(342, 434, 9, WHITE)
    c.circle(320, 460, 5, WHITE, alpha=0.9)
    # half-shut eye (viewer right): heavy lid covers most of it
    c.ellipse(484, 420, 56, 60, WHITE)
    c.ring(484, 420, 56, 60, 9, INK)
    c.circle(498, 448, 24, hexcol("#5a3a1e"))
    c.circle(498, 450, 13, BLACK)
    # the drooping eyelid, following the eye's own curve
    lid = []
    for i in range(17):
        a = math.pi + math.pi * i / 16.0
        lid.append((484 + 57 * math.cos(a), 420 + 61 * math.sin(a)))
    lid += [(540, 428), (512, 452), (478, 456), (446, 446), (428, 428)]
    c.polygon(lid, hexcol("#e8c491"))
    c.curve((430, 420), (468, 452), (516, 452), (544, 416), 13, INK)
    # little lashes on the drooping lid
    for (x, y, dx, dy) in ((452, 446, -0.4, 1.0), (492, 454, 0.0, 1.0),
                           (528, 442, 0.45, 1.0)):
        feather_spike(c, x, y, dx, dy, 26, 6, INK)
    # sleepy bag under the half-shut eye (short, close under the lid)
    c.arc(486, 478, 34, 14, 0.15 * math.pi, 0.85 * math.pi, 6,
          hexcol("#c9a06b"), alpha=0.85)
    # small beak, slightly open in concentration
    c.polygon([(368, 492), (430, 490), (400, 540)], ORANGE)
    c.polygon([(378, 522), (422, 521), (400, 552)], hexcol("#c96a1d"))
    c.line([(372, 494), (428, 492)], 6, hexcol("#a85414"))
    # resting left wing hugging the body
    c.ellipse(230, 644, 44, 104, OWL_D, rot=0.18)
    c.ellipse(237, 640, 34, 92, OWL, rot=0.18)
    for i in range(3):
        y = 592 + i * 46
        c.curve((216, y), (236, y + 14), (248, y + 32), (250, y + 52),
                5, OWL_D, alpha=0.5)
    # --- apron ------------------------------------------------------
    # neck straps angling up to the shoulders, buttons at the bib
    c.line([(348, 598), (322, 552)], 15, APRON_D)
    c.line([(462, 594), (486, 550)], 15, APRON_D)
    c.circle(348, 598, 11, hexcol("#e8a13c"))
    c.circle(462, 594, 11, hexcol("#e8a13c"))
    # bib top, narrower than the skirt, with a curved upper edge
    bib = [(338, 596), (472, 590), (512, 700), (548, 806), (262, 820),
           (288, 700)]
    c.polygon(bib, APRON)
    c.polygon([(338, 596), (472, 590), (500, 688), (300, 700)],
              APRON_L, alpha=0.5)
    c.curve((338, 596), (392, 616), (430, 614), (472, 590), 9, APRON_D)
    c.line([(288, 700), (262, 820)], 9, APRON_D)
    c.line([(512, 700), (548, 806)], 9, APRON_D)
    # stitched edge
    for t in range(9):
        y = 640 + t * 20
        c.line([(292 - t * 3, y), (292 - t * 3, y + 10)], 5, FOAM, alpha=0.8)
        c.line([(516 + t * 3, y - 8), (516 + t * 3, y + 2)], 5, FOAM, alpha=0.8)
    # waist tie and bow at the side
    c.rect(272, 700, 538, 730, APRON_D)
    c.ellipse(556, 700, 34, 20, APRON_D, rot=0.6)
    c.ellipse(556, 738, 34, 20, APRON_D, rot=-0.6)
    c.circle(540, 718, 14, APRON)
    # pocket with a spoon and a tiny heart patch
    c.polygon([(344, 752), (466, 748), (458, 818), (352, 820)], APRON_D)
    c.line([(344, 752), (466, 748)], 8, APRON_L)
    c.line([(392, 752), (384, 706)], 10, STEEL_D)
    c.ellipse(382, 694, 15, 20, STEEL)
    heart_patch = [(428, 800), (410, 780), (414, 764), (428, 770),
                   (442, 762), (448, 778)]
    c.polygon(heart_patch, hexcol("#e8a13c"))
    # feet peeking under the apron, standing on the counter top
    c.ellipse(400, 842, 190, 22, WOOD_D, alpha=0.4)
    for fx in (316, 486):
        for dx in (-30, 0, 30):
            c.ellipse(fx + dx, 832, 19, 13, ORANGE)
        c.ellipse(fx, 824, 40, 15, ORANGE)
    # sleepy Zzz drifting from the head
    zcol = hexcol("#7d9fc4")
    c.line([(612, 268), (652, 268), (614, 306), (654, 306)], 11, zcol)
    c.line([(664, 196), (700, 196), (666, 230), (702, 230)], 10, zcol,
           alpha=0.8)
    c.line([(716, 140), (744, 140), (718, 166), (746, 166)], 8, zcol,
           alpha=0.6)


def paint_pour(c):
    """Wing, steel pitcher, milk stream, big ceramic mug, crooked heart."""
    # --- wing reaching out to hold the pitcher --------------------
    # A broad tapered arm from the owl's side to the pitcher handle,
    # drawn first so the mug and pitcher sit in front of it.
    wing = [(500, 640), (560, 548), (660, 472), (756, 430), (806, 440),
            (812, 492), (730, 548), (632, 622), (548, 682), (504, 678)]
    c.polygon(wing, OWL_D)
    wing_in = [(516, 632), (574, 550), (668, 480), (754, 444), (792, 452),
               (792, 486), (720, 536), (630, 606), (554, 660), (518, 656)]
    c.polygon(wing_in, OWL)
    c.polygon([(516, 632), (574, 550), (668, 480), (720, 458),
               (640, 540), (556, 624)], OWL_L, alpha=0.55)
    for i in range(3):
        t = i / 2.0
        x = 580 + 130 * t
        y = 606 - 96 * t
        c.curve((x, y), (x + 36, y), (x + 58, y + 18), (x + 66, y + 40),
                6, OWL_D, alpha=0.45)
    # --- mug shadow and saucer on the counter ---------------------
    c.ellipse(706, 946, 252, 40, WOOD_D, alpha=0.45)
    c.ellipse(700, 930, 248, 42, hexcol("#f0e2cc"))
    c.ellipse(700, 924, 248, 42, hexcol("#fbf2df"))
    c.ellipse(700, 926, 178, 30, hexcol("#e3d0ae"))
    # --- mug handle (behind body edge) ----------------------------
    c.arc(908, 800, 74, 88, -1.25, 1.25, 40, MUG_D)
    c.arc(908, 800, 74, 88, -1.25, 1.25, 26, MUG)
    c.arc(900, 786, 74, 88, -1.1, 0.2, 9, MUG_L)
    # --- mug body: plump ceramic, slightly tapered ----------------
    body = []
    for i in range(25):                      # left side, top to bottom
        t = i / 24.0
        body.append((492 + 26 * t * t, 706 + 196 * t))
    for i in range(25):                      # rounded bottom
        a = math.pi - math.pi * i / 24.0
        body.append((700 + 182 * math.cos(a), 902 + 28 * math.sin(a)))
    for i in range(25):                      # right side, bottom to top
        t = 1.0 - i / 24.0
        body.append((908 - 26 * t * t, 706 + 196 * t))
    c.polygon(body, MUG)
    c.polygon([(492, 706), (560, 706), (550, 896), (522, 902)], MUG_L,
              alpha=0.65)
    c.polygon([(828, 706), (908, 706), (884, 900), (838, 896)], MUG_D,
              alpha=0.55)
    # painted stripes following the mug's taper
    c.polygon([(506, 858), (894, 858), (890, 878), (510, 878)], FOAM,
              alpha=0.92)
    c.polygon([(512, 886), (888, 886), (886, 897), (514, 897)],
              hexcol("#e8a13c"), alpha=0.92)
    # --- rim and latte surface ------------------------------------
    c.ellipse(700, 706, 216, 74, MUG_D)
    c.ellipse(700, 700, 216, 74, hexcol("#f6e7d2"))
    c.ellipse(700, 702, 196, 63, LATTE)
    c.ellipse(648, 688, 120, 36, hexcol("#a06a34"), alpha=0.8)
    c.ellipse(764, 720, 104, 30, LATTE_D, alpha=0.65)
    # --- the crooked heart -----------------------------------------
    # A true heart curve, then bent: the left lobe is swollen and
    # high, the right lobe is small and low, and the tip hooks
    # sideways.  Flattened to lie on the latte surface.
    def heart_points(scale, dy):
        pts = []
        for i in range(90):
            t = 2.0 * math.pi * i / 90.0
            hx = 16.0 * math.sin(t) ** 3
            hy = (13.0 * math.cos(t) - 5.0 * math.cos(2 * t)
                  - 2.0 * math.cos(3 * t) - math.cos(4 * t))
            # blend from the big, high left lobe to the small, low
            # right lobe so the notch stays a smooth dip
            f = 0.5 + 0.5 * math.tanh(hx / 4.0)
            x = 700 + hx * (10.6 - 3.2 * f) * scale
            y = 706 - hy * (3.9 - 0.6 * f) * scale + (-9 + 16 * f)
            if y > 716:     # tip hooks off to the right
                x += (y - 716) * 0.85
            pts.append((x, y + dy))
        return pts
    c.polygon(heart_points(1.07, 5), hexcol("#d9a860"))   # foam shadow edge
    c.polygon(heart_points(1.0, 0), FOAM)
    # a stray foam blob and a drip trail: the pour went astray
    c.ellipse(548, 726, 24, 12, FOAM)
    c.ellipse(590, 740, 12, 7, FOAM, alpha=0.9)
    c.ellipse(852, 720, 17, 9, FOAM, alpha=0.9)
    # foam highlight so the heart reads as milk, not paint
    c.ellipse(624, 666, 40, 13, WHITE, alpha=0.85)
    # --- steel milk pitcher, tilted toward the mug ----------------
    # handle first (wing tips wrap it later)
    c.arc(796, 478, 46, 58, -1.3, 1.3, 20, STEEL_D)
    c.arc(796, 478, 46, 58, -1.3, 1.3, 11, STEEL)
    # body, leaning left as it pours
    c.polygon([(640, 414), (770, 392), (792, 540), (748, 592),
               (656, 588), (618, 500)], STEEL)
    c.polygon([(640, 414), (692, 406), (676, 588), (656, 588), (618, 500)],
              STEEL_L, alpha=0.85)
    c.polygon([(738, 398), (770, 392), (792, 540), (748, 592), (724, 590)],
              STEEL_D, alpha=0.6)
    # spout lip pointing down-left
    c.polygon([(640, 414), (588, 452), (606, 492), (648, 470)], STEEL)
    c.polygon([(640, 414), (588, 452), (600, 470), (646, 444)], STEEL_L)
    # milk surface inside the pitcher mouth
    c.ellipse(706, 404, 68, 20, STEEL_D, rot=-0.16)
    c.ellipse(700, 402, 58, 15, MILK, rot=-0.16)
    c.ellipse(676, 398, 24, 7, WHITE, rot=-0.16)
    # wing tip wrapped around the handle, feather grooves on top
    c.ellipse(790, 484, 33, 46, OWL, rot=-0.25)
    c.ellipse(782, 472, 22, 33, OWL_L, rot=-0.25, alpha=0.7)
    for i in range(2):
        y = 468 + i * 30
        c.curve((770, y), (790, y + 6), (802, y + 16), (806, y + 30),
                5, OWL_D, alpha=0.5)
    # --- the milk stream: one continuous ribbon to the heart ------
    stream = [(604, 470), (622, 540), (640, 606), (652, 664),
              (668, 664), (654, 600), (642, 532), (628, 472)]
    c.polygon(stream, MILK)
    c.line([(616, 478), (632, 548), (646, 616), (656, 660)], 9, WHITE)
    # small splash where the stream lands, left of the heart's notch
    for (x, y, r) in ((638, 670, 10), (658, 664, 11), (650, 680, 9)):
        c.circle(x, y, r, MILK)
    # a couple of escaping droplets
    c.circle(606, 576, 8, MILK)
    c.circle(700, 596, 7, MILK)
    c.circle(626, 630, 6, MILK)
    # --- steam curls, kept clear of face and heart ----------------
    steam = hexcol("#ffffff")
    c.curve((536, 660), (514, 618), (550, 592), (534, 552), 11, steam,
            alpha=0.5)
    c.curve((864, 652), (890, 606), (854, 574), (876, 532), 11, steam,
            alpha=0.45)


def paint():
    c = Canvas()
    paint_background(c)
    paint_counter(c)
    paint_owl(c)
    paint_pour(c)
    return c


def main(argv):
    out = argv[1] if len(argv) > 1 else "/output/entry.png"
    canvas = paint()
    data = canvas.downscale_png()
    parent = os.path.dirname(os.path.abspath(out))
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)
    with open(out, "wb") as fh:
        fh.write(data)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
