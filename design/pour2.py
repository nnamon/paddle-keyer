"""GND pours on BOTH layers, stitched together with GND vias.

Per layer: pour = board inset EDGE, minus non-GND copper grown by CLEAR, minus drills grown by HOLE_CLEAR,
minus every SMD pad (any net) grown by CLEAR on the top layer (GND pads join the pour through their own traces, which
works as a thermal relief and avoids tombstoning 0402 parts), thin necks removed (opening by MIN_NECK/2).
GND traces/vias/plated holes on that layer are merged in.
Stitching vias (0.3/0.6 mm, GND) go on a grid wherever a via fits inside both layers' pour with clearance and keeps
>= HOLE_GAP mm drill-edge spacing to every other hole. Islands are kept only if they connect to real GND copper
(directly or through stitching vias); vias that don't join a kept island on both layers are dropped.
Usage: python3 -I pour2.py routed.json out.json
"""
import json
import sys

from shapely.affinity import rotate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

EDGE, CLEAR, HOLE_CLEAR, MIN_NECK = 0.4, 0.25, 0.3, 0.25
VIA_OD, VIA_HOLE, HOLE_GAP, NPTH_GAP, GRID = 0.6, 0.3, 0.55, 0.5, 2.0
MIN_ISLAND = 0.5

src, dst = sys.argv[1:3]
d = json.load(open(src))
b = next(e for e in d if e["type"] == "pcb_board")
board = Polygon([(p["x"], p["y"]) for p in b["outline"]])

nets = {e["source_net_id"]: e["name"] for e in d if e["type"] == "source_net"}
src_port_net = {}
for t in d:
    if t["type"] == "source_trace":
        for sp in t.get("connected_source_port_ids", []):
            for sn in t.get("connected_source_net_ids", []):
                src_port_net.setdefault(sp, nets.get(sn))
pcb_port_src = {e["pcb_port_id"]: e["source_port_id"] for e in d if e["type"] == "pcb_port"}
def port_net(pid):
    return src_port_net.get(pcb_port_src.get(pid)) or ""
def is_gnd(n):
    return (n or "").startswith("GND")

def rect(x, y, w, h, rot=0):
    g = box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    return rotate(g, rot, origin=(x, y)) if rot else g

L = ("top", "bottom")
other = {l: [] for l in L}; gnd = {l: [] for l in L}; pads = {l: [] for l in L}
holes, npth = [], []          # (Point, radius)
for e in d:
    t = e["type"]
    if t == "pcb_smtpad":
        g = Point(e["x"], e["y"]).buffer(e["radius"]) if e["shape"] == "circle" else rect(e["x"], e["y"], e["width"], e["height"], e.get("ccw_rotation", 0))
        pads[e["layer"]].append(g)
        if is_gnd(port_net(e.get("pcb_port_id"))):
            if e["layer"] == "bottom":
                gnd["bottom"].append(g)      # bottom bars: solid connection is fine (hand-soldered)
        else:
            other[e["layer"]].append(g)
    elif t == "pcb_plated_hole":
        if e["shape"] == "circle":
            g = Point(e["x"], e["y"]).buffer(e["outer_diameter"] / 2); r = e["hole_diameter"] / 2
        else:
            w, hh = e["outer_width"], e["outer_height"]; r0 = min(w, hh) / 2
            a, c = ((e["x"] - w / 2 + r0, e["y"]), (e["x"] + w / 2 - r0, e["y"])) if w >= hh else ((e["x"], e["y"] - hh / 2 + r0), (e["x"], e["y"] + hh / 2 - r0))
            g = LineString([a, c]).buffer(r0); r = min(e["hole_width"], e["hole_height"]) / 2
            holes.append((LineString([a, c]), r)); g_is_slot = True
        if e["shape"] == "circle":
            holes.append((Point(e["x"], e["y"]), r))
        for l in L:
            (gnd if is_gnd(port_net(e.get("pcb_port_id"))) else other)[l].append(g)
    elif t == "pcb_hole":
        npth.append((Point(e["x"], e["y"]), e["hole_diameter"] / 2))
    elif t == "pcb_via":
        g = Point(e["x"], e["y"]).buffer(e["outer_diameter"] / 2)
        holes.append((Point(e["x"], e["y"]), e["hole_diameter"] / 2))
        for l in L:
            (gnd if is_gnd(e.get("net_name")) else other)[l].append(g)
    elif t == "pcb_trace":
        r = e["route"]
        for p, q in zip(r, r[1:]):
            if p.get("route_type") == "wire" and q.get("route_type") == "wire" and p.get("layer") == q.get("layer"):
                g = LineString([(p["x"], p["y"]), (q["x"], q["y"])]).buffer(p["width"] / 2)
                (gnd if is_gnd(e.get("net_name")) else other)[p["layer"]].append(g)

# the exposed-copper fish is the touch-key pad (net FISH), added to the bottom copper in the Gerbers: clear it by 0.4 mm
import os as _os
_ff = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "art", "fish_fixed.json")
if _os.path.exists(_ff):
    from shapely.geometry import shape as _shape
    other["bottom"].append(_shape(json.load(open(_ff))["fish"]).buffer(0.15))
inner = board.buffer(-EDGE, join_style=1)
drills = unary_union([g.buffer(r) for g, r in holes + npth])
area, gu = {}, {}
for l in L:
    a = inner.difference(unary_union(other[l]).buffer(CLEAR)).difference(drills.buffer(HOLE_CLEAR))
    if l == "top":
        a = a.difference(unary_union(pads[l]).buffer(CLEAR))
    a = a.buffer(-MIN_NECK / 2, join_style=1).buffer(MIN_NECK / 2, join_style=1)
    area[l] = a
    gu[l] = unary_union(gnd[l]).intersection(inner)

# keep stitching vias off the silkscreen labels (drilling would punch holes in the text)
import os
_argv = sys.argv; sys.argv = ["silk_text.py", "_unused"]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import silk_text as _st
sys.argv = _argv
_ak = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "art_keepout.json")
_akd = json.load(open(_ak)) if os.path.exists(_ak) else []
art_keepout = unary_union([box(*b) for b in (_akd if _akd and isinstance(_akd[0], list) else [_akd] if _akd else [])])   # no stitching vias in the art / logo zones
label_keepout = unary_union([_st.label_geo(*t, True) for t in _st.LABELS] + [_st.label_geo(*t, False) for t in _st.TOP_LABELS]).buffer(0.4)

# stitching via candidates: grid points where the via pad + CLEAR sits inside both pours and the drill keeps its distance
vias = []
minx, miny, maxx, maxy = inner.bounds
taken = list(holes)
y = miny + GRID / 2
while y < maxy:
    x = minx + GRID / 2
    while x < maxx:
        p = Point(x, y)
        pad = p.buffer(VIA_OD / 2 + CLEAR)
        if area["top"].contains(pad) and area["bottom"].contains(pad) and not pad.intersects(label_keepout) and not pad.intersects(art_keepout):
            ok = all(p.distance(g) - r - VIA_HOLE / 2 >= HOLE_GAP for g, r in taken) and \
                 all(p.distance(g) - r - VIA_HOLE / 2 >= NPTH_GAP for g, r in npth)
            if ok:
                vias.append((round(x, 4), round(y, 4))); taken.append((p, VIA_HOLE / 2))
        x += GRID
    y += GRID

# islands + connectivity (union-find over islands of both layers, joined by stitching vias); seeds = real GND copper
isl = {}
for l in L:
    a = area[l].union(gu[l])
    isl[l] = [g for g in getattr(a, "geoms", [a]) if g.area > MIN_ISLAND]
par = {}
def f(k):
    par.setdefault(k, k)
    while par[k] != k:
        k = par[k]
    return k
def j(a, c):
    par[f(a)] = f(c)
for l in L:
    for i, g in enumerate(isl[l]):
        f((l, i))
        if g.intersects(gu[l]) and gu[l].intersection(g).area > 1e-6:
            j((l, i), "GND")
via_isl = []
for x, y in vias:
    p = Point(x, y)
    it = next((i for i, g in enumerate(isl["top"]) if g.contains(p)), None)
    ib = next((i for i, g in enumerate(isl["bottom"]) if g.contains(p)), None)
    via_isl.append((it, ib))
    if it is not None and ib is not None:
        j(("top", it), ("bottom", ib))
keep = {l: [i for i in range(len(isl[l])) if f((l, i)) == f("GND")] for l in L}
kept_vias = [(x, y) for (x, y), (it, ib) in zip(vias, via_isl) if it in keep["top"] and ib in keep["bottom"]]

out = [e for e in d if e["type"] != "pcb_copper_pour"]
for l in L:
    polys = []
    for i in keep[l]:
        g = isl[l][i]
        polys.append({"exterior": [list(c) for c in g.exterior.coords], "interiors": [[list(c) for c in r.coords] for r in g.interiors]})
    out.append({"type": "pcb_copper_pour", "pcb_copper_pour_id": f"gnd_pour_{l}", "layer": l, "net_name": "GND", "polygons": polys})
for k, (x, y) in enumerate(kept_vias):
    out.append({"type": "pcb_via", "pcb_via_id": f"stitch_{k}", "x": x, "y": y, "outer_diameter": VIA_OD, "hole_diameter": VIA_HOLE,
                "layers": ["top", "bottom"], "from_layer": "top", "to_layer": "bottom", "net_name": "GND"})
json.dump(out, open(dst, "w"))
for l in L:
    kept_area = sum(isl[l][i].area for i in keep[l])
    print(f"{l} pour: {len(keep[l])} islands kept, {len(isl[l]) - len(keep[l])} dropped, area {kept_area:.1f} mm2")
print(f"stitching vias: {len(kept_vias)} (of {len(vias)} candidates); board {board.area:.1f} mm2")
