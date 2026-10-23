"""Assembly drawing (top and bottom) from final.circuit.json and the order CPL.
Usage: python3 assembly_drawing.py final.circuit.json CPL.csv "title" out.html
Writes an HTML page with two SVG drawings; print it to PDF (assembly_pdf.mjs does this with Chromium).
Each part: pads in grey, outline around its pads, designator in black, pad 1 in red for the parts where
orientation matters, with the polarity note listed underneath."""
import csv
import json
import sys

CJ, CPL, TITLE, OUT = sys.argv[1:5]
d = json.load(open(CJ))
board = [e for e in d if e["type"] == "pcb_board"][0]
src = {e["source_component_id"]: e for e in d if e["type"] == "source_component"}
# the order files use these designators for the MCW parts (see jlc_files.py)
RENAME = {"R_A": "R12", "R_B": "R13", "C_F": "C16", "C_DC": "C17", "Q_PTT": "Q2"}
pcb = {e["pcb_component_id"]: RENAME.get(n, n) for e in d if e["type"] == "pcb_component" for n in [src[e["source_component_id"]]["name"]]}
cpl = {r["Designator"]: r for r in csv.DictReader(open(CPL, encoding="utf-8-sig"))}

POLAR = {  # what pad 1 is, for parts where orientation matters
    "U1": "pin 1 (RP2040)", "U2": "pin 1 (flash)", "U3": "pin 1 VSS", "Y1": "pin 1", "J1": "",
    "J2": "pin 1 sleeve", "BZ1": "pad 1 +", "D1": "pad 1 cathode", "D2": "pad 1 cathode",
    "LED1": "pad 1 anode", "Q1": "pin 1 gate", "Q2": "pin 1 gate", "Q3": "pin 1 gate", "Q4": "pin 1 gate",
}
# K1 differs between the boards: the relay's pin 1 is coil +; the switch's pin 1 is the RADIO-side tip contact
K1 = [e for e in d if e["type"] == "source_component" and e["name"] == "K1"][0]
POLAR["K1"] = "pin 1 coil +" if "G6K" in (K1.get("manufacturer_part_number") or "") else "pin 1 RADIO side (tip)"

pads = {}
for e in d:
    if e["type"] != "pcb_smtpad" or e.get("pcb_component_id") not in pcb:
        continue
    if e["shape"] == "circle":
        w = h = 2 * e["radius"]
    else:
        w, h = e["width"], e["height"]
    pads.setdefault(pcb[e["pcb_component_id"]], []).append((e["x"], e["y"], w, h, e.get("layer", "top"), (e.get("port_hints") or [""])[0]))
holes = [e for e in d if e["type"] in ("pcb_hole", "pcb_plated_hole")]

S = 14  # px per mm


def drawing(layer):
    # landscape: board +y (USB-C end) on the left, as in the renders
    W, H = board["height"], board["width"]
    # seen from below, the board is mirrored left to right: the USB-C end is on the right
    def X(x, y): return (-y + W / 2) * S + 20 if layer == "top" else (y + W / 2) * S + 20
    def Y(x, y): return (-x + H / 2) * S + 20
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W*S+40}" height="{H*S+40}" font-family="Helvetica, Arial, sans-serif">']
    pts = " ".join(f"{X(p['x'], p['y']):.1f},{Y(p['x'], p['y']):.1f}" for p in board["outline"])
    o.append(f'<polygon points="{pts}" fill="#f4f6f2" stroke="#222" stroke-width="1.5"/>')
    for h in holes:
        r = (h.get("hole_diameter") or h.get("outer_diameter") or 0.6) / 2 * S
        o.append(f'<circle cx="{X(h["x"], h["y"]):.1f}" cy="{Y(h["x"], h["y"]):.1f}" r="{r:.1f}" fill="none" stroke="#999" stroke-width="1"/>')
    for ref, pl in sorted(pads.items()):
        pl = [p for p in pl if p[4] == layer]
        if not pl:
            continue
        xs = [X(p[0], p[1]) for p in pl]; ys = [Y(p[0], p[1]) for p in pl]
        for (px, py, w, h, _, hint) in pl:
            ww, hh = h * S, w * S  # rotated 90 degrees on the page
            cx, cy = X(px, py), Y(px, py)
            pin1 = hint in ("pin1",) and ref in POLAR and POLAR[ref]
            col = "#d33" if pin1 else "#bbb"
            o.append(f'<rect x="{cx-ww/2:.1f}" y="{cy-hh/2:.1f}" width="{ww:.1f}" height="{hh:.1f}" fill="{col}" stroke="#777" stroke-width="0.5"/>')
        if ref.startswith("TP_"):
            name = ref[3:].replace("GNDP", "GND").replace("GNDB", "GND").replace("SWCLK", "CLK").replace("SWDIO", "DIO")
            o.append(f'<text x="{(min(xs)+max(xs))/2:.1f}" y="{min(ys)-14:.1f}" text-anchor="middle" font-size="12" font-weight="700">{name}</text>')
            continue
        pad = 0.5 * S
        x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
        o.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1-x0:.1f}" height="{y1-y0:.1f}" fill="none" stroke="#2a5" stroke-width="1"/>')
        fs = 13 if len(pl) > 3 else 10
        o.append(f'<text x="{(x0+x1)/2:.1f}" y="{(y0+y1)/2+fs/3:.1f}" text-anchor="middle" font-size="{fs}" font-weight="700" fill="#000" stroke="#fff" stroke-width="3" paint-order="stroke">{ref}</text>')
    o.append("</svg>")
    return "\n".join(o)


rows = []
for ref in sorted(cpl, key=lambda r: (r.rstrip("0123456789"), int("0" + "".join(c for c in r if c.isdigit())))):
    r = cpl[ref]
    rows.append(f"<tr><td>{ref}</td><td>{r['Mid X']}</td><td>{r['Mid Y']}</td><td>{r['Rotation']}</td><td>{POLAR.get(ref, '')}</td></tr>")

html = f"""<!doctype html><html><head><meta charset="utf-8"><title>{TITLE}</title>
<style>body{{font-family:Helvetica,Arial,sans-serif;margin:24px;color:#111}} h1{{font-size:20px}} h2{{font-size:16px;margin-top:18px}}
p{{font-size:12px;max-width:900px}} table{{border-collapse:collapse;font-size:11px}} td,th{{border:1px solid #ccc;padding:2px 6px}}
.pb{{page-break-before:always}}</style></head><body>
<h1>{TITLE}: assembly drawing</h1>
<p>Top side, all parts assembled by JLCPCB. USB-C end on the left, paddle jack on the right. Grey: pads. Red: pad 1 of each part
where orientation matters (see the table). Green: outline around each part's pads, not the part body. Drawn from
<code>design/final.circuit.json</code>; the CPL in <code>order/</code> is what JLCPCB places by.</p>
<h2>Top</h2>{drawing("top")}
<h2 class="pb">Bottom (seen from below, USB-C end on the right)</h2>
<p>No parts. Hand-solder pads: TONE / GND / PTT (MCW output) and BOOT / CLK / GND / DIO (recovery and SWD). The fish is the touch key.</p>
{drawing("bottom")}
<h2>Placement (from the CPL) and polarity</h2>
<table><tr><th>Ref</th><th>X</th><th>Y</th><th>Rotation</th><th>Pad 1 / polarity</th></tr>{''.join(rows)}</table>
</body></html>"""
open(OUT, "w").write(html)
