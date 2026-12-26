"""python common/panel.py nest S|M|L   or   python common/panel.py centinela
Pictures without background and a drawing with the main sizes for the web panel, for the products that are drawn as CAD solids. Writes to web/: CODE_photo.png, CODE_side.png, CODE_drawing.svg"""
import os, sys
HW = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); what = sys.argv[1]; sys.path[:0] = [os.path.join(HW, "common"), os.path.join(HW, what)]
size = sys.argv[2].upper() if what == "nest" else ""; sys.argv = ["model.py"]+([size] if size else [])
if size in ("S", "M"): os.environ["NEST"] = size; sys.argv = ["model.py"]; import flat as model
else: import model
from oro import MATERIALS
from solids import from_cad, Man, CS, m3
from meshasm import MeshAssembly
A = model.A; B = MeshAssembly.__new__(MeshAssembly); B.__dict__.update(A.__dict__); B.parts = []
for p in A.parts:
    q = type("P", (), {})(); q.name, q.m, q.mat, q.mass, q.unit = p.name, from_cad(p.shape, .1), p.mat, p.mass, "body"; B.parts.append(q)
def draw(views, title, sub, W=1000, H=760):
    """views: name, how to turn the solid, centre on the sheet, scale, sizes"""
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Plus Jakarta Sans, DM Sans, Arial, sans-serif">', "<style>.l{fill:none;stroke:#8f8bb0;stroke-width:.5}.o{fill:none;stroke:#1B2559;stroke-width:1.2;stroke-linejoin:round}.d{stroke:#4318FF;stroke-width:.7;fill:none}.t{fill:#1B2559;font-size:12px}.s{fill:#5b6796;font-size:12px}.h{fill:#1B2559;font-size:22px;font-weight:700}</style>", f'<rect width="{W}" height="{H}" fill="#fff"/>']
    path = lambda L, X, Y, k, c: " ".join("M"+" L".join(f"{X+k*(a-c[0]):.1f} {Y-k*(b-c[1]):.1f}" for a, b in q)+" Z" for q in L)
    for name, f, (X, Y), k, dims in views:
        P = [f(p.m).project() for p in B.parts]; w = CS.batch_boolean(P, m3.OpType.Add); b = w.bounds(); c = ((b[0]+b[2])/2, (b[1]+b[3])/2)
        o += [f'<path class="l" d="{path(q.simplify(.1).to_polygons(), X, Y, k, c)}"/>' for p, q in zip(B.parts, P) if "screw" not in p.name]+[f'<path class="o" d="{path(w.simplify(.1).to_polygons(), X, Y, k, c)}"/>', f'<text class="s" x="{X}" y="{Y-k*(b[3]-b[1])/2-12:.0f}" text-anchor="middle">{name}</text>']
        x1, x2, y1, y2 = X-k*(b[2]-b[0])/2, X+k*(b[2]-b[0])/2, Y+k*(b[3]-b[1])/2, Y-k*(b[3]-b[1])/2
        if "h" in dims: y = y1+16; o.append(f'<path class="d" d="M{x1:.1f} {y-5:.1f}v10M{x2:.1f} {y-5:.1f}v10M{x1:.1f} {y:.1f}H{x2:.1f}"/><text class="t" x="{X}" y="{y+15:.1f}" text-anchor="middle">{b[2]-b[0]:.0f}</text>')
        if "v" in dims: x = x2+16; o.append(f'<path class="d" d="M{x-5:.1f} {y1:.1f}h10M{x-5:.1f} {y2:.1f}h10M{x:.1f} {y1:.1f}V{y2:.1f}"/><text class="t" x="{x+8:.1f}" y="{Y+4:.1f}">{b[3]-b[1]:.0f}</text>')
    o.append(f'<text class="h" x="40" y="46">{title}</text>'); o += [f'<text class="s" x="40" y="{H-20-16*(len(sub)-1-i)}">{t}</text>' for i, t in enumerate(sub)]+["</svg>"]
    open(os.path.join(HW, A.dir if os.path.isabs(A.dir) else A.dir, "web", A.code+"_drawing.svg"), "w").write("\n".join(o))
top = lambda m: m.rotate((0, 0, 90)); front = lambda m: m.rotate((0, 0, 90)).rotate((-90, 0, 0)); side = lambda m: m.rotate((-90, 0, 0)); note = f"Sizes in mm. Mass {A.total_mass()/1000:.1f} kg, calculated from the design files."
if size:
    k = 480/max(p.m.bounding_box()[4]-p.m.bounding_box()[1] for p in B.parts); draw([("Top, swallow up", top, (300, 360), k, "hv"), ("Front", front, (775, 200), k*.72, "v"), ("Side, swallow to the right", side, (775, 420), k*.72, "hv")], f"Nest {size}", (note, "The supply stands on the ground and is not drawn."))
else:
    z = max(p.m.bounding_box()[5] for p in B.parts); k = 570/z; hd = lambda m: front(m ^ Man.cube((6000, 6000, 700), True).translate((0, 0, z-300))); draw([("Side", side, (170, 370), k, "hv"), ("Front", front, (400, 370), k, "h")], "Centinela", (note, "Mast of 5 m. The foundation is not drawn."))
B.panel(studio=not size)      # the strip lights of the drones wash out the flat metal of a Nest
