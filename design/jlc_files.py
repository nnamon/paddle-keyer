"""JLCPCB BOM + CPL for the v0.0.2 keyer, solved against JLCPCB's own (EasyEDA) footprints.

For every top-side part with an LCSC number: fetch the EasyEDA footprint pads, find the rotation (0/90/180/270) and
translation that map them onto the board pads (paired by pin number where possible), and check the residual.
Also asks the JLCPCB parts API for each code: library type, Economic-assembly eligibility, stock.
Usage: python3 -I jlc_files.py final.circuit.json outdir prefix
"""
import csv
import json
import math
import sys
import urllib.request

U = 0.254
HDR = {"User-Agent": "Mozilla/5.0 (pcb-research)"}
TOL_IC, TOL_PASSIVE = 0.05, 0.15      # max pad-centre residual (mm); tscircuit passives have slightly wider pad pitch

cj, outdir, prefix = sys.argv[1:4]
d = json.load(open(cj))
src = {e["source_component_id"]: e for e in d if e["type"] == "source_component"}
pcomp = {e["pcb_component_id"]: src[e["source_component_id"]] for e in d if e["type"] == "pcb_component"}
layer_of = {src[e["source_component_id"]]["name"]: e.get("layer", "top") for e in d if e["type"] == "pcb_component"}

board_pads = {}
for e in d:
    if e["type"] in ("pcb_smtpad", "pcb_plated_hole") and e.get("pcb_component_id") in pcomp:
        hints = [h for h in e.get("port_hints", []) if h.startswith("pin") and h[3:].isdigit()]
        board_pads.setdefault(pcomp[e["pcb_component_id"]]["name"], []).append((hints[0] if hints else "?", e["x"], e["y"]))


def get(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={**HDR, "Content-Type": "application/json"}, method="POST" if body else "GET")
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.load(r)


import os
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eda_cache")
# EasyEDA footprints that are the same standard land pattern (used only when the API is unreachable)
SAME_FOOTPRINT = {"C49308148": "C17714"}   # 47R 0805 1/4 W uses JLC's standard 0805 resistor footprint


def easyeda_pads(code):
    try:
        r = get(f"https://easyeda.com/api/products/{code}/components?version=6.4.19.5")
        if not isinstance(r.get("result"), dict):
            raise RuntimeError(f"no footprint in reply: {str(r)[:80]}")
        os.makedirs(CACHE, exist_ok=True)
        json.dump(r, open(f"{CACHE}/{code}.json", "w"))
    except Exception as ex:
        alt = code if os.path.exists(f"{CACHE}/{code}.json") else SAME_FOOTPRINT.get(code, code)
        print(f"  EasyEDA API unreachable ({ex}); using cached footprint {alt} for {code}")
        r = json.load(open(f"{CACHE}/{alt}.json"))
    ds = r["result"]["packageDetail"]["dataStr"]
    ox, oy = float(ds["head"]["x"]), float(ds["head"]["y"])
    return [((float(f[2]) - ox) * U, -(float(f[3]) - oy) * U, f[8]) for f in (s.split("~") for s in ds["shape"]) if f[0] == "PAD"]


def jlc_info(code):
    r = get("https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList",
            {"keyword": code, "currentPage": 1, "pageSize": 10, "searchSource": "search"})
    for c in ((r.get("data") or {}).get("componentPageInfo") or {}).get("list") or []:
        if c.get("componentCode") == code:
            return c
    return {}


def comment(c):
    if c["name"].startswith("FB"):   # ferrite beads are drawn as 0603 resistors; name the real part
        return "600R@100MHz bead"
    if c.get("resistance"):
        v = c["resistance"]
        return (f"{v / 1000:g}k" if v >= 1000 else f"{v:g}R")
    if c.get("capacitance"):
        v = c["capacitance"]
        s = f"{v * 1e6:g}uF" if v >= 1e-6 else f"{v * 1e9:g}nF" if v >= 1e-9 else f"{v * 1e12:g}pF"
        return s
    return c.get("manufacturer_part_number") or c["name"]


# JLCPCB-friendly designators for parts named descriptively in the design
RENAME = {"R_A": "R12", "R_B": "R13", "C_F": "C16", "C_DC": "C17", "Q_PTT": "Q2"}
rows, problems, info = [], [], {}
dnp = {src[e["source_component_id"]]["name"] for e in d if e["type"] == "pcb_component" and (e.get("do_not_place") or e.get("layer") == "bottom")}
parts = [c for c in src.values() if (c.get("supplier_part_numbers") or {}).get("jlcpcb") and c["name"] not in dnp]
print("not assembled (hand-solder / bare pads):", ", ".join(sorted(dnp)))
for c in parts:
    ref, code = c["name"], c["supplier_part_numbers"]["jlcpcb"][0]
    if layer_of.get(ref) != "top":
        problems.append(f"{ref} is not on the top side")
    epn = easyeda_pads(code)
    ep = [(x, y) for x, y, _ in epn]
    bp = [(x, y) for _, x, y in board_pads[ref]]
    named = {h: (x, y) for h, x, y in board_pads[ref] if h != "?"}
    by_number = len(named) == len(bp) == len(epn) and all(f"pin{n}" in named for _, _, n in epn)
    best = None
    for rot in (0, 90, 180, 270):
        a = math.radians(rot)
        rp = [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in ep]
        if by_number:
            pairs = [(rp[i], named[f"pin{epn[i][2]}"]) for i in range(len(epn))]
            cx = sum(q[0] - p[0] for p, q in pairs) / len(pairs)
            cy = sum(q[1] - p[1] for p, q in pairs) / len(pairs)
            res = max(math.hypot(p[0] + cx - q[0], p[1] + cy - q[1]) for p, q in pairs)
        else:
            cx = sum(p[0] for p in bp) / len(bp) - sum(p[0] for p in rp) / len(rp)
            cy = sum(p[1] for p in bp) / len(bp) - sum(p[1] for p in rp) / len(rp)
            res = max(min(math.hypot(px + cx - qx, py + cy - qy) for qx, qy in bp) for px, py in rp)
            if len(rp) != len(bp):
                res += 99
        if best is None or res < best[0]:
            best = (res, rot, cx, cy)
    res, rot, cx, cy = best
    tol = TOL_PASSIVE if c.get("ftype") in ("simple_resistor", "simple_capacitor") else TOL_IC
    if res > tol:
        problems.append(f"footprint mismatch {ref} {code}: residual {res:.3f} mm")
    if code not in info:
        info[code] = jlc_info(code)
    rows.append((RENAME.get(ref, ref), code, cx, cy, rot, res, by_number))

print(f"{'ref':5} {'LCSC':10} {'match':8} {'x':>8} {'y':>8} {'rot':>4} {'resid':>6}")
for ref, code, cx, cy, rot, res, bn in rows:
    print(f"{ref:5} {code:10} {'pin#' if bn else 'shape':8} {cx:8.3f} {cy:8.3f} {rot:4} {res:6.3f}")
print()
for code, c in info.items():
    refs = [r[0] for r in rows if r[1] == code]
    eco = c.get("componentProductType")
    lib = c.get("componentLibraryType")
    pref = c.get("preferredComponentFlag")
    print(f"{code:10} {lib!s:7} preferred={pref!s:5} economic={'OK' if eco == 0 else eco!s:5} stock={c.get('stockCount')!s:8} {', '.join(refs)}")
    if not c:
        problems.append(f"{code}: not found in the JLCPCB parts API")
    elif eco not in (0, None):
        problems.append(f"{code} ({', '.join(refs)}) is not Economic-assembly eligible (componentProductType {eco})")
    elif (c.get("stockCount") or 0) < 20:
        problems.append(f"{code} ({', '.join(refs)}) low stock: {c.get('stockCount')}")

with open(f"{outdir}/{prefix}_CPL.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for ref, code, cx, cy, rot, _, _ in sorted(rows, key=lambda r: (r[0][0], int("".join(ch for ch in r[0] if ch.isdigit()) or 0))):
        w.writerow([ref, f"{cx:.3f}mm", f"{cy:.3f}mm", "Top", rot])
groups = {}
for ref, code, *_ in rows:
    groups.setdefault(code, []).append(ref)
byname = {RENAME.get(c["name"], c["name"]): c for c in parts}
with open(f"{outdir}/{prefix}_BOM.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for code, refs in groups.items():
        c0 = byname[refs[0]]
        w.writerow([comment(c0), ",".join(refs), (info.get(code) or {}).get("componentSpecificationEn") or "", code])
print(f"\n{len(rows)} placements, {len(groups)} BOM lines")
print("RESULT:", "PASS" if not problems else "PROBLEMS")
for p in problems:
    print("  -", p)
