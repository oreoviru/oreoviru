"""Generate assets/neural-commits.svg from tools/github_data.json.

Uses only the Python standard library.
Run:  python3 tools/neural_commits.py
"""
import datetime as dt
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(HERE, "github_data.json")
OUT = os.path.join(ROOT, "assets", "neural-commits.svg")


def level(c):
    if c == 0:
        return "l0"
    if c <= 2:
        return "l1"
    if c <= 5:
        return "l2"
    if c <= 15:
        return "l3"
    return "l4"


def main():
    with open(DATA, encoding="utf-8") as f:
        data = json.load(f)

    login = data["login"].upper()
    days = data["contributions"]["days"]
    total = data["contributions"]["total"]
    active = sum(1 for _, c in days if c > 0)
    peak = max((c for _, c in days), default=0)

    best = cur = 0
    for _, c in days:
        if c > 0:
            cur += 1
            best = max(best, cur)
        else:
            cur = 0

    # Align to Sunday-start weeks (pad leading blanks if GitHub starts mid-week)
    start_date = dt.date.fromisoformat(days[0][0])
    pad_front = (start_date.weekday() + 1) % 7  # Monday=0..Sunday=6 -> Sunday=0
    padded = ([("", 0)] * pad_front) + list(days)
    weeks = [padded[i:i + 7] for i in range(0, len(padded), 7)]
    ncols = len(weeks)

    x0, y0, cell, step = 36.0, 144.0, 10.8, 13.8
    grid_w = max((ncols - 1) * step + cell, 10.8)
    # Keep beam width aligned neatly with the original 53-week layout (728px)
    grid_clip_w = 728.0 if ncols == 53 else grid_w

    cells_svg = []
    syn_pts = []
    for ci, wk in enumerate(weeks):
        dl = round(ci * 6.0 / max(ncols - 1, 1), 2)
        x = x0 + ci * step
        for ri, (day, cnt) in enumerate(wk):
            if not day:
                continue
            y = y0 + ri * step
            lv = level(cnt)
            cells_svg.append(
                f'<rect class="c {lv}" x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" '
                f'rx="2" fill="#2f2550" style="animation-delay:{dl:.2f}s"><title>{day}: {cnt}</title></rect>'
            )
            if cnt >= 4:
                syn_pts.append((x + cell / 2, y + cell / 2, cnt))

    # Keep up to 14 strongest recent active hubs in chronological order
    if len(syn_pts) > 14:
        top = sorted(range(len(syn_pts)), key=lambda i: (-syn_pts[i][2], -i))[:14]
        syn_pts = [syn_pts[i] for i in sorted(top)]

    syn_path = ""
    nodes_svg = ""
    if len(syn_pts) >= 2:
        d_str = "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py, _ in syn_pts)
        syn_path = f'<path class="syn" d="{d_str}"/>\n'
        nodes_svg = (
            "\n".join(
                f'<circle class="node" cx="{px:.1f}" cy="{py:.1f}" r="2.5" opacity="0"/>'
                for px, py, _ in syn_pts
            )
            + "\n"
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="320" viewBox="0 0 800 320" role="img" aria-label="Neural Commits: an AI model training on {total} GitHub contributions">
<style>
    .k {{ font: 700 11px 'SFMono-Regular', Consolas, 'Liberation Mono', monospace; letter-spacing: 2px; fill: #b99cff; }}
    .h {{ font: 700 22px -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif; fill: #fbf8ff; }}
    .b {{ font: 400 14px -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif; fill: #b8acd6; }}
    .m {{ font: 600 11px 'SFMono-Regular', Consolas, 'Liberation Mono', monospace; letter-spacing: 1px; fill: #8a80aa; }}
    .ok {{ fill: #f0c8ff; }}
    .ibox {{ fill: #1f1640; stroke: #3b2c6e; }}
    .ico {{ fill: none; stroke: #c9b2ff; stroke-width: 1.6; stroke-linecap: round; }}
    .c {{ animation: 10.0s linear infinite both; }}
    .beam {{ animation: beam 10.0s linear infinite; }}
    .bar {{ transform-box: fill-box; transform-origin: left; animation: bar 10.0s linear infinite; }}
    .syn {{ stroke: #c9b2ff; stroke-width: 1; fill: none; stroke-dasharray: 1400; animation: syn 10.0s ease-out infinite; }}
    .node {{ fill: #c9b2ff; animation: node 10.0s ease-out infinite; }}
    .done {{ animation: done 10.0s linear infinite; }}
    .run {{ animation: run 10.0s linear infinite; }}
    .pulse {{ animation: pulse 2.4s ease-in-out infinite; }}
    @keyframes pulse {{ 0%,100% {{ opacity: .35; }} 50% {{ opacity: 1; }} }}
    @keyframes beam {{ 0% {{ transform: translateX(0); opacity: 1; }} 60% {{ transform: translateX({grid_clip_w:.1f}px); opacity: 1; }}
                      60.1%,100% {{ opacity: 0; transform: translateX({grid_clip_w:.1f}px); }} }}
    @keyframes bar {{ 0% {{ transform: scaleX(0); }} 60%,85% {{ transform: scaleX(1); }} 100% {{ transform: scaleX(0); }} }}
    @keyframes syn {{ 0%,60% {{ stroke-dashoffset: 1400; opacity: 0; }} 61% {{ opacity: .6; }}
                     78% {{ stroke-dashoffset: 0; opacity: .6; }} 85%,100% {{ stroke-dashoffset: 0; opacity: 0; }} }}
    @keyframes node {{ 0%,60% {{ opacity: 0; }} 66% {{ opacity: 1; }} 72%,82% {{ opacity: .85; }} 85%,100% {{ opacity: 0; }} }}
    @keyframes run  {{ 0%,59.9% {{ opacity: 1; }} 60%,100% {{ opacity: 0; }} }}
    @keyframes done {{ 0%,59.9% {{ opacity: 0; }} 60%,85% {{ opacity: 1; }} 100% {{ opacity: 0; }} }}
    @keyframes l0 {{ 0% {{ fill: #2f2550; }} 2.5% {{ fill: #3a3058; }} 6.25%,85% {{ fill: #2f2550; }} 100% {{ fill: #2f2550; }} }} .l0 {{ animation-name: l0; }}@keyframes l1 {{ 0% {{ fill: #2f2550; }} 2.5% {{ fill: #FFFFFF; }} 6.25%,85% {{ fill: #3b2c6e; }} 100% {{ fill: #2f2550; }} }} .l1 {{ animation-name: l1; }}@keyframes l2 {{ 0% {{ fill: #2f2550; }} 2.5% {{ fill: #FFFFFF; }} 6.25%,85% {{ fill: #6a4fc0; }} 100% {{ fill: #2f2550; }} }} .l2 {{ animation-name: l2; }}@keyframes l3 {{ 0% {{ fill: #2f2550; }} 2.5% {{ fill: #FFFFFF; }} 6.25%,85% {{ fill: #b99cff; }} 100% {{ fill: #2f2550; }} }} .l3 {{ animation-name: l3; }}@keyframes l4 {{ 0% {{ fill: #2f2550; }} 2.5% {{ fill: #FFFFFF; }} 6.25%,85% {{ fill: #f0c8ff; }} 100% {{ fill: #2f2550; }} }} .l4 {{ animation-name: l4; }}</style>
<defs><linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="#b99cff"/><stop offset="1" stop-color="#b99cff" stop-opacity="0"/></linearGradient><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#c9b2ff" stop-opacity="0"/><stop offset=".8" stop-color="#c9b2ff" stop-opacity=".35"/><stop offset="1" stop-color="#ece4ff" stop-opacity=".9"/></linearGradient><clipPath id="grid"><rect x="36" y="0" width="{grid_clip_w:.1f}" height="320"/></clipPath></defs>
<rect x="8" y="8" width="784" height="304" rx="12" fill="#130d22" stroke="#2f2550"/>
<rect x="9" y="9" width="260" height="2" rx="1" fill="url(#bar)"/>
<g transform="translate(36,28)"><rect class="ibox" width="40" height="40" rx="10"/><circle cx="12" cy="13" r="2.4" fill="#c9b2ff"/><circle cx="28" cy="13" r="2.4" fill="#c9b2ff"/><circle class="pulse" cx="20" cy="27" r="2.8" fill="#f0c8ff"/><path class="ico" d="M12 13 L20 27 L28 13 M12 13 H28"/></g>
<text x="92" y="44" class="k">MODEL.TRAIN(COMMITS=@{login})</text>
<text x="92" y="66" class="h">Neural Commits</text>
<text x="764" y="44" class="m" text-anchor="end">{ncols} WEEKS · {total} TOKENS</text>
<text x="36" y="102" class="b">An AI model training on my GitHub activity: an attention beam reads every day, busy days</text>
<text x="36" y="122" class="b">light up, and my biggest days wire together like neurons. Refreshed daily.</text>
{chr(10).join(cells_svg)}
{syn_path}{nodes_svg}<g clip-path="url(#grid)"><g class="beam"><rect x="6" y="138" width="32" height="105.5" fill="url(#g)"/><rect x="37" y="138" width="1.5" height="105.5" fill="#ece4ff"/></g></g>
<rect x="36" y="259.5" width="{grid_clip_w:.1f}" height="4" rx="2" fill="#2f2550"/>
<rect class="bar" x="36" y="259.5" width="{grid_clip_w:.1f}" height="4" rx="2" fill="#b99cff"/>
<text x="36" y="285.5" class="m run">TRAINING… READING {active} ACTIVE DAYS</text>
<text x="36" y="285.5" class="m done"><tspan class="ok">✓ TRAINED</tspan> · BEST STREAK {best} DAYS · PEAK {peak} IN A DAY</text>
<text x="764" y="285.5" class="m" text-anchor="end">LOSS ↓  CURIOSITY ↑</text>
</svg>
"""
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Updated {OUT}: {len(svg)} bytes, {total} tokens, {active} active days, best={best}, peak={peak}, hubs={len(syn_pts)}")


if __name__ == "__main__":
    main()
