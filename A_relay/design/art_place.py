"""Place a back-side art ink mask into the bottom silkscreen.

ink.png: white = silk, at PX px/mm, as it should look seen FROM BELOW with the top of the image toward the USB-C end.
The mask is vectorised (pixel runs -> polygons), mirrored into board (top-view) coordinates, clipped to the agreed art
area (art/art_area.json: keeps clear of pads, vias, slots, the edge and the two label blocks), and slivers thinner than
0.15 mm left by the clipping are removed. Written to art/art.json and, if a gerber dir is given, inserted into
B_SilkScreen.gbr before the labels.
Usage: python3 -I art_place.py ink.png center_x center_y [gerber_dir]   (centre in board mm, centred coords, seen from below)
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from shapely.affinity import scale, translate
from shapely.geometry import box, mapping, shape
from shapely.ops import unary_union

PX, MIN_W = 40, 0.15
here = os.path.dirname(os.path.abspath(__file__))
ink_path, cx, cy = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
gdir = sys.argv[4] if len(sys.argv) > 4 else None

m = np.asarray(Image.open(ink_path).convert("L")) > 127
h, w = m.shape
rects = []
for r in range(h):
    row = m[r]
    d = np.diff(np.concatenate([[0], row.astype(int), [0]]))
    starts, ends = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
    for s, e in zip(starts, ends):
        rects.append(box(s, h - r - 1, e, h - r))         # image row 0 = top (+y)
g = unary_union(rects)
g = scale(g, 1 / PX, 1 / PX, origin=(0, 0))
g = translate(g, -w / PX / 2, -h / PX / 2)               # centred, seen from below
from shapely.affinity import affine_transform
if os.environ.get("ORIENT", "portrait") == "landscape":
    # viewer holds the board landscape, seen from below: jack end left, USB-C end right, image up = board +x
    g = affine_transform(g, [0, 1, 1, 0, 0, 0])           # (u right, v up) -> (x = v, y = u)
    g = translate(g, cx, cy)
else:
    g = translate(g, cx, cy)
    g = scale(g, -1, 1, origin=(0, 0))                    # seen from below -> board (top view) coordinates
area = shape(json.load(open(os.path.join(here, "art", "art_area.json"))))
g = g.intersection(area)
g = g.buffer(-MIN_W / 2 + 0.005, join_style=2).buffer(MIN_W / 2 - 0.005, join_style=2)   # drop slivers from clipping
g = g.simplify(0.005)
polys = [p for p in getattr(g, "geoms", [g]) if p.area > 0.02]
g = unary_union(polys)
json.dump(mapping(g), open(os.path.join(here, "art", "art.json"), "w"))
print(f"art: {len(polys)} pieces, {g.area:.1f} mm2 of silk, bounds {tuple(round(v, 2) for v in g.bounds)}")

if gdir:
    def fmt(v):
        return str(int(round(v * 1e6)))
    out = ["G04 back art*"]
    for p in polys:
        for ring, pol in [(p.exterior, "D")] + [(r, "C") for r in p.interiors]:
            pts = list(ring.coords)
            out += [f"%LP{pol}*%", "G36*", f"X{fmt(pts[0][0])}Y{fmt(pts[0][1])}D02*"] + [f"X{fmt(x)}Y{fmt(y)}D01*" for x, y in pts[1:]] + ["G37*"]
    out.append("%LPD*%")
    path = os.path.join(gdir, "B_SilkScreen.gbr")
    txt = open(path).read()
    assert "G04 back art*" not in txt
    i = txt.find("G04 bottom labels")
    assert i > 0, "labels must already be in B_SilkScreen.gbr"
    open(path, "w").write(txt[:i] + "\n".join(out) + "\n" + txt[i:])
    print(f"{path}: art inserted before the labels")
