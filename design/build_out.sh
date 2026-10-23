#!/bin/bash
# build_out.sh routed.json : silk -> final -> gerbers (+pour) -> renders
set -e
cd "$(dirname "$0")"
python3 -I silk.py "$1" out/final.circuit.json
python3 -I -c "
import json;d=json.load(open('out/final.circuit.json'));json.dump([e for e in d if e['type']!='pcb_copper_pour'],open('out/final_nopour.circuit.json','w'))"
npx tsci export out/final_nopour.circuit.json -f gerbers -o g_raw.zip 2>&1 | tail -1
cd out; rm -rf g gp; mkdir g; (cd g && unzip -q ../g_raw.zip)
python3 -I ../pour_gerber.py g final.circuit.json
[ -n "$LOGOS" ] && python3 -I ../logo_place.py final.circuit.json g
python3 -I ../paste_fix.py g final.circuit.json
python3 -I ../silk_text.py g final.circuit.json
[ -n "$ART" ] && python3 -I ../art_place.py $ART g
mkdir gp; cp g/*.gbr g/*.drl gp/; rm gp/F_Fab.gbr gp/B_Paste.gbr
python3 -m gerbonara pretty -t gp top.svg 2>/dev/null >/dev/null; python3 -m gerbonara pretty -b gp bot.svg 2>/dev/null >/dev/null
cd ..; node shot_hi.mjs out/top.svg out/bot.svg out/both_sides_from_gerbers.png   # needs playwright (npm i playwright)
