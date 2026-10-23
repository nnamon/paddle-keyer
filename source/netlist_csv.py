"""Pad-level netlist from the built circuit.json: one row per pad with net, ref, pad number (what JLCPCB places by), pin function, part."""
import csv, json, re, sys
d = json.load(open(sys.argv[1]))
comp = {e["source_component_id"]: e for e in d if e["type"] == "source_component"}
lbl = {}
for f in __import__("glob").glob("parts/*.tsx"):
    t = open(f).read(); m = re.search(r"const pinLabels = \{(.*?)\} as const", t, re.S)
    if m: lbl[re.search(r"export const (\w+)", t).group(1)] = dict(re.findall(r'(pin\d+): \["([^"]+)"', m.group(1)))
refcomp = dict((b, a) for a, b in re.findall(r"<(\w+) name=\"(\w+)\"", open("paddle-keyer.tsx").read()))
port = {e["source_port_id"]: e for e in d if e["type"] == "source_port"}
par = {}
def f(x):
    par.setdefault(x, x)
    while par[x] != x: x = par[x]
    return x
netname = {}
for e in d:
    if e["type"] == "source_net": netname[e["source_net_id"]] = e["name"]
for e in d:
    if e["type"] == "source_trace":
        ids = e.get("connected_source_port_ids", []) + e.get("connected_source_net_ids", [])
        for a in ids[1:]: par[f(a)] = f(ids[0])
rootname = {f(k): v for k, v in netname.items()}
rows = []
for pid, p in port.items():
    c = comp[p["source_component_id"]]
    r = f(pid); members = [q for q in port if f(q) == r]
    if len(members) < 2: net = "(not connected)"
    else: net = rootname.get(r, "?")
    mpn = c.get("manufacturer_part_number") or c.get("ftype", "")
    func = lbl.get(refcomp.get(c["name"]), {}).get(f"pin{p.get('pin_number')}", p["name"])
    rows.append((net, c["name"], p.get("pin_number"), func, mpn))
rows.sort(key=lambda r: (r[0] == "(not connected)", r[0], r[1], r[2] or 0))
w = csv.writer(open(sys.argv[2], "w", newline=""))
w.writerow(["net", "ref", "pad", "pin", "part"]); w.writerows(rows)
print(len(rows), "pads;", len({r[0] for r in rows}) - 1, "nets;", sum(r[0] == "(not connected)" for r in rows), "unconnected pads")
for r in rows:
    if r[0] == "(not connected)": print("  NC:", r[1], r[2], r[3])
