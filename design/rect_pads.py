"""Make the bottom test pads oblong (2.8 x 1.2 mm bars running across the board) so header pins or wires lying flat get a long
solder joint. Edits the built circuit JSON in place, before the Specctra export.
Usage: python3 -I rect_pads.py dist/board/circuit.json"""
import json, sys
p = sys.argv[1]
d = json.load(open(p))
src = {e["source_component_id"]: e["name"] for e in d if e["type"] == "source_component"}
pc = {e["pcb_component_id"]: src[e["source_component_id"]] for e in d if e["type"] == "pcb_component"}
n = 0
for e in d:
    if e["type"] == "pcb_smtpad" and (pc.get(e.get("pcb_component_id")) or "").startswith("TP_") and pc.get(e.get("pcb_component_id")) != "TP_FISH":
        e.pop("radius", None)
        e.update(shape="rect", width=2.8, height=1.2)
        n += 1
    if e["type"] == "pcb_component" and (pc.get(e["pcb_component_id"]) or "").startswith("TP_") and pc.get(e["pcb_component_id"]) != "TP_FISH":
        e.update(width=2.8, height=1.2)
json.dump(d, open(p, "w"))
print(f"{n} test pads made 2.8 x 1.2 mm bars")
