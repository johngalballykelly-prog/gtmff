"""Explore alternative logo directions (fast, sharp, dynamic) for John to choose from.

Run from the site folder:
  uv run --no-project --with fonttools --with uharfbuzz --with resvg-py build/logo_options.py

Writes SVGs to build/options/ (not committed) and a comparison sheet build/options.html.
Every typeface is SIL Open Font License, downloaded on first run into build/fonts/.
"""
import io
import math
import subprocess
import sys
import urllib.parse
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from logo import gear_d, circle_d, mark_paths, svg_doc  # noqa: E402  (shared gear geometry)

SITE = Path(__file__).resolve().parent.parent
FONTS = SITE / "build" / "fonts"
OUT = SITE / "build" / "options"
GF = "https://github.com/google/fonts/raw/main/ofl/"

INK, WHITE = "#0C1F17", "#FFFFFF"
BRASS, BRASS_HI, BRASS_INK = "#D39A3A", "#E7B75E", "#A06A16"
GREEN, GREEN_DARK_BG, SAGE = "#2A5C40", "#3F7A57", "#9FC2AB"
EM = 100.0


def font(path, axes):
    local = FONTS / Path(path).name
    if not local.exists():
        FONTS.mkdir(parents=True, exist_ok=True)
        subprocess.run(["curl", "-fsSL", "-o", str(local), GF + urllib.parse.quote(path)], check=True)
    f = TTFont(local)
    if "fvar" in f:
        f = instancer.instantiateVariableFont(f, axes)
    buf = io.BytesIO(); f.save(buf); data = buf.getvalue()
    f = TTFont(io.BytesIO(data))
    return {"tt": f, "data": data, "upm": f["head"].unitsPerEm, "cap": f["OS/2"].sCapHeight, "xh": f["OS/2"].sxHeight}


def run(fd, text, x0, baseline, size=EM, track=0.0):
    """Shape and outline text. track = extra letter spacing in em. Returns (d, advance)."""
    hfont = hb.Font(hb.Face(fd["data"]))
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    hb.shape(hfont, buf, {"kern": True})
    s = size / fd["upm"]
    order, gs = fd["tt"].getGlyphOrder(), fd["tt"].getGlyphSet()
    pen = SVGPathPen(gs)
    x = x0
    infos = list(zip(buf.glyph_infos, buf.glyph_positions))
    for i, (info, pos) in enumerate(infos):
        gs[order[info.codepoint]].draw(TransformPen(pen, (s, 0, 0, -s, x + pos.x_offset * s, baseline - pos.y_offset * s)))
        x += pos.x_advance * s + (track * size if i < len(infos) - 1 else 0)
    return pen.getCommands(), x - x0


def cap(fd, size=EM):
    return fd["cap"] / fd["upm"] * size


# ---------------- gear variants ----------------
def solid_mark(ox, oy, size, brass, green):
    """Bold, flat gears: chunkier teeth, no spoke windows (Precision)."""
    k = size / 64.0
    small = gear_d(ox + 46.5 * k, oy + 17.5 * k, 9, 11.6 * k, 4.4 * k)
    big = gear_d(ox + 25.0 * k, oy + 39.0 * k, 12, 21.0 * k, 7.6 * k)
    return f'<path d="{small}" fill="{green}" fill-rule="evenodd"/><path d="{big}" fill="{brass}" fill-rule="evenodd"/>'


def speed_mark(ox, oy, size, brass, green, lines):
    """The standard mark, slanted forward, with three speed lines trailing left (Velocity)."""
    k = size / 64.0
    cx, cy = ox + 32 * k, oy + 32 * k
    trail = ""
    for i, (yy, ln) in enumerate(((30, 16), (39, 24), (48, 13))):
        y = oy + yy * k
        x1 = ox - 4 * k
        trail += f'<rect x="{x1 - ln * k:.2f}" y="{y - 1.9 * k:.2f}" width="{ln * k:.2f}" height="{3.8 * k:.2f}" rx="{1.9 * k:.2f}" fill="{lines}"/>'
    return (f'<g transform="translate({cx:.2f} {cy:.2f}) skewX(-12) translate({-cx:.2f} {-cy:.2f})">'
            f'{trail}{mark_paths(ox, oy, size, brass, green)}</g>')


def orbit_mark(ox, oy, size, brass, green, arc):
    """The standard mark with a motion arc sweeping around it (Momentum)."""
    k = size / 64.0
    cx, cy, r = ox + 30 * k, oy + 34 * k, 33 * k
    a0, a1 = math.radians(115), math.radians(205)
    p0 = (cx + r * math.cos(a0), cy + r * math.sin(a0))
    p1 = (cx + r * math.cos(a1), cy + r * math.sin(a1))
    w = 4.2 * k
    # arrowhead at the trailing end pointing clockwise (upward on the left side)
    tip = (cx + r * math.cos(a1 + 0.22), cy + r * math.sin(a1 + 0.22))
    ox1 = (cx + (r + 5.5 * k) * math.cos(a1), cy + (r + 5.5 * k) * math.sin(a1))
    ox2 = (cx + (r - 5.5 * k) * math.cos(a1), cy + (r - 5.5 * k) * math.sin(a1))
    return (f'<path d="M{p0[0]:.2f} {p0[1]:.2f} A{r:.2f} {r:.2f} 0 0 1 {p1[0]:.2f} {p1[1]:.2f}" fill="none" '
            f'stroke="{arc}" stroke-width="{w:.2f}" stroke-linecap="round"/>'
            f'<path d="M{ox1[0]:.2f} {ox1[1]:.2f} L{tip[0]:.2f} {tip[1]:.2f} L{ox2[0]:.2f} {ox2[1]:.2f} Z" fill="{arc}"/>'
            + mark_paths(ox, oy, size, brass, green))


# ---------------- directions ----------------
def velocity(theme):
    """Archivo Expanded, black italic: wide, heavy, leaning forward."""
    strong, accent, brass, green, lines = theme
    bold = font("archivo/Archivo-Italic[wdth,wght].ttf", {"wdth": 125, "wght": 850})
    light = font("archivo/Archivo-Italic[wdth,wght].ttf", {"wdth": 125, "wght": 500})
    c = cap(bold)
    size, pad = c * 1.9, 6
    base = pad + size / 2 + c / 2
    lead = size * 0.62
    mark = speed_mark(pad + lead, base - c / 2 - size / 2, size, brass, green, lines)
    x = pad + lead + size + c * 0.38
    d1, w1 = run(bold, "GTM", x, base, track=-0.01)
    d2, w2 = run(light, "for founders", x + w1 + c * 0.32, base, size=EM * 0.62)
    w = x + w1 + c * 0.32 + w2 + pad
    h = base + EM * 0.08 + pad
    body = mark + f'<path d="{d1}" fill="{strong}"/><path d="{d2}" fill="{accent}"/>'
    return svg_doc(w, h, body)


def precision(theme):
    """Space Grotesk: technical, sharp terminals, engineered."""
    strong, accent, brass, green, _ = theme
    bold = font("spacegrotesk/SpaceGrotesk[wght].ttf", {"wght": 700})
    med = font("spacegrotesk/SpaceGrotesk[wght].ttf", {"wght": 500})
    c = cap(bold)
    size, pad = c * 1.75, 6
    base = pad + size / 2 + c / 2
    mark = solid_mark(pad, base - c / 2 - size / 2, size, brass, green)
    x = pad + size + c * 0.42
    d1, w1 = run(bold, "GTM", x, base, track=-0.02)
    d2, w2 = run(med, "for", x + w1 + c * 0.30, base, track=-0.01)
    d3, w3 = run(bold, "Founders", x + w1 + c * 0.30 + w2 + c * 0.30, base, track=-0.02)
    w = x + w1 + w2 + w3 + c * 0.6 + pad
    h = base + EM * 0.2 + pad
    body = mark + f'<path d="{d1}" fill="{strong}"/><path d="{d2}" fill="{accent}"/><path d="{d3}" fill="{strong}"/>'
    return svg_doc(w, h, body)


def monogram(theme):
    """Inter Tight ExtraBold 'GTM', a rule, and FOR / FOUNDERS stacked in spaced capitals."""
    strong, accent, brass, green, _ = theme
    heavy = font("intertight/InterTight[wght].ttf", {"wght": 800})
    semi = font("intertight/InterTight[wght].ttf", {"wght": 600})
    c = cap(heavy)
    size, pad = c * 1.85, 6
    base = pad + size / 2 + c / 2
    mark = mark_paths(pad, base - c / 2 - size / 2, size, brass, green)
    x = pad + size + c * 0.38
    d1, w1 = run(heavy, "GTM", x, base, track=-0.035)
    rx = x + w1 + c * 0.30
    small = EM * 0.40
    sc = cap(semi, small)
    gap = (c - 2 * sc) / 1.0
    d2, w2 = run(semi, "FOR", rx + c * 0.28, base - c + sc, size=small, track=0.16)
    d3, w3 = run(semi, "FOUNDERS", rx + c * 0.28, base, size=small, track=0.16)
    rule = f'<rect x="{rx:.2f}" y="{base - c:.2f}" width="{c * 0.06:.2f}" height="{c:.2f}" fill="{brass}"/>'
    w = rx + c * 0.28 + max(w2, w3) + pad
    h = base + pad + 2
    body = mark + f'<path d="{d1}" fill="{strong}"/>' + rule + f'<path d="{d2}" fill="{accent}"/><path d="{d3}" fill="{strong}"/>'
    return svg_doc(w, h, body)


def momentum(theme):
    """Unbounded: wide geometric lowercase."""
    strong, accent, brass, green, lines = theme
    bold = font("unbounded/Unbounded[wght].ttf", {"wght": 700})
    reg = font("unbounded/Unbounded[wght].ttf", {"wght": 400})
    xh = bold["xh"] / bold["upm"] * EM
    size, pad = xh * 2.7, 6
    base = pad + size * 0.5 + xh / 2
    mark = mark_paths(pad, base - xh / 2 - size / 2, size, brass, green)
    x = pad + size + xh * 0.4
    d1, w1 = run(bold, "gtm", x, base, track=-0.02)
    d2, w2 = run(reg, "for", x + w1 + xh * 0.42, base, track=-0.02)
    d3, w3 = run(bold, "founders", x + w1 + w2 + xh * 0.84, base, track=-0.02)
    w = x + w1 + w2 + w3 + xh * 0.84 + pad
    h = max(base + EM * 0.08, pad + size) + pad
    body = mark + f'<path d="{d1}" fill="{strong}"/><path d="{d2}" fill="{accent}"/><path d="{d3}" fill="{strong}"/>'
    return svg_doc(w, h, body)


DIRECTIONS = [
    ("velocity", "1 · Velocity", "Archivo Expanded, black italic. Wide, heavy and leaning forward, with speed lines trailing the gears. The most kinetic option.", velocity),
    ("precision", "2 · Precision", "Space Grotesk. Technical and engineered, with sharp terminals and bold, solid gears. Reads like a product company.", precision),
    ("monogram", "3 · Monogram", "Inter Tight ExtraBold. A tight, heavy GTM, a brass rule, and FOR / FOUNDERS in spaced capitals. Crisp and enterprise-ready.", monogram),
    ("momentum", "4 · Momentum", "Unbounded, lowercase. Wide, rounded and geometric. Friendly and fast; the most startup-native of the four.", momentum),
]
LIGHT = (INK, BRASS_INK, BRASS, GREEN, GREEN)
DARK = (WHITE, BRASS_HI, BRASS, GREEN_DARK_BG, SAGE)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for slug, title, blurb, fn in DIRECTIONS:
        for v, theme in (("light", LIGHT), ("dark", DARK)):
            (OUT / f"{slug}-{v}.svg").write_text(fn(theme))
        rows.append(f'''<section><div class="head"><h2>{title}</h2><p>{blurb}</p></div>
<div class="pair"><div class="light"><img src="options/{slug}-light.svg" class="big"></div>
<div class="dark"><img src="options/{slug}-dark.svg" class="big"></div></div>
<div class="pair small"><div class="light sig">John Kelly · Founder and Principal<br><img src="options/{slug}-light.svg" style="height:40px;margin-top:8px"></div>
<div class="dark nav"><img src="options/{slug}-dark.svg" style="height:34px"><span>The System&nbsp;&nbsp; Services&nbsp;&nbsp; GTM Engineering&nbsp;&nbsp; About</span></div></div></section>''')
    current = '''<section class="current"><div class="head"><h2>Current · for reference</h2><p>Source Serif 4. Classic, editorial.</p></div>
<div class="pair"><div class="light"><img src="../brand/gtmff-logo-light-bg.svg" class="big"></div><div class="dark"><img src="../brand/gtmff-logo-dark-bg.svg" class="big"></div></div></section>'''
    (SITE / "build" / "options.html").write_text(f'''<!doctype html><meta charset="utf-8"><title>GTM for Founders · logo directions</title>
<style>body{{margin:0;background:#e9ece9;font:15px -apple-system,BlinkMacSystemFont,sans-serif;color:#1b2621}}
section{{margin:0 0 28px;background:#fff}}.head{{padding:20px 28px 6px}}h2{{margin:0;font-size:20px}}.head p{{margin:6px 0 0;color:#56665d;max-width:70ch}}
.pair{{display:grid;grid-template-columns:1fr 1fr}}.pair>div{{padding:30px 28px;display:flex;align-items:center;min-height:120px}}
.light{{background:#fff}}.dark{{background:#0c1f17;color:#c6d8cc}}.big{{height:84px;max-width:100%}}
.small>div{{min-height:70px;padding:18px 28px}}.sig{{display:block!important;font:13px Arial,sans-serif;color:#333}}.nav{{justify-content:space-between;gap:20px;font-size:13px}}
.current{{opacity:.75}}</style>
<h1 style="margin:0;padding:24px 28px;font-size:24px">Logo directions</h1>{"".join(rows)}{current}''')
    print("\n".join(sorted(p.name for p in OUT.iterdir())))


if __name__ == "__main__":
    main()
