#!/bin/bash
# export.sh   Checks, then fabrication files into outputs/. Adapted from the ARIS hardware tools, CERN-OHL-S-2.0.
#   outputs/prototype   the board as it is: the place of the seal says PROTOTYPE, NOT VERIFIED
#   outputs/verified    the same board with the seal of the ARIS Alliance. Not to be made before the model is verified
set -e
cd "$(dirname "$0")/.."
ROOT=$PWD; N=pluma; O=outputs; APP=${KICAD_APP:-/Applications/KiCad/KiCad.app/Contents}; CLI=${KICAD_CLI:-$APP/MacOS/kicad-cli}; PY=${KICAD_PY:-$APP/Frameworks/Python.framework/Versions/Current/bin/python3}
mkdir -p $O; V=$ROOT/work/verified; rm -rf "$V"; mkdir -p "$V"; cp -R $N.kicad_sch $N.kicad_pro fp-lib-table lib "$V/"
$PY tools/gen_pcb.py seal "$ROOT/$N.kicad_pcb" "$V/$N.kicad_pcb"
for K in prototype verified; do
  D=$ROOT; [ $K = verified ] && D=$V; F=$O/$K; rm -rf $F; mkdir -p $F; G=$(mktemp -d)
  $CLI sch erc --severity-all --exit-code-violations -o $F/erc.rpt "$D/$N.kicad_sch"
  $CLI pcb drc --severity-all --schematic-parity --exit-code-violations -o $F/drc.rpt "$D/$N.kicad_pcb"
  $CLI pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask -o "$G/" "$D/$N.kicad_pcb"
  $CLI pcb export drill --excellon-separate-th -o "$G/" "$D/$N.kicad_pcb"
  $CLI pcb export pos --format csv --units mm --side both --exclude-dnp -o $F/positions.csv "$D/$N.kicad_pcb"
  (cd "$G" && zip -q -X "$ROOT/$F/$N-$K-gerbers.zip" *)
done
$CLI sch export pdf -o $O/schematic.pdf $N.kicad_sch
$CLI sch export bom --fields 'Reference,${QUANTITY},Value,Footprint,MPN,LCSC,Origin' --labels 'References,Qty,Value,Footprint,MPN,LCSC,Origin of the brand' --group-by 'Value,Footprint,MPN' --ref-range-delimiter '' -o $O/bom.csv $N.kicad_sch
$CLI pcb export step --subst-models --no-dnp -f -o $O/$N.step $N.kicad_pcb
