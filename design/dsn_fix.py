"""Fix tscircuit's Specctra DSN for Freerouting.

- boundary: the real rounded outline, inset by EDGE (copper-to-edge clearance)
- keepouts: every NPTH (pcb_hole) plus clearance, on both layers
- plated slots: padstacks sized to the real copper (outer) dimensions, both layers
- duplicate pin numbers inside an image (e.g. two "13" slots) renamed 13, 13_2 and added to the net
- rules: signal width/clearance; wider power nets
Usage: python3 -I dsn_fix.py in.dsn circuit.json out.dsn
"""
import json
import re
import sys

from shapely.geometry import Polygon

import os
EDGE, NPTH_CLEAR, NPTH_CLEAR_SMALL = float(os.environ.get('EDGE', '0.10')), 0.12, 0.12    # the router adds CLEAR on top of these   # router adds CLEAR at the boundary too
import os
VV = float(os.environ.get('VV', '0.22'))
SIG_W, CLEAR, PWR_W, VIA_OD = 0.15, float(os.environ.get('CLEAR', '0.15')), float(os.environ.get('PWR_W', '0.25')), float(os.environ.get('VIA_OD', '0.6'))
POWER = ("VBUS", "V3V3", "GND", "DVDD")

src, cj, dst = sys.argv[1:4]
s = open(src).read()
d = json.load(open(cj))
UM = 1000.0

b = next(e for e in d if e["type"] == "pcb_board")
inset = Polygon([(p["x"], p["y"]) for p in b["outline"]]).buffer(-EDGE, join_style=1).simplify(0.02)
pts = " ".join(f"{x * UM:.1f} {y * UM:.1f}" for x, y in list(inset.exterior.coords))
s = re.sub(r"\(boundary\s*\(path pcb 0[^)]*\)\s*\)", f"(boundary\n      (path pcb 0  {pts})\n    )", s, count=1)

keep = []
for e in d:
    if e["type"] == "pcb_hole":
        r = (e["hole_diameter"] / 2 + (NPTH_CLEAR if e["hole_diameter"] >= 1.0 else NPTH_CLEAR_SMALL)) * UM
        for lay in ("F.Cu", "B.Cu"):
            keep.append(f'    (keepout "" (circle {lay} {2 * r:.1f} {e["x"] * UM:.1f} {e["y"] * UM:.1f}))')
# the exposed-copper fish (touch-key pad, net FISH) is merged into bottom copper after routing: keep every bottom trace
# and via off it (0.4 mm), except a 2.0 mm hole around the fish pad so its own via can drop in there
_ff = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "fish_fixed.json")
if os.path.exists(_ff):
    from shapely.geometry import shape as _shape, Point as _Pt
    from shapely.geometry import Polygon as _Poly
    from shapely.ops import unary_union as _uu
    _fish = _shape(json.load(open(_ff))["fish"]).buffer(0.4, join_style=1)
    _fish = _uu([_Poly(g.exterior) for g in getattr(_fish, "geoms", [_fish])])   # fill the eye: keepout there too
    _fp = next(((e["x"], e["y"]) for e in d if e["type"] == "pcb_smtpad" and e.get("layer") == "bottom" and e.get("shape") == "circle" and abs(e.get("radius", 0) - 0.5) < 0.01), None)
    if _fp:
        from shapely.geometry import box as _box
        _fish = _fish.difference(_Pt(*_fp).buffer(2.0))
        # Specctra polygons have no holes: open the hole to the outside with a 0.02 mm slit (far too narrow for any
        # trace at 0.15 mm clearance), straight down toward the fish's belly edge
        _fish = _fish.difference(_box(_fp[0] - 0.01, _fp[1] - 20, _fp[0] + 0.01, _fp[1]))
    _fish = _fish.simplify(0.03)
    for _g in getattr(_fish, "geoms", [_fish]):
        assert not _g.interiors, "fish keepout still has a hole"
        _pts = " ".join(f"{x * UM:.1f} {y * UM:.1f}" for x, y in list(_g.exterior.coords)[:-1])
        keep.append(f'    (keepout "fish" (polygon B.Cu 0 {_pts}))')
    print(f"fish keepout: {len(getattr(_fish, 'geoms', [_fish]))} polygon(s), pad hole at {_fp}")
# keep the bottom clear where the flower logo goes (as big as on the earlier routing: 5.0 x 5.2 mm, + 0.6 mm clearance)
_fl = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "flower_keepout.json")
if os.path.exists(_fl):
    f = json.load(open(_fl))
    keep.append(f'    (keepout "flower" (rect B.Cu {f["x0"] * UM:.1f} {f["y0"] * UM:.1f} {f["x1"] * UM:.1f} {f["y1"] * UM:.1f}))')
# no vias under the BOOT label or the Morse rows on the back (their fixed spots)
_ev = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "extra_via_keepout.json")
if os.path.exists(_ev):
    for f in json.load(open(_ev)):
        for lay in ("F.Cu", "B.Cu"):
            keep.append(f'    (via_keepout "label" (rect {lay} {f["x0"] * UM:.1f} {f["y0"] * UM:.1f} {f["x1"] * UM:.1f} {f["y1"] * UM:.1f}))')
# no vias under ANY silkscreen label (top and bottom, at their nominal spots) or the pin-1 dots: labels then never
# have to slide away from what they name
import sys as _sys
_av = _sys.argv; _sys.argv = ["silk_text.py", "_"]
_sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import silk_text as _st
_sys.argv = _av
_lab = [_st.label_geo(*t, True) for t in _st.LABELS + _st.BACK_TEXT] + [_st.label_geo(*t, False) for t in _st.TOP_LABELS]
_n = 0
for _g in _lab:
    x0, y0, x1, y1 = _g.buffer(0.35).bounds
    for lay in ("F.Cu", "B.Cu"):
        keep.append(f'    (via_keepout "label" (rect {lay} {x0 * UM:.1f} {y0 * UM:.1f} {x1 * UM:.1f} {y1 * UM:.1f}))')
    _n += 1
for (dx, dy) in _st.PIN1_DOTS:
    for lay in ("F.Cu", "B.Cu"):
        keep.append(f'    (via_keepout "dot" (circle {lay} {1.2 * UM:.1f} {dx * UM:.1f} {dy * UM:.1f}))')
print(f"label via keepouts: {_n} labels, {len(_st.PIN1_DOTS)} dots")
# no vias inside the three faces of the back-side photo (a drill there punches a hole in the face)
_fk = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "face_keepout.json")
if os.path.exists(_fk):
    for f in json.load(open(_fk)):
        for lay in ("F.Cu", "B.Cu"):
            keep.append(f'    (via_keepout "face" (rect {lay} {f["x0"] * UM:.1f} {f["y0"] * UM:.1f} {f["x1"] * UM:.1f} {f["y1"] * UM:.1f}))')
    print(f"face via keepouts: {len(json.load(open(_fk)))}")
# reserved spots (env RESERVE="x/y/dia+x/y/dia"): no copper of any net on either layer, so a GND via can go there after the
# pour (the second RP2040 exposed-pad via, Gate 2 finding 1 of v0.2.2)
for _r in filter(None, os.environ.get("RESERVE", "").split("+")):
    _x, _y, _dia = map(float, _r.split("/"))
    for lay in ("F.Cu", "B.Cu"):
        keep.append(f'    (keepout "reserve" (circle {lay} {_dia * UM:.1f} {_x * UM:.1f} {_y * UM:.1f}))')
s = s.replace("    (via ", "\n".join(keep) + "\n    (via ", 1)

# plated slots: find outer sizes from circuit json, map by hole size
slot_outer = {}
for e in d:
    if e["type"] == "pcb_plated_hole" and e.get("shape") in ("pill", "oval"):
        slot_outer[(round(e["hole_width"] * UM), round(e["hole_height"] * UM))] = (e["outer_width"], e["outer_height"])
def fix_oval(m):
    name = m.group(1)
    mm = re.search(r"Oval\[A\]Pad_([\d.]+)x([\d.]+)_um", name)
    hw, hh = round(float(mm.group(1))), round(float(mm.group(2)))
    ow, oh = slot_outer.get((hw, hh), (hw / UM, hh / UM))
    ow, oh = ow * UM, oh * UM
    r = min(ow, oh) / 2
    import math as _m
    pts = []
    for k in range(9):          # top semicircle
        a = _m.pi * k / 8
        pts.append((r * _m.cos(a), (oh / 2 - r) + r * _m.sin(a)))
    for k in range(9):          # bottom semicircle
        a = _m.pi + _m.pi * k / 8
        pts.append((r * _m.cos(a), -(oh / 2 - r) + r * _m.sin(a)))
    pts.append(pts[0])
    poly = " ".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    shapes = "".join(f"\n      (shape (polygon {lay} 0 {poly}))" for lay in ("F.Cu", "B.Cu"))
    return f'(padstack "{name}"{shapes}\n      (attach off)\n    )'
s = re.sub(r'\(padstack "(Oval\[A\]Pad_[^"]+)"(?:.|\n)*?\(attach off\)\s*\)', fix_oval, s)

# duplicate pin numbers inside images
dups = {}
def fix_image(m):
    body = m.group(0)
    img = re.search(r'\(image "([^"]+)"', body).group(1)
    seen = {}
    def ren(pm):
        pid = pm.group(2)
        seen[pid] = seen.get(pid, 0) + 1
        if seen[pid] == 1:
            return pm.group(0)
        new = f"{pid}_{seen[pid]}"
        dups.setdefault(img, []).append((pid, new))
        return f"{pm.group(1)}{new}{pm.group(3)}"
    return re.sub(r"(\(pin \S+ )(\S+)( -?[\d.e+-]+ -?[\d.e+-]+)", ren, body)
s = re.sub(r'\(image "[^"]+"(?:.|\n)*?\n    \)', fix_image, s)
# add renamed pins to the nets of their originals, for each placed component using that image
place = {}
for comp in re.finditer(r'\(component "([^"]+)"((?:.|\n)*?)\n    \)', s):
    for p in re.finditer(r"\(place (\S+)", comp.group(2)):
        place.setdefault(comp.group(1), []).append(p.group(1))
for img, pairs in dups.items():
    for ref in place.get(img, []):
        for old, new in pairs:
            s = re.sub(rf"(\(pins [^)]*\b{re.escape(ref)}-{re.escape(old)}\b)", rf"\1 {ref}-{new}", s, count=1)

# drop single-pin placeholder nets ("unconnected-(...)"); some duplicate pins that belong to real nets
s, ndrop = re.subn(r'\n\s*\(net "unconnected-[^"]*"\s*\(pins [^)]*\)\s*\)', "", s)
print("dropped placeholder nets:", ndrop)
# rules
s = re.sub(r"\(rule\s*\(width \d+\)\s*\(clearance \d+\)\s*\(clearance \d+ \(type smd_smd\)\)\s*\)",
           f"(rule\n      (width {SIG_W * UM:.0f})\n      (clearance {CLEAR * UM:.0f})\n      (clearance {CLEAR * UM:.0f} (type smd_smd))\n      (clearance {VV * UM:.0f} (type via_via))\n    )", s, count=1)
nets = re.findall(r'\(net "([^"]+)"', s)
pwr = [n for n in nets if any(n == p or n.startswith(p + "_") or f"-{p}" in n or n.endswith(p) for p in POWER)]
if pwr:
    cls = f'    (class power {" ".join(chr(34) + n + chr(34) for n in pwr)}\n      (circuit (use_via "Via[0-1]_600:300_um"))\n      (rule (width {PWR_W * UM:.0f}) (clearance {CLEAR * UM:.0f}))\n    )\n'
    s = re.sub(r"(\(network(?:.|\n)*?)(\n  \)\n)", lambda m: m.group(1) + "\n" + cls.rstrip("\n") + m.group(2), s, count=1)
# bottom-side parts: tscircuit exports them on the top-side images (wrong layer and mirrored), so give each one
# its own image built from the real pad geometry in the circuit JSON, on B.Cu, placed "front" at rotation 0
srcname = {e["source_component_id"]: e["name"] for e in d if e["type"] == "source_component"}
bot_comps = [c for c in d if c["type"] == "pcb_component" and c.get("layer") == "bottom"]
images, padstacks, places = [], {}, []
for c in bot_comps:
    ref = srcname[c["source_component_id"]] + "_" + c["source_component_id"]
    cx, cy = c["center"]["x"], c["center"]["y"]
    pins = []
    for e in d:
        if e["type"] == "pcb_smtpad" and e.get("pcb_component_id") == c["pcb_component_id"]:
            num = next(h[3:] if h.startswith("pin") else h for h in e["port_hints"] if h.isdigit() or (h.startswith("pin") and h[3:].isdigit()))
            if e["shape"] == "circle":
                ps = f"BOT_circle_{e['radius'] * 2 * UM:.0f}"
                padstacks[ps] = f"(shape (circle B.Cu {e['radius'] * 2 * UM:.0f}))"
            else:
                w, h = e["width"] * UM, e["height"] * UM
                ps = f"BOT_rect_{w:.0f}x{h:.0f}"
                padstacks[ps] = f"(shape (rect B.Cu {-w / 2:.1f} {-h / 2:.1f} {w / 2:.1f} {h / 2:.1f}))"
            pins.append(f'      (pin {ps} {num} {(e["x"] - cx) * UM:.1f} {(e["y"] - cy) * UM:.1f})')
    images.append(f'    (image "BOT_{ref}"\n' + "\n".join(pins) + "\n    )")
    places.append(f'    (component "BOT_{ref}"\n      (place {ref} {cx * UM:.1f} {cy * UM:.1f} front 0)\n    )')
    s, k = re.subn(rf"\n\s*\(place {re.escape(ref)} [^\n]*", "", s)
    assert k == 1, (ref, k)
s = re.sub(r"\n    \(component \"[^\"]+\"\s*\n    \)", "", s)   # drop component blocks left empty
s = s.replace("  (library\n", "  (library\n" + "\n".join(images) + "\n" +
              "\n".join(f'    (padstack "{n}"\n      {sh}\n      (attach off)\n    )' for n, sh in padstacks.items()) + "\n", 1)
s = re.sub(r"(  \(placement\n)", lambda m: m.group(1) + "\n".join(places) + "\n", s, count=1)
print(f"bottom parts given own B.Cu images: {len(bot_comps)}")
# bottom SMD padstacks: parts are placed "back", which mirrors F.Cu -> B.Cu, so a [B] padstack must be defined on F.Cu only
def _fix_b(m):
    body = m.group(0)
    shapes = re.findall(r"\(shape \((\w+) ([FB])\.Cu ([^)]*)\)\)", body)
    keep = [sh for sh in shapes if sh[1] == "F"] or [(sh[0], "F", sh[2]) for sh in shapes if sh[1] == "B"]
    name = re.search(r'\(padstack "([^"]+)"', body).group(1)
    return f'(padstack "{name}"' + "".join(f"\n      (shape ({k} F.Cu {r}))" for k, _, r in keep[:1]) + "\n      (attach off)\n    )"
s, kb = re.subn(r'\(padstack "[^"]*\[B\][^"]*"(?:.|\n)*?\(attach off\)\s*\)', _fix_b, s)
print("bottom padstacks made single-layer:", kb)
open(dst, "w").write(s)
print(f"boundary inset {EDGE} mm; {len(keep) // 2} NPTH keepouts; slots fixed: {len(slot_outer)}; renamed pins: {dups}; power nets: {pwr}")
print("nets:", len(nets))
