"""Silkscreen labels (top and bottom) as filled Gerber regions in Inter ExtraBold, so strokes meet JLCPCB's 0.15 mm minimum.

tscircuit's own silkscreen font draws strokes of about 0.08 x font size (0.04 mm at 0.5 mm), which would not print.
Text is rendered with matplotlib's TextPath (DejaVu Sans Bold), mirrored for the bottom side so it reads correctly
from below, and appended to B_SilkScreen.gbr.
Usage: python3 -I silk_text.py gerber_dir
"""
import sys

from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
from shapely.affinity import rotate, scale, translate
from shapely.geometry import Polygon
from shapely.ops import unary_union

gdir = sys.argv[1]
import os
FP = FontProperties(fname=os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "Inter-ExtraBold.ttf"))
CAP = 0.728  # Inter cap height per unit font size
import json as _jj
YO = -_jj.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "design.json")))["board"][3] / 2

ROT_LAND = 90
PIN1_DOTS = [(-4.0, 0.1), (-4.39, 2.07)]   # U1 (RP2040) and U2 (flash) pin-1 dots, centred board coords
# (text, x, y [un-centred board mm], cap height mm, rotation deg as read from below)
LABELS = [  # pad labels sit just inboard of each 2.8 x 1.2 mm bar (bar inner edge at x -3.6)
    ("TONE", -2.0, 47.0, 0.65, 0), ("GND", -2.25, 49.54, 0.65, 0), ("PTT", -2.4, 52.08, 0.65, 0),
    ("MCW", -5.0, 44.9, 0.65, 0),
    ("BOOT", -2.0, 2.2, 0.65, 0), ("CLK", -2.4, 4.74, 0.65, 0), ("GND", -2.25, 7.28, 0.65, 0), ("DIO", -2.45, 9.82, 0.65, 0),
]
BACK_TEXT = [  # back-art text at the USB-C end, read with the board held landscape (jack left, USB-C right)
    ("9V1NE", 6.15, 57.1, 1.0, ROT_LAND), ("cwfren", -6.15, 57.1, 1.0, ROT_LAND),
]


def text_poly(s, cap):
    size = cap / CAP
    tp = TextPath((0, 0), s, size=size, prop=FP)
    polys = []
    for verts in tp.to_polygons(closed_only=True):
        if len(verts) >= 3:
            polys.append(Polygon(verts))
    # even-odd fill: outer contours and holes (counters of O, D, 0 ...)
    geo = Polygon()
    for p in sorted(polys, key=lambda q: -abs(q.area)):
        p = p.buffer(0)
        geo = geo.difference(p) if geo.contains(p) else geo.union(p)
    minx, miny, maxx, maxy = geo.bounds
    return translate(geo, -(minx + maxx) / 2, -(miny + maxy) / 2)


def fmt(v):
    return str(int(round(v * 1e6)))


TOP_LABELS = []   # (text, x, y, cap, rot) on the top side, read from above; filled in by place_top_labels.py
try:
    import json as _j
    TOP_LABELS = [tuple(t) for t in _j.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "top_labels.json")))]
    # the board version comes from VERSION (one line, e.g. 0.2.1a) so the silkscreen always matches the file names
    _vf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "VERSION")
    _ver = open(_vf).read().strip() if os.path.exists(_vf) else "0.0.0"
    TOP_LABELS = [(("v" + _ver) if t[0] == "{VERSION}" else t[0],) + tuple(t[1:]) for t in TOP_LABELS]
except FileNotFoundError:
    pass


def embolden(cap):
    """Inter ExtraBold's thinnest strokes (crossbars, lowercase joins) are ~0.2 x cap, under the 0.15 mm the silk
    printer holds below ~0.75 mm cap height; thicken the outline so every stroke reaches >= 0.15 mm."""
    return 0.03 if cap < 0.65 else 0.02


def label_geo(s, x, y, cap, rot, bottom):
    g = rotate(text_poly(s, cap).buffer(embolden(cap), join_style=1), rot, origin=(0, 0))
    if bottom:
        g = scale(g, -1, 1, origin=(0, 0))      # bottom side: mirror so it reads correctly from below
    return translate(g, x, y + YO)


def write(fname, geo, tag):
    out = [f"G04 {tag} (Inter ExtraBold regions)*"]
    for p in getattr(geo, "geoms", [geo]):
        for ring, pol in [(p.exterior, "D")] + [(r, "C") for r in p.interiors]:
            pts = list(ring.coords)
            out += [f"%LP{pol}*%", "G36*", f"X{fmt(pts[0][0])}Y{fmt(pts[0][1])}D02*"] + [f"X{fmt(a)}Y{fmt(b)}D01*" for a, b in pts[1:]] + ["G37*"]
    out.append("%LPD*%")
    path = f"{gdir}/{fname}"
    txt = open(path).read()
    assert tag not in txt
    i = txt.rstrip().rfind("M02*")
    open(path, "w").write(txt[:i] + "\n".join(out) + "\n" + txt[i:])
    ok = all(p.buffer(-0.075).area > 0 for p in getattr(geo, "geoms", [geo]))
    print(f"{fname}: labels added; every glyph part survives a 0.15 mm-wide erosion: {ok}")


def obstacles(cj, side):
    """drill holes and vias (both sides) plus that side's pads: silk must stay 0.15 mm clear of these"""
    import json
    from shapely.geometry import Point, box
    d = json.load(open(cj))
    obs = []
    for e in d:
        t = e["type"]
        if t in ("pcb_via", "pcb_hole"):
            r = (e.get("outer_diameter") or e["hole_diameter"]) / 2
            obs.append(Point(e["x"], e["y"]).buffer(r + 0.15))
        elif t == "pcb_plated_hole":
            w = e.get("outer_diameter") or e["outer_width"]; h = e.get("outer_diameter") or e["outer_height"]
            obs.append(box(e["x"] - w / 2, e["y"] - h / 2, e["x"] + w / 2, e["y"] + h / 2).buffer(0.2))
        elif t == "pcb_silkscreen_path" and e["layer"] == side:   # existing footprint outlines
            from shapely.geometry import LineString
            pts = [(p["x"], p["y"]) for p in e["route"]]
            if len(pts) > 1:
                obs.append(LineString(pts).buffer(e.get("stroke_width", 0.15) / 2 + 0.15))
        elif t == "pcb_component" and e.get("layer", "top") == side:   # part bodies: text under a part is hidden
            c = e["center"]
            obs.append(box(c["x"] - e["width"] / 2, c["y"] - e["height"] / 2, c["x"] + e["width"] / 2, c["y"] + e["height"] / 2).buffer(0.15))
        elif t == "pcb_smtpad" and e["layer"] == side:
            g = Point(e["x"], e["y"]).buffer(e["radius"]) if e["shape"] == "circle" else box(e["x"] - e["width"] / 2, e["y"] - e["height"] / 2, e["x"] + e["width"] / 2, e["y"] + e["height"] / 2)
            obs.append(g.buffer(0.2))
    return unary_union(obs)


def place(labels, bottom, obs):
    """slide each label until it clears every obstacle: along its own text direction first (cheap),
    across it only a little (it must stay next to what it names). Long labels (titles) may slide further."""
    import math
    out = []
    for s, x, y, cap, rot in labels:
        far = len(s) > 8
        along_max, across_max = (8.0, 2.5) if far else (1.0, 0.6)
        ux, uy = math.cos(math.radians(rot)), math.sin(math.radians(rot))      # text direction
        cands = []
        k = 0.1
        steps = [round(i * k, 2) for i in range(int(along_max / k) + 1)]
        for a in steps:
            for c in [round(i * k, 2) for i in range(int(across_max / k) + 1)]:
                for sa in ((1, -1) if a else (1,)):
                    for sc in ((1, -1) if c else (1,)):
                        cands.append((a + 2.5 * c, sa * a, sc * c))
        cands.sort()
        best = None
        for _, a, c in cands:
            dx, dy = a * ux - c * uy, a * uy + c * ux
            g = label_geo(s, x + dx, y + dy, cap, rot, bottom)
            if not g.intersects(obs):
                best = (x + dx, y + dy, g)
                break
        if best is None:
            print(f"  WARNING: label {s!r} could not be cleared of vias/pads; left at ({x}, {y})")
            best = (x, y, label_geo(s, x, y, cap, rot, bottom))
        elif (round(best[0], 2), round(best[1], 2)) != (x, y):
            print(f"  moved label {s!r} by ({best[0] - x:+.1f}, {best[1] - y:+.1f}) mm to clear a via/pad")
        out.append(best[2])
    return unary_union(out)


if __name__ == "__main__":
    cj = sys.argv[2] if len(sys.argv) > 2 else None
    obs_b = obstacles(cj, "bottom") if cj else Polygon()
    obs_t = obstacles(cj, "top") if cj else Polygon()
    # "9V1NE" in Morse (two rows: 9V / 1NE, 0.25 mm unit) between "9V1NE" and "cwfren" at the USB-C end, reading left to
    # right with the board held landscape, seen from below. Spot found clear of every pad, via, slot and label.
    from shapely.geometry import Point as _P, LineString as _LS
    from shapely.affinity import affine_transform as _aff
    _M = {"9": "----.", "V": "...-", "1": ".----", "N": "-.", "E": ".", "B": "-...", "L": ".-..", "U": "..-", "S": "...", "H": "...."}
    def _row(text, u0, v, unit):
        parts, p = [], u0
        for i, ch in enumerate(text):
            if i: p += 2 * unit
            for sym in _M[ch]:
                n = 1 if sym == "." else 3
                seg = _P(p + unit / 2, v) if n == 1 else _LS([(p + unit / 2, v), (p + (n - 0.5) * unit, v)])
                parts.append(seg.buffer(unit / 2)); p += (n + 1) * unit
        return unary_union(parts)
    # and "BLUSH" below it (BL / USH), same unit and left edge; the only row height that clears the USB-C holes there
    morse = _aff(unary_union([_row("9V", 22.7, 1.3, 0.25), _row("1NE", 22.7, 0.55, 0.25),
                              _row("BL", 22.7, -0.75, 0.25), _row("USH", 22.7, -1.5, 0.25)]), [0, 1, 1, 0, 0, 0])   # viewer -> board
    write("B_SilkScreen.gbr", unary_union([place(LABELS + BACK_TEXT, True, obs_b), morse]), "bottom labels")
    if TOP_LABELS:
        # pin-1 dots for U1 (RP2040) and U2 (flash): the footprints' own dots were dropped because they touched copper;
        # these sit just outside pin 1, clear of pads and vias (centred board coords, r = 0.15 mm)
        from shapely.geometry import Point as _P
        from shapely.ops import unary_union as _uu
        dots = [_P(x, y).buffer(0.15) for x, y in PIN1_DOTS]
        # hidden under relay K1's body on purpose (seen only on the bare board): fixed spot found clear of every pad,
        # via and footprint outline by >= 0.25 mm, so it is not slid out by place()
        hidden = []   # switch-only version: the relay it hid under is gone, and no other body has room for it
        # more hidden ones (hidden_top.py): Morse 9V1NE + 73 under the jack, a tiny fish under the buzzer, HI under SW1
        _ht = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art", "hidden_top.json")
        if os.path.exists(_ht):
            from shapely.geometry import shape as _sh
            hidden.append(_sh(_jj.load(open(_ht))))
        write("F_SilkScreen.gbr", _uu([place(TOP_LABELS, False, obs_t)] + dots + hidden), "top labels")

