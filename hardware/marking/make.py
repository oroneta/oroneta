"""Artwork of the marking plates for PROTOTYPES: the place of the ARIS Alliance seal is left empty on purpose.
python hardware/marking/make.py [serial] [band]   writes one SVG per model, 1 unit = 1 mm."""
import os, sys
SIZES = {"QN020": (27, 18), "QN035": (28, 18), "QN060": (36, 22), "QN100": (44, 28), "QN210": (56, 34), "CENTINELA": (72, 44)}
serial = sys.argv[1] if len(sys.argv) > 1 else "0000"; band = sys.argv[2] if len(sys.argv) > 2 else "868 MHz"
here = os.path.dirname(os.path.abspath(__file__))
for m, (w, h) in SIZES.items():
    D = max(12.0, h-5); x = 1.2+D+1.3; tw = w-1.2-x; f = min(tw/6.4, (h-2)/6.6)
    rows = [f"{m} rev A", "ARIS v3", band, "Oroneta", f"S/N {serial}"]
    t = "".join(f'<text x="{x:.2f}" y="{h/2+(i-2)*(h-2.6)/5+f*.35:.2f}">{r}</text>' for i, r in enumerate(rows))
    open(os.path.join(here, f"{m}-prototype.svg"), "w").write(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" rx="1.5" fill="#0b0b14"/>'
        f'<!-- Seal place, {D:.0f} mm wide, empty until the model is verified --><g fill="#fff" font-family="Arial, Helvetica, sans-serif" font-size="{f:.2f}">{t}</g></svg>\n')
