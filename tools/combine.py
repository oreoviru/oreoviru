"""Stack every section image into ONE seamless SVG (assets/profile.svg) on #0d1117.
Run after build.py and the neural_commits / toolkit_card scripts:  python3 tools/combine.py
Each section keeps its own look; it is embedded as a nested image, so nothing is redrawn."""
import base64, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "assets")
W, GAP, BG = 1000, 14, "#0d1117"


def load(name):
    return open(os.path.join(A, name), "rb").read()


def size(raw):
    m = re.search(rb'viewBox="0 0 ([\d.]+) ([\d.]+)"', raw)
    return float(m.group(1)), float(m.group(2))


def scope(raw, p):
    """Return the inner markup of an SVG with ids, classes and keyframe names prefixed by p."""
    t = raw.decode()
    t = re.sub(r"^<svg[^>]*>", "", t.strip(), count=1, flags=re.S)
    t = re.sub(r"</svg>\s*$", "", t)
    t = re.sub(r"<title>.*?</title>", "", t, count=1, flags=re.S)
    ids = set(re.findall(r'\bid="([^"]+)"', t))
    t = re.sub(r'\bid="([^"]+)"', lambda m: f'id="{p}{m.group(1)}"', t)
    t = re.sub(r'url\(#([^)]+)\)', lambda m: f'url(#{p}{m.group(1)})' if m.group(1) in ids else m.group(0), t)
    t = re.sub(r'((?:xlink:)?href)="#([^"]+)"', lambda m: f'{m.group(1)}="#{p}{m.group(2)}"' if m.group(2) in ids else m.group(0), t)
    t = re.sub(r'\bclass="([^"]*)"', lambda m: 'class="' + " ".join(p + c for c in m.group(1).split()) + '"', t)
    css = " ".join(re.findall(r"<style[^>]*>(.*?)</style>", t, flags=re.S))
    kf = set(re.findall(r"@keyframes\s+([\w-]+)", css))

    def fix_css(c):
        c = re.sub(r"\.(?=[A-Za-z_])([\w-]+)", lambda m: "." + p + m.group(1), c)
        for k in sorted(kf, key=len, reverse=True):
            c = re.sub(r"(?<![\w-])" + re.escape(k) + r"(?![\w-])", p + k, c)
        return c

    t = re.sub(r"(<style[^>]*>)(.*?)(</style>)", lambda m: m.group(1) + fix_css(m.group(2)) + m.group(3), t, flags=re.S)

    def fix_attr(m):
        v = m.group(1)
        for k in sorted(kf, key=len, reverse=True):
            v = re.sub(r"(animation(?:-name)?:\s*)" + re.escape(k) + r"(?![\w-])", lambda mm: mm.group(1) + p + k, v)
        return 'style="' + v + '"'

    return re.sub(r'style="([^"]*)"', fix_attr, t)


def main():
    order = ["hero.svg", "sections/about.svg", "about.svg", "divider.svg", "sections/github-stats.svg",
             "github-stats.svg", "divider.svg", "sections/neural-commits.svg", "neural-commits.svg", "divider.svg",
             "sections/ai-toolkit.svg", "toolkit.svg", "sections/connect.svg", "@connect", "footer.svg"]
    body, y = [], 0.0
    for i, n in enumerate(order):
        if n == "@connect":
            h = 90
            pills = [
                (36, 298, "https://www.instagram.com/oreo._.viru/", "INSTAGRAM · @oreo._.viru"),
                (351, 298, "https://www.linkedin.com/in/viraj-salunkhe/", "LINKEDIN · in/viraj-salunkhe"),
                (666, 298, "mailto:oreoviru2008@gmail.com", "EMAIL · oreoviru2008@gmail.com"),
            ]
            items = "".join(
                f'<a href="{href}" target="_blank" rel="noopener noreferrer">'
                f'<rect x="{px}" y="22" width="{pw}" height="46" rx="23" fill="#130d22" '
                f'stroke="#9d7ff0" stroke-width="1.5"/>'
                f'<text x="{px + pw / 2:.1f}" y="49.5" text-anchor="middle" '
                f'font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12.5" letter-spacing="0.4" '
                f'fill="#e9defc">{label}</text></a>'
                for px, pw, href, label in pills
            )
            body.append(f'<g transform="translate(0 {y:.1f})">{items}</g>')
        else:
            raw = load(n)
            w, h0 = size(raw)
            h = h0 * W / w
            body.append(f'<svg x="0" y="{y:.1f}" width="{W}" height="{h:.1f}" viewBox="0 0 {w:g} {h0:g}">{scope(raw, f"s{i}_")}</svg>')
        y += h + GAP
    H = y - GAP
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H:.0f}" '
           f'width="{W}" height="{H:.0f}" role="img" aria-label="Viraj Salunkhe (@oreoviru), Full-Stack Developer exploring AI/ML, Rishihood University. '
           f'About, GitHub stats and graphs, neural commits, AI agents and tools, connect on Instagram @oreo._.viru, LinkedIn in/viraj-salunkhe, Email oreoviru2008@gmail.com.">'
           f'<title>Viraj Salunkhe · @oreoviru</title>'
           f'<rect width="{W}" height="{H:.0f}" fill="{BG}"/>{"".join(body)}</svg>\n')
    open(os.path.join(A, "profile.svg"), "w").write(svg)
    print(f"profile.svg {len(svg)/1024/1024:.2f} MB, {W}x{H:.0f}")


if __name__ == "__main__":
    main()
