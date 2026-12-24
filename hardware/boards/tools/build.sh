#!/bin/bash
# build.sh <board> [sch]   Regenerates schematic and board of a folder from its design.py, routes and checks. Overwrites hand edits.
# Needs KiCad 8 and a C compiler (tools/route.c is the router). Adapted from the ARIS hardware tools, CERN-OHL-S-2.0.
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
cp $N.kicad_pcb $W/placed.kicad_pcb
$PY $T/gen.py finish 2>&1 | grep -v -E "memory leak|wxApp"
$CLI pcb drc --severity-all --schematic-parity --exit-code-violations -o $W/drc.rpt $N.kicad_pcb | grep Found; grep -E "^\[" $W/drc.rpt | sort | uniq -c
