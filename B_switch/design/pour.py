"""Add a bottom-layer GND pour to a routed circuit JSON as a custom `pcb_copper_pour` element.

Pour = board inset EDGE, minus every non-GND bottom copper (traces, vias, plated holes, pads) grown by CLEAR,
minus drills grown by HOLE_CLEAR. GND bottom copper is merged in. Only islands touching a GND via/pad are kept,
and thin necks narrower than MIN_NECK are removed (opening by MIN_NECK/2).
Usage: python3 -I pour.py routed.circuit.json out.circuit.json
"""
import json
import sys

from shapely.geometry import LineString, Point, Polygon, box, mapping
from shapely.affinity import rotate
from shapely.ops import unary_union

EDGE, CLEAR, HOLE_CLEAR, MIN_NECK = 0.4, 0.25, 0.3, 0.25
GND_PREFIX = "GND"

src, dst = sys.argv[1:3]
d = json.load(open(src))
b = next(e for e in d if e["type"] == "pcb_board")
board = Polygon([(p["x"], p["y"]) for p in b["outline"]])

# port -> net name
src_port_net = {}
nets = {e["source_net_id"]: e["name"] for e in d if e["type"] == "source_net"}
for t in d:
    if t["type"] == "source_trace":
        for sp in t.get("connected_source_port_ids", []):
            for sn in t.get("connected_source_net_ids", []):
                src_port_net.setdefault(sp, nets.get(sn))
pcb_port_src = {e["pcb_port_id"]: e["source_port_id"] for e in d if e["type"] == "pcb_port"}
def port_net(pid):
    return src_port_net.get(pcb_port_src.get(pid)) or ""

def is_gnd(name):
    return (name or "").startswith(GND_PREFIX)

other, gnd_bot, holes = [], [], []
def rect(x, y, w, h, rot=0):
    g = box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    return rotate(g, rot, origin=(x, y)) if rot else g

for e in d:
    t = e["type"]
    if t == "pcb_smtpad" and e["layer"] == "bottom":
        s = e["shape"]
        g = Point(e["x"], e["y"]).buffer(e["radius"]) if s == "circle" else rect(e["x"], e["y"], e["width"], e["height"], e.get("ccw_rotation", 0))
        (gnd_bot if is_gnd(port_net(e.get("pcb_port_id"))) else other).append(g)
    elif t == "pcb_plated_hole":
        if e["shape"] == "circle":
            g = Point(e["x"], e["y"]).buffer(e["outer_diameter"] / 2)
            h = Point(e["x"], e["y"]).buffer(e["hole_diameter"] / 2)
        else:
            w, hh = e["outer_width"], e["outer_height"]
            r = min(w, hh) / 2
            a, c = ((e["x"] - w / 2 + r, e["y"]), (e["x"] + w / 2 - r, e["y"])) if w >= hh else ((e["x"], e["y"] - hh / 2 + r), (e["x"], e["y"] + hh / 2 - r))
            g = LineString([a, c]).buffer(r)
            h = g.buffer(-(min(w, hh) - min(e["hole_width"], e["hole_height"])) / 2)
        if is_gnd(port_net(e.get("pcb_port_id"))):
            gnd_bot.append(g)
        else:
            other.append(g); holes.append(h)
    elif t == "pcb_hole":
        holes.append(Point(e["x"], e["y"]).buffer(e["hole_diameter"] / 2))
    elif t == "pcb_via":
        g = Point(e["x"], e["y"]).buffer(e["outer_diameter"] / 2)
        if is_gnd(e.get("net_name")):
            gnd_bot.append(g)
        else:
            other.append(g); holes.append(Point(e["x"], e["y"]).buffer(e["hole_diameter"] / 2))
    elif t == "pcb_trace":
        r = e["route"]
        for p, q in zip(r, r[1:]):
            if p.get("route_type") == "wire" and q.get("route_type") == "wire" and p.get("layer") == "bottom" == q.get("layer"):
                g = LineString([(p["x"], p["y"]), (q["x"], q["y"])]).buffer(p["width"] / 2)
                (gnd_bot if is_gnd(e.get("net_name")) else other).append(g)

area = board.buffer(-EDGE, join_style=1)
area = area.difference(unary_union(other).buffer(CLEAR)).difference(unary_union(holes).buffer(HOLE_CLEAR))
area = area.buffer(-MIN_NECK / 2, join_style=1).buffer(MIN_NECK / 2, join_style=1)   # remove slivers / necks
gu = unary_union(gnd_bot)
area = area.union(gu.intersection(board.buffer(-EDGE, join_style=1)))
pieces = [p for p in (area.geoms if hasattr(area, "geoms") else [area]) if p.intersects(gu) and p.area > 0.5]
dropped = (len(area.geoms) if hasattr(area, "geoms") else 1) - len(pieces)
polys = []
for p in pieces:
    polys.append({"exterior": [list(c) for c in p.exterior.coords], "interiors": [[list(c) for c in i.coords] for i in p.interiors]})
out = [e for e in d if e["type"] != "pcb_copper_pour"]
out.append({"type": "pcb_copper_pour", "pcb_copper_pour_id": "gnd_pour", "layer": "bottom", "net_name": "GND", "polygons": polys})
json.dump(out, open(dst, "w"))
print(f"pour: {len(pieces)} islands kept, {dropped} dropped, area {sum(p.area for p in pieces):.1f} mm2 (board {board.area:.1f})")
