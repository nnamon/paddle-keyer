#!/bin/bash
# variants.sh name:ENV=.. ... : route each variant (2 at a time), then eval + nudge + DRC summary
cd "$(dirname "$0")"
one() {
  local spec=$1 n=${1%%:*} envs=${1#*:}
  local MP=$(echo "$envs" | tr , "\n" | sed -n "s/^MP=//p")
  env ${envs//,/ } python3 -I dsn_fix.py dist/board/board.dsn dist/board/circuit.json runs/$n.dsn >/dev/null
  timeout 1800 xvfb-run -a java -jar ${FREEROUTING_JAR:-freerouting-1.9.0.jar} -de runs/$n.dsn -do runs/$n.ses -mp ${MP:-80} > runs/$n.log 2>&1
  ./evalrun.sh $n | head -1 > runs/$n.eval
  python3 -I nudge.py runs/$n.json runs/${n}n.json > runs/$n.nudge 2>&1
  python3 -I pour.py runs/${n}n.json runs/${n}n_pour.json >/dev/null
  python3 -I drc.py runs/${n}n_pour.json runs/${n}n_pour.png > runs/${n}n.drc.txt 2>&1
  echo "$n [$envs]: $(cat runs/$n.eval | cut -d';' -f1) | after nudge: $(grep -c 'OPEN\|CLEARANCE\|SHORT\|drill-to-drill\|EDGE' runs/${n}n.drc.txt) problems ($(grep -o 'drill-to-drill [0-9.]*' runs/${n}n.drc.txt))"
}
args=("$@")
for ((i=0; i<${#args[@]}; i+=2)); do
  one "${args[i]}" & [ -n "${args[i+1]}" ] && one "${args[i+1]}" & wait
done
