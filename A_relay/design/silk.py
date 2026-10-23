"""Silkscreen cleanup and labels for the v0.0.2 keyer.

- drop every footprint text (refdes / TP names: no room on a 13 mm board)
- split footprint outlines: keep only the parts inside the board (inset 0.2) and >= 0.15 mm clear of exposed copper
- drop silk circles that touch copper
- add bottom labels for the pads and a title along the board
Usage: python3 -I silk.py in.circuit.json out.circuit.json
"""
import json
import sys

from shapely.geometry import LineString, MultiLineString, Point, Polygon, box
from shapely.ops import unary_union

src, dst = sys.argv[1:3]
d = json.load(open(src))
b = next(e for e in d if e["type"] == "pcb_board")
inner = Polygon([(p["x"], p["y"]) for p in b["outline"]]).buffer(-0.2)

copper = {"top": [], "bottom": []}
for e in d:
    if e["type"] == "pcb_smtpad":
        g = Point(e["x"], e["y"]).buffer(e["radius"]) if e["shape"] == "circle" else box(e["x"] - e["width"] / 2, e["y"] - e["height"] / 2, e["x"] + e["width"] / 2, e["y"] + e["height"] / 2)
        copper[e["layer"]].append(g)
    elif e["type"] == "pcb_plated_hole":
        w = e.get("outer_diameter") or e["outer_width"]; h = e.get("outer_diameter") or e["outer_height"]
        g = box(e["x"] - w / 2, e["y"] - h / 2, e["x"] + w / 2, e["y"] + h / 2)
        copper["top"].append(g); copper["bottom"].append(g)
    elif e["type"] == "pcb_hole":
        g = Point(e["x"], e["y"]).buffer(e["hole_diameter"] / 2)
        copper["top"].append(g); copper["bottom"].append(g)
    elif e["type"] == "pcb_via":   # vias are drilled through the silkscreen: keep outlines off them
        g = Point(e["x"], e["y"]).buffer(e["outer_diameter"] / 2)
        copper["top"].append(g); copper["bottom"].append(g)
keep_area = {l: inner.difference(unary_union(g).buffer(0.28)) for l, g in copper.items()}

srcn = {e["source_component_id"]: e["name"] for e in d if e["type"] == "source_component"}
pcn = {e["pcb_component_id"]: srcn.get(e.get("source_component_id")) for e in d if e["type"] == "pcb_component"}
NO_OUTLINE = {"R_A", "R_B", "C_F", "C_DC"}   # hand-solder 0805s: value labels are enough, outlines crowd them
out, n_text, n_path, n_split = [], 0, 0, 0
for e in d:
    t = e["type"]
    if t == "pcb_silkscreen_text":
        n_text += 1
        continue
    if t == "pcb_silkscreen_path" and pcn.get(e.get("pcb_component_id")) in NO_OUTLINE:
        n_path += 1
        continue
    if t == "pcb_silkscreen_path":
        line = LineString([(p["x"], p["y"]) for p in e["route"]])
        clipped = line.intersection(keep_area[e["layer"]])
        parts = [g for g in getattr(clipped, "geoms", [clipped]) if isinstance(g, LineString) and g.length > 0.25]
        if not parts:
            n_path += 1
            continue
        if len(parts) > 1 or parts[0].length < line.length - 1e-6:
            n_split += 1
        for k, g in enumerate(parts):
            q = dict(e)
            q["pcb_silkscreen_path_id"] = f"{e['pcb_silkscreen_path_id']}_{k}"
            q["route"] = [{"x": round(x, 4), "y": round(y, 4)} for x, y in g.coords]
            q["stroke_width"] = max(q.get("stroke_width", 0.1), 0.15)   # JLCPCB minimum silk line width
            out.append(q)
        continue
    if t == "pcb_silkscreen_circle":
        c = Point(e["center"]["x"], e["center"]["y"]).buffer(e["radius"] + 0.1)
        if not keep_area[e["layer"]].contains(c):
            n_path += 1
            continue
        e = dict(e, stroke_width=max(e.get("stroke_width", 0.1), 0.15))   # JLCPCB minimum silk line width
    out.append(e)

# bottom labels are added as bold filled regions straight into B_SilkScreen.gbr by silk_text.py
json.dump(out, open(dst, "w"))
print(f"silk: dropped {n_text} texts, {n_path} paths/circles; clipped {n_split} paths; labels via silk_text.py")
