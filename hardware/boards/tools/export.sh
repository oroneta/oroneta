#!/bin/bash
# export.sh <board>   Checks, then the fabrication files into <board>/outputs. Stops at the first error. Adapted from the ARIS hardware tools, CERN-OHL-S-2.0.
set -e
cd "$(dirname "$0")/../${1:?board}"
ROOT=$PWD; N=$1; F=outputs; CLI=${KICAD_CLI:-/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli}
mkdir -p $F; G=$(mktemp -d)
$CLI sch erc --severity-all --exit-code-violations -o $F/erc.rpt $N.kicad_sch
$CLI sch export pdf -o $F/schematic.pdf $N.kicad_sch
$CLI sch export bom --fields 'Reference,${QUANTITY},Value,Footprint,MPN,LCSC,Origin' --labels 'References,Qty,Value,Footprint,MPN,LCSC,Origin of the brand' --group-by 'Value,Footprint,MPN' --ref-range-delimiter '' -o $F/bom.csv $N.kicad_sch
[ -f $N.kicad_pcb ] || exit 0          # only a schematic
$CLI pcb drc --severity-all --schematic-parity --exit-code-violations -o $F/drc.rpt $N.kicad_pcb
$CLI pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask -o "$G/" $N.kicad_pcb
$CLI pcb export drill --excellon-separate-th -o "$G/" $N.kicad_pcb
$CLI pcb export pos --format csv --units mm --side both --exclude-dnp -o $F/positions.csv $N.kicad_pcb
rm -f $F/$N-gerbers.zip; (cd "$G" && zip -q -X "$ROOT/$F/$N-gerbers.zip" *)
$CLI pcb export step --subst-models --no-dnp -f -o $F/$N.step $N.kicad_pcb
