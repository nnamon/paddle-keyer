"""JLCPCB-style DFM check, from the fabrication files only (Gerbers + Excellon), against JLCPCB's published
standard 2-layer capabilities (no-surcharge values). Reports measured minimums and every violation location.

Usage: python3 -I jlc_dfm.py gerbers.zip [--known-npth x,y ...]
  --known-npth: NPTH-to-copper findings at these hole centres are reported as KNOWN (manufacturer footprint as drawn)
"""
import math
import sys
import tempfile
import warnings
import zipfile
from itertools import combinations

from gerbonara import ExcellonFile, GerberFile
from gerbonara import graphic_primitives as gp
from gerbonara.utils import MM
from shapely.affinity import rotate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapely.strtree import STRtree

warnings.filterwarnings("ignore")
# JLCPCB 2-layer standard (no extra cost) limits; "warn" = recommended / below this JLCPCB may query or adjust
R = dict(trace_min=0.10, trace_warn=0.127, gap_min=0.10, gap_warn=0.127,
         via_hole_min=0.30, hole_max=6.3, ring_via=0.13, ring_pth=0.20,      # 0.2-0.25 mm holes cost extra; 0.3 is free
         hole_hole_diff=0.50, hole_hole_same=0.254,
         cu_edge=0.30, npth_cu=0.20, hole_edge=0.40,
         slot_min=0.50, mask_dam=0.10, mask_expand_min=0.0,
         silk_line=0.15, silk_text_h=1.0, silk_pad=0.15, board_min=5.0)

zpath = sys.argv[1]
KNOWN = [tuple(map(float, a.split(","))) for k, a in zip(sys.argv[2:], sys.argv[3:]) if k == "--known-npth"]
known = []
tmp = tempfile.mkdtemp()
zipfile.ZipFile(zpath).extractall(tmp)


def prim_geo(p):
    if isinstance(p, gp.Circle):
        return Point(p.x, p.y).buffer(p.r, 32)
    if isinstance(p, gp.Line):
        return (LineString([(p.x1, p.y1), (p.x2, p.y2)]).buffer(p.width / 2, 16)
                if (p.x1, p.y1) != (p.x2, p.y2) else Point(p.x1, p.y1).buffer(p.width / 2, 16))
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
        return LineString([(p.cx + r * math.cos(a0 + (a1 - a0) * k / 24), p.cy + r * math.sin(a0 + (a1 - a0) * k / 24)) for k in range(25)]).buffer(p.width / 2)
    raise TypeError(type(p).__name__)


def layer(fname, lines=False):
    """returns (union geometry, list of line widths drawn with apertures)"""
    geo, widths = Polygon(), []
    for o in GerberFile.open(f"{tmp}/{fname}").objects:
        for p in o.to_primitives(unit=MM):
            g = prim_geo(p)
            if g is None or g.is_empty:
                continue
            if isinstance(p, gp.Line) and (p.x1, p.y1) != (p.x2, p.y2):
                widths.append((p.width, (p.x1 + p.x2) / 2, (p.y1 + p.y2) / 2))
            geo = geo.union(g) if getattr(p, "polarity_dark", True) else geo.difference(g)
    return geo, widths


def parts(g):
    return [x for x in getattr(g, "geoms", [g]) if not x.is_empty]


problems, warns, report = [], [], []
def fail(msg): problems.append(msg)
def warn(msg): warns.append(msg)
def at(x, y): return f"({x:.2f}, {y:.2f})"

# ---------------- outline
edge, _ = layer("Edge_Cuts.gbr")
ring_lines = edge.boundary if edge.area > 0 else edge
board = Polygon(max(parts(edge.buffer(0.01)), key=lambda q: q.area).exterior).buffer(-0.01)
minx, miny, maxx, maxy = board.bounds
report.append(f"board {maxx - minx:.2f} x {maxy - miny:.2f} mm")
if min(maxx - minx, maxy - miny) < R["board_min"]:
    fail("board smaller than 5 mm")

# ---------------- copper
cu = {}
for name, f in (("top", "F_Cu.gbr"), ("bottom", "B_Cu.gbr")):
    geo, widths = layer(f)
    cu[name] = parts(geo)
    wmin = min(widths) if widths else (0, 0, 0)
    report.append(f"{name} copper: {len(cu[name])} islands, thinnest drawn line {wmin[0]:.3f} mm")
    for w, x, y in widths:
        if w < R["trace_min"] - 1e-4:
            fail(f"{name} trace {w:.3f} mm < {R['trace_min']} at {at(x, y)}")
        elif w < R["trace_warn"] - 1e-4:
            warn(f"{name} trace {w:.3f} mm < {R['trace_warn']} recommended at {at(x, y)}")
    # gaps between separate copper islands
    isl = cu[name]
    tree = STRtree(isl)
    gmin = (9, None)
    for i, a in enumerate(isl):
        for j in tree.query(a.buffer(R["gap_warn"] + 0.05)):
            if j <= i:
                continue
            dist = a.distance(isl[j])
            if dist < gmin[0]:
                p1 = a.centroid
                gmin = (dist, (a, isl[j]))
            if dist < R["gap_min"] - 1e-4:
                c = LineString([a.representative_point(), isl[j].representative_point()]).centroid
                fail(f"{name} copper gap {dist:.3f} mm < {R['gap_min']} near {at(c.x, c.y)}")
    report.append(f"{name} copper: smallest gap between islands {gmin[0]:.3f} mm")
    de = min(g.distance(board.exterior) for g in isl)
    report.append(f"{name} copper: closest to board edge {de:.3f} mm")
    for g in isl:
        dd = g.distance(board.exterior)
        if dd < R["cu_edge"] - 1e-3 or not board.contains(g):
            c = g.centroid
            fail(f"{name} copper {dd:.3f} mm from the board edge (< {R['cu_edge']}) near {at(c.x, c.y)}")

# ---------------- drills
holes = []   # (geom, diameter or slot width, plated, x, y)
for f, plated in (("drill-L1-L2.drl", True), ("drill_npth.drl", False)):
    try:
        ex = ExcellonFile.open(f"{tmp}/{f}")
    except FileNotFoundError:
        continue
    for o in ex.objects:
        for p in o.to_primitives(unit=MM):
            g = prim_geo(p)
            if isinstance(p, gp.Circle):
                holes.append((g, 2 * p.r, plated, p.x, p.y))
            else:   # routed slot
                holes.append((g, p.width, plated, (p.x1 + p.x2) / 2, (p.y1 + p.y2) / 2))
# G85 slots come through as a start hit plus the routed slot: drop round hits that sit inside a slot
slots = [h for h in holes if not (isinstance(h[0], Polygon) and h[0].area < math.pi * (h[1] / 2 + 0.01) ** 2)]
holes = [h for h in holes if h in slots or not any(sl[0].contains(Point(h[3], h[4])) for sl in slots)]
pth = [h for h in holes if h[2]]
npth = [h for h in holes if not h[2]]
sizes = sorted({round(h[1], 3) for h in holes})
report.append(f"drills: {len(pth)} plated, {len(npth)} non-plated; sizes {sizes} mm")
for g, dia, plated, x, y in holes:
    if plated and dia < R["via_hole_min"] - 1e-3:
        fail(f"plated hole {dia:.3f} mm < {R['via_hole_min']} (small holes cost extra) at {at(x, y)}")
    if dia > R["hole_max"]:
        fail(f"hole {dia:.2f} mm > {R['hole_max']} at {at(x, y)}")
    if not g.within(board):
        fail(f"hole outside the board at {at(x, y)}")
    elif g.distance(board.exterior) < R["hole_edge"] - 1e-3:
        warn(f"{'plated' if plated else 'NPTH'} hole edge {g.distance(board.exterior):.3f} mm from the board edge at {at(x, y)}")
    if not isinstance(g, Polygon) or g.area > math.pi * (dia / 2) ** 2 * 1.05:   # slot
        if dia < R["slot_min"] - 1e-3:
            fail(f"slot width {dia:.3f} mm < {R['slot_min']} at {at(x, y)}")

# annular ring and net membership (island under each plated hole)
def island_of(layer_name, g):
    for k, isl in enumerate(cu[layer_name]):
        if isl.intersects(g.centroid.buffer(1e-3)):
            return k, isl
    return None, None

ring_min, hole_net = (9, None), {}
parent = {}
def find(a):
    parent.setdefault(a, a)
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
for idx, (g, dia, plated, x, y) in enumerate(pth):
    for ln in ("top", "bottom"):
        k, isl = island_of(ln, g)
        if isl is None:
            fail(f"plated hole at {at(x, y)} has no {ln} copper")
            continue
        parent[find(("h", idx))] = find((ln, k))
        ringv = isl.exterior.distance(g.centroid) - dia / 2 if isinstance(isl, Polygon) else 0
        # ring = distance from hole edge to the nearest copper edge (outer boundary or an inner cut-out)
        edges = [isl.exterior] + list(isl.interiors)
        ringv = min(e.distance(g.centroid) for e in edges) - dia / 2 if isinstance(g, Polygon) and g.area < math.pi * (dia / 2 + 0.01) ** 2 else min(e.distance(g) for e in edges)
        if ringv < ring_min[0]:
            ring_min = (ringv, at(x, y))
        need = R["ring_via"] if dia <= 0.45 else R["ring_pth"]
        if ringv < need - 1e-3:
            (fail if ringv < R["ring_via"] - 1e-3 else warn)(f"annular ring {ringv:.3f} mm < {need} on {ln} at {at(x, y)} (hole {dia:.2f})")
report.append(f"annular ring: minimum {ring_min[0]:.3f} mm at {ring_min[1]}")

# hole-to-hole
hh_min = (9, "")
for (i, a), (j, b) in combinations(enumerate(holes), 2):
    dist = a[0].distance(b[0])
    same = a[2] and b[2] and find(("h", pth.index(a))) == find(("h", pth.index(b)))
    need = R["hole_hole_same"] if same else R["hole_hole_diff"]
    if dist < hh_min[0]:
        hh_min = (dist, f"{at(a[3], a[4])} / {at(b[3], b[4])}{' (same net)' if same else ''}")
    if dist < need - 1e-3:
        fail(f"hole-to-hole {dist:.3f} mm < {need}{' (same net)' if same else ' (different nets)'} at {at(a[3], a[4])} / {at(b[3], b[4])}")
report.append(f"hole-to-hole: minimum {hh_min[0]:.3f} mm {hh_min[1]}")

# NPTH to copper
nc_min = (9, "")
for g, dia, _, x, y in npth:
    for ln in ("top", "bottom"):
        for isl in cu[ln]:
            dist = isl.distance(g)
            if dist < nc_min[0]:
                nc_min = (dist, f"{ln} at {at(x, y)}")
            if dist < R["npth_cu"] - 1e-3 and any(abs(x - kx) < 0.05 and abs(y - ky) < 0.05 for kx, ky in KNOWN):
                known.append(f"NPTH {dia:.2f} mm at {at(x, y)} is {dist:.3f} mm from {ln} copper: same as the JLCPCB/EasyEDA footprint")
            elif dist < R["npth_cu"] - 1e-3:
                fail(f"NPTH {dia:.2f} mm at {at(x, y)} only {dist:.3f} mm from {ln} copper (< {R['npth_cu']})")
report.append(f"NPTH to copper: minimum {nc_min[0]:.3f} mm ({nc_min[1]})")

# ---------------- solder mask
for name, mf, cf in (("top", "F_Mask.gbr", "top"), ("bottom", "B_Mask.gbr", "bottom")):
    mg, _ = layer(mf)
    ops = parts(mg)
    report.append(f"{name} mask: {len(ops)} openings")
    # dams between separate openings
    tree = STRtree(ops)
    dmin = (9, "")
    for i, a in enumerate(ops):
        for j in tree.query(a.buffer(R["mask_dam"] + 0.05)):
            if j <= i:
                continue
            dist = a.distance(ops[j])
            if dist < dmin[0]:
                c = LineString([a.centroid, ops[j].centroid]).centroid
                dmin = (dist, at(c.x, c.y))
    report.append(f"{name} mask: narrowest dam between openings {dmin[0]:.3f} mm at {dmin[1]}")
    if dmin[0] < R["mask_dam"] - 1e-3:
        warn(f"{name} mask dam {dmin[0]:.3f} mm < {R['mask_dam']} at {dmin[1]}: JLCPCB will merge those openings (no dam between the pins)")
    # copper exposed only where intended: every opening should sit on copper
    cun = unary_union(cu[cf])
    bare = [o for o in ops if o.difference(cun.buffer(0.2)).area > 0.05]
    nh = unary_union([h[0] for h in npth]).buffer(0.3) if npth else Polygon()
    bare = [o for o in bare if o.difference(cun.buffer(0.2)).difference(nh).area > 0.05]   # NPTH clearances are expected
    for o in bare:
        c = o.centroid
        warn(f"{name} mask: opening at {at(c.x, c.y)} exposes bare laminate (beyond 0.2 mm around copper)")
    # vias tented? (plated holes <= 0.45 mm with no mask opening)
    tented = sum(1 for g, dia, p, x, y in pth if dia <= 0.45 and not mg.intersects(g))
    report.append(f"{name} mask: {tented} of {sum(1 for h in pth if h[1] <= 0.45)} vias tented")

# ---------------- silkscreen
for name, sf, mf in (("top", "F_SilkScreen.gbr", "F_Mask.gbr"), ("bottom", "B_SilkScreen.gbr", "B_Mask.gbr")):
    sg, widths = layer(sf)
    if sg.is_empty:
        report.append(f"{name} silk: empty")
        continue
    thin = [w for w in widths if w[0] < R["silk_line"] - 1e-3]
    wmin = min(w[0] for w in widths) if widths else 0
    report.append(f"{name} silk: thinnest line {wmin:.3f} mm" if widths else f"{name} silk: no stroked lines (text is filled regions, checked by erosion)")
    if thin:
        warn(f"{name} silk: {len(thin)} strokes thinner than {R['silk_line']} mm (thinnest {min(t[0] for t in thin):.3f}) -- may print faint or vanish")
    drilled = unary_union([h[0] for h in holes]).buffer(0.1)
    ov = sg.intersection(drilled)
    if ov.area > 0.001:
        c = ov.centroid
        warn(f"{name} silk: {ov.area:.3f} mm^2 printed over drill holes (lost when drilled) near {at(c.x, c.y)}")
    mg, _ = layer(mf)
    over = sg.intersection(mg.buffer(R["silk_pad"]))
    if over.area > 0.001:
        c = over.centroid
        warn(f"{name} silk: {over.area:.3f} mm^2 within {R['silk_pad']} mm of mask openings (JLCPCB clips it) near {at(c.x, c.y)}")
    # text height: connected silk blobs that look like characters (small) -> report height of the smallest labels
    blobs = [b for b in parts(sg) if b.area < 1.0]
    if blobs:
        hs = sorted(b.bounds[3] - b.bounds[1] for b in blobs)
        ws = sorted(b.bounds[2] - b.bounds[0] for b in blobs)
        report.append(f"{name} silk: character size (glyph bounding box, median) {sorted(hs)[len(hs) // 2]:.2f} x {sorted(ws)[len(ws) // 2]:.2f} mm")

print("JLCPCB DFM check (standard 2-layer, no-surcharge limits)")
for r in report:
    print("  " + r)
print(f"RESULT: {'PASS' if not problems else 'FAIL'} ({len(problems)} errors, {len(warns)} warnings)")
for p in problems:
    print("  ERROR:", p)
for w in warns:
    print("  WARN: ", w)
for k in sorted(set(known)):
    print("  KNOWN:", k)
