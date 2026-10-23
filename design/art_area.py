"""Bottom-side area free for silkscreen art.
Allowed = board inset EDGE, minus bottom pads / exposed copper (mask openings) + PAD_CLR, minus every drill
(vias at their pad size, plated slots at their ring, NPTH) + HOLE_CLR, minus the bottom pad labels + LABEL_CLR.
Writes art_area.json (polygons, centred board mm, as seen from the TOP / Gerber frame),
art_area_view.svg (seen from below, 1 unit = 1 mm) and art placeholder regions appended to a copy of B_SilkScreen.
Usage: python3 -I art_area.py final.circuit.json gerber_dir out_dir"""
import json, sys, os
from shapely.geometry import Point, Polygon, box, LineString, mapping
from shapely.ops import unary_union
from shapely.affinity import scale
EDGE, PAD_CLR, HOLE_CLR, LABEL_CLR = 0.3, 0.2, 0.15, 0.6   # labels get a clear box so they stay readable
cj, gdir, odir = sys.argv[1:4]
d = json.load(open(cj))
b = next(e for e in d if e["type"] == "pcb_board")
board = Polygon([(p["x"], p["y"]) for p in b["outline"]])
obs = []
for e in d:
    t = e["type"]
    if t == "pcb_smtpad" and e["layer"] == "bottom":
        obs.append((Point(e["x"], e["y"]).buffer(e["radius"]) if e.get("shape") == "circle" else box(e["x"] - e["width"] / 2, e["y"] - e["height"] / 2, e["x"] + e["width"] / 2, e["y"] + e["height"] / 2)).buffer(PAD_CLR))
    elif t == "pcb_via":
        obs.append(Point(e["x"], e["y"]).buffer(e["outer_diameter"] / 2 + HOLE_CLR))
    elif t == "pcb_hole":
        obs.append(Point(e["x"], e["y"]).buffer(e["hole_diameter"] / 2 + PAD_CLR + 0.1))
    elif t == "pcb_plated_hole":
        if e["shape"] == "circle":
            obs.append(Point(e["x"], e["y"]).buffer(e["outer_diameter"] / 2 + PAD_CLR))
        else:
            w, h = e["outer_width"], e["outer_height"]
            obs.append(box(e["x"] - w / 2, e["y"] - h / 2, e["x"] + w / 2, e["y"] + h / 2).buffer(PAD_CLR))
# bottom labels as printed
sys.argv = ["silk_text.py", gdir]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import silk_text as st
ob = st.obstacles(cj, "bottom")
labels = st.place(st.LABELS, True, ob)
# one clean rectangle per pad group (pads + their labels), squared off to the nearby board edges
BLOCK_CLR = 0.5
bpads = [box(e["x"] - e["width"] / 2, e["y"] - e["height"] / 2, e["x"] + e["width"] / 2, e["y"] + e["height"] / 2)
         for e in d if e["type"] == "pcb_smtpad" and e["layer"] == "bottom" and e.get("shape") != "circle"]   # circle = fish pad
parts = list(getattr(labels, "geoms", [labels]))
bx0, by0, bx1, by1 = board.bounds
for side in (-1, 1):      # jack end (y < 0) and USB-C end (y > 0)
    g = unary_union([p for p in bpads + parts if (p.centroid.y > 0) == (side > 0)])
    x0, y0, x1, y1 = g.buffer(BLOCK_CLR).bounds
    if x0 - bx0 < 1.5: x0 = bx0          # snap to an edge when the gap to it would only be a sliver
    if bx1 - x1 < 1.5: x1 = bx1
    if y0 - by0 < 1.5: y0 = by0
    if by1 - y1 < 1.5: y1 = by1
    obs.append(box(x0, y0, x1, y1))
    print(f"label block {'USB-C end' if side > 0 else 'jack end'}: x {x0:.2f}..{x1:.2f}, y {y0:.2f}..{y1:.2f}")
area = board.buffer(-EDGE, join_style=1).difference(unary_union(obs))
area = area.buffer(-0.1).buffer(0.1)   # drop slivers
polys = [p for p in getattr(area, "geoms", [area]) if p.area > 1.0]
area = unary_union(polys)
json.dump(mapping(area), open(f"{odir}/art_area.json", "w"))
print(f"art area {area.area:.1f} mm2 of board {board.area:.1f} mm2 in {len(polys)} pieces; bounds {tuple(round(v,2) for v in area.bounds)}")
# placeholder fill appended to a COPY of the bottom silk
def fmt(v): return str(int(round(v * 1e6)))
out = ["G04 art placeholder*"]
for p in polys:
    for ring, pol in [(p.exterior, "D")] + [(r, "C") for r in p.interiors]:
        pts = list(ring.coords)
        out += [f"%LP{pol}*%", "G36*", f"X{fmt(pts[0][0])}Y{fmt(pts[0][1])}D02*"] + [f"X{fmt(x)}Y{fmt(y)}D01*" for x, y in pts[1:]] + ["G37*"]
out.append("%LPD*%")
txt = open(f"{gdir}/B_SilkScreen.gbr").read()
# insert BEFORE the labels: the placeholder's clear-polarity holes would otherwise erase the label text drawn earlier
i = txt.find("G04 bottom labels")
assert i > 0
open(f"{odir}/B_SilkScreen_art_placeholder.gbr", "w").write(txt[:i] + "\n".join(out) + "\n" + txt[i:])
# SVG seen from below (mirror x), mm units, with the board outline
v = scale(area, -1, 1, origin=(0, 0)); bo = scale(board, -1, 1, origin=(0, 0))
minx, miny, maxx, maxy = bo.bounds
def path(g):
    s = ""
    for p in getattr(g, "geoms", [g]):
        for r in [p.exterior] + list(p.interiors):
            c = list(r.coords); s += "M" + " L".join(f"{x:.3f},{-y:.3f}" for x, y in c) + " Z "
    return s
W, H = maxx - minx, maxy - miny
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W:.2f}mm" height="{H:.2f}mm" viewBox="{minx:.3f} {-maxy:.3f} {W:.3f} {H:.3f}">
<path d="{path(bo)}" fill="#2f6b3a"/>
<path d="{path(v)}" fill="#ffffff" fill-rule="evenodd"/>
</svg>'''
open(f"{odir}/art_area_view.svg", "w").write(svg)
