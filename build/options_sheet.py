"""Compose build/options/*.svg into one comparison image: build/logo-directions.png."""
import re
from pathlib import Path
import resvg_py

B = Path(__file__).resolve().parent
rows = [("velocity", "1  Velocity", "Archivo Expanded black italic, speed lines"),
        ("precision", "2  Precision", "Space Grotesk, bold solid gears"),
        ("monogram", "3  Monogram", "Inter Tight ExtraBold, FOR / FOUNDERS stacked"),
        ("momentum", "4  Momentum", "Unbounded, wide geometric lowercase")]
W, ROW, PAD, LH = 1800, 230, 40, 70
parts = []
y = 0
for slug, title, sub in rows:
    parts.append(f'<rect x="0" y="{y}" width="{W/2}" height="{ROW}" fill="#ffffff"/><rect x="{W/2}" y="{y}" width="{W/2}" height="{ROW}" fill="#0c1f17"/>')
    parts.append(f'<text x="{PAD}" y="{y+42}" font-family="Helvetica, Arial" font-size="22" font-weight="700" fill="#1b2621">{title}</text>'
                 f'<text x="{PAD+190}" y="{y+42}" font-family="Helvetica, Arial" font-size="18" fill="#56665d">{sub}</text>')
    for i, v in enumerate(("light", "dark")):
        s = (B / "options" / f"{slug}-{v}.svg").read_text()
        vb = re.search(r'viewBox="([^"]+)"', s).group(1)
        inner = re.search(r'<svg[^>]*>(.*)</svg>', s, re.S).group(1)
        vw, vh = map(float, vb.split()[2:])
        h = LH * 1.25
        w = h * vw / vh
        maxw = W / 2 - 2 * PAD
        if w > maxw: w, h = maxw, maxw * vh / vw
        x = i * W / 2 + PAD
        parts.append(f'<svg x="{x:.1f}" y="{y + 70 + (ROW - 70 - h) / 2:.1f}" width="{w:.1f}" height="{h:.1f}" viewBox="{vb}">{inner}</svg>')
    y += ROW + 8
svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{y-8}" viewBox="0 0 {W} {y-8}"><rect width="{W}" height="{y}" fill="#e9ece9"/>{"".join(parts)}</svg>'
(B / "logo-directions.png").write_bytes(bytes(resvg_py.svg_to_bytes(svg_string=svg, width=W)))
print("ok")
