#!/bin/bash
# build.sh   Regenerates schematic and board from tools/design.py, routes and checks. Overwrites hand edits.
# Needs KiCad 8 and, to route, Java and freerouting 1.9 (FREEROUTING=/path/to.jar). Adapted from the ARIS hardware tools, CERN-OHL-S-2.0.
set -e
cd "$(dirname "$0")/.."
APP=${KICAD_APP:-/Applications/KiCad/KiCad.app/Contents}; N=pluma; W=work; mkdir -p $W
CLI=${KICAD_CLI:-$APP/MacOS/kicad-cli}; PY=${KICAD_PY:-$APP/Frameworks/Python.framework/Versions/Current/bin/python3}
quiet() { grep -v -E "memory leak|wxApp|Debug: Adding duplicate" || true; }
python3 tools/gen_lib.py; python3 tools/gen_sch.py
$CLI sch export netlist --format kicadsexpr -o $W/board.net $N.kicad_sch >/dev/null
python3 tools/check_pins.py $W/board.net
$CLI sch erc --severity-all --exit-code-violations -o work/erc.rpt $N.kicad_sch || cat work/erc.rpt
$PY tools/gen_pcb.py place 2>&1 | quiet
if [ -z "$NOROUTE" ]; then
  cp $N.kicad_pcb $W/placed.kicad_pcb; best=999
  for how in 133 135 131 137 132 139 134 141; do                    # clearance given to the router, in um: enough to change its path
    cp $W/placed.kicad_pcb $N.kicad_pcb; rm -f $W/board.ses; sed "s/(clearance 133/(clearance $how/" $W/board.dsn > $W/try.dsn
    java -Xmx1g -Djava.awt.headless=${HEADLESS:-false} -Dapple.awt.UIElement=true -jar "${FREEROUTING:?set FREEROUTING to the jar}" -de $W/try.dsn -do $W/board.ses -mp "${PASSES:-25}" -mt 0 -dct 0 > $W/route.log 2>&1 || true
    [ -f $W/board.ses ] || { echo "the router stopped with $how"; continue; }
    $PY tools/gen_pcb.py finish > $W/finish.log 2>&1 || { cat $W/finish.log; exit 1; }
    grep -E "stitching|grid|no path" $W/finish.log || true
    $CLI pcb drc --severity-all -o $W/drc.rpt $N.kicad_pcb >/dev/null
    left=$(sed -n -E 's/^\*\* Found ([0-9]+) (DRC violations|unconnected pads).*/\1/p' $W/drc.rpt | paste -sd+ - | bc)
    left=$((left + $($PY tools/check_reset.py $N.kicad_pcb 2>>$W/finish.log | tail -1))); tail -1 $W/finish.log      # a bad reset line counts as one problem
    echo "routed with $how: $left problems left"
    if [ "$left" -lt "$best" ]; then best=$left; cp $N.kicad_pcb $W/best.kicad_pcb; fi
    [ "$left" = 0 ] && break
  done
  cp $W/best.kicad_pcb $N.kicad_pcb
fi
$CLI pcb drc --severity-all --schematic-parity --exit-code-violations -o work/drc.rpt $N.kicad_pcb || grep -E "^\[|^\*\*" work/drc.rpt | sort | uniq -c
