#!/usr/bin/env python3
"""render.py <board>   <board>/renders/<board>.glb and the pictures beside it. Adapted from the ARIS hardware tools, CERN-OHL-S-2.0.

KiCad 8 exports the parts but not the look of the board. This script paints the board faces from the fabrication layers
(copper, mask, silkscreen), writes a finished GLB and renders it with a path tracer.
Needs numpy, pillow, pypdfium2 and mitsuba (in a venv) and kicad-cli. Options: --board=file, --tag=-name, --bottom, --glb (no pictures), --draft, --size=1600
"""
import json, os, re, struct, subprocess, sys
from io import BytesIO
import numpy as np
import pypdfium2
from PIL import Image, ImageFilter

NAME = next((a for a in sys.argv[1:] if a[0] != "-"), "") or sys.exit(__doc__)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/" + NAME
CLI = os.environ.get("KICAD_CLI", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
BOARD = next((a[8:] for a in sys.argv if a.startswith("--board=")), ROOT + "/%s.kicad_pcb" % NAME)
X0, Y0, K = 100.0, 60.0, 30                                   # board origin in the KiCad page, texture pixels per mm
MASK = {"black": ((.006, .015, .016), (.013, .030, .031)), "teal": ((.004, .062, .060), (.008, .110, .104))}   # over laminate, over copper
GOLD, FR4, SILK = (.83, .57, .20), (.30, .24, .12), (.86, .87, .85)
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055)
linear = lambda x: np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
PAPER = linear(np.array([0xf3, 0xf1, 0xea]) / 255)


def info(name):
    """Size and mask colour, read from the definition without importing KiCad."""
    s = open(ROOT + "/design.py").read()
    w, h, r = map(float, re.search(r"^W, H, R(?:, THICK)? = ([\d.]+), ([\d.]+), ([\d.]+)", s, re.M).groups())
    m = re.search(r'^MASK = "(\w+)"', s, re.M); return w, h, r, m.group(1) if m else "black"


def layer(name, l, W, H):
    out = ROOT + "/work/layer.pdf"
    subprocess.run([CLI, "pcb", "export", "pdf", "--black-and-white", "-l", l, "-o", out, BOARD], check=True, capture_output=True)
    s = K * 25.4 / 72; im = pypdfium2.PdfDocument(out)[0].render(scale=s).to_pil().convert("L")
    x, y = X0 * K, Y0 * K; im = im.crop((round(x), round(y), round(x + W * K), round(y + H * K)))
    return 1 - np.asarray(im, float) / 255


def paint(name, side, W, H, colour):
    cu, mask, silk = (layer(name, side + s, W, H) for s in (".Cu", ".Mask", ".SilkS"))
    lam, cop = (np.array(c) for c in MASK[colour]); a = lambda m: m[..., None]
    col = lam * (1 - a(cu)) + cop * a(cu)
    silk = silk * (1 - mask); col = col * (1 - a(silk)) + np.array(SILK) * a(silk)
    bare = np.array(FR4) * (1 - a(cu)) + np.array(GOLD) * a(cu); col = col * (1 - a(mask)) + bare * a(mask)
    metal = mask * cu; rough = .42 * (1 - metal) + .24 * metal + .3 * silk
    h = cu * 1.0 * (1 - mask) + mask * (cu * .8 - .6) + silk * .5
    h = np.asarray(Image.fromarray((np.clip((h + 1) / 3, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1)), float) / 255 * 3
    gy, gx = np.gradient(h); n = np.dstack([-gx * .8, gy * .8, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    if side == "B": col, metal, rough, n = (np.flip(v, 1) for v in (col, metal, rough, n)); n = n * [-1, 1, 1]        # as seen from below
    im = lambda v: Image.fromarray((np.clip(v, 0, 1) * 255 + .5).astype(np.uint8))
    return {"base": im(srgb(col)), "mr": im(np.dstack([np.zeros_like(metal), rough, metal])), "normal": im(n / 2 + .5)}


def material(c):
    """The STEP models carry only colours: guess metal or plastic from them."""
    r, g, b = c; mx, mn = max(c), min(c); sat = (mx - mn) / (mx + 1e-6)
    if r > .35 and b > .06 * r and sat > .42 and g > .45 * r and b < .75 * g: return dict(c=GOLD, m=1.0, r=.26)
    if sat < .12 and .28 < mx < .85: return dict(c=(.78, .78, .77), m=1.0, r=.3)
    if mx < .05: return dict(c=tuple(max(v, .012) for v in c), m=0.0, r=.46)
    return dict(c=c, m=0.0, r=.35)


def load(path):
    """Triangles of a GLB: list of (part, position, normal, colour)."""
    raw = open(path, "rb").read(); n = struct.unpack("<I", raw[12:16])[0]; j = json.loads(raw[20:20 + n]); bin_ = raw[28 + n:]
    def acc(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; k = {"SCALAR": 1, "VEC3": 3}[a["type"]]; t = {5126: "<f4", 5123: "<u2", 5125: "<u4", 5121: "u1"}[a["componentType"]]
        x = np.frombuffer(bin_, t, a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)); return x.reshape(-1, k) if k > 1 else x
    out = []
    def walk(i, M, part):
        nd = j["nodes"][i]; T = np.eye(4)
        if "rotation" in nd:
            x, y, z, w = nd["rotation"]
            T[:3, :3] = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
        if "translation" in nd: T[:3, 3] = nd["translation"]
        if "matrix" in nd: T = np.array(nd["matrix"]).reshape(4, 4).T
        M = M @ T; nm = nd.get("name", ""); part = nm if nm and not nm.startswith("=>") else part
        if "mesh" in nd:
            mesh = j["meshes"][nd["mesh"]]; part_ = mesh.get("name", "") if mesh.get("name", "").endswith("_PCB") else part
            for p in mesh["primitives"]:
                P = acc(p["attributes"]["POSITION"]) @ M[:3, :3].T + M[:3, 3]; N = acc(p["attributes"]["NORMAL"]) @ M[:3, :3].T; I = acc(p["indices"]).astype(int)
                c = (j["materials"][p["material"]] if "material" in p else {}).get("pbrMetallicRoughness", {}).get("baseColorFactor", [.5, .5, .5, 1])[:3]
                out.append((part_, P[I] * 1000, N[I], tuple(round(v, 3) for v in c)))           # millimetres from here on
        for k in nd.get("children", []): walk(k, M, part)
    for r in j["scenes"][j.get("scene", 0)]["nodes"]: walk(r, np.eye(4), "")
    return out


def holes(name):
    """Plated round holes, from the drill file: (x, y, diameter)."""
    d = ROOT + "/work/drill/"; os.makedirs(d, exist_ok=True)
    subprocess.run([CLI, "pcb", "export", "drill", "--excellon-separate-th", "-o", d, BOARD], check=True, capture_output=True)
    dia, tool, out = {}, None, []
    for l in open(d + NAME + "-PTH.drl"):
        if m := re.match(r"T(\d+)C([\d.]+)", l): dia[m[1]] = float(m[2])
        elif m := re.match(r"T(\d+)$", l.strip()): tool = m[1]
        elif m := re.match(r"X(-?[\d.]+)Y(-?[\d.]+)$", l.strip()): out.append((float(m[1]) - X0, -float(m[2]) - Y0, dia[tool]))
    return out


def assemble(name):
    """Meshes of the finished board: dict material name -> (positions, normals, uv or None, material)."""
    W, H, R, colour = info(name); raw = ROOT + "/work/raw.glb"
    subprocess.run([CLI, "pcb", "export", "glb", "--subst-models", "--no-dnp", "--user-origin", "%gx%gmm" % (X0, Y0), "-f", "-o", raw, BOARD], check=True, capture_output=True)
    out = {}
    def add(key, P, N, mat, uv=None):
        a = out.setdefault(key, [[], [], [], mat]); 
        if not P.size: return
        a[0].append(P.reshape(-1, 3)); a[1].append(N.reshape(-1, 3)); a[2].append(uv) if len(P) else None
    for part, P, N, c in load(raw):
        t = P.reshape(-1, 3, 3)
        if not part.endswith("_PCB"):
            m = material(c); add("part %.2f %.2f %.2f %.0f" % (*m["c"], m["m"]), P, N, m); continue
        fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12; cy = t[:, :, 1].mean(1); mid = .4            # the board goes from 0 to 0.8 or 1.0 mm
        flat = np.abs(fn[:, 1]) > .9; Q = P.reshape(-1, 3, 3); M = N.reshape(-1, 3, 3)
        for key, sel in (("top", flat & (cy > mid)), ("bottom", flat & (cy < mid))):
            q = Q[sel].reshape(-1, 3); add(key, q, M[sel], None, np.column_stack([q[:, 0] / W if key == "top" else 1 - q[:, 0] / W, q[:, 2] / H]))
        wall = ~flat                                                              # edge of the board, or barrel of a plated hole
        mx, mz = t[:, :, 0].mean(1), t[:, :, 2].mean(1); plated = np.zeros(len(t), bool)
        for hx, hy, hd in holes(name): plated |= np.abs(np.hypot(mx - hx, mz - hy) - hd / 2) < .08
        fr = wall & ~plated; add("barrel", Q[wall & plated], M[wall & plated], dict(c=GOLD, m=1.0, r=.35)); add("edge", Q[fr], M[fr], dict(c=(.05, .042, .028), m=0.0, r=.7))
    tex = {"top": paint(name, "F", W, H, colour), "bottom": paint(name, "B", W, H, colour)}
    return {k: (np.concatenate(a[0]), np.concatenate(a[1]), np.concatenate(a[2]) if a[2][0] is not None else None, a[3]) for k, a in out.items() if sum(map(len, a[0]))}, tex, (W, H, R)


def write_glb(path, name, parts, tex, W, H):
    """Centred on the board, metres, y up, textures inside."""
    blob = bytearray(); views, accs, prims, mats, images, textures = [], [], [], [], [], []
    def view(b, target=None):
        while len(blob) % 4: blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(b), **({"target": target} if target else {})}); blob.extend(b); return len(views) - 1
    def acc(a, typ, comp, target, **kw): accs.append({"bufferView": view(a.tobytes(), target), "componentType": comp, "count": len(a), "type": typ, **kw}); return len(accs) - 1
    def texture(im, kind):
        b = BytesIO(); s = 1400 / max(im.size); im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS) if s < 1 else im
        im.save(b, "JPEG", quality=86 if kind == "base" else 80); images.append({"bufferView": view(b.getvalue()), "mimeType": "image/jpeg"}); textures.append({"source": len(images) - 1, "sampler": 0}); return {"index": len(textures) - 1}
    for key, (P, N, uv, m) in parts.items():
        P = (P - [W / 2, 0, H / 2]) / 1000; V = np.column_stack([np.round(P, 7), np.round(N, 3)] + ([np.round(uv, 5)] if uv is not None else [])).astype("<f4")
        U, I = np.unique(V, axis=0, return_inverse=True); at = {"POSITION": acc(U[:, :3].copy(), "VEC3", 5126, 34962, min=U[:, :3].min(0).tolist(), max=U[:, :3].max(0).tolist()), "NORMAL": acc(U[:, 3:6].copy(), "VEC3", 5126, 34962)}
        if uv is not None: at["TEXCOORD_0"] = acc(U[:, 6:8].copy(), "VEC2", 5126, 34962)
        big = len(U) > 65535; ix = acc(I.ravel().astype("<u4" if big else "<u2"), "SCALAR", 5125 if big else 5123, 34963)
        if m is None: t = tex[key]; mats.append({"name": key, "pbrMetallicRoughness": {"baseColorTexture": texture(t["base"], "base"), "metallicRoughnessTexture": texture(t["mr"], "mr")}, "normalTexture": texture(t["normal"], "n")})
        else: mats.append({"name": key, "doubleSided": True, "pbrMetallicRoughness": {"baseColorFactor": [*map(float, m["c"]), 1.0], "metallicFactor": m["m"], "roughnessFactor": m["r"]}})
        prims.append({"attributes": at, "indices": ix, "material": len(mats) - 1, "mode": 4})
    while len(blob) % 4: blob.append(0)
    j = {"asset": {"version": "2.0", "generator": "oroneta/hardware/boards tools/render.py", "copyright": "Oroneta, derived from ARIS hardware, CERN-OHL-S-2.0. ARIS and Oroneta marks excluded"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": "Oroneta Pluma"}], "meshes": [{"primitives": prims, "name": name}],
         "materials": mats, "images": images, "textures": textures, "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}], "accessors": accs, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    js = json.dumps(j, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
    with open(path, "wb") as fh: fh.write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(blob)) + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(blob), b"BIN\0") + blob)
    print(path, "%.1f MB" % (os.path.getsize(path) / 1e6))


def PAPER_LIT(empty): return empty.mean(axis=(0, 1), keepdims=True)


def view(name):
    """Azimuth and elevation of the camera, chosen per board so that nothing hides the logo."""
    m = re.search(r"^VIEW = (-?[\d.]+), ([\d.]+)", open(ROOT + "/design.py").read(), re.M); return (float(m[1]), float(m[2])) if m else (-24, 42)


def pictures(name, parts, tex, size, WH, width, draft):
    import mitsuba as mi
    mi.set_variant("metal_ad_rgb" if "metal_ad_rgb" in mi.variants() and sys.platform == "darwin" else "llvm_ad_rgb")
    import drjit as dr
    T = mi.ScalarTransform4f; W, H = size
    def bitmap(im, raw, flip=False):
        a = np.array(im)
        if flip: a[..., 1] = 255 - a[..., 1]
        return {"type": "bitmap", "bitmap": mi.Bitmap(a), "raw": raw, "wrap_mode": "clamp"}
    def chan(im, i): return {"type": "bitmap", "bitmap": mi.Bitmap(np.array(np.asarray(im)[..., i:i + 1], order="C")), "raw": True, "wrap_mode": "clamp"}
    def bsdf(key, m):
        if m is None:
            t = tex[key]; return {"type": "normalmap", "normalmap": bitmap(t["normal"], True), "bsdf": {"type": "principled", "base_color": bitmap(t["base"], False), "metallic": chan(t["mr"], 2), "roughness": chan(t["mr"], 1), "specular": .32}}
        return {"type": "twosided", "bsdf": {"type": "principled", "base_color": {"type": "rgb", "value": list(map(float, m["c"]))}, "metallic": m["m"], "roughness": m["r"], "specular": .5}}
    def scene(flip, floor, board=True):
        s = {"type": "scene", "integrator": {"type": "path", "max_depth": 7, "hide_emitters": True}}; low = 1e9
        if board:
            for i, (key, (P, N, uv, m)) in enumerate(parts.items()):
                P = P - [W / 2, 0, H / 2]; N = N.copy()
                if flip: P = P * [-1, -1, 1]; N = N * [-1, -1, 1]           # turned over like a page
                low = min(low, P[:, 1].min()); props = mi.Properties(); props["b"] = mi.load_dict(bsdf(key, m))
                mesh = mi.Mesh("m%d" % i, len(P), len(P) // 3, has_vertex_normals=True, has_vertex_texcoords=uv is not None, props=props); q = mi.traverse(mesh)
                q["vertex_positions"] = P.astype(np.float32).ravel(); q["vertex_normals"] = N.astype(np.float32).ravel(); q["faces"] = np.arange(len(P), dtype=np.uint32)
                if uv is not None: q["vertex_texcoords"] = uv.astype(np.float32).ravel()
                q.update(); s["m%d" % i] = mesh
            self_low[flip] = low
        if floor: s["floor"] = {"type": "rectangle", "to_world": T().translate([0, self_low[flip] - .05, 0]).rotate([1, 0, 0], -90).scale(2500), "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": PAPER.tolist()}}}
        L = max(W, H)
        def light(pos, target, sx, sy, v): return {"type": "rectangle", "to_world": T().look_at(origin=pos, target=target, up=[0, 1, .01]).scale([sx, sy, 1]), "emitter": {"type": "area", "radiance": {"type": "rgb", "value": v}}}
        s["key"] = light([-1.3 * L * side, 2.6 * L, -1.7 * L], [0, 0, 0], 1.0 * L, .8 * L, [9.2, 9.0, 8.6]); s["rim"] = light([2.2 * L * side, 1.5 * L, -.9 * L], [0, 0, 0], .35 * L, 1.0 * L, [6.5, 6.7, 7.0]); s["fill"] = light([.2 * L * side, 2.5 * L, 2.4 * L], [0, 0, 0], 1.3 * L, .5 * L, [2.3, 2.3, 2.4])
        s["env"] = {"type": "constant", "radiance": {"type": "rgb", "value": [.55, .55, .56]}}
        return mi.load_dict(s)
    self_low = {}; side = 1 if view(name)[0] < 0 else -1                       # the main light never mirrors into the camera
    def shoot(path, flip, cam, h, spp):
        w = width; film = {"type": "hdrfilm", "width": w, "height": h, "pixel_format": "rgba", "rfilter": {"type": "gaussian"}, "component_format": "float32"}
        def render(sc, n):
            acc = 0
            for k in range(max(1, n // 32)): acc = acc + np.array(mi.render(sc, sensor=mi.load_dict({**cam, "film": film, "sampler": {"type": "independent", "sample_count": 32}}), spp=32, seed=k))
            return acc / max(1, n // 32)
        full = render(scene(flip, True), spp); alone = render(scene(flip, False), 64)[..., 3:4].clip(0, 1); empty = render(scene(flip, True, False), 128)[..., :3]
        def blur(a, r):
            n = int(3 * r) + 1; g = np.exp(-.5 * (np.arange(-n, n + 1) / r) ** 2); g /= g.sum()
            for ax in (0, 1): a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, n, mode="edge"), g, "valid"), ax, a)
            return a
        lum = lambda a: a[..., :3].mean(axis=2); out = 1 - alone[..., 0]; r = w / 260                       # shadow on the paper, without grain
        shade = blur(np.where(out > .5, lum(full) / np.maximum(blur(lum(empty), 8), 1e-4), 0), r) / np.maximum(blur((out > .5) * 1.0, r), 1e-3)
        ref = np.median(np.r_[shade[:4].ravel(), shade[-4:].ravel()]); shade = np.clip(shade / ref / .95, .25, 1)[..., None]; cover = full[..., :3] - (1 - alone) * PAPER_LIT(empty)          # light that belongs to the board
        t = lambda v: np.where(v < .7, v, .7 + .3 * (1 - np.exp(-(v - .7) / .3)))                 # soft shoulder for the highlights on the parts
        x = alone * t(np.maximum(cover, 0) / np.maximum(alone, .05) * 1.12) + (1 - alone) * PAPER * shade
        Image.fromarray((srgb(np.clip(x, 0, 1)) * 255 + .5).astype(np.uint8)).save(path, optimize=True); print(path)
    L = max(W, H * 1.35); f = 28.0; import math
    def cam(az, el, dist, aim=(0, 0, 0), fov=f):
        a, e = math.radians(az), math.radians(el); o = [aim[0] + dist * math.cos(e) * math.sin(a), aim[1] + dist * math.sin(e), aim[2] + dist * math.cos(e) * math.cos(a)]
        return {"type": "perspective", "fov": fov, "fov_axis": "x", "to_world": T().look_at(origin=o, target=list(aim), up=[0, 1, 0])}
    def framed(az, el):
        """Closest camera that leaves a margin around the real extent of the parts, with the board centred."""
        P = np.concatenate([p[0][::7] for p in parts.values()]) - [W / 2, 0, H / 2]; a, e = math.radians(az), math.radians(el)
        back = np.array([math.cos(e) * math.sin(a), math.sin(e), math.cos(e) * math.cos(a)]); right = np.cross([0, 1, 0], back); right /= np.linalg.norm(right); up = np.cross(back, right)
        dist, aim, t = 4 * L, np.zeros(3), math.tan(math.radians(f / 2))
        for _ in range(30):
            q = P - aim; z = dist - q @ back; x, y = q @ right / z, q @ up / z; aim = aim + right * (x.max() + x.min()) / 2 * dist + up * (y.max() + y.min()) / 2 * dist
            dist *= max((x.max() - x.min()) / 2 / (t * .88), (y.max() - y.min()) / 2 / (t * .66 * .84))
        return cam(az, el, float(dist), tuple(float(v) for v in aim))
    spp = 128 if draft else 320; d = 1.18 * L / (2 * math.tan(math.radians(f / 2))); out = "%s/renders/%s" % (ROOT, name)
    only = "--bottom" in sys.argv
    if not only: shoot(out + ".png", False, framed(*view(name)), round(width * .66), spp)
    flat = lambda flip: {"type": "perspective", "fov": 9.0, "fov_axis": "x", "to_world": T().look_at(origin=[0, 1.16 * L / (2 * math.tan(math.radians(4.5))), .001], target=[0, 0, 0], up=[0, 0, -1])}
    hh = round(width * min(1.4, max(.5, (H + .16 * L) / (1.16 * L))))
    if not only: shoot(out + "-top.png", False, flat(False), hh, spp // 2)
    shoot(out + "-bottom.png", True, flat(True), hh, spp // 2)


if __name__ == "__main__":
    opts = [a for a in sys.argv[1:] if a.startswith("--")]; width = next((int(o[7:]) for o in opts if o.startswith("--size=")), 1600)
    n = NAME; tag = next((o[6:] for o in opts if o.startswith("--tag=")), ""); os.makedirs(ROOT + "/renders", exist_ok=True); parts, tex, (W, H, R) = assemble(n)
    if not tag: write_glb("%s/renders/%s.glb" % (ROOT, n), n, parts, tex, W, H)
    if "--glb" not in opts: pictures(n + tag, parts, tex, (W, H), None, width, "--draft" in opts)
