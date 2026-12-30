#!/usr/bin/env python3
"""shared.py   Writes shared/: the symbols and footprints that KiCad does not bring. Pin tables from the data sheets named beside each part."""
import os
S = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/shared"
PARTS = {   # name: (data sheet, left pins from the top, right pins from the top); a pin is (number, name, type)
    "LM74502": ("https://www.ti.com/lit/ds/symlink/lm74502.pdf", [(5, "VS", "power_in"), (4, "VCAP", "passive"), (1, "EN/UVLO", "input"), (7, "OV", "input"), (2, "GND", "power_in")], [(6, "GATE", "output"), (8, "SRC", "passive"), (3, "NC", "no_connect")]),
    "LTC7001": ("https://www.analog.com/media/en/technical-documentation/data-sheets/ltc7001.pdf", [(1, "VCC", "power_in"), (2, "VCCUV", "passive"), (4, "INP", "input"), (5, "OVLO", "input"), (3, "GND", "power_in"), (11, "GND", "power_in")], [(9, "BST", "passive"), (7, "TGUP", "output"), (6, "TGDN", "output"), (8, "TS", "passive"), (10, "NC", "no_connect")]),
    "HY2213": ("https://www.lcsc.com/datasheet/C113632.pdf", [(2, "VDD", "power_in"), (3, "VSS", "power_in")], [(6, "OUT", "output"), (1, "NC", "no_connect"), (4, "NC", "no_connect"), (5, "NC", "no_connect")]),
    "74LVC2G02": ("https://www.ti.com/lit/ds/symlink/sn74lvc2g02.pdf", [(8, "VCC", "power_in"), (1, "1A", "input"), (2, "1B", "input"), (5, "2A", "input"), (6, "2B", "input"), (4, "GND", "power_in")], [(7, "1Y", "output"), (3, "2Y", "output")]),
    "BSS138DW": ("https://www.diodes.com/assets/Datasheets/ds30203.pdf", [(2, "G1", "input"), (1, "S1", "passive"), (5, "G2", "input"), (4, "S2", "passive")], [(6, "D1", "passive"), (3, "D2", "passive")]),
    "BQ77216": ("https://www.ti.com/lit/ds/symlink/bq77216.pdf", [(2, "VDD", "power_in")] + [(n, "V%d" % v, "input") for v, n in ((16, 3), (15, 4), (14, 5), (13, 6), (12, 7), (11, 8), (10, 9), (9, 10), (8, 11), (7, 12), (6, 13), (5, 14), (4, 17), (3, 18), (2, 19), (1, 20))] + [(21, "VSS", "power_in")],
                [(22, "COUT", "output"), (23, "DOUT", "output"), (24, "TS", "passive"), (1, "NC", "no_connect"), (15, "NC", "no_connect"), (16, "NC", "no_connect")])}
G = lambda n: (n, "GND", "power_in")
PARTS.update({      # the Nest strip switch
    "LM5069": ("https://www.ti.com/lit/ds/symlink/lm5069.pdf", [(2, "VIN", "power_in"), (1, "SENSE", "input"), (3, "UVLO", "input"), (4, "OVLO", "input"), (7, "PWR", "passive"), (6, "TIMER", "passive"), G(5)], [(10, "GATE", "output"), (9, "OUT", "input"), (8, "PGD", "open_collector")]),
    "ADC128S102": ("https://www.ti.com/lit/ds/symlink/adc128s102.pdf", [(4 + i, "IN%d" % i, "input") for i in range(8)] + [(3, "AGND", "power_in"), (12, "DGND", "power_in")], [(2, "VA", "power_in"), (13, "VD", "power_in"), (1, "~{CS}", "input"), (16, "SCLK", "input"), (14, "DIN", "input"), (15, "DOUT", "tri_state")]),
    "INA186DCK": ("https://www.ti.com/lit/ds/symlink/ina186.pdf", [(4, "IN+", "input"), (5, "IN-", "input"), (1, "REF", "input"), G(2)], [(3, "VS", "power_in"), (6, "OUT", "output")]),
    "PT4115": ("https://www.lcsc.com/datasheet/C84512.pdf", [(5, "VIN", "power_in"), (4, "CSN", "input"), (3, "DIM", "input"), G(2)], [(1, "SW", "open_collector")]),
    "74HC21": ("https://www.ti.com/lit/ds/symlink/sn74hc21.pdf", [(1, "1A", "input"), (2, "1B", "input"), (4, "1C", "input"), (5, "1D", "input"), (9, "2A", "input"), (10, "2B", "input"), (12, "2C", "input"), (13, "2D", "input"), G(7)], [(14, "VCC", "power_in"), (6, "1Y", "output"), (8, "2Y", "output"), (3, "NC", "no_connect"), (11, "NC", "no_connect")]),
    "74LVC1G123": ("https://www.ti.com/lit/ds/symlink/sn74lvc1g123.pdf", [(1, "~{A}", "input"), (2, "B", "input"), (3, "~{CLR}", "input"), G(4)], [(8, "VCC", "power_in"), (5, "Q", "output"), (7, "RCEXT", "passive"), (6, "CEXT", "passive")]),
    "74HC04": ("https://www.ti.com/lit/ds/symlink/sn74hc04.pdf", [(n, "%dA" % (i + 1), "input") for i, n in enumerate((1, 3, 5, 9, 11, 13))] + [G(7)], [(n, "%dY" % (i + 1), "output") for i, n in enumerate((2, 4, 6, 8, 10, 12))] + [(14, "VCC", "power_in")]),
    "74HCT125": ("https://assets.nexperia.com/documents/data-sheet/74HC_HCT125.pdf", [(1, "~{1OE}", "input"), (2, "1A", "input"), (4, "~{2OE}", "input"), (5, "2A", "input"), (10, "~{3OE}", "input"), (9, "3A", "input"), (13, "~{4OE}", "input"), (12, "4A", "input"), G(7)], [(14, "VCC", "power_in"), (3, "1Y", "tri_state"), (6, "2Y", "tri_state"), (8, "3Y", "tri_state"), (11, "4Y", "tri_state")]),
    "74HC594": ("https://www.ti.com/lit/ds/symlink/sn74hc594.pdf", [(14, "SER", "input"), (11, "SRCLK", "input"), (12, "RCLK", "input"), (10, "~{SRCLR}", "input"), (13, "~{RCLR}", "input"), G(8)], [(16, "VCC", "power_in"), (15, "QA", "output")] + [(i + 1, "Q" + "BCDEFGH"[i], "output") for i in range(7)] + [(9, "QH'", "output")])})
PARTS.update({      # the Nest controller
    "URB4812YMD": ("https://www.lcsc.com/datasheet/C22750049.pdf", [(2, "VIN+", "power_in"), (6, "CTRL", "input"), (1, "VIN-", "power_in")], [(3, "VO+", "passive"), (4, "TRIM", "passive"), (5, "VO-", "passive")]),
    "VOM1271": ("https://www.vishay.com/docs/83469/vom1271t.pdf", [(1, "A", "passive"), (2, "K", "passive")], [(4, "V+", "output"), (3, "V-", "passive")]),
    "ISO7721": ("https://www.ti.com/lit/ds/symlink/iso7721.pdf", [(1, "VCC1", "power_in"), (2, "OUTA", "output"), (3, "INB", "input"), G(4)], [(8, "VCC2", "power_in"), (7, "INA", "input"), (6, "OUTB", "output"), (5, "GND2", "power_in")]),
    "HX1188": ("https://www.lcsc.com/datasheet/C9363.pdf", [(1, "TD+", "passive"), (2, "TCT", "passive"), (3, "TD-", "passive"), (4, "NC", "no_connect"), (5, "NC", "no_connect"), (6, "RD+", "passive"), (7, "RCT", "passive"), (8, "RD-", "passive")],
               [(16, "TX+", "passive"), (15, "CMT", "passive"), (14, "TX-", "passive"), (13, "NC", "no_connect"), (12, "NC", "no_connect"), (11, "RX+", "passive"), (10, "CMT", "passive"), (9, "RX-", "passive")]),
    "GDT3": ("https://www.lcsc.com/datasheet/C18342.pdf", [(1, "A", "passive"), (3, "B", "passive")], [(2, "E", "passive")])})
PARTS.update({      # the shell board of the Nest
    "DRV8873H": ("https://www.ti.com/lit/ds/symlink/drv8873.pdf", [(7, "IN1", "input"), (8, "IN2", "input"), (11, "nSLEEP", "input"), (9, "DISABLE", "input"), (3, "MODE", "input"), (4, "SR", "passive"), (5, "nITRIP", "passive"), (6, "nOL", "input"), (2, "nFAULT", "open_collector"), (10, "IPROPI1", "passive"), (12, "IPROPI2", "passive"), (1, "DVDD", "passive")],
                [(13, "VM", "power_in"), (20, "VM", "power_in"), (21, "VCP", "passive"), (22, "CPH", "passive"), (23, "CPL", "passive"), (19, "OUT1", "passive"), (18, "OUT1", "passive"), (15, "OUT2", "passive"), (14, "OUT2", "passive"), (17, "SRC", "passive"), (16, "SRC", "passive"), G(24), (25, "PAD", "passive")]),
    "PMOS_SO8": ("https://www.aosmd.com/pdfs/datasheet/AO4407A.pdf", [(4, "G", "input"), (1, "S", "passive"), (2, "S", "passive"), (3, "S", "passive")], [(5, "D", "passive"), (6, "D", "passive"), (7, "D", "passive"), (8, "D", "passive")])})
o = ['(kicad_symbol_lib (version 20231120) (generator "oroneta") (generator_version "8.0")']
E = "(effects (font (size 1.27 1.27))%s)"
for name, (ds, left, right) in PARTS.items():
    n = max(len(left), len(right)); top = round(n / 2) * 2.54; w = 7.62
    o.append('(symbol "%s" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)' % name)
    for k, v, y, hide in (("Reference", "U", top + 2.54, ""), ("Value", name, top - 2.54 * n - 2.54, ""), ("Footprint", "", 0, " hide"), ("Datasheet", ds, 0, " hide"), ("Description", name, 0, " hide")):
        o.append('(property "%s" "%s" (at 0 %g 0) %s)' % (k, v, y, E % hide))
    o.append('(symbol "%s_0_1" (rectangle (start %g %g) (end %g %g) (stroke (width 0.254) (type default)) (fill (type background))))' % (name, -w, top + 1.27, w, top - 2.54 * n + 1.27))
    o.append('(symbol "%s_1_1"' % name)
    for side, pins in ((-1, left), (1, right)):
        for i, (num, nm, typ) in enumerate(pins): o.append('(pin %s line (at %g %g %d) (length 2.54) (name "%s" %s) (number "%d" %s))' % (typ, side * (w + 2.54), top - 2.54 * i, 0 if side < 0 else 180, nm, E % "", num, E % ""))
    o.append("))")
open(S + "/oro.kicad_sym", "w").write("\n".join(o) + "\n)\n")


def pads(name, w, h, n=1, pitch=0, descr="", both=False):
    x = lambda i: (i - (n - 1) / 2) * pitch; a, b = ((n - 1) * pitch + w) / 2 + .2, h / 2 + .2
    l = ['(footprint "%s" (version 20240108) (generator "oroneta") (generator_version "8.0") (layer "F.Cu")' % name, '(descr "%s") (attr smd exclude_from_pos_files exclude_from_bom)' % descr,
         '(property "Reference" "REF**" (at 0 %g 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))' % -(b + 1), '(property "Value" "%s" (at 0 %g 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))' % (name, b + 1),
         '(fp_rect (start %g %g) (end %g %g) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))' % (-a, -b, a, b)]
    for i in range(n):
        for side in ("F", "B") if both else ("F",): l.append('(pad "%d" smd roundrect (at %g 0) (size %g %g) (layers "%s.Cu" "%s.Mask") (roundrect_rratio %g))' % (i + 1, x(i), w, h, side, side, .1 if i or n == 1 else 0))
    if both: l.append('(fp_rect (start %g %g) (end %g %g) (stroke (width 0.05) (type solid)) (fill none) (layer "B.CrtYd"))' % (-a, -b, a, b))
    os.makedirs(S + "/oro.pretty", exist_ok=True); open("%s/oro.pretty/%s.kicad_mod" % (S, name), "w").write("\n  ".join(l) + "\n)\n")


pads("Wire_4x6mm", 4, 6, descr="Pad on both sides for a power wire of 12 or 14 AWG", both=True)
pads("Wire_3x3.6mm", 3, 3.6, descr="Pad on both sides for a wire of 16 to 20 AWG", both=True)
pads("Wire_3x3.6mm_1side", 3, 3.6, descr="Pad for a wire of 16 to 20 AWG")
pads("Wire_2x3mm", 2, 3, descr="Pad for a thin wire")
pads("Pads_1x02_P2.00mm", 1.4, 2.2, 2, 2.0, "2 pads for thin wires, 2 mm apart")
pads("Pads_1x03_P2.00mm", 1.4, 2.2, 3, 2.0, "3 pads for thin wires, 2 mm apart")
pads("Pads_1x05_P2.00mm", 1.4, 2.2, 5, 2.0, "5 pads for thin wires, 2 mm apart")
pads("Pads_1x05_P2.40mm", 1.5, 2.2, 5, 2.4, "5 pads for thin wires, 2.4 mm apart")
pads("Pads_1x07_P2.00mm", 1.4, 2.2, 7, 2.0, "7 pads for the balance wires, 2 mm apart")
pads("Pads_1x05_P1.70mm", 1.2, 1.6, 5, 1.7, "5 bare pads for pogo pins or wires")


def free(name, pins, body, descr, attr):
    """A footprint from its drawing: pins are (number, kind, x, y, w, h, drill); body is x0, y0, x1, y1."""
    x0, y0, x1, y1 = body; l = ['(footprint "%s" (version 20240108) (generator "oroneta") (generator_version "8.0") (layer "F.Cu")' % name, '(descr "%s") (attr %s)' % (descr, attr),
         '(property "Reference" "REF**" (at 0 %g 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))' % (y0 - 1), '(property "Value" "%s" (at 0 %g 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))' % (name, y1 + 1),
         '(fp_rect (start %g %g) (end %g %g) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))' % body, '(fp_rect (start %g %g) (end %g %g) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))' % (x0 - .25, y0 - .25, x1 + .25, y1 + .25)]
    for i, (num, kind, x, y, w, h, drill) in enumerate(pins):
        l.append('(pad "%s" %s (at %g %g) (size %g %g) %s)' % (num, "smd roundrect" if kind == "smd" else "thru_hole " + ("rect" if i == 0 else "circle"), x, y, w, h, '(layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio 0.1)' if kind == "smd" else '(drill %g) (layers "*.Cu" "*.Mask")' % drill))
    l.append('(model "${KIPRJMOD}/lib/3d/%s.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))' % name)
    open("%s/oro.pretty/%s.kicad_mod" % (S, name), "w").write("\n  ".join(l) + "\n)\n")


free("DCDC_1x1in", [(n, "tht", x, y, 2.2, 2.2, 1.5) for n, x, y in ((1, -2.54, 10.16), (2, 2.54, 10.16), (3, 10.16, -10.16), (4, 0, -10.16), (5, -10.16, -10.16), (6, -10.16, 10.16))], (-12.7, -12.7, 12.7, 12.7), "Isolated converter of 25.4 x 25.4 x 12 mm, YLPTEC URB48xxYMD-40WR3", "through_hole")
free("GDT_3R_5S", [(n, "smd", x, 0, w, 5, 0) for n, x, w in ((1, -3.7, 1.6), (2, 0, 2.8), (3, 3.7, 1.6))], (-4.5, -2.5, 4.5, 2.5), "Gas discharge tube with three terminals, 5 x 5 x 7.5 mm, Ruilon 3RxxxA-5S", "smd")
