"""Independent electrical check from the exact fabrication files.

Rebuilds copper connectivity from the Gerber copper layers and the plated drill file only (not from the design source):
each layer's copper is unioned into islands, and plated holes/slots join top and bottom islands. Pads are then located by
position (from the circuit JSON) to name what each net touches. Compares against the intended netlist.
Compares against the circuit JSON netlist (source traces/nets), generic for any design.
Usage: python3 -I gerber_netcheck2.py gerbers.zip final.circuit.json
"""
import json
import math
import sys
import tempfile
import zipfile
import warnings

from gerbonara import ExcellonFile, GerberFile
from gerbonara import graphic_primitives as gp
from gerbonara.utils import MM
from shapely.geometry import LineString, Point, Polygon, box
from shapely.affinity import rotate
from shapely.ops import unary_union

warnings.filterwarnings("ignore")
zpath, cj = sys.argv[1:3]
tmp = tempfile.mkdtemp()
zipfile.ZipFile(zpath).extractall(tmp)


def prim_geo(p):
    if isinstance(p, gp.Circle):
        return Point(p.x, p.y).buffer(p.r, 48)
    if isinstance(p, gp.Line):
        return LineString([(p.x1, p.y1), (p.x2, p.y2)]).buffer(p.width / 2, 24) if (p.x1, p.y1) != (p.x2, p.y2) else Point(p.x1, p.y1).buffer(p.width / 2, 24)
    if isinstance(p, gp.Rectangle):
        return rotate(box(p.x - p.w / 2, p.y - p.h / 2, p.x + p.w / 2, p.y + p.h / 2), p.rotation, origin=(p.x, p.y), use_radians=True)
    if isinstance(p, gp.ArcPoly):
        pts = [tuple(q) for q in p.outline]
        return Polygon(pts).buffer(0) if len(pts) >= 3 else None
    if isinstance(p, gp.Arc):
        a0, a1 = math.atan2(p.y1 - p.cy, p.x1 - p.cx), math.atan2(p.y2 - p.cy, p.x2 - p.cx)
        r = math.hypot(p.x1 - p.cx, p.y1 - p.cy)
        if p.clockwise and a1 > a0: a1 -= 2 * math.pi
        if not p.clockwise and a1 < a0: a1 += 2 * math.pi
        n = 32
        return LineString([(p.cx + r * math.cos(a0 + (a1 - a0) * k / n), p.cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]).buffer(p.width / 2)
    raise TypeError(type(p).__name__)


def layer(fname):
    geo = Polygon()
    for o in GerberFile.open(f"{tmp}/{fname}").objects:
        for p in o.to_primitives(unit=MM):
            g = prim_geo(p)
            if g is None or g.is_empty:
                continue
            geo = geo.union(g) if getattr(p, "polarity_dark", True) else geo.difference(g)
    return list(getattr(geo, "geoms", [geo]))


top, bot = layer("F_Cu.gbr"), layer("B_Cu.gbr")
drills = []
for o in ExcellonFile.open(f"{tmp}/drill-L1-L2.drl").objects:
    for p in o.to_primitives(unit=MM):
        drills.append(prim_geo(p))

# islands: ("T", i) / ("B", i); union-find joined by plated drills
parent = {}
def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
def join(a, b): parent[find(a)] = find(b)
for i in range(len(top)): find(("T", i))
for i in range(len(bot)): find(("B", i))
for h in drills:
    ts = [i for i, g in enumerate(top) if g.intersects(h)]
    bs = [i for i, g in enumerate(bot) if g.intersects(h)]
    ids = [("T", i) for i in ts] + [("B", i) for i in bs]
    for a in ids[1:]: join(ids[0], a)

# intended nets from the circuit JSON
d = json.load(open(cj))
T = {}
for e in d:
    T.setdefault(e["type"], []).append(e)
src_port = {e["source_port_id"]: e for e in T["source_port"]}
src_comp = {e["source_component_id"]: e for e in T["source_component"]}
pcb_port = {e["pcb_port_id"]: e for e in T["pcb_port"]}
sparent = {}
def sfind(x):
    sparent.setdefault(x, x)
    while sparent[x] != x:
        sparent[x] = sparent[sparent[x]]; x = sparent[x]
    return x
used = set()
for t in T["source_trace"]:
    p = list(t.get("connected_source_port_ids", [])) + [f"net:{n}" for n in t.get("connected_source_net_ids", [])]
    used.update(t.get("connected_source_port_ids", []))
    for q in p[1:]:
        sparent[sfind(p[0])] = sfind(q)

pads = []
for e in d:
    if e["type"] in ("pcb_smtpad", "pcb_plated_hole") and e.get("pcb_port_id") in pcb_port:
        spid = pcb_port[e["pcb_port_id"]]["source_port_id"]
        sp = src_port[spid]
        nm = f"{src_comp[sp['source_component_id']]['name']}.{sp['name']}"
        lay = e.get("layer", "top") if e["type"] == "pcb_smtpad" else "top"
        pads.append((nm, spid, lay, e["x"], e["y"]))

island_of, problems = {}, []
for nm, spid, lay, x, y in pads:
    pt = Point(x, y)
    src = bot if lay == "bottom" else top
    hits = [i for i, g in enumerate(src) if g.contains(pt)]
    if not hits:
        problems.append(f"pad {nm} has no copper under it"); continue
    island_of[(nm, spid)] = find(("B" if lay == "bottom" else "T", hits[0]))

intended = {}
for (nm, spid), r in island_of.items():
    if spid in used:
        intended.setdefault(sfind(spid), set()).add((nm, r))
by_root = {}
for net, mem in intended.items():
    roots = {r for _, r in mem}
    if len(roots) > 1:
        groups = {}
        for nm, r in mem: groups.setdefault(r, []).append(nm)
        problems.append("OPEN: " + " | ".join(", ".join(sorted(v)) for v in groups.values()))
    for r in roots:
        by_root.setdefault(r, set()).add(net)
for r, ns in by_root.items():
    if len(ns) > 1:
        names = sorted(nm for (nm, spid), rr in island_of.items() if rr == r)
        problems.append(f"SHORT: {len(ns)} nets share copper: {names[:12]}")
# unused pads must not touch any net
import re as _re
base_root = {nm: r for (nm, spid), r in island_of.items() if spid in used}
for (nm, spid), r in island_of.items():
    sp_ = src_port[spid]
    hints = {h for h in sp_.get("port_hints", []) if h.startswith("pin")}
    twins = [r2 for (nm2, spid2), r2 in island_of.items() if spid2 in used and src_port[spid2]["source_component_id"] == sp_["source_component_id"]
             and hints & {h for h in src_port[spid2].get("port_hints", []) if h.startswith("pin")}]
    if spid not in used and r in twins:
        continue   # second pad of the same footprint pin (e.g. USB-C shell slots)
    if spid not in used and r in by_root:
        problems.append(f"SHORT: unconnected pad {nm} touches a net")
print(f"copper islands: top {len(top)}, bottom {len(bot)}; plated holes {len(drills)}; intended nets {len(intended)}")
print("RESULT:", "PASS" if not problems else "FAIL")
for p in problems: print("  -", p)
