"""Compare the pad-level connectivity of src/paddle-keyer.tsx (built circuit.json) with the netlist the board was routed from (board/design.json)."""
import json, sys
cj, design = sys.argv[1], sys.argv[2]
d = json.load(open(cj))
comp = {e["source_component_id"]: e["name"] for e in d if e["type"] == "source_component"}
port = {}
for e in d:
    if e["type"] == "source_port":
        n = e.get("pin_number")
        port[e["source_port_id"]] = f'{comp[e["source_component_id"]]}.pin{n}'
parent = {}
def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        parent[x] = parent[parent[x]]; x = parent[x]
    return x
def union(a, b): parent[find(a)] = find(b)
for e in d:
    if e["type"] == "source_trace":
        ids = e.get("connected_source_port_ids", []) + e.get("connected_source_net_ids", [])
        for a in ids[1:]: union(ids[0], a)
groups = {}
for pid, name in port.items():
    groups.setdefault(find(pid), set()).add(name)
src_nets = {frozenset(g) for g in groups.values() if len(g) > 1}
D = json.load(open(design))
# the routed design names the MCW parts R_A, R_B, C_F, C_DC, Q_PTT; the source and the order files use these names
RENAME = {"R_A": "R12", "R_B": "R13", "C_F": "C16", "C_DC": "C17", "Q_PTT": "Q2"}
ren = lambda p: (lambda a, b: RENAME.get(a, a) + "." + b)(*p.split(".", 1)) if "." in p else p
D["nets"] = {k: [ren(p) for p in v] for k, v in D["nets"].items()}
D["pads"] = [[a, x, y, ren(n)] for a, x, y, n in D["pads"]]
want = {k: set(v) for k, v in D["nets"].items()}
for pname, x, y, net in D["pads"]:
    tp = f"TP_{pname}.pin1"
    if "." in net:
        hit = [k for k, v in want.items() if net in v]
        if hit: want[hit[0]].add(tp)
        else: want[f"PAD_{pname}"] = {net, tp}
    else:
        want[net].add(tp)
want_nets = {frozenset(v) for v in want.values() if len(v) > 1}
only_src = src_nets - want_nets; only_want = want_nets - src_nets
for g in only_src: print("only in new source:", sorted(g))
for g in only_want: print("only in routed design:", sorted(g))
print(f"{len(src_nets)} nets in new source, {len(want_nets)} in routed design ->", "IDENTICAL" if not only_src and not only_want else "DIFFERENT")
