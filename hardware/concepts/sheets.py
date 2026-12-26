"""python concepts/sheets.py ref | final   ref: numbers and pictures of reference 0, the worked out Mini. final: sheets and table"""
import json, importlib.util
from kit import *
import run, drag
from PIL import Image, ImageDraw, ImageFont
T = os.environ.get("TMP_DIR", HERE); RD = os.path.join(HERE, "render"); L = ["blade", "manta", "halo", "raptor", "spine"]
fo = lambda s, b=True: ImageFont.truetype("/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf" if b else "/System/Library/Fonts/Supplemental/Arial.ttf", s)
BG, W1, W2, VI = (24, 23, 31), (238, 238, 246), (176, 176, 194), (138, 112, 255)
def ref():
    A = drag.load(os.path.join(HW, "qn050", "concept", "model.py")); G = {}
    m = {"body": drag.GROUPS["body"][0]+("camera_window", "camera_frame"), "arms": drag.GROUPS["arms"][0]+("leg_cap",), "motors": ("motor_",), "legs": ("leg_", "foot_contact"), "tail": ("tail",)}
    for p in A.parts:
        g = next((k for k in ("arms", "body", "motors", "legs", "tail") if p.name.startswith(m[k])), None)
        if g and "screw" not in p.name and "insert" not in p.name: v, f = A.tess(p.shape, .3, .6); G.setdefault(g, []).append((np.asarray(v, float), np.asarray(f, int)))
    N = run.times(run.numbers(G, A.total_mass(), [d[:4] for d in A.discs], dict(body=.38, arms=.6, motors=1.0, legs=.6, tail=.45), 1.3), run.BASE)
    B = np.array([[k.min.X, k.min.Y, k.min.Z, k.max.X, k.max.Y, k.max.Z] for k in (p.shape.bounding_box() for p in A.parts)]); X = B.max(0)[3:]-B.min(0)[:3]
    N.update(name="wedge", size=[round(float(q)) for q in X], how="carbon plates and arms; shells printed", weak="calm shape: strong in numbers, the least surprising"); json.dump(N, open(os.path.join(RD, "wedge.json"), "w"), default=float); print(N)
    A.VIEWS = []; M = A.mesh_for_render(tol=.12); np.savez_compressed(os.path.join(T, "mesh_wedge.npz"), *M)
def natural(sc, az, el, size):
    a, e = math.radians(az), math.radians(el); f = -np.array([math.cos(e)*math.cos(a), math.cos(e)*math.sin(a), math.sin(e)]); r = np.cross(f, [0, 0, 1.]); r /= np.linalg.norm(r); u = np.cross(r, f); P = sc.V-sc.c; px, py = P@r, P@u
    return max((px.max()-px.min())/2/(size[0]/size[1]), (py.max()-py.min())/2)*1.13
def lineup():
    S = {}; size = (1200, 760)
    for n in ["wedge"]+L: z = np.load(os.path.join(T, f"mesh_{n}.npz")); S[n] = render.Scene(*[z[k] for k in z.files], [MATERIALS[k] for k in MATERIALS])
    for v, (az, el) in dict(low=(33, 9), high=(147, 40)).items():
        h = {n: natural(s, az, el, size) for n, s in S.items()}; H = max(h.values())
        for n, s in S.items(): s.shot(os.path.join(T, f"line_{v}_{n}.png"), az, el, h[n]/H, size, 6)
    N = {n: json.load(open(os.path.join(RD, n+".json"))) for n in S}
    for v in ("low", "high"):
        w, hh = 1000, 633; im = Image.new("RGB", (3*w+40, 2*(hh+74)+110), BG); d = ImageDraw.Draw(im); d.text((24, 22), "QN050 MINI: FIVE DESIGNS AND REFERENCE 0", font=fo(56), fill=W1); d.text((1290, 40), "same parts, same view, same light, same scale. Figures are calculated", font=fo(28, False), fill=W2)
        for i, n in enumerate(["wedge"]+L):
            x, y = (i % 3)*(w+20), 100+(i//3)*(hh+74); im.paste(Image.open(os.path.join(T, f"line_{v}_{n}.png")).resize((w, hh), Image.LANCZOS), (x, y)); q = N[n]
            d.text((x+22, y+8), str(i), font=fo(110), fill=VI); d.text((x+90, y+20), n.upper() if i else "REFERENCE", font=fo(60), fill=W1); d.text((x+22, y+hh+14), f"{q['mass']:.0f} g    hover {q['hover']:.1f} min    12 m/s {q['t12']:.1f} min    18 m/s {q['t18']:.1f} min    CdA {q['cda']:.0f} cm2", font=fo(27, False), fill=W2)
        im.save(os.path.join(HERE, f"0-all-{v}.png"))
    for i, n in enumerate(L, 1):
        w, hh = 1200, 760; im = Image.new("RGB", (2*w+16, 2*hh+16+190), BG); d = ImageDraw.Draw(im); q = N[n]
        for k, v in enumerate(("low", "rear", "side", "top")): im.paste(Image.open(os.path.join(RD, f"{n}_{v}.png")).resize((w, hh), Image.LANCZOS), ((k % 2)*(w+16), 100+(k//2)*(hh+16)))
        d.text((24, 12), str(i), font=fo(84), fill=VI); d.text((90, 20), n.upper(), font=fo(64), fill=W1); d.text((330, 38), INFO[n], font=fo(32, False), fill=W2)
        y = 100+2*hh+16+16; d.text((24, y), f"{q['mass']:.0f} g    hover {q['hover']:.1f} min    12 m/s {q['t12']:.1f} min    CdA {q['cda']:.0f} cm2    wash {q['down']:.0f} %    {q['size'][0]} x {q['size'][1]} x {q['size'][2]} mm", font=fo(29, False), fill=W1); d.text((24, y+38), f"Weakest point: {q['weak']}.", font=fo(26, False), fill=W2); d.text((24, y+2-0) if False else (1500, y), "", font=fo(26, False), fill=W2)
        im.save(os.path.join(HERE, f"{i}-{n}.png"))
INFO = dict(blade="racing frame, bare carbon, the battery is the body", manta="one continuous surface, like a ray", halo="four rings guard the propellers, a round body hangs between them", raptor="stepped panels over a dark core, gull arms, ball eye", spine="a long beam with modules under it")
if __name__ == "__main__":
    if sys.argv[1] == "ref": ref()
    else: lineup()
