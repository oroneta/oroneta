#!/usr/bin/env python3
"""gen_pcb.py place|finish. Run it with the Python of KiCad 8 (see build.sh).
  place    parts, antenna line, planes, marks -> pluma.kicad_pcb and work/board.dsn
  finish   imports the routing (work/board.ses), adds the stitching vias, fills the planes
  seal <board> <new board>   the same board with the seal of the ARIS Alliance, only for a verified model"""
import sys
import design
from pluma.pcb import Board
b = Board(design)
if sys.argv[1] == "seal": b.seal(*sys.argv[2:4]); sys.exit()
{"place": b.place_all, "finish": b.finish}[sys.argv[1]]()
