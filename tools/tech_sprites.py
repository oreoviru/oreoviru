"""Render tech motifs (chip, neural net, AI sparkle, robot, laptop, globe, terminal, cloud,
gear, circuit boards) in the same glowing lavender light-dot style as the portrait.

Usage: python tech_sprites.py sprites_dir
Each motif is drawn as a crisp shape mask, then rebuilt from soft dots on a hex grid
(brighter along the outlines), tinted lavender and given a dreamy bloom.
"""
import math
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
SS = 4  # supersampling for the shape masks
FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

deep = np.array([0.36, 0.20, 0.72])
mid = np.array([0.72, 0.52, 1.00])
high = np.array([0.95, 0.89, 1.00])


def lav(t):
    t = np.clip(t, 0, 1)[..., None]
    return np.where(t < .5, deep + (mid - deep) * (t / .5), mid + (high - mid) * ((t - .5) / .5))


def to_im(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def blur(a, r):
    if a.ndim == 3:
        return np.dstack([blur(a[..., i], r) for i in range(a.shape[2])])
    return np.asarray(to_im(a).filter(ImageFilter.GaussianBlur(r)), dtype=np.float32) / 255.0


class Shape:
    """Two layers: 'fill' (dim body) and 'line' (bright outlines/details)."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.fill = Image.new("L", (w * SS, h * SS), 0)
        self.line = Image.new("L", (w * SS, h * SS), 0)
        self.f = ImageDraw.Draw(self.fill)
        self.l = ImageDraw.Draw(self.line)

    def s(self, v):
        return [x * SS for x in v] if isinstance(v, (list, tuple)) else v * SS

    def rect(self, box, r=0, fill=None, line=None, width=3):
        b = self.s(box)
        if fill is not None:
            self.f.rounded_rectangle(b, radius=r * SS, fill=fill)
        if line is not None:
            self.l.rounded_rectangle(b, radius=r * SS, outline=line, width=int(width * SS))

    def circle(self, cx, cy, r, fill=None, line=None, width=3):
        b = self.s([cx - r, cy - r, cx + r, cy + r])
        if fill is not None:
            self.f.ellipse(b, fill=fill)
        if line is not None:
            self.l.ellipse(b, outline=line, width=int(width * SS))

    def seg(self, pts, val=255, width=3, layer="line"):
        d = self.l if layer == "line" else self.f
        d.line([(x * SS, y * SS) for x, y in pts], fill=val, width=int(width * SS), joint="curve")
        for x, y in (pts[0], pts[-1]):
            rr = width * SS / 2
            d.ellipse([x * SS - rr, y * SS - rr, x * SS + rr, y * SS + rr], fill=val)

    def poly(self, pts, fill=None, line=None, width=3):
        p = [(x * SS, y * SS) for x, y in pts]
        if fill is not None:
            self.f.polygon(p, fill=fill)
        if line is not None:
            self.l.line(p + [p[0]], fill=line, width=int(width * SS), joint="curve")

    def text(self, xy, s, size, val=255):
        font = ImageFont.truetype(FONT, int(size * SS))
        self.l.text((xy[0] * SS, xy[1] * SS), s, font=font, fill=val, anchor="mm")

    def arrays(self):
        f = np.asarray(self.fill.resize((self.w, self.h), Image.LANCZOS), dtype=np.float32) / 255
        l = np.asarray(self.line.resize((self.w, self.h), Image.LANCZOS), dtype=np.float32) / 255
        return f, l


def render(name, shape, cell=6.0, glow=1.0, pad=36):
    fill, line = shape.arrays()
    w, h = shape.w, shape.h
    # tone: outlines bright, body soft with a gentle top-left light
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    shade = 0.75 + 0.25 * (1 - (xx / w * .5 + yy / h * .5))
    tone = np.clip(np.maximum(line * 1.0, fill * 0.42 * shade), 0, 1)
    matte = np.clip(np.maximum(line, fill), 0, 1)
    H2, W2 = h + 2 * pad, w + 2 * pad
    Y, X = np.mgrid[0:H2, 0:W2].astype(np.float32)
    dots = np.zeros((H2, W2), np.float32)
    tv = np.zeros((H2, W2), np.float32)
    rows = int(h / (cell * .866)) + 1
    for j in range(rows):
        cy = j * cell * .866 + cell / 2
        off = cell / 2 if j % 2 else 0
        iy = min(int(cy), h - 1)
        for cx in np.arange(off + cell / 2, w, cell):
            ix = min(int(cx), w - 1)
            # sample the cell (max) so thin lines are not missed
            y0, y1 = max(0, iy - 2), min(h, iy + 3)
            x0, x1 = max(0, ix - 2), min(w, ix + 3)
            a = matte[y0:y1, x0:x1].max()
            if a < 0.12:
                continue
            t = tone[y0:y1, x0:x1].max()
            r = (0.7 + 2.0 * t) * (0.6 + 0.4 * a)
            px, py = cx + pad, cy + pad
            bx0, bx1, by0, by1 = int(px - r - 2), int(px + r + 3), int(py - r - 2), int(py + r + 3)
            gx, gy = X[by0:by1, bx0:bx1], Y[by0:by1, bx0:bx1]
            v = np.clip(r + .6 - np.hypot(gx - px, gy - py), 0, 1) * (0.38 + 0.75 * t) * a
            sel = v > dots[by0:by1, bx0:bx1]
            dots[by0:by1, bx0:bx1] = np.where(sel, v, dots[by0:by1, bx0:bx1])
            tv[by0:by1, bx0:bx1] = np.where(sel, t, tv[by0:by1, bx0:bx1])
    light = lav(tv) * dots[..., None]
    M2 = np.pad(matte, pad)
    under = blur(lav(np.pad(tone, pad)) * (M2 * 0.10)[..., None], 2)
    core = np.clip(light + under, 0, 1)
    bloom = (blur(core, 3) * .6 + blur(core, 10) * .55 + blur(core, 24) * .5) * glow
    emit = np.clip(core + bloom * (1 - core), 0, 1)
    alpha = np.clip(emit.max(axis=2) * 1.15, 0, 1)
    straight = np.where(alpha[..., None] > 1e-3, emit / np.maximum(alpha[..., None], 1e-3), 0)
    im = Image.fromarray((np.dstack([np.clip(straight, 0, 1), alpha]) * 255).astype(np.uint8), "RGBA")
    bbox = im.getchannel("A").point(lambda p: 255 if p > 5 else 0).getbbox()
    im = im.crop(bbox)
    im.save(os.path.join(OUT, name + ".webp"), quality=88, method=6)
    print(f"{name:14s} {im.width}x{im.height} {os.path.getsize(os.path.join(OUT, name + '.webp')) / 1024:.1f} KB")


# ------------------------------------------------------------------ motifs

def chip():
    s = Shape(240, 240)
    s.rect([50, 50, 190, 190], 14, fill=255, line=255, width=4)
    s.rect([78, 78, 162, 162], 8, line=255, width=3)
    for i in range(6):
        p = 66 + i * 21.6
        s.seg([(p, 50), (p, 18)], width=5)
        s.seg([(p, 190), (p, 222)], width=5)
        s.seg([(50, p), (18, p)], width=5)
        s.seg([(190, p), (222, p)], width=5)
    for i in range(3):
        for j in range(3):
            x, y = 92 + i * 20, 92 + j * 20
            s.rect([x, y, x + 14, y + 14], 3, fill=255, line=255, width=2)
    render("chip", s, cell=5.0)


def neural():
    s = Shape(380, 250)
    layers = [3, 5, 5, 2]
    pts = []
    for i, n in enumerate(layers):
        x = 40 + i * 100
        col = [(x, 125 + (k - (n - 1) / 2) * 46) for k in range(n)]
        pts.append(col)
    for a, b in zip(pts, pts[1:]):
        for p in a:
            for q in b:
                s.seg([p, q], val=150, width=1.6)
    for col in pts:
        for x, y in col:
            s.circle(x, y, 15, fill=255, line=255, width=4)
    render("neural", s)


def sparkle():
    s = Shape(220, 220)

    def star(cx, cy, R, r):
        pts = []
        for k in range(8):
            a = -math.pi / 2 + k * math.pi / 4
            rr = R if k % 2 == 0 else r
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        # curved-in 4-point star: densify with quadratic curves toward centre
        out = []
        for k in range(0, 8, 2):
            p0, p2 = pts[k], pts[(k + 2) % 8]
            for t in np.linspace(0, 1, 14):
                x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * cx + t * t * p2[0]
                y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * cy + t * t * p2[1]
                out.append((x, y))
        return out

    s.poly(star(100, 110, 92, 20), fill=255, line=255, width=4)
    s.poly(star(185, 40, 30, 8), fill=255, line=255, width=3)
    render("sparkle", s, cell=5.0)


def robot():
    s = Shape(240, 250)
    s.seg([(120, 50), (120, 20)], width=5)
    s.circle(120, 16, 10, fill=255, line=255)
    s.rect([40, 50, 200, 190], 34, fill=255, line=255, width=5)
    s.rect([62, 82, 178, 150], 22, line=255, width=3)
    s.circle(94, 114, 13, fill=None, line=255, width=8)
    s.circle(146, 114, 13, fill=None, line=255, width=8)
    s.seg([(104, 170), (136, 170)], width=5)
    s.rect([18, 98, 40, 142], 8, fill=255, line=255)
    s.rect([200, 98, 222, 142], 8, fill=255, line=255)
    s.rect([80, 196, 160, 238], 12, fill=255, line=255, width=4)
    render("robot", s)


def laptop():
    s = Shape(320, 230)
    s.rect([50, 20, 270, 166], 12, fill=255, line=255, width=5)
    s.rect([68, 38, 252, 148], 6, line=180, width=2)
    for i, (x0, ln) in enumerate([(84, 70), (100, 110), (100, 80), (84, 50), (100, 120)]):
        y = 56 + i * 18
        s.seg([(x0, y), (x0 + ln, y)], width=5)
    s.seg([(222, 128), (238, 128)], width=5)  # cursor
    s.poly([(20, 176), (300, 176), (280, 206), (40, 206)], fill=255, line=255, width=4)
    s.seg([(130, 190), (190, 190)], width=4)
    render("laptop", s)


def globe():
    s = Shape(240, 240)
    cx = cy = 120
    R = 100
    s.circle(cx, cy, R, fill=255, line=255, width=5)
    for k in (0.35, 0.72):
        s.l.ellipse([(cx - R * k) * SS, (cy - R) * SS, (cx + R * k) * SS, (cy + R) * SS], outline=255, width=3 * SS)
    s.seg([(cx, cy - R), (cx, cy + R)], width=3)
    for yy in (-0.55, 0, 0.55):
        hw = R * math.sqrt(1 - yy * yy)
        s.seg([(cx - hw, cy + yy * R), (cx + hw, cy + yy * R)], width=3)
    # orbiting satellite dots
    for a in (0.6, 2.4, 4.2):
        s.circle(cx + 112 * math.cos(a), cy + 112 * math.sin(a) * .4 - 10, 7, fill=255, line=255)
    render("globe", s)


def terminal():
    s = Shape(320, 220)
    s.rect([10, 10, 310, 210], 18, fill=255, line=255, width=5)
    s.seg([(10, 52), (310, 52)], width=3)
    for i in range(3):
        s.circle(36 + i * 24, 31, 7, fill=255, line=255, width=2)
    s.seg([(44, 96), (78, 124), (44, 152)], width=8)
    s.seg([(98, 154), (150, 154)], width=8)
    s.seg([(178, 100), (274, 100)], width=4)
    s.seg([(178, 128), (248, 128)], width=4)
    render("terminal", s)


def cloud():
    s = Shape(320, 210)
    s.f.ellipse([30 * SS, 90 * SS, 150 * SS, 190 * SS], fill=255)
    s.f.ellipse([90 * SS, 30 * SS, 230 * SS, 170 * SS], fill=255)
    s.f.ellipse([180 * SS, 80 * SS, 290 * SS, 190 * SS], fill=255)
    s.f.rectangle([90 * SS, 120 * SS, 240 * SS, 190 * SS], fill=255)
    edge = s.fill.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(4 * SS + 1))
    s.line.paste(edge, (0, 0))
    for x in (120, 160, 200):
        s.seg([(x, 150), (x, 205)], width=4)
        s.circle(x, 205, 6, fill=255, line=255)
    render("cloud", s)


def gear():
    s = Shape(240, 240)
    cx = cy = 120
    pts = []
    for k in range(10):
        for a, r in ((-.17, 82), (-.1, 104), (.1, 104), (.17, 82)):
            ang = k * 2 * math.pi / 10 + a
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    s.poly(pts, fill=255, line=255, width=5)
    s.circle(cx, cy, 34, fill=0, line=255, width=6)
    s.f.ellipse([(cx - 30) * SS, (cy - 30) * SS, (cx + 30) * SS, (cy + 30) * SS], fill=0)
    render("gear", s)


def circuit(name, w=1600, h=230, seed=3):
    s = Shape(w, h)
    r = np.random.default_rng(seed)
    for k in range(int(w / 26)):
        x = 10 + k * 26 + r.uniform(-4, 4)
        y = h - 6
        path = [(x, y)]
        up = r.uniform(.3, .95) * (h - 30)
        y1 = y - up * r.uniform(.3, .6)
        path.append((x, y1))
        dx = r.choice([-1, 1]) * r.uniform(15, 45)
        path.append((x + dx, y1 - abs(dx)))
        path.append((x + dx, y - up))
        s.seg(path, val=200, width=2.5)
        ex, ey = path[-1]
        s.circle(ex, ey, r.uniform(5, 8), fill=255, line=255, width=3)
    # a few chips sitting on the traces
    for _ in range(int(w / 260)):
        x = r.uniform(60, w - 120)
        y = r.uniform(h * .35, h * .7)
        s.rect([x, y, x + 64, y + 44], 6, fill=255, line=255, width=3)
    render(name, s, glow=.9)


def nodes_band(name, w=1000, h=140, seed=5):
    """A drifting band of connected nodes (for dividers / hero bottom)."""
    s = Shape(w, h)
    r = np.random.default_rng(seed)
    pts = [(x, h / 2 + 40 * math.sin(x / 90) + r.uniform(-18, 18)) for x in np.linspace(20, w - 20, 34)]
    for i, p in enumerate(pts):
        for q in pts[i + 1:i + 3]:
            s.seg([p, q], val=130, width=1.6)
    for x, y in pts:
        s.circle(x, y, r.uniform(4, 8), fill=255, line=255, width=2)
    render(name, s, cell=5.0, glow=.9)


# ------------------------------------------------------------------ project icons

def drone():
    s = Shape(300, 220)
    s.rect([115, 90, 185, 130], 14, fill=255, line=255, width=4)
    for (x, y) in ((50, 60), (250, 60), (50, 160), (250, 160)):
        s.seg([(150, 110), (x, y)], width=6)
        s.circle(x, y, 34, line=255, width=3)
        s.circle(x, y, 7, fill=255, line=255)
    s.circle(150, 150, 8, fill=255, line=255)
    render("drone", s)


def burst():
    s = Shape(260, 260)
    cx = cy = 130
    for k in range(16):
        a = k * math.pi / 8
        r0, r1 = 30, 110 if k % 2 == 0 else 80
        s.seg([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))], width=5)
        s.circle(cx + (r1 + 10) * math.cos(a), cy + (r1 + 10) * math.sin(a), 6, fill=255, line=255)
    s.circle(cx, cy, 14, fill=255, line=255)
    render("burst", s)


def constellation():
    s = Shape(280, 220)
    pts = [(30, 170), (80, 110), (140, 130), (190, 60), (250, 40), (230, 150), (140, 130)]
    for a, b in zip(pts, pts[1:]):
        s.seg([a, b], val=170, width=2.5)
    for x, y in set(pts):
        s.circle(x, y, 10, fill=255, line=255, width=3)
    render("constellation", s)


def fish():
    s = Shape(320, 200)
    body = []
    for t in np.linspace(0, 2 * math.pi, 80):
        body.append((140 + 105 * math.cos(t), 100 + 58 * math.sin(t) * (0.6 + 0.4 * math.cos(t))))
    s.poly(body, fill=255, line=255, width=5)
    s.poly([(240, 100), (305, 45), (290, 100), (305, 155)], fill=255, line=255, width=4)
    s.circle(80, 88, 12, fill=0, line=255, width=5)
    for k in range(4):
        x = 120 + k * 28
        s.l.arc([(x - 18) * SS, 70 * SS, (x + 18) * SS, 130 * SS], 300, 60, fill=255, width=3 * SS)
    render("fish", s)


def scissors():
    s = Shape(260, 260)
    s.seg([(70, 40), (190, 170)], width=9)
    s.seg([(190, 40), (70, 170)], width=9)
    s.circle(60, 205, 32, line=255, width=7)
    s.circle(200, 205, 32, line=255, width=7)
    s.circle(130, 105, 8, fill=255, line=255)
    render("scissors", s)


def music():
    s = Shape(280, 240)
    s.seg([(90, 190), (90, 40), (230, 20), (230, 165)], width=8)
    s.seg([(90, 70), (230, 50)], width=8)
    s.circle(66, 192, 28, fill=255, line=255, width=4)
    s.circle(206, 168, 28, fill=255, line=255, width=4)
    render("music", s)


def envelope():
    s = Shape(300, 230)
    s.rect([20, 40, 280, 210], 14, fill=255, line=255, width=5)
    s.seg([(24, 46), (150, 140), (276, 46)], width=5)
    # heart seal
    hx, hy = 150, 150
    pts = [(hx + 16 * (16 * math.sin(t) ** 3) / 16 * 1.6, hy - (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) * 1.6)
           for t in np.linspace(0, 2 * math.pi, 60)]
    s.poly(pts, fill=255, line=255, width=3)
    render("envelope", s)


PROJECT_ICONS = (drone, burst, constellation, fish, scissors, music, envelope)


if __name__ == "__main__":
    which = set(sys.argv[2:])
    for fn in (chip, neural, sparkle, robot, laptop, globe, terminal, cloud, gear):
        if not which or fn.__name__ in which:
            fn()
    if not which or "circuit" in which:
        circuit("circuit")
    if not which or "band" in which:
        nodes_band("band")
    for fn in PROJECT_ICONS:
        if not which or fn.__name__ in which or "projects" in which:
            fn()
