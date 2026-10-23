# Check outputs on the v0.2.1b order files (23 Oct 2026)

Every script in `design/checks/` was run on `order/paddle-keyer_v0.2.1b_gerbers.zip`, the order BOM and CPL, and
`design/final.circuit.json`. The full output of each is saved here.

| File | Result |
|---|---|
| `conn.txt` | No OPEN, SHORT or FLOATING lines: each of the 42 nets is one copper group. "pad without design net" lines are pins left unconnected on purpose (unused RP2040 GPIOs, the flash exposed pads, BZ1's spare pin). |
| `gerber_netcheck2.txt` | PASS |
| `jlc_dfm.txt` | PASS, 0 errors, 0 warnings. The two "KNOWN" lines are the USB-C peg holes, 0.171 mm from pads, as in JLCPCB's own footprint. |
| `clear.txt` | Copper gaps ≥ 0.150 mm. No thin necks (96 top islands before and after a 0.127 mm opening). Holes of different nets ≥ 0.501 mm apart (JLCPCB rule 0.50 mm). |
| `mask.txt` | "mask opening without pad": the USB-C peg holes, the jack's two locating holes, the fish eye (the checker counts its clear-polarity region as an opening; the render shows it covered) and the four flower petals (exposed ground copper, intended). "via exposed in mask": the touch fish's own via, inside the fish (same net). "via pad close to/in smt pad (-6.1, -23.45)" is a GND stitching via inside the bottom debug GND pad (same net); it shows as a 0.3 mm hole in that pad and takes some solder when a wire is soldered there. U1's exposed pad has 4 paste windows (65 % paste coverage). |
| `cpl.txt` | Every CPL placement lands each numbered pad of JLCPCB's footprint on the same board pad. Polarised parts and K1: 0.000 mm. |
| `drc.txt` | Geometry DRC on the circuit JSON, including pours: no opens and no clearance errors. The only lines are the known USB-C peg holes (exit code 1 because they are listed). |
| `bodies3d.txt` | Part bodies from each part's 3D model (legs included), placed as in the CPL: every body ≥ 0.35 mm from every other, none over another part's pads. Run from `design/`: `MIN_GAP=0.35 python3 -I bodies3d.py final.circuit.json`. |
