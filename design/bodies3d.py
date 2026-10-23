"""Real 3D body footprints (XY extent of the EasyEDA/tscircuit 3D models, legs included) for every top part,
placed with each part's rotation. Prints body overlaps and body-to-body gaps below MIN_GAP, and bodies over other parts' pads.
Usage: python3 -I bodies3d.py circuit.json [gen_module_dir]"""
import json, re, glob, os, sys, itertools
from shapely.geometry import box, Polygon
from shapely.affinity import rotate, translate
from shapely.ops import unary_union
cj = sys.argv[1]
MIN_GAP = float(os.environ.get("MIN_GAP", "0.3"))
here = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(here, "design.json")))["parts"]
local = {}
for f in glob.glob(os.path.join(here, "imports/*.tsx")):
    t = open(f).read(); name = re.search(r"export const (\w+)", t).group(1)
    m = re.search(r'assets/(C\d+)\.obj', t)
    if not m: continue
    V, tris = [], []
    for line in open(os.path.join(here, "models", m.group(1) + ".obj")):
        if line.startswith("v "):
            a = line.split(); V.append((float(a[1]), float(a[2]), float(a[3])))
        elif line.startswith("f "):
            idx = [int(p.split("/")[0]) for p in line.split()[1:]]
            tris.append(idx)
    polys = []
    for idx in tris:   # silhouette seen from above: union of every face projected to XY (only what sits above the board)
        pts = [V[i - 1 if i > 0 else len(V) + i] for i in idx]
        if max(p[2] for p in pts) < 0.0: continue
        pg = Polygon([(p[0], p[1]) for p in pts])
        if pg.is_valid and pg.area > 1e-9: polys.append(pg)
    g = unary_union(polys).buffer(0.01)
    off = int(re.search(r'pcbRotationOffset: (-?\d+)', t).group(1))
    org = re.search(r'modelOriginPosition: \{ x: (-?[\d.e-]+), y: (-?[\d.e-]+)', t)
    g = rotate(g, off, origin=(0, 0))
    local[name] = translate(g, -float(org.group(1)), -float(org.group(2)))   # model origin sits at +origin: shift back
# no 3D model: CUI SJ-3524-SMT body from its drawing (footprint frame): body 14.5 x 6.0, nose 2.5 x 5.0
local["SJ_3524_SMT_TR"] = box(-9.2, -3.0, 5.3, 3.0).union(box(-11.7, -2.5, -9.2, 2.5))
SIZES = {"0402": (1.0, 0.5), "0603": (1.6, 0.8), "0805": (2.0, 1.25), "1206": (3.2, 1.6)}
d = json.load(open(cj))
import json as _jj
YO = -_jj.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "design.json")))["board"][3] / 2
bodies = {}
for name, (comp, x, y, rot, extra, lcsc) in P.items():
    if comp in ("resistor", "capacitor"):
        fp = re.search(r'footprint="(\w+)"', extra).group(1); w, h = SIZES[fp]
        g = box(-w / 2, -h / 2, w / 2, h / 2)
    else:
        g = local[comp]
    bodies[name] = translate(rotate(g, rot, origin=(0, 0)), x, y + YO)
src = {e["source_component_id"]: e["name"] for e in d if e["type"] == "source_component"}
pc = {e["pcb_component_id"]: src[e["source_component_id"]] for e in d if e["type"] == "pcb_component"}
pads = {}
for e in d:
    if e["type"] == "pcb_smtpad" and e["layer"] == "top":
        pads.setdefault(pc.get(e.get("pcb_component_id")), []).append(box(e["x"] - e["width"] / 2, e["y"] - e["height"] / 2, e["x"] + e["width"] / 2, e["y"] + e["height"] / 2))
board = box(-7.5, YO, 7.5, -YO)
probs = []
for a, b in itertools.combinations(bodies, 2):
    ga, gb = bodies[a], bodies[b]
    gap = ga.distance(gb)
    if ga.intersects(gb) and ga.intersection(gb).area > 1e-6:
        probs.append((0, f"OVERLAP  {a} / {b}: {ga.intersection(gb).area:.2f} mm2"))
    elif gap < MIN_GAP:
        probs.append((gap, f"close    {a} / {b}: {gap:.2f} mm"))
for a in bodies:
    for b, pl in pads.items():
        if b == a or b is None: continue
        for p in pl:
            if bodies[a].intersects(p) and bodies[a].intersection(p).area > 1e-6:
                probs.append((0, f"BODY ON PAD  {a} body over a {b} pad")); break
for gap, s in sorted(probs):
    print(s)
print(f"{len(bodies)} bodies; {len(probs)} problems (gap < {MIN_GAP} mm)")
from shapely.geometry import mapping
json.dump({k: mapping(v) for k, v in bodies.items()}, open(os.path.join(here, "bodies3d.json"), "w"))
