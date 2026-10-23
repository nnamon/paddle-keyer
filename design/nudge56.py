"""Fix drilled-hole spacing: vias of different nets need HOLE_GAP edge to edge (JLCPCB 0.5 mm).

For each offending pair, try moving one via (and the trace ends attached to it) in 24 directions by growing steps,
accepting the first position whose via and attached segments keep CLEAR from all other-net copper on both layers.
Usage: python3 -I nudge.py in.circuit.json out.circuit.json
"""
import itertools
import json
import math
import sys

from shapely.geometry import LineString, Point, box
from shapely.affinity import rotate
from shapely.ops import unary_union

HOLE_GAP, CLEAR, EDGE = 0.56, 0.15, 0.25
src, dst = sys.argv[1:3]
d = json.load(open(src))

nets = {e["source_net_id"]: e["name"] for e in d if e["type"] == "source_net"}
src_port_net = {}
for t in d:
    if t["type"] == "source_trace":
        for sp in t.get("connected_source_port_ids", []):
            for sn in t.get("connected_source_net_ids", []):
                src_port_net.setdefault(sp, nets.get(sn))
pcb_port_src = {e["pcb_port_id"]: e["source_port_id"] for e in d if e["type"] == "pcb_port"}
from shapely.geometry import Polygon
b = next(e for e in d if e["type"] == "pcb_board")
board = Polygon([(p["x"], p["y"]) for p in b["outline"]])


ENDS = [(t["net_name"], p["layer"], Point(p["x"], p["y"])) for t in d if t["type"] == "pcb_trace" for p in t["route"]]
def pad_net(e, g, layers):
    for n, l, pt in ENDS:
        if l in layers and g.intersects(pt):
            return n
    return src_port_net.get(pcb_port_src.get(e.get("pcb_port_id"))) or f"pad{id(e)}"


def pad_items():
    out = []   # (net, {layer: geom})
    for e in d:
        net = None
        if e["type"] == "pcb_smtpad":
            g = Point(e["x"], e["y"]).buffer(e["radius"]) if e["shape"] == "circle" else box(e["x"] - e["width"] / 2, e["y"] - e["height"] / 2, e["x"] + e["width"] / 2, e["y"] + e["height"] / 2)
            out.append((pad_net(e, g, [e["layer"]]), {e["layer"]: g}))
        elif e["type"] == "pcb_plated_hole":
            r = (e.get("outer_diameter") or min(e["outer_width"], e["outer_height"])) / 2
            g = Point(e["x"], e["y"]).buffer(r) if e["shape"] == "circle" else box(e["x"] - e["outer_width"] / 2, e["y"] - e["outer_height"] / 2, e["x"] + e["outer_width"] / 2, e["y"] + e["outer_height"] / 2)
            out.append((pad_net(e, g, ["top", "bottom"]), {"top": g, "bottom": g}))
    return out
PADS = pad_items()


def copper(exclude_via):
    """other copper as (net, layer, geom); traces/vias rebuilt each time (they move)."""
    out = [(n, l, g) for n, gs in PADS for l, g in gs.items()]
    for e in d:
        if e["type"] == "pcb_via" and e is not exclude_via:
            g = Point(e["x"], e["y"]).buffer(e["outer_diameter"] / 2)
            out += [(e["net_name"], "top", g), (e["net_name"], "bottom", g)]
        elif e["type"] == "pcb_trace":
            r = e["route"]
            for p, q in zip(r, r[1:]):
                if p["layer"] == q["layer"]:
                    out.append((e["net_name"], p["layer"], LineString([(p["x"], p["y"]), (q["x"], q["y"])]).buffer(p["width"] / 2), id(e), id(p), id(q)))
    return out


def attached(v):
    res = []
    for t in d:
        if t["type"] == "pcb_trace":
            for k, p in enumerate(t["route"]):
                if abs(p["x"] - v["x"]) < 1e-3 and abs(p["y"] - v["y"]) < 1e-3:
                    res.append((t, k))
    return res


def ok_at(v, x, y, holes):
    att = attached(v)
    att_pts = {id(t["route"][k]) for t, k in att}
    vg = Point(x, y).buffer(v["outer_diameter"] / 2)
    if not board.buffer(-EDGE).contains(vg):
        return False
    for hx, hy, hd, hn in holes:
        if hn != v["net_name"] and math.hypot(hx - x, hy - y) - (hd + v["hole_diameter"]) / 2 < HOLE_GAP:
            return False
    new_segs = []
    for t, k in att:
        r = t["route"]
        for j in (k - 1, k + 1):
            if 0 <= j < len(r) and r[j]["layer"] == r[k]["layer"]:
                new_segs.append((r[k]["layer"], LineString([(x, y), (r[j]["x"], r[j]["y"])]).buffer(r[k]["width"] / 2)))
    for item in copper(v):
        n, l, g = item[:3]
        if len(item) > 3 and (item[4] in att_pts or item[5] in att_pts):
            continue   # a segment that moves with the via
        if n == v["net_name"]:
            continue
        if vg.distance(g) < CLEAR - 1e-4:
            return False
        for sl, sg in new_segs:
            if sl == l and sg.distance(g) < CLEAR - 1e-4:
                return False
    return True


def move(v, x, y):
    for t, k in attached(v):
        t["route"][k]["x"], t["route"][k]["y"] = round(x, 4), round(y, 4)
    v["x"], v["y"] = round(x, 4), round(y, 4)


def holes_list():
    hs = [(e["x"], e["y"], e["hole_diameter"], e["net_name"]) for e in d if e["type"] == "pcb_via"]
    hs += [(e["x"], e["y"], e["hole_diameter"], "npth") for e in d if e["type"] == "pcb_hole"]
    return hs


fixed = 0
for _ in range(3):
    vias = [e for e in d if e["type"] == "pcb_via"]
    bad = [(a, bb) for a, bb in itertools.combinations(vias, 2) if a["net_name"] != bb["net_name"] and
           math.hypot(a["x"] - bb["x"], a["y"] - bb["y"]) - (a["hole_diameter"] + bb["hole_diameter"]) / 2 < HOLE_GAP]
    if not bad:
        break
    for a, bb in bad:
        done = False
        for v, o in ((a, bb), (bb, a)):
            others = [h for h in holes_list() if not (abs(h[0] - v["x"]) < 1e-6 and abs(h[1] - v["y"]) < 1e-6)]
            for step in [0.03 * k for k in range(1, 21)]:
                for ang in range(0, 360, 15):
                    x = v["x"] + step * math.cos(math.radians(ang)); y = v["y"] + step * math.sin(math.radians(ang))
                    if ok_at(v, x, y, others):
                        print(f"moved {v['net_name']} via ({v['x']:.3f},{v['y']:.3f}) by {step:.2f} mm at {ang} deg")
                        move(v, x, y); done = True; break
                if done: break
            if done: break
        if not done:
            print(f"could not separate {a['net_name']} ({a['x']:.2f},{a['y']:.2f}) / {bb['net_name']} ({bb['x']:.2f},{bb['y']:.2f})")
        fixed += done
# vias too close to non-plated holes (mounting pegs): move the via only
for h in [e for e in d if e["type"] == "pcb_hole"]:
    for v in [e for e in d if e["type"] == "pcb_via"]:
        if math.hypot(v["x"] - h["x"], v["y"] - h["y"]) - (v["hole_diameter"] + h["hole_diameter"]) / 2 >= HOLE_GAP:
            continue
        others = [q for q in holes_list() if not (abs(q[0] - v["x"]) < 1e-6 and abs(q[1] - v["y"]) < 1e-6)]
        done = False
        for step in [0.03 * k for k in range(1, 21)]:
            for ang in range(0, 360, 15):
                x = v["x"] + step * math.cos(math.radians(ang)); y = v["y"] + step * math.sin(math.radians(ang))
                if ok_at(v, x, y, others):
                    print(f"moved {v['net_name']} via ({v['x']:.3f},{v['y']:.3f}) away from NPTH by {step:.2f} mm at {ang} deg")
                    move(v, x, y); done = True; break
            if done: break
        if not done:
            print(f"could not move {v['net_name']} via ({v['x']:.2f},{v['y']:.2f}) away from NPTH ({h['x']:.2f},{h['y']:.2f})")
        fixed += done
json.dump(d, open(dst, "w"))
print("pairs fixed:", fixed)
