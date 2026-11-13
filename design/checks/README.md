# Independent check scripts

A separate reviewer wrote these scripts. They read only the Gerber and drill files, the BOM/CPL and the circuit JSON
(`../design.json`, `../final.circuit.json`), and need Python 3 with numpy, shapely and gerbonara
(`pip install numpy shapely gerbonara==1.6.3`). `results/` holds the output of every script on the order files.

From the repository root, unzip the order Gerbers and run the four main checks; the comment on each line says what it checks.

    cd design/checks
    mkdir zip && unzip ../../order/paddle-keyer_v1.0.0_gerbers.zip -d zip
    python3 conn.py    # copper connectivity from the Gerbers and drills vs ../design.json: prints OPEN / SHORT / FLOATING if any
    python3 clear.py   # copper gaps, copper to edge, thin necks (islands surviving a 0.1/0.127 mm opening), hole spacing
    python3 mask.py    # mask openings vs pads, paste vs pads
    python3 cpl.py     # each CPL placement against JLCPCB's own (EasyEDA) footprint: pad n lands on board pad n

`cpl.py` fetches each footprint from EasyEDA into `eda_cache/` (not committed). The API returns 403 at times; retry later.

The other checks are `jlc_dfm.py` (JLCPCB 2-layer DFM rules on the Gerber zip), `gerber_netcheck2.py` (a second,
separately written Gerber connectivity check) and `drc.py` (DRC on the circuit JSON geometry, including pours, run
from `design/`). Run them from `design/checks`:

    python3 jlc_dfm.py ../../order/paddle-keyer_v1.0.0_gerbers.zip --known-npth 2.89,24.76 --known-npth -2.89,24.76
    python3 gerber_netcheck2.py ../../order/paddle-keyer_v1.0.0_gerbers.zip ../final.circuit.json
    cd .. && python3 checks/drc.py final.circuit.json
