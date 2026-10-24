# Design scripts for paddle keyer v1.0.0

These scripts regenerate the files in `../order/` from `gen.py`. Run everything from this folder.
Tools: Node 22 with tscircuit (`npm i` here installs the versions in `package.json`), Freerouting 1.9 (Java),
Python 3 with numpy, shapely, gerbonara 1.6.3 and Pillow, and Chromium for the renders.

| Step | Command | Output |
|---|---|---|
| 1. Parts, placement, nets | `python3 gen.py` | `board.circuit.tsx`, `design.json` |
| 2. Build | `npx tsci build board.circuit.tsx` then `python3 -I rect_pads.py dist/board/circuit.json` | circuit JSON |
| 3. Routing input | `npx tsci export dist/board/circuit.json -f specctra-dsn -o board.dsn`; `dsn_fix.py` adds the keepouts (fish, flower, faces in the photo, every label and pin-1 dot) | `board_fixed.dsn` |
| 4. Route | `./variants.sh "t1:EDGE=0.15,PWR_W=0.22,CLEAR=0.16,MP=300,RESERVE=-1.95/-4.9/0.95"` (Freerouting 1.9; set `FREEROUTING_JAR`; up to 1800 s). `RESERVE` keeps a spot free of copper for the second exposed-pad via. Then `nudge.py` | `runs/t1n.json` |
| 5. Via spacing | `python3 -I nudge56.py runs/t1.json runs/t1r.json` moves vias of different nets to ≥0.56 mm hole gap | `runs/t1r.json` |
| 6. Ground pour | `python3 -I pour2.py runs/t1r.json runs/t1r_pour2.json` | `runs/t1r_pour2.json` |
| 7. U1 ground via | One GND via at the reserved spot (−1.95, −4.90), inside the bottom pour, with a 0.3 mm top trace to the pad corner (−1.25, −4.20), appended to the poured board after a clearance check, then `drc.py`. After Gate 2, C10 and its trace ends were moved +0.1 mm in x on `runs/t1r.json` (giving `runs/t1r2.json`), re-poured and the via re-appended. (`epvia2.py` lists spots inside both pours, if a route leaves any.) | `runs/t1t_pour2.json` (committed) |
| 8. Art, labels, Gerbers | `LOGOS=1 ORIENT=landscape ART="$PWD/art/band_a3_right_down2.png 0 -3.5" ./build_out.sh runs/t1t_pour2.json` | `out/final.circuit.json`, `out/g/` |
| 9. Hidden top art | `python3 hidden_top.py out/final.circuit.json`, then step 8 again so the silkscreen picks it up | top silkscreen |
| 10. Order files | `python3 jlc_files.py out/final.circuit.json out paddle-keyer_v1.0.0`, then zip the 10 Gerber and drill files from `out/g` | `paddle-keyer_v1.0.0_gerbers.zip`, `_BOM.csv`, `_CPL.csv` |
| 11. Checks | see `checks/README.md`; `MIN_GAP=0.35 python3 -I bodies3d.py final.circuit.json` checks part bodies from their 3D models in `models/` | `checks/results/` |
| 12. Docs | `block_diagram.py`, `assembly_drawing.py` + `assembly_pdf.mjs` | `../renders/`, `../docs/` |

- **Router settings.** Freerouting 1.9 gives the same result for the same input, but small rule changes give very different boards, and run `t1` used the settings in step 4. The routed and poured board, `runs/t1t_pour2.json`, is committed, so a rebuild of the order files runs steps 1, 2 and 8 to 10. After a re-route, run `art_area.py` on a build without `ART` before the full build, so the photo clears the new vias.
- **Version on the board.** `VERSION` holds `1.0.0`. `silk_text.py` prints it on the top silkscreen, so the board always matches the file names.
- **Art.** `art/` holds the band photo source images, the dither and clean-up scripts, the fish and flower logos and the keepouts. `art_area.py` recomputes the area the photo may print in after a re-route.
- **The Gerbers are the record of the copper.** `final.circuit.json` is the board as exported, for the checks.
