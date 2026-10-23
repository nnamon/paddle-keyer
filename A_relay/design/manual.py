"""Hand-route the USB-C receptacle's D+/D- crossover (A6/B6, A7/B7), which the autorouter left open.

D- (pins 21, 19) joins on top with a U below pin 20; D+ (pins 22, 20) joins through two vias and a bottom trace.
Usage: python3 -I manual.py routed.circuit.json out.circuit.json
"""
import json
import sys

src, dst = sys.argv[1:3]
d = json.load(open(src))
W = 0.15
Y_PAD = 22.18497245
X = {22: -0.749935, 21: -0.250063, 20: 0.250063, 19: 0.749935}

def tr(net, pts, layer="top", w=W):
    return {"type": "pcb_trace", "pcb_trace_id": f"man_{net}_{len(new)}", "source_trace_id": None, "net_name": net,
            "route": [{"route_type": "wire", "x": round(x, 4), "y": round(y, 4), "width": w, "layer": layer} for x, y in pts]}

def via(net, x, y):
    return {"type": "pcb_via", "pcb_via_id": f"man_via_{len(new)}", "x": x, "y": y, "outer_diameter": 0.6, "hole_diameter": 0.3,
            "layers": ["top", "bottom"], "from_layer": "top", "to_layer": "bottom", "net_name": net}

# drop the autorouter's D+ bridge and stubs near the socket (everything above y 20.5) and trim the main D+ run there
YCUT = 20.55
drop, main_x = set(), None
for t in d:
    if t["type"] == "pcb_trace" and t["net_name"] == "USB_DP_C":
        ys = [p["y"] for p in t["route"]]
        if min(ys) >= 20.5 and all(-1.3 < p["x"] < 0.6 for p in t["route"]):
            drop.add(t["pcb_trace_id"])
        elif max(ys) > YCUT and min(ys) < YCUT:   # main run coming up from the relay: cut it at YCUT
            r = t["route"]
            if r[0]["y"] > r[-1]["y"]:
                r.reverse()
            k = next(i for i, p in enumerate(r) if p["y"] > YCUT)
            a, b = r[k - 1], r[k]
            x = a["x"] + (b["x"] - a["x"]) * (YCUT - a["y"]) / (b["y"] - a["y"])
            t["route"] = r[:k] + [dict(a, x=round(x, 4), y=YCUT)]
            main_x = x
assert drop and main_x is not None, (drop, main_x)
d = [e for e in d if e.get("pcb_trace_id") not in drop]

new = []
V1 = (0.2, 21.0)     # under pin 20, inside the D- U
V2 = (-1.0, 20.75)   # left of pin 22
# D+: pin 22 -> left -> V2 -> back to the main run; pin 20 -> V1; V1 -> V2 on bottom
new.append(tr("USB_DP_C", [(X[22], Y_PAD), (X[22], 21.4), (-1.0, 21.15), V2, (main_x, 20.5), (main_x, YCUT)]))
new.append(tr("USB_DP_C", [(X[20], Y_PAD), (X[20], 21.25), V1]))
new.append(tr("USB_DP_C", [V1, V2], layer="bottom"))
new += [via("USB_DP_C", *V1), via("USB_DP_C", *V2)]
# D-: pin 21 -> down-left -> U under pin 20 -> pin 19's existing run at x 0.75
AX = max(-0.44, main_x + 0.30)   # D- left arm: >= 0.15 mm from the D+ run, and clear of V1
assert AX <= -0.38, AX
new.append(tr("USB_DM_C", [(X[21], Y_PAD), (X[21], 21.35), (AX, 21.16), (AX, 20.45), (-0.25, 20.26), (X[19], 20.26)]))
json.dump(d + new, open(dst, "w"))
print(f"dropped {len(drop)} traces, added {len(new)} items")
