"""Rewrite F_Paste.gbr: stencil apertures 1:1 with the copper pads (tscircuit shrinks every aperture to 70 % x 70 %,
which leaves 0.14 mm openings on the RP2040's 0.4 mm-pitch pins: too little paste, risk of dry joints).

- every top SMD pad: aperture = pad size
- RP2040 exposed pad (3.1 x 3.1): 2 x 2 windows of 1.25 mm with 0.35 mm webs (~65 % coverage, stops the QFN floating)
- USB-C shell slots: the pill apertures from the original file are kept as they were
Usage: python3 -I paste_fix.py gerber_dir final.circuit.json
"""
import json
import re
import sys

gdir, cj = sys.argv[1:3]
path = f"{gdir}/F_Paste.gbr"
orig = open(path).read().splitlines()
d = json.load(open(cj))
src = {e["source_component_id"]: e["name"] for e in d if e["type"] == "source_component"}
pc = {e["pcb_component_id"]: src[e["source_component_id"]] for e in d if e["type"] == "pcb_component"}


def fmt(v):
    return str(int(round(v * 1e6)))


# keep the header and the pill (slot) apertures + their flashes from the original
header = []
for line in orig:
    if line.startswith("%ADD"):
        break
    header.append(line)
pill_defs = [l for l in orig if l.startswith("%ADD") and "PILL" in l]
pill_ids = {re.match(r"%ADD(\d+)", l).group(1) for l in pill_defs}
pill_flashes, cur = [], None
for l in orig:
    m = re.match(r"^D(\d+)\*$", l)
    if m:
        cur = m.group(1)
        continue
    if cur in pill_ids and l.endswith("D03*"):
        pill_flashes.append((cur, l))

rects = []   # (w, h, x, y)
n_ep = 0
for e in d:
    if e["type"] != "pcb_smtpad" or e["layer"] != "top":
        continue
    assert e["shape"] == "rect", e
    w, h, x, y = e["width"], e["height"], e["x"], e["y"]
    if pc.get(e.get("pcb_component_id")) == "U1" and w > 3 and h > 3:
        s, gap = 1.25, 0.35
        o = (s + gap) / 2
        rects += [(s, s, x + dx, y + dy) for dx in (-o, o) for dy in (-o, o)]
        n_ep += 1
        continue
    rects.append((w, h, x, y))
assert n_ep == 1

sizes = sorted({(round(w, 6), round(h, 6)) for w, h, _, _ in rects})
ap = {sz: 100 + i for i, sz in enumerate(sizes)}
out = header + pill_defs + [f"%ADD{ap[sz]}R,{sz[0]:.6f}X{sz[1]:.6f}*%" for sz in sizes]
for pid in sorted(pill_ids):
    out.append(f"D{pid}*")
    out += [l for i, l in pill_flashes if i == pid]
for sz in sizes:
    out.append(f"D{ap[sz]}*")
    out += [f"X{fmt(x)}Y{fmt(y)}D03*" for w, h, x, y in rects if (round(w, 6), round(h, 6)) == sz]
out.append("M02*")
open(path, "w").write("\n".join(out) + "\n")
print(f"F_Paste.gbr: {len(rects)} apertures 1:1 with pads (RP2040 exposed pad as 4 windows), {len(pill_flashes)} slot apertures kept")
