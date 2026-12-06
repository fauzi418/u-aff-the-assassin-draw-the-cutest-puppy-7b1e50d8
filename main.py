#!/usr/bin/env python3
"""Draw the Cutest Puppy -- make.fun bounty entry.

A pure-stdlib Python program (no dependencies, no network) that draws one
cute puppy with code and writes it to /output/entry.png.

Technique: a tiny software rasterizer (scanline ellipse / polygon fills with
edge anti-aliasing, layered soft shadows, procedural fur strokes) paints a
front-facing golden puppy portrait -- floppy ears, huge round eyes, tiny
paws, a little red collar -- on a warm cream background.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# ---------------------------------------------------------------- palette
FUR = (239, 192, 126)        # warm golden puppy fur
FUR_LIGHT = (246, 217, 168)  # lighter cream fur
FUR_DARK = (201, 138, 75)    # darker golden brown (ears, patch)
FUR_DEEP = (169, 107, 52)    # deep brown accents
CREAM = (251, 227, 184)      # muzzle / chest cream
DARK = (46, 26, 14)          # near-black brown (eyes, nose)
EYE_BROWN = (59, 36, 22)
PINK = (242, 160, 168)       # tongue / blush pink
COLLAR_RED = (192, 57, 43)
GOLD = (212, 175, 55)
BG_TOP = (251, 238, 215)
BG_BOTTOM = (243, 217, 176)
SHADOW = (90, 55, 25)


# ---------------------------------------------------------------- PNG writer
def write_png(path, w, h, px):
    """Write RGB bytearray px (w*h*3) as a PNG file."""
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)  # filter: none
        raw += px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)

    def _blend_pixel(self, x, y, r, g, b, a):
        if a <= 0.0 or x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        p = self.px
        if a >= 1.0:
            p[i] = r
            p[i + 1] = g
            p[i + 2] = b
        else:
            ia = 1.0 - a
            p[i] = int(r * a + p[i] * ia + 0.5)
            p[i + 1] = int(g * a + p[i + 1] * ia + 0.5)
            p[i + 2] = int(b * a + p[i + 2] * ia + 0.5)

    def _span(self, y, x0, x1, r, g, b):
        """Solid horizontal span [x0, x1) on row y (clipped)."""
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0:
            return
        i0 = (y * self.w + x0) * 3
        self.px[i0:(y * self.w + x1) * 3] = bytes((r, g, b)) * (x1 - x0)

    def _span_a(self, y, x0, x1, r, g, b, a):
        """Alpha-blended horizontal span [x0, x1) on row y (clipped)."""
        if y < 0 or y >= self.h or a <= 0.0:
            return
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0:
            return
        if a >= 1.0:
            self._span(y, x0, x1, r, g, b)
            return
        ia = 1.0 - a
        p = self.px
        for x in range(x0, x1):
            i = (y * self.w + x) * 3
            p[i] = int(r * a + p[i] * ia + 0.5)
            p[i + 1] = int(g * a + p[i + 1] * ia + 0.5)
            p[i + 2] = int(b * a + p[i + 2] * ia + 0.5)

    def ellipse(self, cx, cy, rx, ry, color, a=1.0, shear=0.0):
        """Filled ellipse with anti-aliased edges. shear tilts it sideways."""
        r, g, b = color
        y0 = max(0, int(cy - ry))
        y1 = min(self.h - 1, int(cy + ry) + 1)
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) / ry
            if abs(dy) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - dy * dy)
            ccx = cx + shear * (y - cy)
            x0f, x1f = ccx - dx, ccx + dx
            xi0 = int(math.floor(x0f))
            xi1 = int(math.floor(x1f))
            if a >= 1.0:
                self._span(y, xi0 + 1, xi1, r, g, b)
                self._blend_pixel(xi0, y, r, g, b, xi0 + 1 - x0f)
                self._blend_pixel(xi1, y, r, g, b, x1f - xi1)
            else:
                self._span_a(y, xi0 + 1, xi1, r, g, b, a)
                self._blend_pixel(xi0, y, r, g, b, a * (xi0 + 1 - x0f))
                self._blend_pixel(xi1, y, r, g, b, a * (x1f - xi1))

    def circle(self, cx, cy, rad, color, a=1.0):
        self.ellipse(cx, cy, rad, rad, color, a)

    def soft_ellipse(self, cx, cy, rx, ry, color, a=1.0, shear=0.0):
        """Ellipse with a feathered edge: many faint growing layers."""
        steps = 12
        for k in range(steps, 0, -1):
            grow = 1.0 + 0.012 * k
            self.ellipse(cx, cy, rx * grow, ry * grow, color,
                         a * 0.09, shear)
        self.ellipse(cx, cy, rx, ry, color, a, shear)

    def polygon(self, pts, color, a=1.0):
        """Filled polygon (scanline, even-odd)."""
        r, g, b = color
        ys = [p[1] for p in pts]
        y0 = max(0, int(min(ys)))
        y1 = min(self.h - 1, int(max(ys)) + 1)
        n = len(pts)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x0, y0p = pts[i]
                x1, y1p = pts[(i + 1) % n]
                if (y0p <= yc < y1p) or (y1p <= yc < y0p):
                    t = (yc - y0p) / (y1p - y0p)
                    xs.append(x0 + t * (x1 - x0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa, xb = int(math.ceil(xs[k])), int(math.floor(xs[k + 1]))
                if a >= 1.0:
                    self._span(y, xa, xb, r, g, b)
                else:
                    self._span_a(y, xa, xb, r, g, b, a)

    def line(self, x0, y0, x1, y1, width, color, a=1.0):
        """Thick line drawn as stamped circles along the segment."""
        dx, dy = x1 - x0, y1 - y0
        dist = math.hypot(dx, dy)
        steps = max(1, int(dist) + 1)
        rad = width / 2.0
        for s in range(steps + 1):
            t = s / steps
            self.circle(x0 + dx * t, y0 + dy * t, rad, color, a)

    def rounded_rect(self, x0, y0, x1, y1, rad, color, a=1.0):
        self.polygon([(x0 + rad, y0), (x1 - rad, y0), (x1, y0 + rad),
                      (x1, y1 - rad), (x1 - rad, y1), (x0 + rad, y1),
                      (x0, y1 - rad), (x0, y0 + rad)], color, a)
        for cx, cy in ((x0 + rad, y0 + rad), (x1 - rad, y0 + rad),
                       (x0 + rad, y1 - rad), (x1 - rad, y1 - rad)):
            self.circle(cx, cy, rad, color, a)

    def sparkle(self, cx, cy, size, color=(255, 255, 255), a=0.9):
        """Little four-point star sparkle."""
        s = size
        self.polygon([(cx, cy - s), (cx + s * 0.28, cy - s * 0.28),
                      (cx + s, cy), (cx + s * 0.28, cy + s * 0.28),
                      (cx, cy + s), (cx - s * 0.28, cy + s * 0.28),
                      (cx - s, cy), (cx - s * 0.28, cy - s * 0.28)],
                     color, a)


# ---------------------------------------------------------------- background
def draw_background(cv):
    # Warm vertical gradient, painted row by row.
    for y in range(H):
        t = y / (H - 1)
        r = int(BG_TOP[0] + (BG_BOTTOM[0] - BG_TOP[0]) * t)
        g = int(BG_TOP[1] + (BG_BOTTOM[1] - BG_TOP[1]) * t)
        b = int(BG_TOP[2] + (BG_BOTTOM[2] - BG_TOP[2]) * t)
        cv._span(y, 0, W, r, g, b)
    # Soft radial glow in the middle (layered translucent ellipses).
    for k in range(10, 0, -1):
        cv.ellipse(512, 470, 120 * k, 100 * k, (255, 250, 235),
                   a=0.016)
    # Gentle pastel bokeh dots for a dreamy, warm mood.
    for (x, y, rad, col) in (
            (150, 180, 46, (244, 190, 170)), (880, 150, 38, (250, 210, 160)),
            (905, 830, 52, (240, 200, 190)), (120, 820, 40, (250, 215, 170)),
            (830, 260, 26, (245, 205, 180)), (200, 330, 24, (250, 220, 185)),
            (700, 120, 22, (250, 225, 195)), (320, 130, 20, (244, 200, 175))):
        cv.circle(x, y, rad, col, a=0.28)
    # Soft vignette: dark corners, painted with large off-canvas ellipses.
    for (x, y) in ((-140, -140), (1164, -140), (-140, 1164), (1164, 1164)):
        cv.ellipse(x, y, 500, 500, (120, 80, 40), a=0.025)
    # Ground shadow under the puppy (feathered).
    cv.soft_ellipse(512, 905, 300, 62, SHADOW, a=0.16)


# ---------------------------------------------------------------- puppy body
def draw_body(cv):
    # Chest / sitting body, slightly darker rim first for a soft outline.
    cv.ellipse(512, 890, 305, 265, FUR_DARK, a=0.55)
    cv.ellipse(512, 890, 298, 258, FUR)
    # Lighter belly patch.
    cv.ellipse(512, 915, 185, 175, CREAM)
    # Front paws peeking at the bottom edge.
    for cx in (398, 626):
        cv.ellipse(cx, 955, 100, 76, FUR_DARK, a=0.5)
        cv.ellipse(cx, 952, 95, 70, FUR_LIGHT)
        # Toe separator lines.
        for dx in (-28, 28):
            cv.line(cx + dx, 915, cx + dx, 968, 5, FUR_DEEP, a=0.55)
        # Tiny toe beans.
        for dx in (-46, 0, 46):
            cv.circle(cx + dx, 985, 10, (226, 178, 140), a=0.9)


# ---------------------------------------------------------------- ears + head
def draw_ears(cv):
    # Floppy ears hang from the sides of the head; drawn first so the head
    # overlaps their tops. Sheared tall ellipses give the droop.
    for (cx, shear) in ((212, 0.30), (812, -0.30)):
        # Outer ear with soft edge.
        cv.soft_ellipse(cx, 505, 118, 218, FUR_DARK, a=0.95, shear=shear)
        # Inner ear: a smaller, warmer hollow, not a dark hole.
        cv.soft_ellipse(cx + (14 if cx < 512 else -14), 530, 56, 130,
                        (190, 135, 80), a=0.75, shear=shear)
        cv.soft_ellipse(cx + (14 if cx < 512 else -14), 545, 34, 90,
                        (216, 158, 92), a=0.6, shear=shear)
        # Ear tip highlight.
        cv.ellipse(cx + (10 if cx < 512 else -10), 640, 34, 60,
                   (216, 158, 92), a=0.5, shear=shear)


def draw_head(cv):
    # Soft darker rim, then the main head.
    cv.ellipse(512, 442, 312, 292, FUR_DARK, a=0.35)
    cv.ellipse(512, 440, 305, 285, FUR)
    # Chubby cheek fluff widening the lower face.
    for cx in (300, 724):
        cv.ellipse(cx, 565, 112, 105, FUR)
    # Forehead: a light blaze down the middle.
    cv.soft_ellipse(512, 305, 62, 118, CREAM, a=0.9)
    # Brown patch over the puppy's left eye (classic cute marking).
    cv.soft_ellipse(404, 420, 118, 102, FUR_DARK, a=0.95)
    cv.soft_ellipse(404, 420, 100, 86, FUR_DARK, a=0.6)


# ---------------------------------------------------------------- face
def draw_face(cv):
    # Blush on the cheeks (soft pink, under the eyes).
    for cx in (322, 702):
        cv.soft_ellipse(cx, 545, 58, 34, PINK, a=0.38)
    # Big round eyes with glossy highlights.
    for cx in (404, 620):
        cv.circle(cx, 432, 62, (20, 12, 6), a=1.0)          # eye rim
        cv.circle(cx, 432, 57, EYE_BROWN)
        cv.circle(cx, 432, 44, DARK)
        cv.circle(cx - 19, 410, 19, (255, 255, 255), a=0.95)  # main gleam
        cv.circle(cx + 21, 452, 9, (255, 255, 255), a=0.8)    # small gleam
    # Light eyebrows, slightly raised in the middle (surprised-cute look).
    cv.line(348, 348, 448, 336, 10, FUR_LIGHT, a=0.9)
    cv.line(576, 336, 676, 348, 10, FUR_LIGHT, a=0.9)
    # Muzzle: light cream oval.
    cv.soft_ellipse(512, 568, 152, 108, CREAM, a=0.98)
    # Nose: big soft rounded triangle.
    cv.polygon([(512, 480), (566, 512), (556, 556), (468, 556),
                (458, 512)], (32, 18, 10))
    cv.ellipse(512, 520, 56, 40, (32, 18, 10))
    cv.ellipse(490, 502, 15, 10, (255, 255, 255), a=0.75)  # nose shine
    # Philtrum + little "w" mouth.
    cv.line(512, 556, 512, 592, 6, (107, 58, 31), a=0.9)
    cv.line(512, 592, 462, 606, 6, (107, 58, 31), a=0.9)
    cv.line(512, 592, 562, 606, 6, (107, 58, 31), a=0.9)
    # Tiny pink tongue peeking out, with a centre groove.
    cv.ellipse(512, 632, 46, 40, PINK)
    cv.line(512, 606, 512, 664, 4, (214, 120, 130), a=0.8)
    # Whisker dots on the muzzle.
    for (x, y) in ((420, 560), (436, 585), (420, 610),
                   (604, 560), (588, 585), (604, 610)):
        cv.circle(x, y, 4, (120, 80, 45), a=0.45)


# ---------------------------------------------------------------- collar, fur, finish
def draw_collar(cv):
    # Little red collar under the chin with a gold tag.
    cv.rounded_rect(378, 700, 646, 748, 22, COLLAR_RED)
    cv.rounded_rect(384, 706, 640, 742, 18, (205, 72, 55))
    cv.circle(512, 766, 26, GOLD)
    cv.circle(512, 766, 26, (190, 150, 40), a=0.4)
    cv.circle(512, 766, 12, (240, 205, 90))
    cv.circle(512, 758, 4, (255, 255, 255), a=0.8)


def draw_fur(cv):
    """Procedural fur: short strokes along the head, ear and chest outlines."""
    import random
    rng = random.Random(20261206)  # fixed seed: same picture every run
    strokes = ((512, 440, 305, 285, 130, 1.0),
               (512, 890, 298, 258, 70, 0.85),
               (212, 505, 118, 218, 46, 0.9),
               (812, 505, 118, 218, 46, 0.9))
    shades = (FUR_LIGHT, FUR, FUR_DARK, (226, 178, 140))
    for (cx, cy, rx, ry, count, strength) in strokes:
        for _ in range(count):
            ang = rng.uniform(0, math.tau)
            ex = cx + rx * math.cos(ang)
            ey = cy + ry * math.sin(ang)
            if ey > 1000 or ex < 20 or ex > 1004:
                continue
            ln = rng.uniform(7, 15)
            nx, ny = math.cos(ang), math.sin(ang)
            col = shades[rng.randrange(len(shades))]
            cv.line(ex, ey, ex + nx * ln, ey + ny * ln, 3, col,
                    a=0.32 * strength)
    # A soft tuft of hair on top of the head (short, thick, fluffy).
    for dx in (-26, 0, 26):
        cv.line(512 + dx, 172, 512 + dx * 1.5, 150, 10, FUR_LIGHT, a=0.9)
        cv.line(512 + dx, 172, 512 + dx * 1.5, 150, 4, FUR_DARK, a=0.5)


def draw():
    cv = Canvas(W, H)
    draw_background(cv)
    draw_body(cv)
    draw_ears(cv)
    draw_head(cv)
    draw_face(cv)
    draw_fur(cv)      # fur first: no stray strokes on the collar
    draw_collar(cv)
    # Two tiny sparkles for charm.
    cv.sparkle(168, 250, 22)
    cv.sparkle(862, 300, 16)
    return cv


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    cv = draw()
    path = os.path.join(out_dir, "entry.png")
    write_png(path, W, H, cv.px)
    print("wrote", path)


if __name__ == "__main__":
    main()
