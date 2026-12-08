"""Writes the clockwork diagram into index.html, between the clockwork:start/end markers.

Four gears in C-M-A-O order, layered like a watch movement: each gear sits on top of the one
before it and overlaps its rim, but never covers the hub that carries its letter. Spoke windows
let the lower gears show through. Run: python3 build/gears.py
"""
import math, pathlib, re

M = 7.0            # module (tooth size); pitch radius = M*N/2
T1 = 60.0          # seconds per turn of the first gear
HUB = 0.42         # hub radius as a share of pitch radius
SPOKES = 5
gears = [("C", 26), ("M", 18), ("A", 22), ("O", 16)]
steps = [(-30, 120), (30, 122), (-30, 107)]   # (direction in degrees, distance) to the next gear

def outer(n): return M * n / 2 + M
def hub(n): return M * n / 2 * HUB

def arc_pt(rad, th): return f"{rad * math.cos(th):.1f} {rad * math.sin(th):.1f}"

def gear_path(n):
    r = M * n / 2
    ro, rr = r + M, r - 1.25 * M
    pitch = 2 * math.pi / n
    pts = []
    for k in range(n):
        a = k * pitch
        for frac, rad in ((-0.30, rr), (-0.17, ro), (0.17, ro), (0.30, rr)):
            th = a + frac * pitch
            pts.append((rad * math.cos(th), rad * math.sin(th)))
        th = a + 0.5 * pitch
        pts.append((rr * math.cos(th), rr * math.sin(th)))
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + " Z"
    # spoke windows: annular sectors between the hub and the rim
    wi, wo = hub(n) + 0.10 * r, rr - 0.16 * r
    spoke = 0.16 * r                      # spoke width, constant along its length
    for k in range(SPOKES):
        a0 = 2 * math.pi * k / SPOKES
        a1 = 2 * math.pi * (k + 1) / SPOKES
        gi, go = spoke / 2 / wi, spoke / 2 / wo
        d += (f" M{arc_pt(wo, a0 + go)} A{wo:.1f} {wo:.1f} 0 0 1 {arc_pt(wo, a1 - go)}"
              f" L{arc_pt(wi, a1 - gi)} A{wi:.1f} {wi:.1f} 0 0 0 {arc_pt(wi, a0 + gi)} Z")
    return d

centers = [(0.0, 0.0)]
for th, dist in steps:
    x, y = centers[-1]
    centers.append((x + dist * math.cos(math.radians(th)), y + dist * math.sin(math.radians(th))))

# Every hub stays clear of every gear drawn above it.
for i, (ci, (_, ni)) in enumerate(zip(centers, gears)):
    for j in range(i + 1, len(gears)):
        d = math.dist(ci, centers[j])
        assert d > outer(gears[j][1]) + hub(ni) + 4, f"gear {gears[j][0]} covers hub {gears[i][0]}"

pad = 16
minx = min(c[0] - outer(n) for c, (_, n) in zip(centers, gears)) - pad
maxx = max(c[0] + outer(n) for c, (_, n) in zip(centers, gears)) + pad
miny = min(c[1] - outer(n) for c, (_, n) in zip(centers, gears)) - pad
maxy = max(c[1] + outer(n) for c, (_, n) in zip(centers, gears)) + pad
w, h = maxx - minx, maxy - miny

out = [f'<svg class="clockwork" viewBox="{minx:.0f} {miny:.0f} {w:.0f} {h:.0f}" role="img" aria-labelledby="cw-title cw-desc" xmlns="http://www.w3.org/2000/svg">',
       '<title id="cw-title">The Revenue Operating System</title>',
       '<desc id="cw-desc">Four overlapping gears, like a watch movement, in order: C for Client Value, M for Messaging, A for Activity and O for Operational Excellence.</desc>']
for i, ((letter, n), (cx, cy)) in enumerate(zip(gears, centers)):
    dur = T1 * n / gears[0][1]
    direction = "cw" if i % 2 == 0 else "ccw"
    tilt = 360 / n / 2 * i                 # stagger the teeth so the layers don't line up
    out.append(f'<g transform="translate({cx:.1f} {cy:.1f})" class="gear g{i+1}">')
    out.append(f'  <g transform="rotate({tilt:.1f})"><path class="spin {direction}" style="animation-duration:{dur:.0f}s" fill-rule="evenodd" d="{gear_path(n)}"/></g>')
    out.append(f'  <circle class="hub" r="{hub(n):.1f}"/>')
    out.append(f'  <text class="gear-letter" y="{hub(n)*0.36:.1f}" font-size="{hub(n)*1.05:.0f}">{letter}</text>')
    out.append('</g>')
out.append('</svg>')

index = pathlib.Path(__file__).resolve().parent.parent / "index.html"
html = index.read_text()
svg = "\n".join("            " + line for line in out)
html, k = re.subn(r"(<!-- clockwork:start -->\n).*?(\s*<!-- clockwork:end -->)", lambda m: m.group(1) + svg + m.group(2), html, flags=re.S)
assert k == 1, "clockwork markers not found in index.html"
index.write_text(html)
print("updated", index, f"viewBox {w:.0f}x{h:.0f}")
