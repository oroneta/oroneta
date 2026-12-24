#!/bin/bash
# build.sh <board> [sch]   Regenerates schematic and board of a folder from its design.py, routes and checks. Overwrites hand edits.
# Needs KiCad 8 and, to route, Java and freerouting 1.9 (FREEROUTING=/path/to.jar). Adapted from the ARIS hardware tools, CERN-OHL-S-2.0.
cd "$(dirname "$0")/.."; T=$PWD/tools; export ORO=$PWD/${1:?board}; N=$1; cd "$ORO"
APP=${KICAD_APP:-/Applications/KiCad/KiCad.app/Contents}; W=work; mkdir -p $W lib/3d
CLI=${KICAD_CLI:-$APP/MacOS/kicad-cli}; PY=${KICAD_PY:-$APP/Frameworks/Python.framework/Versions/Current/bin/python3}
python3 $T/shared.py; python3 $T/gen.py sch || exit 1
$CLI sch export netlist --format kicadsexpr -o $W/board.net $N.kicad_sch >/dev/null || exit 1
$CLI sch erc --severity-all --exit-code-violations -o $W/erc.rpt $N.kicad_sch >/dev/null || grep -A2 -E "^\[" $W/erc.rpt | head -40
python3 $T/check.py $W/board.net $N || exit 1
[ "$2" = sch ] && exit
$PY $T/gen.py place 2>&1 | grep -v -E "memory leak|wxApp|Debug: Adding duplicate"
[ "$2" = place ] && { $CLI pcb drc --severity-all -o $W/place.rpt $N.kicad_pcb >/dev/null; grep -vE "unconnected|Missing" $W/place.rpt | grep -E "^\[" | sort | uniq -c; exit; }
cp $N.kicad_pcb $W/placed.kicad_pcb; best=999
C=$(grep -oE "\(clearance [0-9.]+" $W/board.dsn | sort | uniq -c | sort -rn | head -1 | grep -oE "[0-9.]+$")
for add in 0 2 4 6 1 8 3 11; do                                 # a little more clearance is enough to change the path of the router
  cp $W/placed.kicad_pcb $N.kicad_pcb; rm -f $W/board.ses; sed "s/(clearance $C/(clearance $(echo "$C + $add" | bc)/" $W/board.dsn > $W/try.dsn
  java -Xmx1g -Djava.awt.headless=${HEADLESS:-false} -Dapple.awt.UIElement=true -jar "${FREEROUTING:?set FREEROUTING to the jar}" -de $W/try.dsn -do $W/board.ses -mp "${PASSES:-20}" -mt 0 -dct 0 > $W/route.log 2>&1
  [ -f $W/board.ses ] || { echo "the router stopped with $add"; continue; }
  $PY $T/gen.py finish > $W/finish.log 2>&1 || { cat $W/finish.log; exit 1; }
  grep -E "stitching|grid|no path" $W/finish.log
  $CLI pcb drc --severity-all -o $W/drc.rpt $N.kicad_pcb >/dev/null
  left=$(sed -n -E 's/^\*\* Found ([0-9]+) (DRC violations|unconnected pads).*/\1/p' $W/drc.rpt | paste -sd+ - | bc); echo "routed with +$add: $left problems left"
  if [ "$left" -lt "$best" ]; then best=$left; cp $N.kicad_pcb $W/best.kicad_pcb; fi
  [ "$left" = 0 ] && break
done
cp $W/best.kicad_pcb $N.kicad_pcb
$CLI pcb drc --severity-all --schematic-parity --exit-code-violations -o $W/drc.rpt $N.kicad_pcb | grep Found; grep -E "^\[" $W/drc.rpt | sort | uniq -c
