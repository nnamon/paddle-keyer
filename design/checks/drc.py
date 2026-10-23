"""Independent DRC + connectivity check on a final circuit JSON (JLCPCB 2-layer rules).

Rebuilds copper per layer with shapely, derives connectivity from copper contact,
and compares it with the intended netlist (source_trace connections).
Usage: python3 -I drc.py final.circuit.json [plot.png]
"""
import json
import sys
from itertools import combinations

from shapely.affinity import rotate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

RULES = dict(clearance=0.15, trace=0.15, via_hole=0.3, via_pad=0.6, edge=0.25,
             npth_to_copper=0.25, hole_to_hole=0.5, slot_width=0.5)

d = json.load(open(sys.argv[1]))
T = {}
for e in d:
    T.setdefault(e["type"], []).append(e)

src_port = {e["source_port_id"]: e for e in T["source_port"]}
src_comp = {e["source_component_id"]: e for e in T["source_component"]}
pcb_port = {e["pcb_port_id"]: e for e in T["pcb_port"]}

parent = {}
def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x
for t in T["source_trace"]:
    p = list(t.get("connected_source_port_ids", [])) + [f"net:{n}" for n in t.get("connected_source_net_ids", [])]
    for q in p[1:]:
        parent[find(p[0])] = find(q)

def label(pid):
    sp = src_port[pcb_port[pid]["source_port_id"]]
    return f"{src_comp[sp['source_component_id']]['name']}.{sp['name']}"

def net(pid):
    return find(pcb_port[pid]["source_port_id"]) if pid else None

items = []  # dict(name, port, geom{layer: geom}, kind)
problems, notes = [], []

def rect(x, y, w, h, rot=0):
    g = box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    return rotate(g, rot, origin=(x, y)) if rot else g

def pill(x, y, w, h, rot=0):
    r = min(w, h) / 2
    if w >= h:
        g = LineString([(x - w / 2 + r, y), (x + w / 2 - r, y)]).buffer(r)
    else:
        g = LineString([(x, y - h / 2 + r), (x, y + h / 2 - r)]).buffer(r)
    return rotate(g, rot, origin=(x, y)) if rot else g

for e in T.get("pcb_smtpad", []):
    s = e["shape"]
    if s == "rect":
        g = rect(e["x"], e["y"], e["width"], e["height"])
    elif s == "rotated_rect":
        g = rect(e["x"], e["y"], e["width"], e["height"], e.get("ccw_rotation", 0))
    elif s == "circle":
        g = Point(e["x"], e["y"]).buffer(e["radius"])
    else:
        raise SystemExit(f"unhandled smtpad {s}")
    pid = e.get("pcb_port_id")
    items.append(dict(name=label(pid) if pid else "pad", port=pid, geom={e["layer"]: g}, kind="pad"))

drills = []  # (geom, plated, name)
for e in T.get("pcb_plated_hole", []):
    s = e["shape"]
    if s == "circle":
        g = Point(e["x"], e["y"]).buffer(e["outer_diameter"] / 2)
        h = Point(e["x"], e["y"]).buffer(e["hole_diameter"] / 2)
    elif s == "pill":
        g = pill(e["x"], e["y"], e["outer_width"], e["outer_height"], e.get("ccw_rotation", 0))
        h = pill(e["x"], e["y"], e["hole_width"], e["hole_height"], e.get("ccw_rotation", 0))
        if min(e["hole_width"], e["hole_height"]) < RULES["slot_width"] - 1e-3:
            problems.append(f"plated slot narrower than {RULES['slot_width']}mm")
        notes.append(f"plated slot {e['hole_width']:.3f} x {e['hole_height']:.3f} mm at ({e['x']:.2f},{e['y']:.2f})")
    else:
        raise SystemExit(f"unhandled plated hole {s}")
    pid = e.get("pcb_port_id")
    items.append(dict(name=label(pid) if pid else "pth", port=pid, geom={l: g for l in e["layers"]}, kind="pth"))
    drills.append((h, True, label(pid) if pid else "pth"))

for e in T.get("pcb_hole", []):
    h = Point(e["x"], e["y"]).buffer(e["hole_diameter"] / 2)
    drills.append((h, False, f"NPTH({e['x']:.2f},{e['y']:.2f})"))

for e in T.get("pcb_via", []):
    g = Point(e["x"], e["y"]).buffer(e["outer_diameter"] / 2)
    h = Point(e["x"], e["y"]).buffer(e["hole_diameter"] / 2)
    if e["hole_diameter"] < RULES["via_hole"] - 1e-6 or e["outer_diameter"] < RULES["via_pad"] - 1e-6:
        problems.append(f"via at ({e['x']:.2f},{e['y']:.2f}) is {e['hole_diameter']}/{e['outer_diameter']}mm")
    items.append(dict(name=f"via({e['x']:.2f},{e['y']:.2f})", port=None, geom={l: g for l in e["layers"]}, kind="via"))
    drills.append((h, True, f"via({e['x']:.2f},{e['y']:.2f})"))

for e in T.get("pcb_copper_pour", []):
    for k, p in enumerate(e["polygons"]):
        items.append(dict(name=f"pour:{e.get('net_name')}[{k}]", port=None, geom={e["layer"]: Polygon(p["exterior"], p["interiors"])}, kind="pour"))

trace_names = {e["source_trace_id"]: e.get("name") for e in T["source_trace"]}
for t in T.get("pcb_trace", []):
    per = {}
    pts = t["route"]
    for a, b in zip(pts, pts[1:]):
        if a["route_type"] == "via" and b["route_type"] == "via":
            problems.append(f"trace {trace_names.get(t.get('source_trace_id'))}: via at ({a['x']:.2f},{a['y']:.2f}) followed directly by via at ({b['x']:.2f},{b['y']:.2f}) — no copper between them")
        if a["route_type"] == "wire" and b["route_type"] in ("wire", "via"):
            la = a["layer"]
            if b["route_type"] == "wire" and b["layer"] != la:
                continue
            w = a.get("width", 0.15)
            if w < RULES["trace"] - 1e-6:
                problems.append(f"trace {trace_names.get(t.get('source_trace_id'))} width {w}")
            per.setdefault(la, []).append(LineString([(a["x"], a["y"]), (b["x"], b["y"])]).buffer(w / 2, cap_style=1))
        elif a["route_type"] == "via" and b["route_type"] == "wire":
            w = b.get("width", 0.15)
            per.setdefault(b["layer"], []).append(LineString([(a["x"], a["y"]), (b["x"], b["y"])]).buffer(w / 2, cap_style=1))
    # one item per physically connected piece, so a gap inside a single trace shows up as an OPEN
    for l, g in per.items():
        u = unary_union(g)
        for k, piece in enumerate(u.geoms if hasattr(u, "geoms") else [u]):
            items.append(dict(name=f"trace:{trace_names.get(t.get('source_trace_id'))}[{l}{k}]", port=None,
                              geom={l: piece}, kind="trace"))

# ---------------- connectivity from copper contact
cp = list(range(len(items)))
def cf(x):
    while cp[x] != x:
        cp[x] = cp[cp[x]]
        x = cp[x]
    return x
for i, j in combinations(range(len(items)), 2):
    for layer, gi in items[i]["geom"].items():
        gj = items[j]["geom"].get(layer)
        if gj is not None and gi.intersects(gj):
            cp[cf(i)] = cf(j)
groups = {}
for i in range(len(items)):
    groups.setdefault(cf(i), []).append(i)

used_ports = {p for t in T["source_trace"] for p in t["connected_source_port_ids"]}
net_groups = {}
for gid, mem in groups.items():
    ns = {net(items[i]["port"]) for i in mem if items[i]["port"] and pcb_port[items[i]["port"]]["source_port_id"] in used_ports}
    pads = sorted(items[i]["name"] for i in mem if items[i]["port"])
    if len(ns) > 1:
        problems.append(f"SHORT between nets: {pads}")
    for n in ns:
        net_groups.setdefault(n, set()).add(gid)
    if not ns and any(items[i]["kind"] in ("trace", "via") for i in mem):
        problems.append(f"floating copper: {[items[i]['name'] for i in mem]}")
for n, gs in net_groups.items():
    if len(gs) > 1:
        members = sorted(label(p["pcb_port_id"]) for p in T["pcb_port"] if net(p["pcb_port_id"]) == n)
        problems.append(f"OPEN: net {members} split into {len(gs)} pieces")
        for g in gs:
            print("   piece:", sorted(items[i]["name"] for i in groups[g] if items[i]["port"]))

# ---------------- clearances
worst = (9, "", "")
for i, j in combinations(range(len(items)), 2):
    if cf(i) == cf(j):
        continue
    for layer, gi in items[i]["geom"].items():
        gj = items[j]["geom"].get(layer)
        if gj is None:
            continue
        dist = gi.distance(gj)
        if dist < worst[0]:
            worst = (dist, f"{items[i]['name']} / {items[j]['name']}", layer)
        if dist < RULES["clearance"] - 1e-6:
            problems.append(f"CLEARANCE {dist:.3f} on {layer}: {items[i]['name']} vs {items[j]['name']}")

# copper vs NPTH, drill vs drill
for h, plated, name in drills:
    if plated:
        continue
    for it in items:
        for layer, g in it["geom"].items():
            dist = g.distance(h)
            if dist < RULES["npth_to_copper"]:
                problems.append(f"NPTH {name} only {dist:.3f}mm from {it['name']} ({layer})")
min_hh = (9, "")
for (h1, p1, n1), (h2, p2, n2) in combinations(drills, 2):
    dist = h1.distance(h2)
    if dist < min_hh[0]:
        min_hh = (dist, f"{n1} / {n2}")
if min_hh[0] < RULES["hole_to_hole"]:
    problems.append(f"drill-to-drill {min_hh[0]:.3f}mm: {min_hh[1]}")

# board edge
b = T["pcb_board"][0]
outline = Polygon([(p["x"], p["y"]) for p in b["outline"]])
inner = outline.buffer(-RULES["edge"])
min_edge = (9, "")
for it in items:
    for layer, g in it["geom"].items():
        dist = outline.exterior.distance(g) if outline.contains(g) else -1
        if dist < min_edge[0]:
            min_edge = (dist, it["name"])
        if not inner.contains(g):
            problems.append(f"EDGE: {it['name']} ({layer}) within {RULES['edge']}mm of the outline")
for h, plated, name in drills:
    dist = outline.exterior.distance(h) if outline.contains(h) else -1
    if dist < 0.3:
        notes.append(f"drill {name} is {dist:.2f}mm from the board edge")

minx, miny, maxx, maxy = outline.bounds
print(f"board {maxx - minx:.2f} x {maxy - miny:.2f} mm; items {len(items)}; copper groups {len(groups)}; nets {len(net_groups)}")
print(f"tightest copper gap {worst[0]:.3f}mm ({worst[1]}, {worst[2]})")
print(f"closest copper to edge {min_edge[0]:.3f}mm ({min_edge[1]}); closest drills {min_hh[0]:.3f}mm ({min_hh[1]})")
for n in notes:
    print("note:", n)
print("PROBLEMS:" if problems else "No problems found.")
for p in problems:
    print(" -", p)

if len(sys.argv) > 2:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    netcol = {}
    pal = ["#d1495b", "#1b6ca8", "#2a9d8f", "#e9a100", "#7b4fa3", "#6a994e", "#e76f51", "#444"]
    def colour(it, gid):
        ns = [net(items[i]["port"]) for i in groups[gid] if items[i]["port"] and pcb_port[items[i]["port"]]["source_port_id"] in used_ports]
        key = ns[0] if ns else None
        if key not in netcol:
            netcol[key] = pal[len(netcol) % len(pal)] if key else "#bbbbbb"
        return netcol[key]
    fig, axes = plt.subplots(1, 2, figsize=(18, 6.4))
    for ax, layer in zip(axes, ("top", "bottom")):
        ax.set_title(f"{layer.upper()} copper (colour = net)  — viewed from top", fontsize=12)
        ax.plot(*outline.exterior.xy, color="#666", lw=1.2)
        for i, it in enumerate(items):
            g = it["geom"].get(layer)
            if g is None:
                continue
            c = colour(it, cf(i))
            for p in (g.geoms if hasattr(g, "geoms") else [g]):
                ax.fill(*p.exterior.xy, fc=c, ec=c, lw=0.2, alpha=0.9)
        for h, plated, name in drills:
            ax.fill(*h.exterior.xy, fc="white", ec="#333" if not plated else "#000", lw=0.6)
        ax.set_aspect("equal")
        ax.set_xlim(minx - 0.6, maxx + 0.6)
        ax.set_ylim(miny - 0.6, maxy + 0.6)
        ax.grid(alpha=0.15)
    plt.tight_layout()
    plt.savefig(sys.argv[2], dpi=110)
    print("plot:", sys.argv[2])
sys.exit(1 if problems else 0)
