# Design scripts for paddle keyer v0.2.1b (switch)

These scripts regenerate the files in `../order/` from `gen.py`. Run everything from this folder.
Tools: Node 22 with tscircuit (`npm i` here installs the versions in `package.json`), Freerouting 1.9 (Java),
Python 3 with numpy, shapely, gerbonara 1.6.3 and Pillow, and Chromium for the renders.

| Step | Command | Output |
|---|---|---|
| 1. Parts, placement, nets | `python3 gen.py` | `board.circuit.tsx`, `design.json` |
| 2. Build | `npx tsci build board.circuit.tsx` then `python3 -I rect_pads.py dist/board/circuit.json` | circuit JSON |
| 3. Routing input | `npx tsci export dist/board/circuit.json -f specctra-dsn -o board.dsn`; `dsn_fix.py` adds the keepouts (fish, flower, faces in the photo, every label and pin-1 dot) | `board_fixed.dsn` |
| 4. Route | `./variants.sh "w3:EDGE=..,PWR_W=..,CLEAR=..,VV=..,MP=300"` (Freerouting 1.9; set `FREEROUTING_JAR`; up to 1800 s), then `nudge.py` | `runs/w3n.json` |
| 5. Ground pour | `python3 -I pour2.py runs/w3n.json runs/w3n_pour2.json`, then `drc.py` | `runs/w3n_pour2.json` (committed) |
| 6. Art, labels, Gerbers | `LOGOS=1 ORIENT=landscape ART="$PWD/art/band_a3_right_down2.png 0 -3.5" ./build_out.sh runs/w3n_pour2.json` | `out/final.circuit.json`, `out/g/` |
| 7. Hidden top art | `python3 hidden_top.py out/final.circuit.json` | top silkscreen |
| 8. Order files | `python3 jlc_files.py out/final.circuit.json out paddle-keyer_v0.2.1b`, then zip the 10 Gerber and drill files from `out/g` | `paddle-keyer_v0.2.1b_gerbers.zip`, `_BOM.csv`, `_CPL.csv` |
| 9. Checks | see `checks/README.md`; `MIN_GAP=0.35 python3 -I bodies3d.py final.circuit.json` checks part bodies from their 3D models in `models/` | `checks/results/` |
| 10. Docs | `block_diagram.py`, `assembly_drawing.py` + `assembly_pdf.mjs` | `../renders/`, `../docs/` |

- **Router settings.** Freerouting 1.9 gives the same result for the same input, but small rule changes give very different boards, and the exact settings of run `w3` were not recorded. The routed board, `runs/w3n_pour2.json`, is committed, so a rebuild of the order files runs steps 1, 2 and 6 to 8.
- **Version on the board.** `VERSION` holds `0.2.1b`. `silk_text.py` prints it on the top silkscreen, so the board always matches the file names.
- **Art.** `art/` holds the band photo source images, the dither and clean-up scripts, the fish and flower logos and the keepouts. `art_area.py` recomputes the area the photo may print in after a re-route.
- **The Gerbers are the record of the copper.** `final.circuit.json` is the board as exported, for the checks.
