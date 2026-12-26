"""Build the dreamy, glowing-dot SVGs for the GitHub profile README.

Run (from anywhere):   python3 ~/Downloads/devpack/github-profile/tools/build.py
Needs, in tools/: portrait_dream.webp, portrait_dots.json, headshot.webp (dream_portrait.py)
and tech/*.webp (tech_sprites.py). Edit PROFILE / ID_CARD / REPO_META for the words;
GitHub numbers come from tools/github_data.json (.github/scripts/github_stats.py).
"""
import base64
import html
import json
import os
import random
import re
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, "assets")
SPRITES = os.path.join(HERE, "tech")

PROFILE = {
    "hello": "HI, I'M",
    "name": "Viraj Salunkhe",
    "role": "FULL-STACK DEV · AI/ML EXPLORER · @OREOVIRU",
    "phrases": ["Builder by craft, strategist by mindset", "Full-stack apps &amp; practical AI/ML",
                "Learning by making projects that work"],
    "education": "RISHIHOOD UNIVERSITY",
    "tagline": "Code · Ship · Learn by building things that work",
}
ABOUT = {
    "intro": ["Builder by craft, strategist by mindset.",
              "Full-stack developer exploring AI/ML and",
              "learning by making projects that actually work."],
    "items": [("sparkle", 56, "MISSION", ["Build practical software that solves", "real problems"]),
              ("robot", 54, "FOCUS", ["Full-stack web apps, AI/ML,", "computer vision and GenAI"]),
              ("terminal", 66, "MOTTO", ["Learning by making projects", "that work"])],
}
ID_CARD = {"org": "OREOVIRU", "kind": "ACCESS PASS", "number": "RISHIHOOD UNIV."}
ID_DETAILS = [
    ("NAME", "Viraj Salunkhe"),
    ("ROLE", "Full-Stack Developer · AI/ML"),
    ("HANDLE", "@oreoviru"),
    ("LOCATION", "Sonipat, Haryana"),
    ("FOCUS", "Full-stack, AI/ML, CV &amp; GenAI"),
    ("UNIVERSITY", "Rishihood University"),
    ("MOTTO", "Projects that actually work"),
    ("STATUS", "Online · building &amp; learning"),
]

BG0, BG1, BORDER = "#08061a", "#1d1438", "#2f2550"
LAV, LILAC, SOFT, MUTED, WHITE = "#b99cff", "#f0c8ff", "#ece4ff", "#b8acd6", "#fbf8ff"
AUR = ["#8a5cff", "#e08cff", "#6f7dff", "#b99cff"]
SANS = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
SERIF = "Georgia,'Times New Roman',serif"
MONO = "'SFMono-Regular',Consolas,'Liberation Mono',monospace"

STYLE = """<style>
  .float{animation:float 7s ease-in-out infinite alternate}
  @keyframes float{from{transform:translateY(-5px)}to{transform:translateY(5px)}}
  .breathe{animation:breathe 4s ease-in-out infinite alternate}
  @keyframes breathe{from{filter:brightness(.95)}to{filter:brightness(1.28)}}
  .aur{animation:aur 18s ease-in-out infinite alternate}
  @keyframes aur{from{transform:translate(-40px,6px) rotate(-3deg) scale(1)}to{transform:translate(40px,-6px) rotate(3deg) scale(1.12)}}
  .bok{animation:bok 14s ease-in-out infinite alternate}
  @keyframes bok{from{transform:translate(0,0);opacity:.35}to{transform:translate(14px,-26px);opacity:.9}}
  .fly{animation:fly 10s linear infinite}
  @keyframes fly{0%{transform:translate(0,0);opacity:0}15%{opacity:1}85%{opacity:.9}100%{transform:translate(12px,-160px);opacity:0}}
  .rise{opacity:0;animation:rise 1.4s ease-out forwards}
  @keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:translateY(0)}}
  .shimmer{animation:shimmer 6s ease-in-out infinite}
  @keyframes shimmer{0%,100%{opacity:.85}50%{opacity:1}}
  .sweep{animation:sweep 7s ease-in-out infinite}
  @keyframes sweep{0%{transform:translateX(0) skewX(-18deg)}60%,100%{transform:translateX(1400px) skewX(-18deg)}}
  .zip{animation:zip 7s ease-in-out infinite}
  @keyframes zip{0%{transform:translateX(0);opacity:0}10%{opacity:1}80%{opacity:1}100%{transform:translateX(840px);opacity:0}}
  .blinkdot{animation:blinkdot 1.6s ease-in-out infinite}
  @keyframes blinkdot{0%,100%{opacity:.35}50%{opacity:1}}
  .tw{animation:tw 3s ease-in-out infinite}
  @keyframes tw{0%,100%{opacity:.2;transform:scale(.6)}50%{opacity:1;transform:scale(1.1)}}
</style>"""

DEFS = f"""<defs>
  <filter id="txtglow" x="-20%" y="-60%" width="140%" height="220%">
    <feGaussianBlur in="SourceAlpha" stdDeviation="6" result="b"/>
    <feFlood flood-color="{LAV}" flood-opacity=".8"/><feComposite in2="b" operator="in" result="g"/>
    <feMerge><feMergeNode in="g"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <filter id="softglow" x="-20%" y="-60%" width="140%" height="220%">
    <feGaussianBlur in="SourceAlpha" stdDeviation="4" result="b"/>
    <feFlood flood-color="{LILAC}" flood-opacity=".6"/><feComposite in2="b" operator="in" result="g"/>
    <feMerge><feMergeNode in="g"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
    <feGaussianBlur stdDeviation="2.4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <radialGradient id="bgrad" cx=".35" cy=".45" r=".9"><stop offset="0" stop-color="{BG1}"/><stop offset="1" stop-color="{BG0}"/></radialGradient>
  {''.join(f'<radialGradient id="aur{i}"><stop offset="0" stop-color="{c}" stop-opacity=".40"/><stop offset=".55" stop-color="{c}" stop-opacity=".12"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>' for i, c in enumerate(AUR))}
  <radialGradient id="bokeh"><stop offset="0" stop-color="{LILAC}" stop-opacity=".55"/><stop offset=".6" stop-color="{LAV}" stop-opacity=".14"/><stop offset="1" stop-color="{LILAC}" stop-opacity="0"/></radialGradient>
  <radialGradient id="hp"><stop offset="0" stop-color="{LAV}" stop-opacity=".5"/><stop offset=".5" stop-color="{LAV}" stop-opacity=".16"/><stop offset="1" stop-color="{LAV}" stop-opacity="0"/></radialGradient>
  <radialGradient id="ff"><stop offset="0" stop-color="#ffffff"/><stop offset=".35" stop-color="{LILAC}" stop-opacity=".9"/><stop offset="1" stop-color="{LILAC}" stop-opacity="0"/></radialGradient>
  <linearGradient id="line" x1="0" x2="1"><stop offset="0" stop-color="{LAV}" stop-opacity="0"/><stop offset=".5" stop-color="{LILAC}"/><stop offset="1" stop-color="{LAV}" stop-opacity="0"/></linearGradient>
  <linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="{LAV}"/><stop offset="1" stop-color="{LAV}" stop-opacity="0"/></linearGradient>
  <linearGradient id="sweepG" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".5"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
</defs>"""


def webp_size(path):
    with open(path, "rb") as f:
        d = f.read(40)
    if d[12:16] == b"VP8X":
        return 1 + int.from_bytes(d[24:27], "little"), 1 + int.from_bytes(d[27:30], "little")
    if d[12:16] == b"VP8L":
        b = int.from_bytes(d[21:25], "little")
        return (b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1
    w, h = struct.unpack("<HH", d[26:30])
    return w & 0x3FFF, h & 0x3FFF


def b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


SIZES = {}


class Doc:
    """One SVG document; embeds each sprite once and reuses it with <use>."""

    def __init__(self, w, h, title):
        self.w, self.h, self.title = w, h, title
        self.used, self.parts, self.defs = set(), [], []
        self.n = 0

    def add(self, s):
        self.parts.append(s)

    def uid(self, p):
        self.n += 1
        return f"{p}{self.n}"

    def use(self, name, width):
        self.used.add(name)
        if name not in SIZES:
            SIZES[name] = webp_size(os.path.join(SPRITES, name + ".webp"))
        w, h = SIZES[name]
        s = width / w
        return (f'<g transform="scale({s:.4f})"><use href="#{name}" xlink:href="#{name}" '
                f'x="{-w / 2:.1f}" y="{-h / 2:.1f}"/></g>'), h * s

    def motif(self, name, x, y, width, delay=0.0, float_=True, opacity=1.0):
        u, _ = self.use(name, width)
        cls = "float" if float_ else ""
        self.add(f'<g transform="translate({x:.1f} {y:.1f})" opacity="{opacity}">'
                 f'<g class="{cls}" style="animation-delay:-{delay:.2f}s"><g class="breathe" style="animation-delay:-{delay * 1.7:.2f}s">'
                 f'{u}</g></g></g>')

    def shine(self, name, x, y, width, dur=7.0, delay=0.0, opacity=1.0):
        u, _ = self.use(name, width)
        mid = self.uid("m")
        self.defs.append(f'<mask id="{mid}" maskUnits="userSpaceOnUse" x="0" y="0" width="{self.w}" height="{self.h}">'
                         f'<g transform="translate({x:.1f} {y:.1f})">{u}</g></mask>')
        self.add(f'<g opacity="{opacity}"><g transform="translate({x:.1f} {y:.1f})"><g class="breathe" '
                 f'style="animation-delay:-{delay:.2f}s">{u}</g></g>'
                 f'<g mask="url(#{mid})"><rect class="sweep" x="{x - width / 2 - 300:.0f}" y="0" width="240" height="{self.h}" '
                 f'fill="url(#sweepG)" style="animation-duration:{dur}s;animation-delay:-{delay:.2f}s"/></g></g>')

    def aurora(self, blobs):
        for i, (cx, cy, rx, ry, k, rot) in enumerate(blobs):
            self.add(f'<g transform="translate({cx} {cy}) rotate({rot})"><ellipse class="aur" rx="{rx}" ry="{ry}" '
                     f'fill="url(#aur{k})" style="animation-delay:-{i * 4}s"/></g>')

    def bokeh(self, n, seed, x0=0, y0=0, x1=None, y1=None):
        x1, y1 = x1 or self.w, y1 or self.h
        r = random.Random(seed)
        for _ in range(n):
            x, y, rad = r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(8, 34)
            self.add(f'<g transform="translate({x:.0f} {y:.0f})"><circle class="bok" r="{rad:.0f}" fill="url(#bokeh)" '
                     f'style="animation-delay:-{r.uniform(0, 14):.1f}s;animation-duration:{r.uniform(10, 18):.1f}s"/></g>')

    def particles(self, n, seed, x0=0, y0=0, x1=None, y1=None):
        x1, y1 = x1 or self.w, y1 or self.h
        r = random.Random(seed)
        for _ in range(n):
            x, y, rad = r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(1.6, 4.4)
            self.add(f'<g transform="translate({x:.0f} {y:.0f})"><circle class="fly" r="{rad:.1f}" fill="url(#ff)" '
                     f'style="animation-delay:-{r.uniform(0, 10):.2f}s;animation-duration:{r.uniform(8, 13):.1f}s"/></g>')

    def twinkles(self, pts):
        for i, (x, y, s) in enumerate(pts):
            d = f"M0 {-s} Q0 0 {s} 0 Q0 0 0 {s} Q0 0 {-s} 0 Q0 0 0 {-s}Z"
            self.add(f'<g transform="translate({x} {y})"><path class="tw" d="{d}" fill="#fff" filter="url(#glow)" '
                     f'style="animation-delay:-{i * .7 % 3:.1f}s"/></g>')

    def render(self, extra_defs=""):
        sprites = "".join(f'<image id="{n}" width="{SIZES[n][0]}" height="{SIZES[n][1]}" '
                          f'href="data:image/webp;base64,{b64(os.path.join(SPRITES, n + ".webp"))}"/>' for n in sorted(self.used))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" aria-label="{self.title}">'
                f"<title>{self.title}</title>{STYLE}{DEFS}<defs>{sprites}{''.join(self.defs)}{extra_defs}"
                f'<clipPath id="frame"><rect width="{self.w}" height="{self.h}" rx="18"/></clipPath></defs>'
                f'<rect width="{self.w}" height="{self.h}" fill="#0d1117"/>'
                f'<g clip-path="url(#frame)">{"".join(self.parts)}</g></svg>\n')


def dreamy(d, seed, aur, bokeh=10, parts=14):
    d.add(f'<rect width="{d.w}" height="{d.h}" rx="18" fill="url(#bgrad)"/>')
    d.aurora(aur)
    step = 26
    dots = "".join(f'<circle cx="{x}" cy="{y}" r=".9"/>' for x in range(step // 2, d.w, step) for y in range(step // 2, d.h, step))
    d.add(f'<g fill="{LAV}" opacity=".10">{dots}</g>')
    d.bokeh(bokeh, seed, x0=d.w * .45 if d.h == 480 else 0)
    d.particles(parts, seed + 1)


def border(d):
    d.add(f'<rect x=".5" y=".5" width="{d.w - 1}" height="{d.h - 1}" rx="18" fill="none" stroke="{BORDER}"/>')


# ------------------------------------------------------------------ hero

INTRO = 3.4   # seconds until the dots have gathered into the portrait
CW = 0.6      # monospace advance in em; typed mono lines use textLength so the cursor lands exactly


def chars(text):
    """Split text into characters, keeping XML entities like &amp; whole."""
    return re.findall(r"&[a-z#0-9]+;|.", text)


def typed(text, t0, cps):
    """Per-character typing reveal; each word flashes bright as it is typed, then a slow
    glow wave runs over the words forever. Returns (tspans, end_time)."""
    out, t, wi = [], t0, 0
    for word in re.split(r"( )", text):
        if not word:
            continue
        if word == " ":
            out.append(f'<tspan class="tc" style="animation-delay:{t:.2f}s"> </tspan>')
            t += 1 / cps
            continue
        inner = ""
        ws = t
        for ch in chars(word):
            inner += f'<tspan class="tc" style="animation-delay:{t:.2f}s">{ch}</tspan>'
            t += 1 / cps
        out.append(f'<tspan class="wd" style="animation-delay:{ws:.2f}s,{ws + 6 + wi * .35:.2f}s">{inner}</tspan>')
        wi += 1
    return "".join(out), t


def cursor(x, y, fs, n, t0, t1, color, hide=True):
    """A blinking block cursor that steps one character at a time along a mono line."""
    cw = fs * CW
    hide_anim = f",chide .01s {t1 + .5:.2f}s forwards" if hide else ""
    return (f'<g style="animation:cshow .01s {t0:.2f}s both{hide_anim}">'
            f'<g style="--L:{n * cw:.1f}px;animation:cmove {t1 - t0:.2f}s steps({max(n, 1)}) {t0:.2f}s both">'
            f'<rect class="cur" x="{x + 1}" y="{y - fs * .82:.1f}" width="{cw * .7:.1f}" height="{fs * .95:.1f}" '
            f'fill="{color}" filter="url(#glow)"/></g></g>')


def hero():
    d = Doc(1000, 480, f"{PROFILE['name']}: Full-Stack Developer exploring AI/ML, Rishihood University. @oreoviru. Code, ship, learn by building things that work.")
    dreamy(d, 1, [(760, 250, 400, 220, 0, 12), (240, 140, 360, 150, 1, -8), (360, 430, 460, 120, 2, 4),
                  (100, 330, 220, 160, 3, -20)], bokeh=0, parts=18)
    d.bokeh(14, 1, 0, 0, 470, 480)
    pw, ph = webp_size(os.path.join(HERE, "portrait_dream.webp"))
    disp_w = 500
    s = disp_w / pw
    disp_h = ph * s
    px, py = 500, 4
    d.add('<ellipse cx="750" cy="250" rx="300" ry="260" fill="url(#hp)"/>')

    # --- loading animation: thousands of tiny dots fly in from everywhere and gather into the portrait
    with open(os.path.join(HERE, "portrait_dots.json")) as f:
        dots = json.load(f)["dots"]
    r = random.Random(42)
    circles = []
    for x, y, rad, col in dots:
        tx, ty = px + x * s, py + y * s
        sx, sy = r.uniform(-60, 1060), r.uniform(-60, 540)
        dl = r.uniform(0, 1.1) + (abs(sx - tx) + abs(sy - ty)) / 4000
        circles.append(f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="{max(.55, rad * s):.2f}" fill="{col}" '
                       f'style="--x:{sx - tx:.0f}px;--y:{sy - ty:.0f}px;--d:{dl:.2f}s"/>')
    d.add('<g class="gather">' + "".join(circles) + "</g>")
    d.add('<g class="meIn"><g class="glowme"><use href="#me" xlink:href="#me"/></g></g>')
    d.add('<g mask="url(#meMask)"><rect class="sweep" x="160" y="0" width="260" height="480" fill="url(#sweepG)" '
          f'style="animation-delay:{INTRO + .6}s"/></g>')
    portrait_defs = (
        f'<image id="me" x="{px}" y="{py}" width="{disp_w}" height="{disp_h:.1f}" '
        f'href="data:image/webp;base64,{b64(os.path.join(HERE, "portrait_dream.webp"))}"/>'
        f'<mask id="meMask" maskUnits="userSpaceOnUse" x="0" y="0" width="1000" height="480"><use href="#me" xlink:href="#me"/></mask>'
        "<style>"
        ".gather circle{animation:gather 2.4s cubic-bezier(.15,.75,.25,1) both;animation-delay:var(--d)}"
        "@keyframes gather{0%{transform:translate(var(--x),var(--y)) scale(.3);opacity:0}20%{opacity:1}100%{transform:translate(0,0) scale(1);opacity:1}}"
        f".gather{{animation:gout 1.1s ease {INTRO + .5}s forwards}}@keyframes gout{{to{{opacity:0}}}}"
        f".meIn{{opacity:0;animation:meIn 1.3s ease {INTRO}s forwards}}@keyframes meIn{{to{{opacity:1}}}}"
        ".glowme{animation:glowme 5s ease-in-out infinite alternate}"
        "@keyframes glowme{from{filter:brightness(1) saturate(1.05)}to{filter:brightness(1.2) saturate(1.15)}}"
        "</style>")
    d.twinkles([(530, 90, 11), (570, 150, 6), (940, 120, 8), (480, 430, 7), (50, 60, 9), (20, 420, 6)])

    # --- words: every line types itself in, character by character, while the dots gather
    x = 56
    t = .3
    hello, t = typed(PROFILE["hello"], t, 16)
    n_h = len(chars(PROFILE["hello"]))
    d.add(f'<text x="{x}" y="138" font-family="{MONO}" font-size="15" font-weight="700" textLength="{n_h * 15 * CW * 1.45:.1f}" '
          f'lengthAdjust="spacing" fill="{LILAC}" filter="url(#softglow)">{hello}</text>')
    name, t = typed(PROFILE["name"], t + .15, 13)
    d.add(f'<g class="shimmer"><text x="{x - 4}" y="206" font-family="{SERIF}" font-size="52" font-style="italic" '
          f'fill="{WHITE}" filter="url(#txtglow)">{name}</text></g>')
    d.add(f'<rect class="grow" x="{x}" y="228" width="360" height="1.5" fill="url(#line)" style="animation-delay:{t:.2f}s"/>')
    role = PROFILE["role"]
    n_r, fs_r = len(chars(role)), 12
    rl = n_r * fs_r * CW * 1.12
    t_r0 = t + .1
    rtxt, t = typed(role, t_r0, 34)
    d.add(f'<text x="{x}" y="260" font-family="{MONO}" font-size="{fs_r}" font-weight="700" textLength="{rl:.1f}" '
          f'lengthAdjust="spacing" fill="{MUTED}">{rtxt}</text>')
    d.add(cursor(x, 260, fs_r * 1.12, n_r, t_r0, t, LILAC).replace(f'width="{fs_r * 1.12 * CW * .7:.1f}"', f'width="{fs_r * CW * .9:.1f}"'))
    # education: a glowing graduation cap, then the line types in
    t_e0 = t + .15
    cap = (f'<g transform="translate({x + 9} 284)" fill="none" stroke="{LILAC}" stroke-width="1.6" stroke-linejoin="round" '
           f'filter="url(#glow)" style="animation:cshow .4s {t_e0:.2f}s both">'
           f'<path d="M-9 -4 L0 -8.5 L9 -4 L0 0.5Z" fill="{LILAC}" fill-opacity=".35"/>'
           f'<path d="M-5 -2 V2.5 Q0 5.5 5 2.5 V-2"/><path d="M8 -4 V2.5"/><circle cx="8" cy="3.6" r="1.2" fill="{LILAC}"/></g>')
    d.add(cap)
    edu = PROFILE["education"]
    n_e = len(chars(edu))
    el = n_e * fs_r * CW * 1.12
    etxt, t = typed(edu, t_e0 + .2, 34)
    d.add(f'<text x="{x + 28}" y="288" font-family="{MONO}" font-size="{fs_r}" font-weight="700" textLength="{el:.1f}" '
          f'lengthAdjust="spacing" fill="{SOFT}">{etxt}</text>')
    d.add(cursor(x + 28, 288, fs_r * 1.12, n_e, t_e0 + .2, t, LILAC).replace(f'width="{fs_r * 1.12 * CW * .7:.1f}"', f'width="{fs_r * CW * .9:.1f}"'))
    t_tag0 = t + .2
    tag, t = typed(PROFILE["tagline"], t_tag0, 30)
    d.add(f'<text x="{x}" y="384" font-family="{SERIF}" font-size="18" font-style="italic" fill="{SOFT}">{tag}</text>')

    # --- then the "> ..." phrases loop forever: typed with a stepping cursor, held, cleared
    fs = 16
    per = 4.4
    n = len(PROFILE["phrases"])
    cyc = n * per
    start = t + .3
    tw_ = 1.9  # typing time per phrase
    css = (f".ty{{transform:scaleX(0);animation:ty {cyc}s infinite}}"
           f"@keyframes ty{{0%{{transform:scaleX(0)}}{100 * tw_ / cyc:.2f}%,100%{{transform:scaleX(1)}}}}"
           f".tcm{{animation:tcm {cyc}s infinite}}"
           f"@keyframes tcm{{0%{{transform:translateX(0)}}{100 * tw_ / cyc:.2f}%,100%{{transform:translateX(var(--L))}}}}"
           f".ph{{opacity:0;animation:ph {cyc}s linear infinite}}"
           f"@keyframes ph{{0%,{100 * (per - .15) / cyc:.2f}%{{opacity:1}}{100 * (per - .05) / cyc:.2f}%,100%{{opacity:0}}}}")
    clips = ""
    for i, p in enumerate(PROFILE["phrases"]):
        txt = "&gt; " + p
        k = len(chars(txt))
        L = k * fs * CW
        dl = start + i * per
        clips += (f'<clipPath id="tc{i}"><rect class="ty" x="{x}" y="305" width="{L + 2:.1f}" height="40" '
                  f'style="transform-origin:{x}px 0;animation-delay:{dl:.2f}s;animation-timing-function:steps({k})"/></clipPath>')
        d.add(f'<g class="ph" style="animation-delay:{dl:.2f}s"><g clip-path="url(#tc{i})"><text x="{x}" y="334" '
              f'font-family="{MONO}" font-size="{fs}" font-weight="700" textLength="{L:.1f}" lengthAdjust="spacingAndGlyphs" '
              f'fill="{LAV}" filter="url(#txtglow)">{txt}</text></g>'
              f'<g class="tcm" style="--L:{L:.1f}px;animation-delay:{dl:.2f}s;animation-timing-function:steps({k})">'
              f'<rect class="cur" x="{x + 1}" y="{334 - fs * .82:.1f}" width="{fs * CW * .7:.1f}" height="{fs * .95:.1f}" '
              f'fill="{LILAC}" filter="url(#glow)"/></g></g>')
    css += (".tc{fill-opacity:0;animation:tc .05s linear both}@keyframes tc{to{fill-opacity:1}}"
            ".wd{animation:wd 1.1s ease-out both,wave 9s ease-in-out infinite}"
            "@keyframes wd{from{fill:#ffffff}}@keyframes wave{0%,8%,100%{}4%{fill:#ffffff}}"
            ".cur{animation:blink .9s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
            "@keyframes cshow{from{opacity:0}to{opacity:1}}@keyframes chide{to{opacity:0}}"
            "@keyframes cmove{from{transform:translateX(0)}to{transform:translateX(var(--L))}}"
            ".grow{transform:scaleX(0);transform-origin:56px 0;animation:grow .9s ease-out both}@keyframes grow{to{transform:scaleX(1)}}")
    d.shine("band", 210, 432, 400, 8, 1, opacity=.7)
    border(d)
    return d.render(portrait_defs + clips + f"<style>{css}</style>")


# ------------------------------------------------------------------ ID card

def about():
    W, H = 1000, 540
    repos = [r for r in my_repos() if r["name"] in FEATURED]
    d = Doc(W, H, "About: Viraj Salunkhe, Full-Stack Developer exploring AI/ML, @oreoviru. Projects: " + "; ".join(r["name"] for r in repos))
    dreamy(d, 31, [(250, 290, 300, 260, 0, 0), (760, 220, 380, 220, 1, 10), (520, 500, 420, 110, 2, -6)], 10, 14)
    cx, top = 250, 0
    card_x, card_y, cw, chh = 110, 100, 280, 380
    k = d.uid("card")
    d.defs.append(f'<clipPath id="{k}"><rect x="{card_x}" y="{card_y}" width="{cw}" height="{chh}" rx="24"/></clipPath>'
                  f'<linearGradient id="cardg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2a1f55"/>'
                  f'<stop offset=".55" stop-color="#171030"/><stop offset="1" stop-color="#22184a"/></linearGradient>'
                  f'<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{LILAC}"/>'
                  f'<stop offset=".5" stop-color="{LAV}" stop-opacity=".35"/><stop offset="1" stop-color="{LILAC}"/></linearGradient>'
                  f'<linearGradient id="strap" x1="0" x2="1"><stop offset="0" stop-color="#5b44b0"/><stop offset="1" stop-color="#8b6be6"/></linearGradient>'
                  f'<clipPath id="photo"><rect x="{cx - 82}" y="{card_y + 64}" width="164" height="164" rx="22"/></clipPath>')
    hw, hh = webp_size(os.path.join(HERE, "headshot.webp"))
    card = []
    # lanyard straps + clip
    card.append(f'<path d="M{cx - 70} -10 L{cx - 14} {card_y - 6}" stroke="url(#strap)" stroke-width="16" stroke-linecap="round"/>'
                f'<path d="M{cx + 70} -10 L{cx + 14} {card_y - 6}" stroke="url(#strap)" stroke-width="16" stroke-linecap="round"/>'
                f'<path d="M{cx - 70} -10 L{cx - 14} {card_y - 6}" stroke="{LILAC}" stroke-width="2" stroke-dasharray="1 7" stroke-linecap="round" opacity=".8"/>'
                f'<path d="M{cx + 70} -10 L{cx + 14} {card_y - 6}" stroke="{LILAC}" stroke-width="2" stroke-dasharray="1 7" stroke-linecap="round" opacity=".8"/>'
                f'<rect x="{cx - 20}" y="{card_y - 16}" width="40" height="26" rx="6" fill="#3b2d70" stroke="{LAV}" stroke-width="1.5"/>')
    # card body
    card.append(f'<rect x="{card_x - 14}" y="{card_y - 14}" width="{cw + 28}" height="{chh + 28}" rx="34" fill="url(#hp)"/>'
                f'<rect x="{card_x}" y="{card_y}" width="{cw}" height="{chh}" rx="24" fill="url(#cardg)"/>')
    gdots = "".join(f'<circle cx="{x}" cy="{y}" r=".9"/>' for x in range(card_x + 10, card_x + cw, 14) for y in range(card_y + 10, card_y + chh, 14))
    card.append(f'<g clip-path="url(#{k})"><g fill="{LAV}" opacity=".16">{gdots}</g>'
                f'<ellipse cx="{cx}" cy="{card_y + 150}" rx="150" ry="120" fill="url(#aur1)"/></g>')
    card.append(f'<rect x="{card_x + 26}" y="{card_y + 12}" width="{cw - 52}" height="6" rx="3" fill="#0d0920"/>')
    card.append(f'<text x="{card_x + 22}" y="{card_y + 44}" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="2.4" fill="{LILAC}">{ID_CARD["org"]}</text>'
                f'<text x="{card_x + cw - 22}" y="{card_y + 44}" text-anchor="end" font-family="{MONO}" font-size="9.5" letter-spacing="2" fill="{MUTED}">{ID_CARD["kind"]}</text>')
    # photo
    card.append(f'<rect x="{cx - 86}" y="{card_y + 60}" width="172" height="172" rx="25" fill="none" stroke="url(#edge)" stroke-width="2"/>'
                f'<g clip-path="url(#photo)"><rect x="{cx - 82}" y="{card_y + 64}" width="164" height="164" fill="#0d0920"/>'
                f'<g class="glowme2"><image x="{cx - 82}" y="{card_y + 64}" width="164" height="164" '
                f'href="data:image/webp;base64,{b64(os.path.join(HERE, "headshot.webp"))}"/></g></g>')
    card.append(f'<text x="{cx}" y="{card_y + 270}" text-anchor="middle" font-family="{SERIF}" font-style="italic" font-size="26" fill="{WHITE}" filter="url(#txtglow)">{PROFILE["name"]}</text>'
                f'<text x="{cx}" y="{card_y + 294}" text-anchor="middle" font-family="{MONO}" font-size="10.5" font-weight="700" letter-spacing="2.4" fill="{LILAC}">FULL-STACK · AI/ML</text>'
                f'<text x="{cx}" y="{card_y + 316}" text-anchor="middle" font-family="{MONO}" font-size="10" letter-spacing="1.8" fill="{MUTED}">{ID_CARD["number"]}</text>')
    # dot barcode + chip
    rr = random.Random(5)
    bars = []
    for i in range(30):
        x = card_x + 92 + i * 5.6
        n = rr.choice([3, 4, 5, 6])
        for j in range(n):
            bars.append(f'<circle cx="{x:.1f}" cy="{card_y + 360 - j * 5}" r="1.6"/>')
    card.append(f'<g fill="{LILAC}" opacity=".85">{"".join(bars)}</g>')
    chip_u, _ = d.use("chip", 40)
    card.append(f'<g transform="translate({card_x + 52} {card_y + 348})">{chip_u}</g>')
    card.append(f'<rect x="{card_x + .75}" y="{card_y + .75}" width="{cw - 1.5}" height="{chh - 1.5}" rx="23.5" fill="none" stroke="url(#edge)" stroke-width="1.5"/>')
    # holographic sheen
    card.append(f'<g clip-path="url(#{k})"><rect class="sweep" x="{card_x - 320}" y="{card_y}" width="200" height="{chh}" '
                f'fill="url(#sweepG)" opacity=".7" style="animation-duration:5s"/></g>')
    d.add(f'<g class="swing">{"".join(card)}</g>')

    # right side: my projects, straight from the GitHub repo list (tools/github_data.json)
    x0 = 470
    gh = GH
    d.add(f'<text class="rise" x="{x0}" y="72" font-family="{MONO}" font-size="12" font-weight="700" letter-spacing="3" '
          f'fill="{LILAC}">MY PROJECTS · GITHUB.COM/{gh["login"].upper()}</text>')
    d.add(f'<text class="rise" style="animation-delay:.2s" x="{x0}" y="114" font-family="{SERIF}" font-style="italic" '
          f'font-size="34" fill="{WHITE}" filter="url(#txtglow)">From idea to production.</text>')
    repos = [r for r in my_repos() if r["name"] in FEATURED]
    compact = len(repos) >= 4
    three = len(repos) == 3
    ch = 156 if len(repos) <= 2 else (118 if three else 92)
    gap = 20 if len(repos) <= 2 else (14 if three else 8)
    y = 144 if three else (150 if not compact else 132)
    for i, rp in enumerate(repos):
        icon, iw, fallback_desc = REPO_META.get(rp["name"], ("laptop", 54, ""))
        desc = fallback_desc if fallback_desc else html.escape(rp["description"] or "")
        rname = html.escape(rp["name"])
        dl = .35 + i * .2
        cw2 = 960 - x0
        d.add(f'<g class="rise" style="animation-delay:{dl:.2f}s">'
              f'<rect x="{x0}" y="{y}" width="{cw2}" height="{ch}" rx="16" fill="#140e2a" fill-opacity=".72" stroke="{BORDER}"/>'
              f'<rect x="{x0 + 1}" y="{y + 1}" width="150" height="2" rx="1" fill="url(#bar)"/>'
              f'<circle cx="{x0 + 52}" cy="{y + ch / 2:.0f}" r="{min(40, ch / 2 - 6):.0f}" fill="url(#hp)"/></g>')
        d.motif(icon, x0 + 52, y + ch / 2, iw if ch > 100 else iw * .8, i * .9)
        tx = x0 + 104
        if compact:
            body = (f'<text x="{tx}" y="{y + 27}" font-family="{MONO}" font-size="16" font-weight="700" fill="{WHITE}" '
                    f'filter="url(#softglow)">{rname}</text>')
            wrapped = wrap(desc, 60) if desc else []
            line1 = wrapped[0] + ("…" if len(wrapped) > 1 else "") if wrapped else ""
            if line1:
                body += f'<text x="{tx}" y="{y + 49}" font-family="{SANS}" font-size="12.5" fill="{MUTED}">{line1}</text>'
            my = y + ch - 16
        elif three:
            body = (f'<text x="{tx}" y="{y + 30}" font-family="{MONO}" font-size="17" font-weight="700" fill="{WHITE}" '
                    f'filter="url(#softglow)">{rname}</text>')
            lines = wrap(desc, 48)[:2] if desc else []
            for j, l in enumerate(lines):
                body += f'<text x="{tx}" y="{y + 54 + j * 19}" font-family="{SANS}" font-size="13.5" fill="{MUTED}">{l}</text>'
            my = y + ch - 18
        else:
            body = (f'<text x="{tx}" y="{y + 40}" font-family="{MONO}" font-size="17" font-weight="700" fill="{WHITE}" '
                    f'filter="url(#softglow)">{rname}</text>')
            lines = wrap(desc, 48)[:3 if ch > 140 else 2] if desc else []
            for j, l in enumerate(lines):
                body += f'<text x="{tx}" y="{y + 66 + j * 21}" font-family="{SANS}" font-size="14.5" fill="{MUTED}">{l}</text>'
            my = y + ch - 20
        meta, mx = "", tx
        if rp["language"]:
            lc = gh["languages"].get(rp["language"], {}).get("color") or LAV
            lang = html.escape(rp["language"])
            meta += (f'<circle cx="{mx + 5}" cy="{my - 4}" r="5" fill="{lc}"/>'
                     f'<text x="{mx + 16}" y="{my}" font-family="{SANS}" font-size="13" fill="{SOFT}">{lang}</text>')
            mx += 30 + len(rp["language"]) * 7.5
        meta += star_icon(mx + 6, my - 4.5) + f'<text x="{mx + 18}" y="{my}" font-family="{SANS}" font-size="13" fill="{SOFT}">{rp["stars"]}</text>'
        mx += 30 + len(str(rp["stars"])) * 8
        meta += fork_icon(mx + 6, my - 5) + f'<text x="{mx + 18}" y="{my}" font-family="{SANS}" font-size="13" fill="{SOFT}">{rp["forks"]}</text>'
        meta += (f'<text x="{x0 + cw2 - 18}" y="{my}" text-anchor="end" font-family="{MONO}" font-size="11" letter-spacing="1" '
                 f'fill="{MUTED}">UPDATED {fmt_day(rp["pushed"][:10]).upper()}</text>')
        d.add(f'<g class="rise" style="animation-delay:{dl + .1:.2f}s">{body}{meta}</g>')
        y += ch + gap
    border(d)
    css = (f".swing{{transform-origin:{cx}px 0px;animation:swing 6s ease-in-out infinite alternate}}"
           "@keyframes swing{from{transform:rotate(-2.4deg)}to{transform:rotate(2.4deg)}}"
           ".glowme2{animation:glowme2 4s ease-in-out infinite alternate}@keyframes glowme2{from{filter:brightness(1)}to{filter:brightness(1.25)}}")
    return d.render(f"<style>{css}</style>")


# ------------------------------------------------------------------ section headers

HEADER_MOTIFS = {"about": ("sparkle", 46), "github-stats": ("chip", 50), 
                 "neural-commits": ("neural", 88), "ai-toolkit": ("robot", 50), "connect": ("globe", 52)}


def header(key, title, seed):
    d = Doc(1000, 100, title)
    d.add(f'<rect width="{d.w}" height="{d.h}" fill="#0d1117"/>')  # GitHub dark colour: readable in light mode
    d.particles(8, seed, 140, 20, 860, 100)
    name, w = HEADER_MOTIFS[key]
    tw = len(title.replace("&amp;", "&")) * 15.5 + 60
    l, r = 500 - tw / 2, 500 + tw / 2
    d.add(f'<rect x="150" y="51" width="{l - 150:.0f}" height="1.2" fill="url(#line)"/>'
          f'<rect x="{r:.0f}" y="51" width="{850 - r:.0f}" height="1.2" fill="url(#line)"/>')
    for x0, x1, dl in ((150, l, 0), (r, 850, 3.5)):
        d.add(f'<circle cx="{x0:.0f}" cy="51.6" r="3" fill="#fff" filter="url(#glow)" class="zipx" '
              f'style="--len:{x1 - x0:.0f}px;animation-delay:-{dl}s"/>')
    d.shine(name, 80, 52, w, 6, 0)
    d.shine(name, 920, 52, w, 6, 3)
    d.twinkles([(l - 18, 34, 6), (r + 18, 70, 5)])
    d.add(f'<text class="shimmer" x="500" y="61" text-anchor="middle" font-family="{SERIF}" font-style="italic" '
          f'font-size="30" fill="{WHITE}" filter="url(#txtglow)">{title}</text>')
    css = (".zipx{animation:zipx 6s ease-in-out infinite}"
           "@keyframes zipx{0%{transform:translateX(0);opacity:0}15%{opacity:1}85%{opacity:1}100%{transform:translateX(var(--len));opacity:0}}")
    return d.render(f"<style>{css}</style>")


# ------------------------------------------------------------------ cards

def _load_gh():
    with open(os.path.join(HERE, "github_data.json")) as f:
        return json.load(f)


GH = _load_gh()   # refreshed daily by .github/scripts/github_stats.py

# icon + concise one-liner for featured repos
REPO_META = {
    "Retrolens": ("burst", 60, "Real-time hand-gesture camera filter portal built with Python, OpenCV &amp; MediaPipe."),
    "portfolio": ("globe", 58, "Editorial portfolio with layered depth, marquees &amp; interactive skill cards."),
    "PuzzleCam": ("laptop", 60, "Browser-based hand-gesture photobooth with zero backend or installation required."),
}
FEATURED = ["Retrolens", "portfolio", "PuzzleCam"]

# chart colours: validated with the dataviz palette checker against the card surface #160f28
# (lightness band, chroma, CVD and normal-vision separation across all pairs, 3:1 contrast)
SERIES = ["#9177f2", "#20aec6", "#c98d22"]
OTHER = "#6f6890"
LINE = "#a98bff"
SURF = "#160f28"


def my_repos():
    """Own, non-fork public repos (the profile repo itself is left out), most-starred then featured first."""
    rs = [r for r in GH["repos"] if not r["fork"] and r["name"].lower() != GH["login"].lower()]
    return sorted(rs, key=lambda r: (-r["stars"], -r["forks"], FEATURED.index(r["name"]) if r["name"] in FEATURED else 99, r["name"]))


def fmt_day(iso):
    import datetime as dt
    t = dt.date.fromisoformat(iso[:10])
    return f"{t.strftime('%b')} {t.day}"


def fmt_n(n):
    return f"{n / 1000:.1f}k".replace(".0k", "k") if n >= 1000 else str(n)


def star_icon(x, y, r=6.5, fill=None):
    import math
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * .45
        pts.append(f"{x + rr * math.cos(a):.1f},{y + rr * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{fill or LILAC}"/>'


def fork_icon(x, y, c=None):
    c = c or LILAC
    return (f'<g fill="none" stroke="{c}" stroke-width="1.6" stroke-linecap="round">'
            f'<circle cx="{x - 4}" cy="{y - 4}" r="2"/><circle cx="{x + 4}" cy="{y - 4}" r="2"/><circle cx="{x}" cy="{y + 5}" r="2"/>'
            f'<path d="M{x - 4} {y - 2} v1.5 q0 2.5 4 2.5 q4 0 4 -2.5 V{y - 2} M{x} {y + 2} v1"/></g>')


def wrap(text, n):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return lines + [cur]


# ------------------------------------------------------------------ github stats & graphs

def nice_max(m, ticks=4):
    m = max(m, 1)
    for step in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 5000, 10000):
        if m / step <= ticks:
            return step * -(-m // step), step
    return m, m


def panel(d, x, y, w, h, kicker, title, dl):
    d.add(f'<g class="rise" style="animation-delay:{dl:.2f}s">'
          f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{SURF}" fill-opacity=".78" stroke="{BORDER}"/>'
          f'<rect x="{x + 1}" y="{y + 1}" width="150" height="2" rx="1" fill="url(#bar)"/>'
          f'<text x="{x + 22}" y="{y + 30}" font-family="{MONO}" font-size="10.5" font-weight="700" letter-spacing="2.2" fill="{MUTED}">{kicker}</text>'
          f'<text x="{x + 22}" y="{y + 56}" font-family="{SERIF}" font-style="italic" font-size="21" fill="{WHITE}" filter="url(#softglow)">{title}</text></g>')


def line_chart(d, x, y, w, h, series, kicker, title, unit, dl):
    """Single-series line + soft area, recessive grid, the peak direct-labelled,
    the line draws itself in and a spark of light keeps travelling along it."""
    panel(d, x, y, w, h, kicker, title, dl)
    l, r, t, b = x + 46, x + w - 24, y + 78, y + h - 38
    vals = [v for _, v in series]
    top, step = nice_max(max(vals))
    n = len(series)
    X = lambda i: l + (r - l) * i / (n - 1)
    Y = lambda v: b - (b - t) * v / top
    g = []
    for k in range(0, top + 1, step):
        yy = Y(k)
        dash = "" if k == 0 else 'stroke-dasharray="2 5"'
        g.append(f'<line x1="{l}" y1="{yy:.1f}" x2="{r}" y2="{yy:.1f}" stroke="{LAV}" stroke-opacity="{.28 if k == 0 else .12}" '
                 f'{dash}/>'
                 f'<text x="{l - 10}" y="{yy + 4:.1f}" text-anchor="end" font-family="{SANS}" font-size="11" fill="{MUTED}">{k}</text>')
    for i in (0, n // 2, n - 1):
        g.append(f'<text x="{X(i):.1f}" y="{b + 22}" text-anchor="{"start" if i == 0 else "end" if i == n - 1 else "middle"}" '
                 f'font-family="{SANS}" font-size="11" fill="{MUTED}">{fmt_day(series[i][0])}</text>')
    d.add(f'<g class="rise" style="animation-delay:{dl + .1:.2f}s">{"".join(g)}</g>')
    pts = [(X(i), Y(v)) for i, (_, v) in enumerate(series)]
    path = "M" + " L".join(f"{px:.1f} {py:.1f}" for px, py in pts)
    gid, pid = d.uid("ag"), d.uid("lp")
    d.defs.append(f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{LINE}" stop-opacity=".42"/>'
                  f'<stop offset="1" stop-color="{LINE}" stop-opacity="0"/></linearGradient>')
    d.add(f'<path class="afade" style="animation-delay:{dl + 1.2:.2f}s" d="{path} L{r} {b} L{l} {b}Z" fill="url(#{gid})"/>')
    d.add(f'<path id="{pid}" class="draw" style="animation-delay:{dl + .3:.2f}s" d="{path}" pathLength="1" fill="none" '
          f'stroke="{LINE}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" filter="url(#glow)"/>')
    d.add(f'<circle class="spark" r="3.4" fill="#fff" filter="url(#glow)" '
          f'style="offset-path:path(\'{path}\');animation-delay:{dl + 1.8:.1f}s"/>')
    peak = max(range(n), key=lambda i: (vals[i], i))
    marks = ""
    for i, (px, py) in enumerate(pts):
        if vals[i] and (vals[i] != vals[i - 1] if i else True):
            marks += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{LINE}" stroke="{SURF}" stroke-width="2"/>'
    px, py = pts[peak]
    lab = f"{vals[peak]} {unit} · {fmt_day(series[peak][0])}"
    anchor = "end" if px > (l + r) / 2 else "start"
    lx = px - 10 if anchor == "end" else px + 10
    marks += (f'<circle cx="{px:.1f}" cy="{py:.1f}" r="6" fill="none" stroke="#fff" stroke-opacity=".7"/>'
              f'<text x="{lx:.1f}" y="{max(py - 10, t + 4):.1f}" text-anchor="{anchor}" font-family="{SANS}" font-size="12.5" '
              f'font-weight="600" fill="{SOFT}">{lab}</text>')
    d.add(f'<g class="rise" style="animation-delay:{dl + 1.4:.2f}s">{marks}</g>')


def donut(d, x, y, w, h, items, kicker, title, center, sub, fmt, dl):
    """Donut with a 2px surface gap between segments; each segment sweeps in, legend carries
    name + value in text ink (colour is never the only cue)."""
    import math
    panel(d, x, y, w, h, kicker, title, dl)
    if len(items) > 4:
        items = items[:3] + [("Other", sum(v for _, v in items[3:]))]
    total = sum(v for _, v in items) or 1
    cx, cy, R, sw = x + 112, y + 148, 58, 17
    C = 2 * math.pi * R
    gap = 2.2
    acc = 0.0
    segs = [f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{LAV}" stroke-opacity=".08" stroke-width="{sw}"/>']
    leg = []
    for i, (name, v) in enumerate(items):
        col = OTHER if name == "Other" else SERIES[i % len(SERIES)]
        L = max(C * v / total - gap, 1.2)
        start = acc
        acc += C * v / total
        segs.append(f'<circle class="seg" cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{col}" stroke-width="{sw}" '
                    f'stroke-dasharray="{L:.1f} {C - L:.1f}" transform="rotate({-90 + 360 * start / C:.2f} {cx} {cy})" '
                    f'style="--c:{C:.1f};animation-delay:{dl + .4 + i * .25:.2f}s"/>')
        ly = y + 102 + i * 34
        lx = x + 200
        pct = 100 * v / total
        leg.append(f'<g class="rise" style="animation-delay:{dl + .5 + i * .2:.2f}s">'
                   f'<rect x="{lx}" y="{ly - 10}" width="12" height="12" rx="3" fill="{col}"/>'
                   f'<text x="{lx + 22}" y="{ly}" font-family="{SANS}" font-size="13" fill="{SOFT}">{name}</text>'
                   f'<text x="{x + w - 24}" y="{ly}" text-anchor="end" font-family="{MONO}" font-size="12" fill="{MUTED}">'
                   f'{fmt(v)} · {pct:.0f}%</text>'
                   f'<line x1="{lx}" y1="{ly + 12}" x2="{x + w - 24}" y2="{ly + 12}" stroke="{LAV}" stroke-opacity=".14" stroke-dasharray="1 4"/></g>')
    d.add(f'<circle cx="{cx}" cy="{cy}" r="{R + 22}" fill="url(#hp)"/>')
    d.add(f'<g class="spinin" style="transform-origin:{cx}px {cy}px">{"".join(segs)}</g>')
    d.add(f'<g class="rise" style="animation-delay:{dl + .9:.2f}s"><text x="{cx}" y="{cy + 6}" text-anchor="middle" font-family="{SERIF}" '
          f'font-style="italic" font-size="26" fill="{WHITE}" filter="url(#softglow)">{center}</text>'
          f'<text x="{cx}" y="{cy + 24}" text-anchor="middle" font-family="{MONO}" font-size="9.5" letter-spacing="1.6" fill="{MUTED}">{sub}</text></g>')
    d.add("".join(leg))


def stats_card():
    import datetime as dt
    W, H = 1000, 676
    repos = my_repos()
    own = [r for r in GH["repos"] if not r["fork"]]
    stars = sum(r["stars"] for r in own)
    forks = sum(r["forks"] for r in own)
    c = GH["contributions"]
    d = Doc(W, H, f"GitHub stats for @{GH['login']}: {stars} stars, {forks} forks, {GH['followers']} followers, "
                  f"{c['total']} contributions in the last year, {len(GH['repos'])} public repos.")
    dreamy(d, 91, [(220, 140, 340, 170, 0, -8), (780, H - 140, 360, 170, 1, 8), (500, H / 2, 440, 150, 2, 0)], 12, 16)

    tiles = [("STARS", fmt_n(stars), "across my repos"), ("FORKS", fmt_n(forks), "people building on it"),
             ("FOLLOWERS", fmt_n(GH["followers"]), "on GitHub"), ("CONTRIBUTIONS", fmt_n(c["total"]), "last 12 months"),
             ("PUBLIC REPOS", str(len(GH["repos"])), f"{len(repos)} of my own projects")]
    tw, gap, x = 176, 14, 32
    for i, (lab, val, sub) in enumerate(tiles):
        tx = x + i * (tw + gap)
        d.add(f'<g class="rise" style="animation-delay:{.1 + i * .12:.2f}s">'
              f'<rect x="{tx}" y="24" width="{tw}" height="100" rx="16" fill="{SURF}" fill-opacity=".78" stroke="{BORDER}"/>'
              f'<rect x="{tx + 1}" y="25" width="80" height="2" rx="1" fill="url(#bar)"/>'
              f'<text x="{tx + 18}" y="50" font-family="{MONO}" font-size="10" font-weight="700" letter-spacing="2" fill="{MUTED}">{lab}</text>'
              f'<text class="shimmer" x="{tx + 16}" y="92" font-family="{SERIF}" font-style="italic" font-size="38" fill="{WHITE}" '
              f'filter="url(#txtglow)">{val}</text>'
              f'<text x="{tx + 18}" y="112" font-family="{SANS}" font-size="11.5" fill="{MUTED}">{sub}</text></g>')

    # last 30 days, the same window on both line charts
    days = c["days"][-30:]
    line_chart(d, 32, 140, 460, 250, days, "ACTIVITY · LAST 30 DAYS", "Contributions per day", "on", .5)
    ft = sorted(t[:10] for r in own for t in r.get("fork_times", []))
    if ft:
        cum = [[day, sum(1 for t in ft if t <= day)] for day, _ in days]
        line_chart(d, 508, 140, 460, 250, cum, "COMMUNITY · LAST 30 DAYS", "Forks of my repos, cumulative", "forks", .7)
    else:
        running, cum = 0, []
        for day, val in days:
            running += val
            cum.append([day, running])
        line_chart(d, 508, 140, 460, 250, cum, "MOMENTUM · LAST 30 DAYS", "Contributions, cumulative", "total", .7)

    langs = sorted(((n, v["bytes"]) for n, v in GH["languages"].items()), key=lambda kv: -kv[1])
    lt = sum(v for _, v in langs)
    donut(d, 32, 406, 460, 246, langs, "CODE · BY BYTES", "Languages I build in",
          f"{len(langs)}", "LANGUAGES", lambda v: f"{v / 1024:.1f} KB", .9)
    sr = [(r["name"], r["stars"]) for r in sorted(own, key=lambda r: -r["stars"]) if r["stars"]]
    if sr:
        donut(d, 508, 406, 460, 246, sr, "STARS · BY REPO", "Where the stars landed",
              fmt_n(stars), "STARS", lambda v: str(v), 1.1)
    else:
        rb = [(r["name"], r.get("bytes", 0)) for r in sorted(own, key=lambda r: -r.get("bytes", 0)) if r.get("bytes", 0)]
        donut(d, 508, 406, 460, 246, rb, "CODE · BY REPO", "Where the code lives",
              f"{len(rb)}", "REPOS", lambda v: f"{v / 1024:.0f} KB", 1.1)
    d.add(f'<text x="{W - 32}" y="{H - 8}" text-anchor="end" font-family="{MONO}" font-size="10" letter-spacing="1.4" '
          f'fill="{MUTED}" opacity=".7">LIVE FROM GITHUB · UPDATED {fmt_day(GH["fetched"]).upper()}</text>')
    border(d)
    css = (".draw{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 2.2s cubic-bezier(.3,.6,.3,1) forwards}"
           "@keyframes draw{to{stroke-dashoffset:0}}"
           ".afade{opacity:0;animation:afade 1.4s ease forwards}@keyframes afade{to{opacity:1}}"
           ".seg{animation:seg 1.1s cubic-bezier(.2,.7,.3,1) both}@keyframes seg{from{stroke-dasharray:0 var(--c)}}"
           ".spark{offset-rotate:0deg;opacity:0;animation:spark 6s linear infinite}"
           "@keyframes spark{0%{offset-distance:0%;opacity:0}8%{opacity:.95}92%{opacity:.95}100%{offset-distance:100%;opacity:0}}"
           ".spinin{animation:spinin 1.8s cubic-bezier(.2,.7,.3,1) both}@keyframes spinin{from{transform:rotate(-40deg)}}")
    return d.render(f"<style>{css}</style>")


# ------------------------------------------------------------------ divider & footer

def footer():
    d = Doc(1000, 250, "Dreamy waves of light. Stay curious.")
    dreamy(d, 7, [(500, 70, 460, 120, 0, 0), (180, 190, 280, 120, 1, -10), (840, 180, 300, 120, 2, 10)], 16, 24)
    d.shine("band", 500, 190, 1000, 9, 0, opacity=.85)
    d.shine("band", 500, 215, 1000, 11, 4, opacity=.45)
    d.twinkles([(300, 50, 8), (700, 46, 7), (120, 110, 6), (880, 100, 8)])
    d.add(f'<text class="shimmer" x="500" y="76" text-anchor="middle" font-family="{SERIF}" font-style="italic" '
          f'font-size="36" fill="{WHITE}" filter="url(#txtglow)">Stay curious.</text>')
    d.add(f'<text x="500" y="106" text-anchor="middle" font-family="{MONO}" font-size="12" letter-spacing="3" fill="{MUTED}">'
          f'THANKS FOR STOPPING BY · SEE YOU IN THE NEXT BUILD</text>')
    border(d)
    return d.render()


def divider():
    d = Doc(1000, 56, "divider")
    d.add(f'<rect width="{d.w}" height="{d.h}" fill="#0d1117"/>')
    d.add(f'<rect x="80" y="27.5" width="840" height="1" fill="url(#line)" opacity=".8"/>')
    d.add('<g transform="translate(80 28)"><circle class="zip" r="3.2" fill="#fff" filter="url(#glow)"/></g>')
    d.add('<g transform="translate(80 28)"><circle class="zip" r="2.4" fill="#fff" filter="url(#glow)" style="animation-delay:-3.5s"/></g>')
    d.motif("sparkle", 500, 28, 30, 0, float_=False)
    return d.render()


def pill_svg(w, h, label, badge=""):
    """Standalone clickable pill button SVG for GitHub README (transparent corners match #0d1117)."""
    fs = 13 if w >= 290 else 12
    ls = 0.6 if w >= 290 else 0.9
    text = f"{label}  {badge}" if badge else label
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
        f'role="img" aria-label="{label}">'
        f'<title>{label}</title>'
        f'<rect width="{w}" height="{h}" fill="#0d1117"/>'
        f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{(h - 2) / 2:.1f}" '
        f'fill="#130d22" stroke="#9d7ff0" stroke-width="1.5"/>'
        f'<text x="{w / 2:.1f}" y="{h / 2 + 4.4:.1f}" text-anchor="middle" '
        f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" '
        f'font-size="{fs}" letter-spacing="{ls}" fill="#e9defc">{text}</text>'
        f'</svg>\n'
    )


def main():
    os.makedirs(os.path.join(ASSETS, "sections"), exist_ok=True)
    os.makedirs(os.path.join(ASSETS, "pills"), exist_ok=True)
    files = {"hero.svg": hero(), "about.svg": about(), "github-stats.svg": stats_card(),
             "footer.svg": footer(), "divider.svg": divider()}
    for i, (key, title) in enumerate([("about", "About"), ("github-stats", "GitHub Stats &amp; Graphs"),
                                      ("neural-commits", "Neural Commits"), ("ai-toolkit", "AI Agents &amp; Tools"),
                                      ("connect", "Connect")]):
        files[f"sections/{key}.svg"] = header(key, title, 60 + i)
    for key, label, badge in [
        ("retrolens", "RETROLENS", "↗"),
        ("portfolio", "PORTFOLIO", "↗"),
        ("puzzlecam", "PUZZLECAM", "↗"),
        ("repos", "ALL REPOS", "↗"),
    ]:
        files[f"pills/{key}.svg"] = pill_svg(230, 44, label, badge)
    for key, label in [
        ("instagram", "INSTAGRAM · @oreo._.viru"),
        ("linkedin", "LINKEDIN · in/viraj-salunkhe"),
        ("email", "EMAIL · oreoviru2008@gmail.com"),
    ]:
        files[f"pills/{key}.svg"] = pill_svg(310, 48, label)
    for fn, data in files.items():
        with open(os.path.join(ASSETS, fn), "w") as f:
            f.write(data)
        print(f"{fn:28s} {len(data) / 1024:7.1f} KB")


if __name__ == "__main__":
    main()
