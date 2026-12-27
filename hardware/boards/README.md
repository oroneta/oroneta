# Halt, its switch, the charge board and the strip switch of the Nest

Small boards: three that every Oroneta drone needs besides [Pluma](../pluma), its radio, and one for the Nest. The limits come from [INTERFACES.md](../INTERFACES.md).

> **Revision A, never built.** KiCad finds no errors in the drawings. Nobody has soldered, powered or measured one. An electronics engineer who did not draw them must review them before you order. Build five of each.

| Board | What it does | Size | State |
|---|---|---|---|
| [Halt](halt) | Ends a flight without the autopilot. The same board is the handset of the observer | 30 x 21 mm | Drawn, factory files |
| [Switch 6S](switch-6s) | Opens the battery when Halt says so. **Only the Mini** | 24 x 24 mm | Drawn, factory files |
| [Charge 6S](charge-6s) | Feet to battery on the Nest. Mini and Plus | 32 x 20 mm | Drawn, factory files |
| [Switch Plus](switch-plus), [switch Pro](switch-pro) | The same for more current | | [Schematic and thermal calculation](docs/SWITCH-PLUS-PRO.md) |
| [Nest strips](nest-strips) | Joins the charger of the Nest S or M to the strips under the feet, and to no other | 100 x 80 mm | Drawn, factory files |
| Charge Pro, Micro, Nano | | | [Not designed, and why](docs/CHARGE-OTHERS.md) |

Read [what happens when one thing fails](halt/docs/FAILURES.md) before you trust Halt.

## To order

Each `outputs/` has gerbers and drill, positions, the parts list with the maker's number, the LCSC code and the country of the brand, the schematic in PDF, a STEP model and the two check reports.

| | Halt | Switch 6S | Charge 6S |
|---|---|---|---|
| Layers | 4 | 4 | 4 |
| Thickness | **0.8 mm** | 1.0 mm | 1.0 mm |
| Copper | 1 oz out, 0.5 oz in | 1 oz out, 0.5 oz in | 1 oz out, 0.5 oz in |
| Track and gap | 0.13 mm | 0.13 mm | 0.13 mm |
| Smallest hole | 0.25 mm, in a 0.45 mm pad | the same | the same |
| Finish | ENIG | ENIG | ENIG |
| Parts on both sides | yes | yes | yes |

**Nest strips** is different: 1.6 mm, track and gap 0.16 mm, and 2 oz outer copper for the Nest M. The rest is the same.

Stock seen at LCSC on 2026-12-24. **The two radio modules of Halt (C19078268 and C7598791) were at zero**: look for them elsewhere first. The rotation of the parts in `positions.csv` follows KiCad: check it in the preview of the assembler.

## Tools

```bash
tools/build.sh halt        # schematic, checks, placement, routing. It overwrites changes made by hand
tools/export.sh halt       # factory files; stops at the first error
python3 tools/calc.py      # every number in these documents
../.venv/bin/python tools/copper.py nest-strips 1 7.5   # heat of its copper: ounces, ampere
```

They need KiCad 8 and a C compiler. Each `design.py` is the board; `tools/route.c` is the router. `tools/check.py` reads the netlist and compares the pins with the data sheets. `tools/render.py` makes the pictures.

## Licence

[CERN-OHL-S-2.0](LICENSE). The scripts derive from the ARIS hardware tools, (c) ARIS Alliance, <https://github.com/aris-radio/hardware>. The lettering is Plus Jakarta Sans (SIL OFL). The Oroneta swallow is not under that licence. These boards do not speak ARIS and carry no ARIS seal.

No CE, FCC or other approval.
