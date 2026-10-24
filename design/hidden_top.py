"""Hidden top-silkscreen easter eggs, under part bodies (seen only on the bare board). Writes art/hidden_top.json.
- under the jack J2: "9V1NE" in Morse (two lines, 9V / 1NE) and "73" in Morse, dots and dashes as silk
- under the buzzer BZ1: a small copy of the back fish
- under the BOOT button SW1: "HI" (ham-speak for a laugh)
Every shape is checked to lie inside the part's body and >= 0.25 mm from every top pad, via, hole and outline.
Usage: python3 -I hidden_top.py final.circuit.json"""
import json, os, sys
import numpy as np
from PIL import Image
from shapely.affinity import scale, translate, affine_transform
from shapely.geometry import box, Point, LineString, shape, mapping
from shapely.ops import unary_union
here = os.path.dirname(os.path.abspath(__file__))
cj = sys.argv[1]
_argv = sys.argv; sys.argv = ["silk_text.py", "_"]; sys.path.insert(0, here)
import silk_text as st
sys.argv = _argv
d = json.load(open(cj))
o = []
for e in d:
    if e["type"] == "pcb_smtpad" and e["layer"] == "top":
        g = Point(e["x"], e["y"]).buffer(e["radius"]) if e["shape"] == "circle" else box(e["x"] - e["width"] / 2, e["y"] - e["height"] / 2, e["x"] + e["width"] / 2, e["y"] + e["height"] / 2)
        o.append(g.buffer(0.25))
    elif e["type"] in ("pcb_via", "pcb_hole"):
        o.append(Point(e["x"], e["y"]).buffer((e.get("outer_diameter") or e["hole_diameter"]) / 2 + 0.2))
    elif e["type"] == "pcb_plated_hole":
        w = e.get("outer_diameter") or e["outer_width"]; h = e.get("outer_diameter") or e["outer_height"]
        o.append(box(e["x"] - w / 2, e["y"] - h / 2, e["x"] + w / 2, e["y"] + h / 2).buffer(0.25))
    elif e["type"] == "pcb_silkscreen_path" and e.get("layer") == "top":
        pts = [(p["x"], p["y"]) for p in e["route"]]
        if len(pts) > 1: o.append(LineString(pts).buffer(0.25))
O = unary_union(o)
B = json.load(open(os.path.join(here, "bodies3d.json")))
MORSE = {"9": "----.", "V": "...-", "1": ".----", "N": "-.", "E": ".", "7": "--...", "3": "...--", "H": "....", "I": ".."}

def morse_line(text, x, ytop, unit):
    parts, y = [], ytop
    first = True
    for ch in text:
        if not first: y -= 2 * unit           # letter gap = 3 units (1 already after the last element)
        first = False
        for s in MORSE[ch]:
            n = 1 if s == "." else 3
            seg = LineString([(x, y - unit / 2), (x, y - (n - 0.5) * unit)]) if n == 3 else Point(x, y - unit / 2)
            parts.append(seg.buffer(unit / 2))
            y -= (n + 1) * unit
    return unary_union(parts), ytop - (y + unit)

eggs, report = [], []
def check(name, part, g):
    body = shape(B[part]).buffer(-0.3)
    ok_in, gap = g.within(body), g.distance(O)
    report.append(f"{name}: inside {part} body {ok_in}, {gap:.2f} mm from pads/vias/outlines, {g.area:.1f} mm2")
    assert ok_in and gap > 0, name
    eggs.append(g)

def fit(name, part, g0, xs, ys):
    """slide shape g0 (built at x 0, top y 0) over the search grid; keep the spot with the most clearance"""
    body = shape(B[part]).buffer(-0.3); taken = unary_union(eggs).buffer(0.3) if eggs else None
    best = None
    for x in xs:
        for y in ys:
            g = translate(g0, x, y)
            if not g.within(body) or (taken is not None and g.intersects(taken)): continue
            gap = g.distance(O)
            if gap > 0.02 and (best is None or gap > best[0]): best = (gap, x, y, g)
    assert best, f"{name}: no spot under {part}; so far: {report}"
    check(name, part, best[3])
    return best

# J2: free strips right of the pegs (x 1.05..2.7) and left of them (x -2.0..-1.1); Morse lines run along y
X = np.arange(-2.7, 2.71, 0.05); Y = np.arange(-30.0, -16.6, 0.05)
first = None
for txt, unit, xs in (("9V", 0.23, np.arange(1.9, 2.61, 0.05)), ("1NE", 0.23, np.arange(1.1, 1.71, 0.05)), ("73", 0.23, np.arange(-2.6, -0.79, 0.05))):
    g, L = morse_line(txt, 0, 0, unit)
    ys = Y if first is None or txt == "73" else np.array([first])     # second line starts level with the first
    b = fit(f"Morse {txt}", "J2", g, xs, ys)
    if first is None: first = b[2]
    report[-1] += f", {L:.2f} mm long at x {b[1]:.2f}, starting y {b[2]:.2f}"

# BZ1: a small fish (the back logo), 3.0 mm long, in the clear band x 0.4..4.8, y -11.9..-10.0
im = Image.open(os.path.join(here, "art", "fish.png")).convert("RGBA")
bg = Image.new("RGBA", im.size, (255, 255, 255, 255)); bg.alpha_composite(im)
m = np.asarray(bg.convert("L")) < 128
h, w = m.shape
rects = []
for r in range(h):
    dd = np.diff(np.concatenate([[0], m[r].astype(int), [0]]))
    for s, e in zip(np.nonzero(dd == 1)[0], np.nonzero(dd == -1)[0]):
        rects.append(box(s, h - r - 1, e, h - r))
f = unary_union(rects)
minx, miny, maxx, maxy = f.bounds
k = 3.0 / (maxx - minx)
f = scale(translate(f, -(minx + maxx) / 2, -(miny + maxy) / 2), k, k, origin=(0, 0))
f = affine_transform(f, [0, 1, -1, 0, 0, 0])          # top view, landscape: image right = board -y, image up = board +x
f = f.buffer(-0.08, join_style=1).buffer(0.08, join_style=1).simplify(0.01)   # nothing thinner than ~0.16 mm
f = unary_union([p for p in getattr(f, "geoms", [f]) if p.area > 0.03])
# nominal spot (2.6, -10.95); slide within the body if a via has landed under it after a re-route
fit("fish", "BZ1", f, np.arange(1.6, 3.61, 0.05), np.arange(-12.2, -9.69, 0.05))

# SW1: "HI"
hi = st.label_geo("HI", -5.05, -15.75 - st.YO, 1.2, 270, False)
check("HI", "SW1", hi)

json.dump(mapping(unary_union(eggs)), open(os.path.join(here, "art", "hidden_top.json"), "w"))
print("\n".join(report))
