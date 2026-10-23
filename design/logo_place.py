"""Exposed-copper logos on the bottom (B_Cu copper + B_Mask opening, HASL makes them silver).

Each logo is a black-on-white PNG. It is placed in a zone given in the VIEWER's frame (board held landscape, seen from
below: u = mm to the right = board y, v = mm up = board x), scaled as large as fits and positioned where it keeps
CLR mm from every non-GND bottom copper (traces, vias, pads), every drill and the edge. GND copper under it just
merges (the logo becomes part of the ground pour). Writes art/logos.json; with a gerber dir, appends the copper to
B_Cu.gbr and the openings to B_Mask.gbr.
Usage: python3 -I logo_place.py final.circuit.json [gerber_dir]   (logos and zones are listed in LOGOS below)
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from shapely.affinity import affine_transform, scale, translate
from shapely.geometry import LineString, Point, Polygon, box, mapping
from shapely.ops import unary_union

here = os.path.dirname(os.path.abspath(__file__))
CLR, EDGE = 0.6, 0.6   # 0.6 mm from other copper: comfortable margin, not just the fab minimum
LOGOS = [  # name, png, viewer zone (u0, u1, v0, v1) in mm
    ("fish", os.path.join(here, "art", "fish.png"), (-30.3, -20.3, 1.0, 7.0)),
    ("flower", os.path.join(here, "art", "flower.png"), (13.6, 21.9, 0.2, 7.0)),
]

cj = sys.argv[1]
gdir = sys.argv[2] if len(sys.argv) > 2 else None
d = json.load(open(cj))
b = next(e for e in d if e["type"] == "pcb_board")
board = Polygon([(p["x"], p["y"]) for p in b["outline"]])
nets = {e["source_net_id"]: e["name"] for e in d if e["type"] == "source_net"}
spn = {}
for t in d:
    if t["type"] == "source_trace":
        for sp in t.get("connected_source_port_ids", []):
            for sn in t.get("connected_source_net_ids", []):
                spn.setdefault(sp, nets.get(sn))
pps = {e["pcb_port_id"]: e["source_port_id"] for e in d if e["type"] == "pcb_port"}
def is_gnd(n):
    return (n or "").startswith("GND")
keep = []
for e in d:
    t = e["type"]
    if t == "pcb_trace":
        if is_gnd(e.get("net_name")) or e.get("net_name") == "FISH":   # FISH: the fish's own pad-to-via stub
            continue
        r = e["route"]
        for p, q in zip(r, r[1:]):
            if p.get("layer") == "bottom" == q.get("layer"):
                keep.append(LineString([(p["x"], p["y"]), (q["x"], q["y"])]).buffer(p["width"] / 2))
    elif t == "pcb_via":
        if e.get("net_name") == "FISH":
            continue
        keep.append(Point(e["x"], e["y"]).buffer(e["outer_diameter"] / 2))   # all vias: no drills inside a logo
    elif t == "pcb_hole":
        keep.append(Point(e["x"], e["y"]).buffer(e["hole_diameter"] / 2 + 0.15))
    elif t == "pcb_plated_hole":
        w, h = e.get("outer_width") or e["outer_diameter"], e.get("outer_height") or e["outer_diameter"]
        keep.append(box(e["x"] - w / 2, e["y"] - h / 2, e["x"] + w / 2, e["y"] + h / 2))
    elif t == "pcb_smtpad" and e["layer"] == "bottom" and e.get("shape") != "circle":   # circle = the fish pad
        keep.append(box(e["x"] - e["width"] / 2, e["y"] - e["height"] / 2, e["x"] + e["width"] / 2, e["y"] + e["height"] / 2))
free = board.buffer(-EDGE).difference(unary_union(keep).buffer(CLR))


def logo_poly(png):
    im = Image.open(png).convert("RGBA")
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255)); bg.alpha_composite(im)   # transparent = background
    m = np.asarray(bg.convert("L")) < 128
    h, w = m.shape
    rects = []
    for r in range(h):
        dd = np.diff(np.concatenate([[0], m[r].astype(int), [0]]))
        for s, e in zip(np.nonzero(dd == 1)[0], np.nonzero(dd == -1)[0]):
            rects.append(box(s, h - r - 1, e, h - r))
    g = unary_union(rects).buffer(0.6).buffer(-0.6).simplify(0.6)
    minx, miny, maxx, maxy = g.bounds
    return translate(g, -(minx + maxx) / 2, -(miny + maxy) / 2), (maxx - minx, maxy - miny)


def to_board(g):   # viewer (u right, v up) -> board (x = v, y = u)
    return affine_transform(g, [0, 1, 1, 0, 0, 0])


placed = {}
# the fish is the touch-key pad (net FISH): it stays exactly where art/fish_fixed.json put it (the router kept clear of
# that shape), merges onto its 1.0 mm FISH pad, and must clear EVERY other copper feature, ground included
FIXED = os.path.join(here, "art", "fish_fixed.json")
from shapely.geometry import shape as _shape
if os.path.exists(FIXED):
    fish = _shape(json.load(open(FIXED))["fish"])
    gkeep = []
    for e in d:
        if e["type"] == "pcb_trace" and is_gnd(e.get("net_name")):
            r = e["route"]
            for p, q in zip(r, r[1:]):
                if p.get("layer") == "bottom" == q.get("layer"):
                    gkeep.append(LineString([(p["x"], p["y"]), (q["x"], q["y"])]).buffer(p["width"] / 2))
    fpad = [Point(e["x"], e["y"]).buffer(e["radius"]) for e in d if e["type"] == "pcb_smtpad" and e["layer"] == "bottom" and e.get("shape") == "circle"]
    others = unary_union(keep + gkeep)
    gap = fish.distance(others)
    on_pad = any(fish.contains(fp) for fp in fpad)
    print(f"fish (touch key, net FISH): fixed position, {fish.area:.1f} mm2, {gap:.2f} mm from all other copper, covers its pad: {on_pad}")
    assert gap >= 0.3 and on_pad, "fish touch pad: clearance or pad overlap problem"
    assert fish.within(board.buffer(-EDGE)), "fish too close to the board edge"
    placed["fish"] = fish
for name, png, (u0, u1, v0, v1) in LOGOS:
    if name in placed:
        continue
    g0, (lw, lh) = logo_poly(png)
    zone = to_board(box(u0, v0, u1, v1))
    region = free.intersection(zone)
    best = None
    k0 = min((u1 - u0) / lw, (v1 - v0) / lh)
    for frac in np.arange(1.0, 0.3, -0.02):
        k = k0 * frac
        gs = scale(g0, k, k, origin=(0, 0))
        for cu in np.arange(u0 + lw * k / 2, u1 - lw * k / 2 + 1e-9, 0.1):
            for cv in np.arange(v0 + lh * k / 2, v1 - lh * k / 2 + 1e-9, 0.1):
                gb = to_board(translate(gs, cu, cv))
                if region.contains(gb):
                    # prefer the most central position in the zone
                    score = abs(cu - (u0 + u1) / 2) + abs(cv - (v0 + v1) / 2)
                    if best is None or score < best[0]:
                        best = (score, k, cu, cv, gb)
        if best:
            break
    if not best:
        print(f"{name}: does not fit anywhere in its zone")
        continue
    _, k, cu, cv, gb = best
    placed[name] = gb
    print(f"{name}: {lw * k:.1f} x {lh * k:.1f} mm (viewer), centre u {cu:.1f} v {cv:.1f}, area {gb.area:.1f} mm2")

json.dump({n: mapping(g) for n, g in placed.items()}, open(os.path.join(here, "art", "logos.json"), "w"))

if gdir and placed:
    def fmt(v):
        return str(int(round(v * 1e6)))
    def regions(g, tag):
        out = [f"G04 {tag}*"]
        for p in getattr(g, "geoms", [g]):
            for ring, pol in [(p.exterior, "D")] + [(r, "C") for r in p.interiors]:
                pts = list(ring.coords)
                out += [f"%LP{pol}*%", "G36*", f"X{fmt(pts[0][0])}Y{fmt(pts[0][1])}D02*"] + [f"X{fmt(x)}Y{fmt(y)}D01*" for x, y in pts[1:]] + ["G37*"]
        return out + ["%LPD*%"]
    allg = unary_union(list(placed.values()))
    for fname in ("B_Cu.gbr", "B_Mask.gbr"):
        path = os.path.join(gdir, fname)
        txt = open(path).read()
        assert "exposed copper logos" not in txt
        i = txt.rstrip().rfind("M02*")
        open(path, "w").write(txt[:i] + "\n".join(regions(allg, "exposed copper logos")) + "\n" + txt[i:])
        print(f"{fname}: logos added")
