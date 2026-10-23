"""Find free spots on the TOP side for silkscreen labels and write top_labels.json.

A label box must stay >= 0.25 mm from pads and plated holes, >= 0.35 mm from NPTH, >= 0.10 mm from vias,
>= 0.4 mm from the board edge, and must not sit under any part body (it would be hidden or squashed).
Traces are fine: silkscreen prints on top of the mask over them.
Usage: python3 -I place_top_labels.py final.circuit.json
"""
import json
import sys

from shapely.affinity import rotate
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import importlib.util
spec = importlib.util.spec_from_file_location("st", __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "silk_text.py"))
st = importlib.util.module_from_spec(spec)
sys.argv = [sys.argv[0], sys.argv[1], "/dev/null"]
spec.loader.exec_module(st)

d = json.load(open(sys.argv[1]))
YO = st.YO
b = next(e for e in d if e["type"] == "pcb_board")
board = Polygon([(p["x"], p["y"]) for p in b["outline"]])
keep = []
for e in d:
    t = e["type"]
    if t == "pcb_smtpad" and e["layer"] == "top":
        g = Point(e["x"], e["y"]).buffer(e["radius"]) if e["shape"] == "circle" else box(e["x"] - e["width"] / 2, e["y"] - e["height"] / 2, e["x"] + e["width"] / 2, e["y"] + e["height"] / 2)
        keep.append(g.buffer(0.25))
    elif t == "pcb_plated_hole":
        w = e.get("outer_diameter") or e["outer_width"]; h = e.get("outer_diameter") or e["outer_height"]
        keep.append(box(e["x"] - w / 2, e["y"] - h / 2, e["x"] + w / 2, e["y"] + h / 2).buffer(0.25))
    elif t == "pcb_hole":
        keep.append(Point(e["x"], e["y"]).buffer(e["hole_diameter"] / 2 + 0.35))
    elif t == "pcb_via":
        keep.append(Point(e["x"], e["y"]).buffer(e["outer_diameter"] / 2 + 0.10))
    elif t == "pcb_component" and e.get("layer", "top") == "top":
        c, w, h = e["center"], e.get("width", 0), e.get("height", 0)
        if w and h:
            keep.append(box(c["x"] - w / 2, c["y"] - h / 2, c["x"] + w / 2, c["y"] + h / 2).buffer(0.1))
blocked = unary_union(keep)
free = board.buffer(-0.4).difference(blocked)

WANT = [s.split("|") for s in (sys.argv[2:] or [])]
CANDS = ["9V1NE", "PADDLE KEYER", "v0.0.2", "DIT  DAH", "PADDLE", "USB"]


def fits(text, cap, rot, step=0.2):
    g0 = st.text_poly(text, cap).buffer(0.15)
    g0 = rotate(g0, rot, origin=(0, 0))
    minx, miny, maxx, maxy = free.bounds
    best = []
    y = miny
    while y <= maxy:
        x = minx
        while x <= maxx:
            g = __import__("shapely.affinity", fromlist=["translate"]).translate(g0, x, y)
            if free.contains(g):
                best.append((x, y))
            x += step
        y += step
    return best


spots = {}
for text in ["PADDLE KEYER v0.0.2", "PADDLE KEYER", "9V1NE", "v0.0.2", "USB-C", "PADDLE"]:
    for cap in (1.0, 0.8, 0.7):
        for rot in (90, 0):
            pos = fits(text, cap, rot)
            if pos:
                spots.setdefault(text, []).append((cap, rot, len(pos), pos[len(pos) // 2]))
                break
        if text in spots:
            break
for k, v in spots.items():
    for cap, rot, n, (x, y) in v:
        print(f"{k!r}: fits at cap {cap} mm rot {rot}: {n} positions, e.g. centre ({x:.2f}, {y - YO:.2f}) [un-centred y]")
print("free area on top: %.1f mm^2 of %.1f" % (free.area, board.area))
