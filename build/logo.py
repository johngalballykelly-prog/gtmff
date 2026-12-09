"""Build the GTM for Founders logo files into ../brand/ (SVG with outlined text, plus PNGs),
the site favicon and touch icon, and the site's heading web font.

Run from the site folder:
  uv run --no-project --with fonttools --with brotli --with uharfbuzz --with resvg-py build/logo.py

The logo is the "Monogram" direction: the clockwork mark (a brass gear layered over a smaller
green one, as in the Revenue Operating System diagram), a heavy "GTM", a brass rule, and
FOR / FOUNDERS stacked in spaced capitals. The typeface is Inter Tight (SIL Open Font License),
downloaded on first run into build/fonts/ (not committed). Logo text is converted to outlines,
so the logo files need no fonts to display. The same typeface is subset into
assets/fonts/inter-tight.woff2 for the site's headings.
"""
import io
import math
import subprocess
import urllib.parse
from pathlib import Path

import resvg_py
import uharfbuzz as hb
from fontTools import subset
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

SITE = Path(__file__).resolve().parent.parent
OUT = SITE / "brand"
FONTS = SITE / "build" / "fonts"
GF = "https://github.com/google/fonts/raw/main/ofl/"
INTER = "intertight/InterTight[wght].ttf"

# Site palette (styles.css)
INK = "#0C1F17"       # deep money green
BRASS = "#D39A3A"
BRASS_HI = "#E7B75E"
BRASS_INK = "#A06A16"  # brass dark enough to read on white
GEAR_GREEN = "#2A5C40"
GEAR_GREEN_DARK_BG = "#3F7A57"
WHITE = "#FFFFFF"

EM = 100.0  # font size in SVG units


# ---------- type ----------
def fetch(path):
    FONTS.mkdir(parents=True, exist_ok=True)
    family = Path(path).parent.name
    for remote, name in ((path, Path(path).name), (f"{family}/OFL.txt", f"{family}-OFL.txt")):
        local = FONTS / name
        if not local.exists():
            subprocess.run(["curl", "-fsSL", "-o", str(local), GF + urllib.parse.quote(remote)], check=True)
    return FONTS / Path(path).name


def load_font(path, wght):
    font = instancer.instantiateVariableFont(TTFont(fetch(path)), {"wght": wght})
    buf = io.BytesIO()
    font.save(buf)
    data = buf.getvalue()
    tt = TTFont(io.BytesIO(data))
    return {"tt": tt, "data": data, "upm": tt["head"].unitsPerEm, "cap": tt["OS/2"].sCapHeight}


HEAVY = load_font(INTER, 800)
SEMI = load_font(INTER, 600)


def run(fd, text, x0, baseline, size=EM, track=0.0):
    """Shape text with HarfBuzz (kerning) and outline it. track = extra letter spacing in em.
    Returns (path d, advance)."""
    hfont = hb.Font(hb.Face(fd["data"]))
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hfont, buf, {"kern": True})
    s = size / fd["upm"]
    order, gs = fd["tt"].getGlyphOrder(), fd["tt"].getGlyphSet()
    pen = SVGPathPen(gs)
    x = x0
    glyphs = list(zip(buf.glyph_infos, buf.glyph_positions))
    for i, (info, pos) in enumerate(glyphs):
        gs[order[info.codepoint]].draw(TransformPen(pen, (s, 0, 0, -s, x + pos.x_offset * s, baseline - pos.y_offset * s)))
        x += pos.x_advance * s + (track * size if i < len(glyphs) - 1 else 0)
    return pen.getCommands(), x - x0


CAP = HEAVY["cap"] / HEAVY["upm"] * EM
SMALL = EM * 0.40
SMALL_CAP = SEMI["cap"] / SEMI["upm"] * SMALL


def wordmark(x0, baseline, strong, accent, brass):
    """GTM | FOR / FOUNDERS, with the baseline at the bottom of GTM. Returns (svg, width)."""
    d1, w1 = run(HEAVY, "GTM", x0, baseline, track=-0.035)
    rx = x0 + w1 + CAP * 0.30
    tx = rx + CAP * 0.28
    d2, w2 = run(SEMI, "FOR", tx, baseline - CAP + SMALL_CAP, size=SMALL, track=0.16)
    d3, w3 = run(SEMI, "FOUNDERS", tx, baseline, size=SMALL, track=0.16)
    rule = f'<rect x="{rx:.2f}" y="{baseline - CAP:.2f}" width="{CAP * 0.06:.2f}" height="{CAP:.2f}" fill="{brass}"/>'
    svg = (f'<path d="{d1}" fill="{strong}"/>{rule}'
           f'<path d="{d2}" fill="{accent}"/><path d="{d3}" fill="{strong}"/>')
    return svg, tx + max(w2, w3) - x0


# ---------- mark ----------
def gear_d(cx, cy, n, r, hole, windows=0):
    """Gear outline (pitch radius r, n teeth) with a center hole and optional spoke windows."""
    m = 2 * r / n
    ro, rr = r + m * 0.85, r - m * 0.95
    pitch = 2 * math.pi / n
    pts = []
    for k in range(n):
        a = k * pitch - math.pi / 2
        for frac, rad in ((-0.29, rr), (-0.15, ro), (0.15, ro), (0.29, rr)):
            th = a + frac * pitch
            pts.append((cx + rad * math.cos(th), cy + rad * math.sin(th)))
    d = "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in pts) + " Z"
    d += circle_d(cx, cy, hole)
    if windows:
        wi, wo = hole + r * 0.16, rr - r * 0.17
        spoke = r * 0.17
        for k in range(windows):
            a0 = 2 * math.pi * k / windows - math.pi / 2
            a1 = 2 * math.pi * (k + 1) / windows - math.pi / 2
            gi, go = spoke / 2 / wi, spoke / 2 / wo
            p = lambda rad, th: f"{cx + rad * math.cos(th):.2f} {cy + rad * math.sin(th):.2f}"
            d += (f" M{p(wo, a0 + go)} A{wo:.2f} {wo:.2f} 0 0 1 {p(wo, a1 - go)}"
                  f" L{p(wi, a1 - gi)} A{wi:.2f} {wi:.2f} 0 0 0 {p(wi, a0 + gi)} Z")
    return d


def circle_d(cx, cy, r):
    return f" M{cx + r:.2f} {cy:.2f} A{r:.2f} {r:.2f} 0 1 0 {cx - r:.2f} {cy:.2f} A{r:.2f} {r:.2f} 0 1 0 {cx + r:.2f} {cy:.2f} Z"


def mark_paths(ox, oy, size, brass, green, windows=5):
    """The mark in a size x size box at (ox, oy): green gear behind, brass gear in front."""
    k = size / 64.0
    small = gear_d(ox + 46.0 * k, oy + 18.0 * k, 12, 11.4 * k, 3.9 * k)
    hole = 5.6 if windows else 7.2   # simple version (favicons): bigger hole, no spoke windows
    big = gear_d(ox + 25.0 * k, oy + 39.0 * k, 18, 20.4 * k, hole * k, windows=windows)
    return (f'<path d="{small}" fill="{green}" fill-rule="evenodd"/>'
            f'<path d="{big}" fill="{brass}" fill-rule="evenodd"/>')


# ---------- lockups ----------
def svg_doc(w, h, body, title="GTM for Founders"):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.1f} {h:.1f}" '
            f'width="{w:.1f}" height="{h:.1f}" role="img" aria-label="{title}"><title>{title}</title>{body}</svg>')


def horizontal(strong, accent, brass, green):
    pad = 6
    size = CAP * 1.85                      # mark height relative to the capitals
    baseline = pad + size / 2 + CAP / 2
    mark = mark_paths(pad, baseline - CAP / 2 - size / 2, size, brass, green)
    words, ww = wordmark(pad + size + CAP * 0.38, baseline, strong, accent, brass)
    w = pad + size + CAP * 0.38 + ww + pad
    h = pad + size + pad
    return svg_doc(w, h, mark + words)


def stacked(strong, accent, brass, green):
    pad = 8
    size = CAP * 2.6
    _, ww = wordmark(0, 0, strong, accent, brass)
    w = max(size, ww) + 2 * pad
    mark = mark_paths((w - size) / 2, pad, size, brass, green)
    baseline = pad + size + CAP * 0.45 + CAP
    words, _ = wordmark((w - ww) / 2, baseline, strong, accent, brass)
    h = baseline + pad
    return svg_doc(w, h, mark + words)


def webfont():
    """Inter Tight, weights 500-900, Latin subset, as woff2 for the site's headings."""
    font = instancer.instantiateVariableFont(TTFont(fetch(INTER)), {"wght": (500, 900)})
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "calt", "tnum", "lnum"]
    opts.name_IDs = ["*"]
    sub = subset.Subsetter(opts)
    text = "".join(chr(c) for c in range(0x20, 0x7F)) + "\u00a0’‘“”–—…·→×$%&@®©"
    sub.populate(text=text)
    sub.subset(font)
    dest = SITE / "assets" / "fonts"
    dest.mkdir(parents=True, exist_ok=True)
    font.flavor = "woff2"
    font.save(dest / "inter-tight.woff2")
    (dest / "OFL.txt").write_bytes((FONTS / "intertight-OFL.txt").read_bytes())


def mark_only(brass, green, bg=None, windows=5):
    if bg:  # avatar / app icon: rounded square in deep green
        body = f'<rect width="64" height="64" rx="14" fill="{bg}"/>' + mark_paths(5, 6.5, 55, brass, green, windows)
    else:
        body = mark_paths(1, 1, 62, brass, green, windows)
    return svg_doc(64, 64, body)


def og_image():
    """1200x630 share card for LinkedIn, Slack, iMessage and search results."""
    W, H, M = 1200.0, 630.0, 80.0
    lock = horizontal(WHITE, BRASS_HI, BRASS, GEAR_GREEN_DARK_BG)
    import re
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', lock).group(1).split()]
    inner = re.search(r"<svg[^>]*>(.*)</svg>", lock, re.S).group(1)
    lh = 96.0
    lw = lh * vb[2] / vb[3]
    size = 66.0
    l1, w1 = run(HEAVY, "Startup sales consulting", M, 0, size=size, track=-0.03)
    l2, w2 = run(HEAVY, "for founders.", M, 0, size=size, track=-0.03)
    sub, _ = run(SEMI, "Turn founder-led sales into a repeatable revenue system.", M, 0, size=27)
    url, _ = run(SEMI, "gtmforfounders.com", M, 0, size=24, track=0.02)
    body = (f'<rect width="{W}" height="{H}" fill="{INK}"/>'
            f'<rect x="0" y="{H - 10}" width="{W}" height="10" fill="{BRASS}"/>'
            f'<svg x="{M}" y="{M - 6}" width="{lw:.1f}" height="{lh}" viewBox="{" ".join(map(str, vb))}">{inner}</svg>'
            f'<g transform="translate(0 {M + lh + 128})"><path d="{l1}" fill="{WHITE}"/></g>'
            f'<g transform="translate(0 {M + lh + 128 + size * 1.12:.1f})"><path d="{l2}" fill="{WHITE}"/></g>'
            f'<g transform="translate(0 {H - M - 52})"><path d="{sub}" fill="#C6D8CC"/></g>'
            f'<g transform="translate(0 {H - M})"><path d="{url}" fill="{BRASS_HI}"/></g>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}">{body}</svg>')
    png(svg, SITE / "assets" / "og-image.png", width=1200)


def png(svg, path, height=None, width=None):
    kw = {"height": height} if height else {"width": width}
    path.write_bytes(bytes(resvg_py.svg_to_bytes(svg_string=svg, **kw)))


def main():
    OUT.mkdir(exist_ok=True)
    light = (INK, BRASS_INK, BRASS, GEAR_GREEN)            # white or light backgrounds
    dark = (WHITE, BRASS_HI, BRASS, GEAR_GREEN_DARK_BG)    # deep green or dark backgrounds
    for v, colors in (("light-bg", light), ("dark-bg", dark)):
        svg = horizontal(*colors)
        base = OUT / f"gtmff-logo-{v}"
        base.with_suffix(".svg").write_text(svg)
        png(svg, Path(f"{base}-email.png"), height=120)    # email signatures: shown at 60 px tall or less
        png(svg, Path(f"{base}-print.png"), height=600)    # proposals, slides and print
        svg = stacked(*colors)
        base = OUT / f"gtmff-logo-stacked-{v}"
        base.with_suffix(".svg").write_text(svg)
        png(svg, Path(f"{base}-print.png"), height=900)
    for name, svg in (("gtmff-mark", mark_only(BRASS, GEAR_GREEN)),
                      ("gtmff-mark-dark-bg", mark_only(BRASS, GEAR_GREEN_DARK_BG)),
                      ("gtmff-app-icon", mark_only(BRASS, GEAR_GREEN_DARK_BG, INK))):
        (OUT / f"{name}.svg").write_text(svg)
        png(svg, OUT / f"{name}.png", width=1024)
    # favicon for the website: the icon without spoke windows, which blur at 16-32 px
    (SITE / "assets" / "favicon.svg").write_text(mark_only(BRASS, GEAR_GREEN_DARK_BG, INK, windows=0))
    png(mark_only(BRASS, GEAR_GREEN_DARK_BG, INK, windows=0), SITE / "assets" / "apple-touch-icon.png", width=180)
    webfont()
    og_image()
    print("\n".join(sorted(p.name for p in OUT.iterdir())))


if __name__ == "__main__":
    main()
