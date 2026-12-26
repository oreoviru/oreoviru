"""Turn the photo into a dreamy, glowing portrait made of soft light dots (like the
"face made of code" version, but with glowing dots instead of characters).

Usage: python dream_portrait.py portrait.jpg out_dir
Writes portrait_dream.webp (RGBA) and portrait_dream_check.jpg (on a dark background).
"""
import math
import sys
import numpy as np
from PIL import Image, ImageFilter

src, out = sys.argv[1], sys.argv[2]
W = 820
raw_im = Image.open(src)
has_alpha = raw_im.mode in ("RGBA", "LA")
if has_alpha:
    raw_rgba = raw_im.convert("RGBA")
    h = round(raw_rgba.height * W / raw_rgba.width)
    raw_rgba = raw_rgba.resize((W, h), Image.LANCZOS)
    rgb = np.asarray(raw_rgba.convert("RGB"), dtype=np.float32) / 255.0
    src_alpha = np.asarray(raw_rgba.getchannel("A"), dtype=np.float32) / 255.0
else:
    img = raw_im.convert("RGB")
    h = round(img.height * W / img.width)
    img = img.resize((W, h), Image.LANCZOS)
    rgb = np.asarray(img, dtype=np.float32) / 255.0
    src_alpha = None


def to_im(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def blur(a, r):
    if a.ndim == 3:
        return np.dstack([blur(a[..., i], r) for i in range(a.shape[2])])
    return np.asarray(to_im(a).filter(ImageFilter.GaussianBlur(r)), dtype=np.float32) / 255.0


def morph(a, size, n, grow):
    im = to_im(a)
    f = ImageFilter.MaxFilter if grow else ImageFilter.MinFilter
    for _ in range(n):
        im = im.filter(f(size))
    return np.asarray(im, dtype=np.float32) / 255.0


# ---------------------------------------------------------------- clean matte
# subject = anything clearly not the white backdrop; then close holes, drop specks,
# and smooth the outline so the silhouette is clean (no ragged halo)
if src_alpha is not None:
    matte = np.clip((src_alpha - 0.15) / 0.7, 0, 1)
else:
    mn = rgb.min(axis=2)
    raw = (mn < 0.90).astype(np.float32)
    P = 60
    m = np.pad(raw, P)
    m = morph(morph(m, 11, 1, False), 11, 1, True)   # remove thin flyaway strands and specks
    m = morph(morph(m, 11, 3, True), 11, 3, False)  # close holes (teeth, eye whites, highlights)
    m = m[P:-P, P:-P]
    m = blur(m, 3.0)
    matte = np.clip((m - 0.5) * 4 + 0.5, 0, 1)      # crisp but anti-aliased edge
# gentle fade at the very bottom so the crop is not a hard line
yy = np.arange(h, dtype=np.float32)[:, None]
matte *= np.clip((h - yy) / 90, 0, 1) ** 1.2

# ---------------------------------------------------------------- dot field
lum = (rgb @ np.array([0.30, 0.55, 0.15], np.float32))
# local contrast so hair strands and features read in the dots
detail = np.clip(lum - blur(lum, 6) + 0.5, 0, 1)
tone = np.clip(0.55 * lum + 0.45 * detail, 0, 1)
tone = np.clip((tone - 0.10) / 0.85, 0, 1) ** 1.3

cell = 4.6
PAD = 70
H2, W2 = h + 2 * PAD, W + 2 * PAD
Y, X = np.mgrid[0:H2, 0:W2].astype(np.float32)
dots = np.zeros((H2, W2), np.float32)
dcol = np.zeros((H2, W2, 3), np.float32)

# lavender colour map: shadows deep violet, mids orchid, highlights pale lilac-white,
# keeping a little of the photo's own warmth in the skin
deep = np.array([0.36, 0.20, 0.72])
mid = np.array([0.72, 0.52, 1.00])
high = np.array([0.93, 0.85, 1.00])


def lav(t, photo):
    t = np.clip(t, 0, 1)
    c = np.where(t < .5, deep + (mid - deep) * (t / .5), mid + (high - mid) * ((t - .5) / .5))
    # true photo colour (slightly lifted + saturated) blended over the lavender grade;
    # bright areas keep more of the real colour, shadows stay lavender
    g = photo.mean(axis=-1, keepdims=True)
    vivid = np.clip(g + (photo - g) * 1.35, 0, 1) ** 0.8
    w = 0.40 + 0.50 * np.clip(t, 0, 1)
    w = w[..., None] if np.ndim(w) == np.ndim(c) - 1 else w
    return np.clip(c * (1 - w) + vivid * w, 0, 1)


rows = int(h / (cell * 0.866)) + 1
for j in range(rows):
    cy = j * cell * 0.866 + cell / 2
    off = (cell / 2) if j % 2 else 0
    xs = np.arange(off + cell / 2, W, cell)
    iy = min(int(cy), h - 1)
    for cx in xs:
        ix = min(int(cx), W - 1)
        a = matte[iy, ix]
        if a < 0.08:
            continue
        t = tone[iy, ix]
        r = (0.55 + 1.65 * t) * (0.55 + 0.45 * a)
        col = lav(t, rgb[iy, ix])
        px, py = cx + PAD, cy + PAD
        x0, x1 = int(px - r - 2), int(px + r + 3)
        y0, y1 = int(py - r - 2), int(py + r + 3)
        gx, gy = X[y0:y1, x0:x1], Y[y0:y1, x0:x1]
        d = np.hypot(gx - px, gy - py)
        v = np.clip(r + 0.6 - d, 0, 1) * (0.42 + 0.72 * t) * a
        sel = v > dots[y0:y1, x0:x1]
        dots[y0:y1, x0:x1] = np.where(sel, v, dots[y0:y1, x0:x1])
        dcol[y0:y1, x0:x1] = np.where(sel[..., None], col, dcol[y0:y1, x0:x1])

light = dcol * dots[..., None]

# soft dreamy underglow: a very blurred, lavender-tinted version of the photo inside the silhouette
M2 = np.pad(matte, PAD)
R2 = np.pad(rgb, ((PAD, PAD), (PAD, PAD), (0, 0)))
L2 = np.pad(tone, PAD)
under = lav(L2[..., None], R2) * (M2 * (0.10 + 0.20 * L2))[..., None]
under = blur(under, 2.0)

# bloom
core = np.clip(light + under, 0, 1)
bloom = blur(core, 3) * 0.42 + blur(core, 10) * 0.40 + blur(core, 28) * 0.45
# rim glow around the clean silhouette
rim = blur(np.clip(M2 - morph(M2, 5, 2, False), 0, 1), 4)[..., None] * np.array([0.80, 0.66, 1.0]) * 0.30
halo = blur(M2, 26)[..., None] * np.array([0.55, 0.40, 0.95]) * 0.55
emit = np.clip(core + bloom * (1 - core) + rim + halo * (1 - M2[..., None]) * 0.9, 0, 1)

alpha = np.clip(emit.max(axis=2) * 1.15, 0, 1)
straight = np.where(alpha[..., None] > 1e-3, emit / np.maximum(alpha[..., None], 1e-3), 0)
rgba = np.dstack([np.clip(straight, 0, 1), alpha])
Image.fromarray((rgba * 255).astype(np.uint8), "RGBA").save(f"{out}/portrait_dream.webp", quality=90, method=6)
bg = np.array([0.05, 0.03, 0.09])
chk = emit + bg * (1 - alpha[..., None])
to_im(chk).save(f"{out}/portrait_dream_check.jpg", quality=88)
print(W2, H2)

# ---------------------------------------------------------------- coarse dot list
# (for the "dots fly together" loading animation in the README header)
import json
coarse = []
cell2 = 6.2
for j in range(int(h / (cell2 * 0.866)) + 1):
    cy = j * cell2 * 0.866 + cell2 / 2
    off = (cell2 / 2) if j % 2 else 0
    iy = min(int(cy), h - 1)
    for cx in np.arange(off + cell2 / 2, W, cell2):
        ix = min(int(cx), W - 1)
        a = matte[iy, ix]
        if a < 0.3:
            continue
        t = float(tone[iy, ix])
        col = lav(t, rgb[iy, ix])
        col = np.clip(col * (0.75 + 0.5 * t), 0, 1)
        coarse.append([round(float(cx) + PAD, 1), round(float(cy) + PAD, 1), round(float((0.9 + 1.9 * t) * a), 2),
                       "#%02x%02x%02x" % tuple(int(c * 255) for c in col)])
with open(f"{out}/portrait_dots.json", "w") as f:
    json.dump({"w": W2, "h": H2, "dots": coarse}, f)
print("dots", len(coarse))

# ---------------------------------------------------------------- ID-card headshot (square crop)
im = Image.open(f"{out}/portrait_dream.webp")
im.crop((195, 70, 685, 560)).resize((340, 340), Image.LANCZOS).save(f"{out}/headshot.webp", quality=90, method=6)
