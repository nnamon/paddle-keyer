"""Import a Freerouting Specctra session (.ses) into a tscircuit circuit JSON as pcb_trace / pcb_via elements.

Coordinates in the DSN/SES are the circuit's own (centred) board coordinates.
Usage: python3 -I ses_import.py circuit.json board.ses out.circuit.json
"""
import json
import re
import sys

cj, ses, dst = sys.argv[1:4]
d = json.load(open(cj))
s = open(ses).read()

m = re.search(r"\(routes\s*\(resolution\s+(\w+)\s+(\d+)\)", s)
unit, res = m.group(1), float(m.group(2))
scale = {"um": 1e-3, "mm": 1.0, "mil": 0.0254, "inch": 25.4}[unit] / res   # SES units -> mm

# via padstack sizes
vsize = {}
for vm in re.finditer(r'\(padstack "([^"]+)"\s*\(shape\s*\(circle \S+ ([\d.]+)', s):
    vsize[vm.group(1)] = float(vm.group(2)) * scale

LAYER = {"F.Cu": "top", "B.Cu": "bottom"}
traces, vias = [], []
net_blocks = re.split(r'\(net ', s.split("(network_out", 1)[1])[1:]
for blk in net_blocks:
    name = blk[1:].split('"', 1)[0] if blk.startswith('"') else blk.split(None, 1)[0]
    for wm in re.finditer(r"\(wire\s*\(path (\S+) ([\d.]+)((?:\s+-?[\d.]+)+)\s*\)", blk):
        layer, width = LAYER[wm.group(1)], float(wm.group(2)) * scale
        nums = [float(v) * scale for v in wm.group(3).split()]
        pts = list(zip(nums[0::2], nums[1::2]))
        traces.append({"type": "pcb_trace", "pcb_trace_id": f"fr_trace_{len(traces)}", "source_trace_id": None,
                       "net_name": name.split("_source")[0],
                       "route": [{"route_type": "wire", "x": round(x, 4), "y": round(y, 4), "width": round(width, 4), "layer": layer} for x, y in pts]})
    for vm in re.finditer(r'\(via "([^"]+)" (-?[\d.]+) (-?[\d.]+)', blk):
        od = vsize.get(vm.group(1), 0.6)
        vias.append({"type": "pcb_via", "pcb_via_id": f"fr_via_{len(vias)}", "x": round(float(vm.group(2)) * scale, 4),
                     "y": round(float(vm.group(3)) * scale, 4), "outer_diameter": round(od, 4), "hole_diameter": 0.3,
                     "layers": ["top", "bottom"], "from_layer": "top", "to_layer": "bottom", "net_name": name.split("_source")[0]})

drop_types = {"pcb_trace", "pcb_via", "pcb_trace_missing_error", "pcb_port_not_connected_error", "pcb_autorouting_error"}
out = [e for e in d if e["type"] not in drop_types] + traces + vias
json.dump(out, open(dst, "w"))
widths = sorted({p["width"] for t in traces for p in t["route"]})
print(f"imported {len(traces)} wire paths, {len(vias)} vias from {len(net_blocks)} nets; widths {widths} mm (unit {unit}/{res:g})")
