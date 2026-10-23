"""Write the pcb_copper_pour polygons into the bottom copper Gerber.

The pour is inserted BEFORE the first draw command, so its clear-polarity holes only cut the pour itself;
traces, pads and vias drawn afterwards land on top in dark polarity.
Usage: python3 -I pour_gerber.py gerber_dir final.circuit.json
"""
import json
import re
import sys

gdir, cj = sys.argv[1:3]
d = json.load(open(cj))
pours = [e for e in d if e["type"] == "pcb_copper_pour"]


def fmt(v):
    return str(int(round(v * 1e6)))


def ring(pts, pol):
    out = [f"%LP{pol}*%", "G36*", f"X{fmt(pts[0][0])}Y{fmt(pts[0][1])}D02*"]
    out += [f"X{fmt(x)}Y{fmt(y)}D01*" for x, y in pts[1:]]
    return out + ["G37*"]


for layer, fname in (("bottom", "B_Cu.gbr"), ("top", "F_Cu.gbr")):
    body = []
    for e in pours:
        if e["layer"] != layer:
            continue
        for p in e["polygons"]:
            body += ring(p["exterior"], "D")
            for h in p["interiors"]:
                body += ring(h, "C")
    if not body:
        continue
    body = [f"G04 {layer} copper pour {pours[0].get('net_name')}*"] + body + ["%LPD*%"]
    path = f"{gdir}/{fname}"
    txt = open(path).read()
    assert "copper pour" not in txt, f"{fname} already has a pour"
    lines = txt.split("\n")
    k = next(i for i, l in enumerate(lines) if re.match(r"^(D\d+\*|.*D0[123]\*)$", l) and not l.startswith("%"))
    open(path, "w").write("\n".join(lines[:k] + body + lines[k:]))
    print(f"{fname}: pour inserted before line {k} ({len(body)} lines)")
