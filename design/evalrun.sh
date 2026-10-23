#!/bin/bash
# evalrun.sh name... : import runs/<name>.ses, pour, DRC; print one summary line each
cd "$(dirname "$0")"
for n in "$@"; do
  [ -s "runs/$n.ses" ] || { echo "$n: no ses"; continue; }
  python3 -I ses_import.py dist/board/circuit.json "runs/$n.ses" "runs/$n.json" >/dev/null || { echo "$n: import failed"; continue; }
  python3 -I pour.py "runs/$n.json" "runs/${n}_pour.json" > "runs/$n.pour.txt"
  python3 -I drc.py "runs/${n}_pour.json" "runs/${n}_pour.png" > "runs/$n.drc.txt" 2>&1
  echo "$n: $(grep -c OPEN runs/$n.drc.txt) open, $(grep -c 'SHORT\|CLEARANCE\|EDGE' runs/$n.drc.txt) clr/short; $(cat runs/$n.pour.txt)"
  grep "piece:" "runs/$n.drc.txt" | cut -c1-160
done
