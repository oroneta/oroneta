#!/usr/bin/env python3
"""gen.py sch|place|finish   Run by build.sh, with ORO = folder of the board. place and finish need the Python of KiCad 8."""
import os, sys
sys.path[:0] = [os.environ["ORO"], os.path.dirname(os.path.abspath(__file__))]; sys.dont_write_bytecode = True
if sys.argv[1] == "sch":
    import design as d
    from oro import sch
    sch.begin(d.NAME); d.schematic(); sch.end(d.TITLE, d.REV, d.DATE)
else:
    import pcbnew
    import design as d
    from oro.pcb import Board
    b = Board(d); {"place": b.place_all, "finish": b.finish}[sys.argv[1]]()
