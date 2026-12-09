"""Build the GTM for Founders logo files into ../brand/ (SVG with outlined text, plus PNGs).

Run from the site folder:
  uv run --with fonttools --with uharfbuzz --with resvg-py build/logo.py

The mark is the site's clockwork in miniature: a brass gear layered over a smaller green one, like
the Revenue Operating System diagram. The wordmark is Source Serif 4 (SIL Open Font License),
"GTM" and "Founders" in semibold, "for" in brass italic, as in the site header. The font files
are downloaded on first run into build/fonts/ (not committed); text is converted to outlines,
so the logo files need no fonts to display.
"""
import io
import math
import subprocess
import urllib.parse
from pathlib import Path

import resvg_py
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

SITE = Path(__file__).resolve().parent.parent
OUT = SITE / "brand"
FONTS = SITE / "build" / "fonts"
FONT_URL = "https://github.com/google/fonts/raw/main/ofl/sourceserif4/"
FONT_FILES = {"roman": "SourceSerif4[opsz,wght].ttf", "italic": "SourceSerif4-Italic[opsz,wght].ttf"}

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
def load_font(kind, wght):
    FONTS.mkdir(parents=True, exist_ok=True)
    path = FONTS / FONT_FILES[kind]
    for name in (FONT_FILES[kind], "OFL.txt"):
        if not (FONTS / name).exists():
            subprocess.run(["curl", "-fsSL", "-o", str(FONTS / name), FONT_URL + urllib.parse.quote(name)], check=True)
    font = instancer.instantiateVariableFont(TTFont(path), {"wght": wght, "opsz": 48})
    buf = io.BytesIO()
    font.save(buf)
    data = buf.getvalue()
    return TTFont(io.BytesIO(data)), data


ROMAN, ROMAN_DATA = load_font("roman", 620)
ITALIC, ITALIC_DATA = load_font("italic", 520)


def run(font, data, text, x0, baseline):
    """Shape text with HarfBuzz (kerning, ligatures) and outline it. Returns (path d, advance)."""
    face = hb.Face(data)
    hfont = hb.Font(face)
    upm = font["head"].unitsPerEm
    s = EM / upm
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hfont, buf, {"kern": True, "liga": True})
    order = font.getGlyphOrder()
    gs = font.getGlyphSet()
    pen = SVGPathPen(gs)
    x = x0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        name = order[info.codepoint]
        gs[name].draw(TransformPen(pen, (s, 0, 0, -s, x + pos.x_offset * s, baseline - pos.y_offset * s)))
        x += pos.x_advance * s
    return pen.getCommands(), x - x0


CAP = ROMAN["OS/2"].sCapHeight / ROMAN["head"].unitsPerEm * EM
SPACE = ROMAN["hmtx"]["space"][0] / ROMAN["head"].unitsPerEm * EM


def wordmark(x0, baseline, strong, accent):
    """'GTM for Founders' as three outlined runs. Returns (svg, width)."""
    parts, x = [], x0
    d, w = run(ROMAN, ROMAN_DATA, "GTM", x, baseline); parts.append((d, strong)); x += w + SPACE * 0.95
    d, w = run(ITALIC, ITALIC_DATA, "for", x, baseline); parts.append((d, accent)); x += w + SPACE * 0.95
    d, w = run(ROMAN, ROMAN_DATA, "Founders", x, baseline); parts.append((d, strong)); x += w
    return "".join(f'<path d="{d}" fill="{c}"/>' for d, c in parts), x - x0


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
    pad = 4
    size = CAP * 2.35                     # mark height relative to the capitals
    lift = size * 0.06                    # the brass gear sits below the box centre; lift it to the capitals
    baseline = pad + size * 0.5 + CAP * 0.5 - lift
    mark = mark_paths(pad, baseline - CAP / 2 - size / 2 + lift, size, brass, green)
    words, ww = wordmark(pad + size + CAP * 0.36, baseline, strong, accent)
    w = pad + size + CAP * 0.36 + ww + pad
    h = max(baseline + EM * 0.23, pad + size + lift) + pad   # room for descenders
    return svg_doc(w, h, mark + words)


def stacked(strong, accent, brass, green):
    pad = 6
    size = CAP * 3.0
    _, ww = wordmark(0, 0, strong, accent)
    w = max(size, ww) + 2 * pad
    mark = mark_paths((w - size) / 2, pad, size, brass, green)
    baseline = pad + size + CAP * 0.55 + CAP
    words, _ = wordmark((w - ww) / 2, baseline, strong, accent)
    h = baseline + EM * 0.23 + pad
    return svg_doc(w, h, mark + words)


def mark_only(brass, green, bg=None, windows=5):
    if bg:  # avatar / app icon: rounded square in deep green
        body = f'<rect width="64" height="64" rx="14" fill="{bg}"/>' + mark_paths(5, 6.5, 55, brass, green, windows)
    else:
        body = mark_paths(1, 1, 62, brass, green, windows)
    return svg_doc(64, 64, body)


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
    print("\n".join(sorted(p.name for p in OUT.iterdir())))


if __name__ == "__main__":
    main()
