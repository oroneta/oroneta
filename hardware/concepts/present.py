"""python concepts/present.py NAME light|dark   six clean views of one design, then the sheet. FINISH is set before the kit is loaded."""
import os, sys
fin = sys.argv[2] if len(sys.argv) > 2 else "light"; os.environ["FINISH"] = {"light": "light", "dark": "dark"}[fin]
import importlib
from kit import *
from PIL import Image
SIX = dict(front=(24, 9), rear=(150, 30), side=(90, 3), top=(.01, 89), face=(0, 4), below=(38, -32))
if __name__ == "__main__":
    n = sys.argv[1]; A = importlib.import_module(n).build(); M = A.scene(); size = (1300, 820); shots(f"{n}_{fin}", M, SIX, size, 6)
    im = Image.new("RGB", (3*size[0]+24, 2*size[1]+12), (24, 23, 31))
    for i, v in enumerate(SIX): im.paste(Image.open(os.path.join(HERE, "render", f"{n}_{fin}_{v}.png")), ((i % 3)*(size[0]+12), (i//3)*(size[1]+12)))
    im.save(os.path.join(HERE, f"{n}-{fin}.png"), optimize=True); im.resize((1950, 826), Image.LANCZOS).save(os.path.join(os.environ.get("TMP_DIR", HERE), f"{n}-{fin}-small.png"))
    if len(sys.argv) > 3:                                                   # hero picture: dark studio
        a, e = (float(q) for q in sys.argv[3].split(",")); render.BACK = np.array([.060, .060, .085]); shots(f"{n}_hero", M, {"x": (a, e)}, (1800, 1010), 10); os.replace(os.path.join(HERE, "render", f"{n}_hero_x.png"), os.path.join(HERE, f"{n}-hero.png"))
