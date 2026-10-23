"""GND via spots near the U1 exposed pad that sit fully inside both GND pours (so the via joins EP, top pour and
bottom pour), outside the photo face keepouts, with hole spacing >= 0.56 mm to other nets and >= 0.3 mm to GND holes.
Usage: python3 -I epvia2.py poured.json"""
import json, sys, numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
d = json.load(open(sys.argv[1]))
pour = {p["layer"]: unary_union([Polygon(x["exterior"], x["interiors"]).buffer(0) for x in p["polygons"]]) for p in d if p["type"] == "pcb_copper_pour"}
holes = [(e["net_name"], e["x"], e["y"], e["hole_diameter"]) for e in d if e["type"] == "pcb_via"]
holes += [("?", e["x"], e["y"], 1.0) for e in d if e["type"] in ("pcb_plated_hole", "pcb_hole")]
faces = [box(f["x0"], f["y0"], f["x1"], f["y1"]) for f in json.load(open("art/face_keepout.json"))]
ep = box(-1.55, -4.5, 1.55, -1.4)
res = []
for x in np.arange(-4, 4.01, 0.05):
    for y in np.arange(-8, 2.01, 0.05):
        v = Point(x, y).buffer(0.3)
        if not (v.within(pour["top"]) and v.within(pour["bottom"])): continue
        if any(v.intersects(f) for f in faces): continue
        if any(((hx-x)**2+(hy-y)**2)**0.5 - hd/2 - 0.15 < (0.3 if n == "GND" else 0.56) for n, hx, hy, hd in holes): continue
        res.append((round(v.distance(ep), 2), round(float(x), 2), round(float(y), 2)))
res.sort(); print(len(res))
pick=[]
for r in res:
    if all(((r[1]-p[1])**2+(r[2]-p[2])**2)**0.5>0.9 for p in pick): pick.append(r)
print(pick[:12])
