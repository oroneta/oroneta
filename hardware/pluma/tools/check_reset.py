#!/usr/bin/env python3
"""check_reset.py <board>   The reset line must stay short and out from under the radio: a long one picks up the transmitter and resets the processor. Prints 0 or 1."""
import sys
import pcbnew
MOST, TOP = 42, 16.5                                         # mm of track; and no reset track above this y, where the radio module is
o = pcbnew.LoadBoard(sys.argv[1]); y0 = o.GetBoardEdgesBoundingBox().GetY() / 1e6
t = [t for t in o.GetTracks() if t.GetNetname() == "/NRST" and t.GetClass() != "PCB_VIA"]
length = sum(x.GetLength() for x in t) / 1e6; top = min(min(x.GetStart().y, x.GetEnd().y) for x in t) / 1e6 - y0
print("reset line %.1f mm, highest at y %.1f" % (length, top), file=sys.stderr); print(int(length > MOST or top < TOP))
