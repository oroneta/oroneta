"""Product pictures of the drones, rendered with Blender (Cycles). They are renders of the design, not photographs. Everything is made here: materials, light, rooms. Nothing is loaded from outside.
  Blender -b --factory-startup -P product/product.py -- MESHES OUT SHOT [SCALE] [SAMPLES]
MESHES: folder with the .npz files of export.py.  SHOT: a key of SHOTS.  SCALE .3 for a quick look.  One unit of the scene is 100 mm; x is the nose of the drone, z is up."""
import json, math, os, random, sys
import bpy, numpy as np
from mathutils import Euler, Matrix, Vector
ARG = sys.argv[sys.argv.index("--")+1:]; MESH, OUT, SHOT = ARG[:3]; SCALE = float(ARG[3]) if len(ARG) > 3 else 1.0; SPP = int(ARG[4]) if len(ARG) > 4 else 384
U = .01; VIOLET = (.19, .022, .85)       # chosen so that it looks like #4318FF after the film curve
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
SC = bpy.context.scene

# ---------------------------------------------------------------- materials
class Net:
    """short way to write a node tree"""
    def __init__(self, name):
        self.mat = bpy.data.materials.new(name); self.mat.use_nodes = True; self.t = self.mat.node_tree; self.t.nodes.clear(); self.out = self.t.nodes.new("ShaderNodeOutputMaterial")
    def n(self, kind, set=None, **inp):
        q = self.t.nodes.new("ShaderNode"+kind)
        for k, v in (set or {}).items(): setattr(q, k, v)
        for k, v in inp.items():
            s = q.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else q.inputs[k.replace("_", " ")]
            self.put(s, v)
        return q
    def put(self, s, v):
        if isinstance(v, bpy.types.Node): v = v.outputs[0]
        if isinstance(v, bpy.types.NodeSocket): self.t.links.new(v, s)
        elif isinstance(v, (tuple, list)) and len(v) == 3 and s.type == "RGBA": s.default_value = (*v, 1)
        else: s.default_value = v
    def m(self, op, a, b=0., c=0.): return self.n("Math", dict(operation=op), i0=a, i1=b, i2=c).outputs[0]
    def mix(self, f, a, b): q = self.n("Mix", dict(data_type="RGBA")); self.put(q.inputs[0], f); self.put(q.inputs[6], a); self.put(q.inputs[7], b); return q.outputs[2]
    def mm(self): return self.n("VectorMath", dict(operation="SCALE"), i0=self.n("TexCoord").outputs["Object"], Scale=1/U).outputs[0]      # position on the part, in mm
    def noise(self, scale, detail=2., rough=.5, at=None): return self.n("TexNoise", Vector=at or self.mm(), Scale=scale, Detail=detail, Roughness=rough).outputs[0]
    def ramp(self, x, a, b, c=0., d=1.): return self.n("MapRange", Value=x, From_Min=a, From_Max=b, To_Min=c, To_Max=d).outputs[0]
    def bump(self, h, depth, normal=None): return self.n("Bump", Height=h, Strength=1., Distance=depth*U, **({"Normal": normal} if normal else {})).outputs[0]     # depth in mm
    def edge(self, r): return self.n("Bevel", dict(samples=6), Radius=r*U).outputs[0]                                                                          # edges rounded by r mm
    def bsdf(self, color, rough, metal=0., normal=None, **k):
        q = self.n("BsdfPrincipled", Base_Color=color, Roughness=rough, Metallic=metal, **k)
        if normal: self.put(q.inputs["Normal"], normal)
        return q
    def done(self, sh): self.t.links.new(sh.outputs[0], self.out.inputs[0]); return self.mat
DONE = {}
def material(name, col, metal, rough, bevel):
    key = (name, tuple(np.round(col, 3)), bevel)
    if key not in DONE: DONE[key] = make(name, tuple(col), metal, rough, bevel)
    return DONE[key]
def make(name, col, metal, rough, bevel):
    n = Net(name); e = n.edge(bevel)
    if name == "tinted":                                                              # moulded violet plastic: light goes a little way in
        g = n.noise(5., 2.); return n.done(n.bsdf(col, n.ramp(n.noise(.06, 3.), .3, .7, .22, .32), 0, n.bump(g, .008, e), Subsurface_Weight=.35, Subsurface_Radius=(.5, .2, 1.), Subsurface_Scale=.9*U, Coat_Weight=.25, Coat_Roughness=.12))
    if name == "anodised": return n.done(n.bsdf((.26, .045, .95), n.ramp(n.noise(.4, 3.), .3, .7, .20, .30), 1., n.bump(n.noise(7., 2.), .004, e)))
    if name in ("shell", "throat", "belly", "back"):                                  # moulded plastic, fine matt grain, a trace of handling
        g = n.noise(5.5, 3.); w = n.noise(.035, 4.); b = n.bump(g, .012, e)
        ao = n.n("AmbientOcclusion", dict(samples=6), Distance=1.1*U, Normal=e).outputs["AO"]
        return n.done(n.bsdf(n.mix(n.ramp(ao, .25, .8), tuple(.12*c for c in col), n.mix(n.ramp(w, .35, .7, 0, .5), col, tuple(c*.95 for c in col))), n.m("ADD", n.ramp(w, .3, .7, .27, .35), n.ramp(g, .3, .7, -.03, .03)), 0, b, Coat_Weight=.35, Coat_Roughness=.16, Subsurface_Weight=.06, Subsurface_Radius=(1., 1., 1.), Subsurface_Scale=.5*U, Specular_IOR_Level=.5))
    if name in ("graphite", "petg", "pa_cf", "tpu"):                                  # filled nylon: coarser grain, short fibres that shine
        k = 1. if name == "pa_cf" else .5; g = n.noise(3.2, 4., .65); f = n.n("TexVoronoi", Vector=n.mm(), Scale=3.).outputs[0]; w = n.noise(.05, 3.); b = n.bump(g, .045*k+.01, e)
        return n.done(n.bsdf(n.mix(n.ramp(f, .0, .12, .35*k, 0), n.mix(w, tuple(c*.75 for c in col), tuple(c*1.15 for c in col)), (.16, .16, .18)), n.ramp(w, .3, .7, .46, .58), 0, b, Specular_IOR_Level=.5))
    if name == "carbon":                                                              # 2 x 2 twill under clear resin
        s = n.n("SeparateXYZ", i0=n.mm()); T = 1.5; nz = n.n("SeparateXYZ", i0=n.n("NewGeometry").outputs["True Normal"]); side = n.m("LESS_THAN", n.m("ABSOLUTE", nz.outputs[2]), .5)
        x = n.m("DIVIDE", n.m("ADD", s.outputs[0], 500.), T); y = n.m("DIVIDE", n.m("ADD", n.m("ADD", s.outputs[1], n.m("MULTIPLY", s.outputs[2], side)), 500.), T)
        warp = n.m("LESS_THAN", n.m("MODULO", n.m("ADD", n.m("FLOOR", x), n.m("FLOOR", y)), 4.), 1.5); u = n.m("FRACT", n.n("Mix", i0=warp, i2=x, i3=y).outputs[0]); v = n.m("FRACT", n.n("Mix", i0=warp, i2=y, i3=x).outputs[0])
        h = n.m("SINE", n.m("MULTIPLY", v, math.pi)); fib = n.n("TexNoise", Vector=n.n("CombineXYZ", i0=n.m("MULTIPLY", n.n("Mix", i0=warp, i2=y, i3=x).outputs[0], 14.), i1=n.m("MULTIPLY", n.n("Mix", i0=warp, i2=x, i3=y).outputs[0], .6)), Scale=1., Detail=1.).outputs[0]
        b = n.bump(n.m("ADD", n.m("MULTIPLY", h, .8), n.m("MULTIPLY", fib, .3)), .05, e)
        return n.done(n.bsdf(n.mix(warp, (.016, .016, .018), (.034, .034, .038)), n.ramp(fib, .3, .7, .30, .44), .35, b, Coat_Weight=.6, Coat_Roughness=.12, Coat_Normal=e))
    if name in ("motor", "motor_v", "steel", "titanium", "aluminium", "alu_black", "brass", "gold", "baffle"):
        g = n.noise(6., 2.); w = n.noise(.12, 3.)
        if name == "baffle": return n.done(n.bsdf((.006, .006, .007), .55, 0, n.edge(.05)))
        if name == "motor":                                                           # turned and anodised: rings around the axis
            s = n.n("SeparateXYZ", i0=n.mm()); r = n.m("SQRT", n.m("ADD", n.m("POWER", s.outputs[0], 2.), n.m("POWER", s.outputs[1], 2.))); t = n.n("TexNoise", dict(noise_dimensions="2D"), Vector=n.n("CombineXYZ", i0=n.m("MULTIPLY", r, 9.), i1=n.m("MULTIPLY", s.outputs[2], 9.)), Scale=1., Detail=2.).outputs[0]
            return n.done(n.bsdf((.13, .125, .15), n.ramp(w, .3, .7, .30, .40), .95, n.bump(t, .01, e), Anisotropic=.55, Tangent=n.n("Tangent", dict(direction_type="RADIAL", axis="Z"))))
        return n.done(n.bsdf(col, n.ramp(w, .3, .7, rough*.8, rough*1.1), max(metal, .9), n.bump(g, .004, e)))
    if name == "blade":                                                               # moulded, slightly translucent
        g = n.noise(4., 2.); return n.done(n.bsdf((.25, .26, .28), n.ramp(n.noise(.08, 3.), .3, .7, .24, .34), 0, n.bump(g, .006, n.edge(.12)), Subsurface_Weight=.25, Subsurface_Radius=(1., 1., 1.), Subsurface_Scale=.8*U))
    if name in ("violet_light", "light", "light_green", "light_red"):
        tint, pw = dict(violet_light=((.19, .025, 1.), .3), light=((1., .95, .87), 1.), light_green=((.04, .9, .35), .5), light_red=((1., .05, .06), .5))[name]; pw *= POWER.get(name, 1.)
        if name == "light":                                                           # frosted window, small lamps behind it
            y = n.n("SeparateXYZ", i0=n.mm()).outputs[1]; d = n.m("ABSOLUTE", n.m("SUBTRACT", n.m("FRACT", n.m("DIVIDE", n.m("ADD", y, 500.), 3.2)), .5)); s = n.m("ADD", .55, n.m("MULTIPLY", n.m("POWER", n.m("SUBTRACT", 1., n.m("MULTIPLY", d, 2.)), 2.5), 1.8)); return n.done(n.bsdf((.75, .74, .72), .35, 0, e, Emission_Color=tint, Emission_Strength=n.m("MULTIPLY", s, pw*.55), Coat_Weight=.6, Coat_Roughness=.08))
        lw = n.n("LayerWeight", Blend=.35).outputs["Facing"]; return n.done(n.bsdf(tuple(.25+.5*c if name == "light" else .7*c for c in tint), .32, 0, e, Emission_Color=n.mix(lw, tint, tuple(.75*c for c in tint)), Emission_Strength=n.ramp(lw, 0, 1, pw, pw*.55), Coat_Weight=.4, Coat_Roughness=.1))
    if name == "smoke":                                                               # smoked clear plastic; shadow rays pass with the same tint
        g = n.bsdf((.50, .46, .56), .025, 0, e, Transmission_Weight=1., IOR=1.5); t = n.n("BsdfTransparent", Color=(.42, .38, .48)); q = n.n("MixShader", i0=n.n("LightPath").outputs["Is Shadow Ray"]); n.t.links.new(g.outputs[0], q.inputs[1]); n.t.links.new(t.outputs[0], q.inputs[2]); return n.done(q)
    if name in ("optic", "optic2", "optic3"):                                         # coated glass
        film = dict(optic=360., optic2=430., optic3=300.)[name]; g = n.bsdf((1., 1., 1.) if name != "optic3" else (.35, .30, .55), .0, 0, None, Transmission_Weight=1., IOR=1.55, Thin_Film_Thickness=film, Thin_Film_IOR=1.36)
        t = n.n("BsdfTransparent", Color=(.95, .95, .95)); q = n.n("MixShader", i0=n.n("LightPath").outputs["Is Shadow Ray"]); n.t.links.new(g.outputs[0], q.inputs[1]); n.t.links.new(t.outputs[0], q.inputs[2]); return n.done(q)
    if name == "germanium": return n.done(n.bsdf((.17, .15, .16), .06, 1., e, Thin_Film_Thickness=520., Thin_Film_IOR=1.7))
    if name in ("visor", "lens"): return n.done(n.bsdf((.006, .006, .010), n.ramp(n.noise(.05, 3.), .3, .7, .035, .06), 0, n.edge(bevel), Specular_IOR_Level=.6, Coat_Weight=1., Coat_Roughness=.02))
    if name == "rubber": return n.done(n.bsdf((.018, .018, .019), n.ramp(n.noise(.3, 3.), .3, .7, .55, .75), 0, n.bump(n.noise(2.5, 3.), .02, e)))
    if name in ("code", "logo"): return n.done(n.bsdf(col, .5, 0, None))
    if name == "pcb": return n.done(n.bsdf(n.mix(n.ramp(n.noise(.9, 0.), .48, .52), (.006, .022, .018), (.012, .040, .032)), .3, 0, e, Coat_Weight=.5))
    if name == "battery" or name == "cells": return n.done(n.bsdf((.035, .03, .075), .3, 0, n.bump(n.noise(.25, 2.), .15, e)))
    return n.done(n.bsdf(col, rough, metal, e))
POWER = {}; LIFT = .17

# ---------------------------------------------------------------- objects
def mesh_object(name, v, f, mat, origin=(0, 0, 0), sharp=22):
    m = bpy.data.meshes.new(name); m.from_pydata([], [], []); o = np.asarray(origin, float); v = (np.asarray(v, float)-o)*U
    m.vertices.add(len(v)); m.vertices.foreach_set("co", v.astype(np.float32).ravel()); m.loops.add(len(f)*3); m.loops.foreach_set("vertex_index", np.asarray(f, np.int32).ravel()); m.polygons.add(len(f)); m.polygons.foreach_set("loop_start", np.arange(0, len(f)*3, 3, dtype=np.int32))
    m.update(calc_edges=True); m.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); m.set_sharp_from_angle(angle=math.radians(sharp)); m.materials.append(mat); ob = bpy.data.objects.new(name, m); SC.collection.objects.link(ob); ob.location = o*U; w = ob.modifiers.new("n", "WEIGHTED_NORMAL"); w.mode = "FACE_AREA_WITH_ANGLE"; w.keep_sharp = True; w.weight = 60; return ob
def drone(code, at=(0, 0, 0), yaw=0., spin=True, blades={}, seed=1, tilt=(0, 0), ground=True):
    """All the parts of one drone under one empty. at: mm, where the middle of its feet stands"""
    d = np.load(os.path.join(MESH, code+".npz")); I = json.loads(str(d["info"])); R = random.Random(seed); e = bpy.data.objects.new(code, None); SC.collection.objects.link(e); small = dict(qn020=.16, qn035=.22, qn060=.3, qn100=.4, qn210=.6, nest=.3)[code]; low = min(p["box"][2] for p in I["parts"]); ang = [blades.get(i+1, a) for i, a in enumerate([R.uniform(0, 360) for _ in I["discs"]])]; props = []
    for i, p in enumerate(I["parts"]):
        nm, mt, un = p["name"], p["mat"], p["unit"]
        if nm.startswith("proptip"): mt = "tinted"
        if nm.startswith("motor") and nm.endswith("_ring"): mt = "anodised"
        if mt == "throat" and code != "nest": mt = "tinted"
        if nm.startswith("bird"): mt = "logo"
        col, me, ro = I["mats"].get(mt, [(.02, .02, .02), 0, .5]); col = VIOLET if mt == "tinted" else tuple(.55*c for c in VIOLET) if mt == "throat" else tuple(c*2.3 for c in col) if mt in ("graphite", "pa_cf", "petg") else tuple(c*1.1 for c in col) if mt == "shell" and code != "qn210" else col; k = un.startswith(("propeller", "motor")); o = (*I["discs"][int(un[-1])-1][:2], I["discs"][int(un[-1])-1][2]) if k else (0, 0, 0)
        ob = mesh_object(code+"_"+nm, d[f"v{i}"], d[f"f{i}"], material(mt, col, me, ro, small*(.5 if mt in ("steel", "titanium", "aluminium", "brass", "gold") else 1)), o); ob.parent = e
        if un.startswith("propeller"): ob.rotation_euler = (0, 0, math.radians(ang[int(un[-1])-1])*(1 if spin else 0)); props.append((ob, int(un[-1])))
        if mt == "pcb" and code in ("qn020", "qn035"): parts_on(ob, R, e)
    e.location = (at[0]*U, at[1]*U, (at[2]-(low if ground else 0))*U); e.rotation_euler = Euler((math.radians(tilt[0]), math.radians(tilt[1]), math.radians(yaw)), "XYZ"); return e, props, I
def parts_on(ob, R, e):
    """small parts soldered on a board: seen through the smoked hood"""
    m = ob.data; b = np.array(ob.bound_box); lo, hi = b.min(0), b.max(0); k = int(np.argmin(hi-lo)); V, F = [], []; mats = material("chip", (.012, .012, .015), .1, .45, .05)
    for _ in range(90):
        c = np.array([R.uniform(lo[j]*.93+hi[j]*.07, hi[j]*.93+lo[j]*.07) for j in range(3)]); c[k] = hi[k]; s = np.array([R.choice([.3, .5, .8]), R.choice([.3, .5, .8]), .35])*U; s = np.roll(s, 1 if k == 0 else 0) if k == 0 else s; hit = ob.ray_cast(Vector(c+(np.arange(3) == k)*.02), Vector(tuple(-(np.arange(3) == k).astype(float))))
        if not hit[0] or abs(hit[1][k]-hi[k]) > .001: continue
        n = len(V)*1; V += [tuple(c+s*np.array(q)) for q in [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]]; F += [tuple(n+j for j in q) for q in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]]
    if not V: return
    q = bpy.data.meshes.new("smd"); q.from_pydata(V, [], F); q.materials.append(mats); q.materials.append(material("petg_light", (.45, .40, .33), 0, .5, .05))
    for i, p in enumerate(q.polygons): p.material_index = (i//6) % 3 == 0
    o = bpy.data.objects.new("smd", q); SC.collection.objects.link(o); o.parent = e
def plane(name, sx, sy, at, mat, rot=(0, 0, 0)):
    m = bpy.data.meshes.new(name); m.from_pydata([(-sx/2, -sy/2, 0), (sx/2, -sy/2, 0), (sx/2, sy/2, 0), (-sx/2, sy/2, 0)], [], [(0, 1, 2, 3)]); m.materials.append(mat); o = bpy.data.objects.new(name, m); SC.collection.objects.link(o); o.location = at; o.rotation_euler = rot; return o
def block(name, size, at, mat, rot=0., r=0.):
    x, y, z = (s/2 for s in size); V = [(a*x, b*y, c*z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]; m = bpy.data.meshes.new(name); m.from_pydata(V, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); m.materials.append(mat); o = bpy.data.objects.new(name, m); SC.collection.objects.link(o); o.location = at; o.rotation_euler = (0, 0, math.radians(rot))
    if r: b = o.modifiers.new("b", "BEVEL"); b.width = r; b.segments = 3
    return o
def aim(o, at): o.rotation_euler = (Vector(at)-o.location).to_track_quat("-Z", "Y").to_euler()
def soft(at, to, sx, sy, power, color=(1, 1, 1), spread=160):
    """a softbox"""
    l = bpy.data.lights.new("soft", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = sx, sy; l.energy = power*sx*sy; l.color = color; l.spread = math.radians(spread); o = bpy.data.objects.new("soft", l); SC.collection.objects.link(o); o.location = at; aim(o, to); return o
def camera(target, az, el, dist, mm, f, focus=None, shift=(0, 0)):
    """target in mm; az from the nose, el over the ground; dist in mm; f: number of the lens at true size; focus in mm"""
    c = bpy.data.cameras.new("cam"); o = bpy.data.objects.new("cam", c); SC.collection.objects.link(o); t = Vector(target)*U; a, b = math.radians(az), math.radians(el); o.location = t+Vector((math.cos(a)*math.cos(b), math.sin(a)*math.cos(b), math.sin(b)))*dist*U; aim(o, t); c.lens = mm; c.sensor_width = 36; c.clip_start = .01; c.clip_end = 60000; c.shift_x, c.shift_y = shift
    c.dof.use_dof = True; p = Vector(focus)*U if focus else t; c.dof.focus_distance = (p-o.location).dot(o.matrix_world.to_quaternion() @ Vector((0, 0, -1))) if False else (p-o.location).dot((t-o.location).normalized()); c.dof.aperture_fstop = f/10; c.dof.aperture_blades = 9; SC.camera = o; return o

# ---------------------------------------------------------------- studio
def studio(size, tone=.30, key=1., warm=(1., .97, .93), cool=(.90, .94, 1.)):
    """paper roll, big softbox over it, two strips. size: mm, how wide the subject is"""
    k = size*U; n = Net("paper"); g = n.noise(.9, 4.); mat = n.done(n.bsdf((tone, tone*1.005, tone*1.03), n.ramp(n.noise(.004, 3.), .3, .7, .24, .34), 0, n.bump(g, .012), Specular_IOR_Level=.4)); W, F, B, H, R = 14*k, 8*k, 3.2*k, 9*k, 2.2*k
    P = [(F, 0)]+[(-B-R*math.sin(a), R-R*math.cos(a)) for a in np.linspace(0, math.pi/2, 40)]+[(-B-R, H)]; V = [(x, y, z) for x, z in P for y in (-W, W)]; m = bpy.data.meshes.new("roll"); m.from_pydata(V, [], [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(P)-1)]); m.materials.append(mat)
    for p in m.polygons: p.use_smooth = True
    o = bpy.data.objects.new("roll", m); SC.collection.objects.link(o)
    return o, k
def world(c, s): w = bpy.data.worlds.new("w"); SC.world = w; w.use_nodes = True; b = next(q for q in w.node_tree.nodes if q.type == "BACKGROUND"); b.inputs[0].default_value = (*c, 1); b.inputs[1].default_value = s; return w
def hero(code, size, az=32, el=17, dist=None, mm=85, f=16, look=None, yaw=0, seed=1, tone=.24, ev=.12, blades={}):
    roll, k = studio(size, tone); e, props, I = drone(code, seed=seed, yaw=yaw, blades=blades); a = math.radians(az); roll.rotation_euler = (0, 0, a); v = lambda x, y, z: (k*(x*math.cos(a)-y*math.sin(a)), k*(x*math.sin(a)+y*math.cos(a)), k*z)      # x to the camera, y to the right of the picture
    world((.5, .55, .7), .02); c = (0, 0, k*.15)
    soft(v(.3, 0, 1.9), c, 1.5*k, 3.*k, 11)                                       # one large key over it: the shadow stays under the drone
    soft(v(.35, -1.9, .85), c, .16*k, 1.9*k, 75, (1., .97, .93), 100); soft(v(-1.1, 1.9, 1.), c, .14*k, 2.*k, 110, (.9, .94, 1.), 100); soft(v(2.3, .5, .8), c, 1.6*k, .7*k, 7)      # thin strips: lines of light along the curves, almost no shadow
    q = bpy.data.lights.new("glow", "SPOT"); q.energy = 2600*k*k; q.spot_size = math.radians(62); q.spot_blend = 1.; q.shadow_soft_size = .3*k; q.color = (.93, .95, 1.); g = bpy.data.objects.new("glow", q); SC.collection.objects.link(g); g.location = v(-2.2, .2, 3.6); aim(g, v(-5.4, .15, 1.2))
    camera(look or (0, 0, size*.05), az, el, dist or size*2.9, mm, f)
    SC["ev"] = ev; return e, props, I

def detail(code, size, point, az, el, dist, f, mm=100, shift=(0, 0), **k):
    """near the part at point, given in the axes of the drone"""
    e, props, I = hero(code, size, az=az, **k); bpy.data.objects.remove(SC.camera); low = -min(p["box"][2] for p in I["parts"]); camera((point[0], point[1], point[2]+low), az, el, dist, mm, f, shift=shift); return e, props, I
def family():
    size = 1500; studio(size, .25); k = size*U; roll = bpy.data.objects["roll"]; roll.location.x = -4; world((.5, .55, .7), .02); c = (0, 0, 2); SC["size"] = (2400, 1350); SC["ev"] = .1
    for q in (("qn210", (-560, 0), 8, 9), ("qn100", (110, 440), -8, 5), ("qn060", (240, -480), 16, 3), ("qn035", (560, -130), 10, 2), ("qn020", (640, 215), -14, 4)): drone(q[0], (*q[1], 0), q[2], seed=q[3])
    soft((-.2*k, 0, 1.5*k), c, 1.9*k, .8*k, 30); soft((.5*k, -1.9*k, .7*k), c, .7*k, 1.5*k, 48, (1., .96, .91)); soft((-.8*k, 1.8*k, .8*k), c, .4*k, 1.7*k, 85, (.88, .93, 1.)); soft((2.2*k, .7*k, .9*k), c, 1.6*k, .9*k, 12)
    camera((40, 12, 130), 0, 13, 3780, 85, 22, focus=(200, 0, 100))

# ---------------------------------------------------------------- places
def sky(stops, s, cloud=.0):
    """colour from the horizon to the zenith, with a little cloud"""
    w = world((0, 0, 0), s); t = w.node_tree; b = next(q for q in t.nodes if q.type == "BACKGROUND"); g = t.nodes.new("ShaderNodeTexCoord"); x = t.nodes.new("ShaderNodeSeparateXYZ"); r = t.nodes.new("ShaderNodeValToRGB"); a = t.nodes.new("ShaderNodeMath"); no = t.nodes.new("ShaderNodeTexNoise"); mp = t.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 6); no.inputs["Scale"].default_value = 2.2; no.inputs["Detail"].default_value = 5
    t.links.new(g.outputs["Generated"], x.inputs[0]); t.links.new(g.outputs["Generated"], mp.inputs[0]); t.links.new(mp.outputs[0], no.inputs["Vector"]); a.operation = "MULTIPLY_ADD"; t.links.new(no.outputs[0], a.inputs[0]); a.inputs[1].default_value = cloud; t.links.new(x.outputs[2], a.inputs[2]); t.links.new(a.outputs[0], r.inputs[0]); t.links.new(r.outputs[0], b.inputs[0]); e = r.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for q, (at, c) in zip(e, stops): q.position = at+cloud*.5; q.color = (*c, 1)
def glow(name, col, s): n = Net(name); return n.done(n.n("Emission", Color=col, Strength=s))
def lamp(at, r, col, s):
    m = bpy.data.meshes.new("lamp"); t = np.linspace(0, 2*math.pi, 12, endpoint=False); V = [(0, 0, r), (0, 0, -r)]+[(r*math.cos(a), r*math.sin(a), 0) for a in t]; m.from_pydata(V, [], [(0, 2+i, 2+(i+1) % 12) for i in range(12)]+[(1, 2+(i+1) % 12, 2+i) for i in range(12)]); key = ("lamp", col, s); DONE.setdefault(key, glow("lamp", col, s)); m.materials.append(DONE[key]); o = bpy.data.objects.new("lamp", m); SC.collection.objects.link(o); o.location = at; return o
def plain(name, col, rough=.6): n = Net(name); w = n.noise(.002, 4.); return n.done(n.bsdf(n.mix(n.ramp(w, .3, .7), tuple(.7*c for c in col), col), rough))
def wet():
    """old concrete after rain: damp, with thin puddles"""
    n = Net("wet"); big = n.noise(.0034, 4., .5); mid = n.noise(.02, 5., .6); fine = n.noise(.35, 5., .7); pore = n.n("TexVoronoi", Vector=n.mm(), Scale=.09).outputs[0]; pud = n.ramp(n.m("ADD", big, n.m("MULTIPLY", mid, .10)), .575, .66); q = n.n("SeparateXYZ", i0=n.mm()); line = lambda x, at: n.ramp(n.m("ABSOLUTE", n.m("ADD", n.m("SUBTRACT", n.m("MODULO", n.m("ADD", x, 50000.-at), 1500.), 750.), n.m("MULTIPLY", n.m("SUBTRACT", mid, .5), 5.))), 3.5, 6., 1., 0.); joint = n.m("MAXIMUM", line(q.outputs[0], 300.), line(q.outputs[1], 520.)); far = n.ramp(n.m("SQRT", n.m("ADD", n.m("POWER", q.outputs[0], 2.), n.m("POWER", q.outputs[1], 2.))), 900., 2600., 1., .0); pud = n.m("MULTIPLY", n.m("MULTIPLY", pud, far), n.m("SUBTRACT", 1., joint)); dry = n.m("SUBTRACT", 1., pud); col = n.mix(n.ramp(mid, .3, .7), (.13, .127, .12), (.23, .222, .21)); col = n.mix(n.ramp(fine, .35, .7, 0, .5), col, (.08, .08, .08)); col = n.mix(pud, col, (.045, .046, .047)); col = n.mix(joint, col, (.012, .012, .013))
    h = n.m("MULTIPLY", n.m("ADD", n.m("ADD", n.m("MULTIPLY", mid, 1.2), n.m("MULTIPLY", fine, .5)), n.m("MULTIPLY", n.ramp(pore, 0, .12), .25)), dry); h = n.m("SUBTRACT", h, n.m("MULTIPLY", joint, 6.)); return n.done(n.bsdf(col, n.m("ADD", n.m("MULTIPLY", dry, n.ramp(fine, .3, .7, .30, .55)), .012), 0, n.bump(h, .45), Specular_IOR_Level=.5))
def turning(props, deg):
    """blades in the time that the shutter is open"""
    SC.render.use_motion_blur = True; SC.render.motion_blur_shutter = 1.; SC.frame_set(1); cw = {1: 1, 2: 1, 3: -1, 4: -1}
    for ob, i in props:
        a = ob.rotation_euler.z; ob.cycles.motion_steps = 5
        for f, k in ((0, -1), (2, 1)): ob.rotation_euler.z = a+math.radians(deg)*k*cw[i]; ob.keyframe_insert("rotation_euler", frame=f)
        act = ob.animation_data.action
        for c in (act.fcurves if hasattr(act, "fcurves") else act.layers[0].strips[0].channelbags[0].fcurves):
            for q in c.keyframe_points: q.interpolation = "LINEAR"
    SC.frame_set(1)
def bent(u, e): c, s = math.cos(u), math.sin(u); return math.copysign(abs(c)**(2/e), c), math.copysign(abs(s)**(2/e), s)
def skin(name, mats, h, p, a0, a1, N=96, M=24, end=1., thick=.03, grow=0., plan=4.8, A=3.32, B=3.24):
    """part of a soft box, from its edge (z = 0) to its top or bottom. The sizes of nest/post.py"""
    v, f = [], []
    for j in range(M+1):
        t = end*j/M*math.pi/2; s, z = math.cos(t)**(2/p), math.sin(t)**(2/p)
        for i in range(N+1): x, y = bent(a0+(a1-a0)*i/N, plan); v.append(((A+grow)*s*x, (B+grow)*s*y, h*z))
    for j in range(M):
        for i in range(N): q = j*(N+1)+i; f.append((q, q+1, q+N+2, q+N+1) if h > 0 else (q, q+N+1, q+N+2, q+1))
    m = bpy.data.meshes.new(name); m.from_pydata(v, [], f); [m.materials.append(k) for k in mats]; m.validate(); o = bpy.data.objects.new(name, m); SC.collection.objects.link(o)
    for q in m.polygons: q.use_smooth = True
    s = o.modifiers.new("t", "SOLIDIFY"); s.thickness = thick; s.offset = -1; s.material_offset = s.material_offset_rim = len(mats)-1; o.modifiers.new("w", "WEIGHTED_NORMAL"); return o
def pipe(name, pts, r, mat, closed=False):
    c = bpy.data.curves.new(name, "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 4; s = c.splines.new("POLY"); s.points.add(len(pts)-1); s.use_cyclic_u = closed; [setattr(k, "co", (*q, 1)) for k, q in zip(s.points, pts)]; c.use_fill_caps = True; c.materials.append(mat); o = bpy.data.objects.new(name, c); SC.collection.objects.link(o); return o
def post_nest(top=46., opening=1.):
    """the Nest S on its post: deck at the height of a street lamp, shell in two halves"""
    e, _, I = drone("nest", (0, 0, 0), 0, ground=False); e.location.z = top; hub = bpy.data.objects.new("post", None); SC.collection.objects.link(hub); hub.location = (0, 0, top)
    for o in list(SC.objects):
        if o.parent == e and any(k in o.name for k in ("levelling", "deck_screw")): o.hide_render = True
    def own(o, to=None): o.parent = to or hub; return o
    n = Net("podwhite"); white = n.done(n.bsdf((.57, .58, .61), .36)); lining, black = plain("lining", (.030, .031, .038), .55), plain("band", (.008, .008, .011), .3); n = Net("galvanised"); w = n.noise(.05, 4.); steel = n.done(n.bsdf(n.mix(n.ramp(w, .3, .7), (.36, .37, .39), (.50, .51, .53)), .48, .75)); violet, warm = glow("line", (.17, .03, 1.), 5.), glow("street", (1., .86, .66), 9.)
    own(skin("bowl", [white, lining], -1.25, 2.5, 0, 2*math.pi, 160, end=.93)).location.z = -.34; own(skin("band", [black], -.30, 60, 0, 2*math.pi, 160, 2, end=.6, grow=-.05)).location.z = -.05
    P = [bent(2*math.pi*i/160, 4.8) for i in range(160)]; own(pipe("line", [(3.305*x, 3.225*y, -.055) for x, y in P], .04, violet, True)); m = bpy.data.meshes.new("floor"); m.from_pydata([(3.24*x, 3.16*y, -.30) for x, y in P], [], [tuple(range(160))]); m.materials.append(lining); o = bpy.data.objects.new("floor", m); SC.collection.objects.link(o); own(o)
    for g in (1, -1):
        h = bpy.data.objects.new("hinge", None); SC.collection.objects.link(h); own(h); h.location = (0, g*3.24, .03); h.rotation_euler = (-g*math.radians(178)*opening, 0, 0); L = []
        for i in range(81): t = math.pi*i/80; c, z = math.cos(t), math.sin(t); L.append((3.24*math.copysign(abs(c)**(2/2.7), c), g*.03, 1.64*z**(2/2.7)))
        for o in (skin("half", [white, lining], 1.72, 2.7, 0 if g > 0 else math.pi, math.pi if g > 0 else 2*math.pi), pipe("lip", L, .022, violet)): own(o, h); o.location = (0, -g*3.24, 0)
        for x in (-1.7, 1.7): own(pipe("knuckle", [(x-.3, 0, -.02), (x+.3, 0, -.02)], .09, lining), h)
    pipe("pole", [(0, 0, .2), (0, 0, top-1.5)], .572, steel); pipe("collar", [(0, 0, top-2.3), (0, 0, top-1.4)], .70, steel); own(pipe("street", [(1.5*math.cos(a), 1.5*math.sin(a), -1.62) for a in np.linspace(0, 2*math.pi, 72, endpoint=False)], .06, warm, True)); return top
def dusk():
    """a Mini leaves its Nest S, on a post, after sunset"""
    R = random.Random(5); POWER.update(light=9., light_green=5., light_red=6., violet_light=5.); sky([(0, (.95, .42, .16)), (.06, (.62, .34, .27)), (.17, (.20, .22, .36)), (.45, (.05, .085, .20)), (1, (.02, .035, .10))], .75, .05); plane("ground", 3000, 3000, (0, 0, 0), wet())
    H = post_nest(); e, props, I = drone("qn060", (15, -22, H*100+330), 8, seed=3, tilt=(-3, 4)); turning(props, 160); dark = plain("quay", (.12, .11, .115))
    for i in range(26): y = -1500+R.uniform(0, 3000); block("shed", (R.uniform(80, 200), R.uniform(90, 330), R.uniform(35, 120)), (-1500-R.uniform(0, 700), y, 20), dark)
    for i in range(60): lamp((-900-R.uniform(0, 900), R.uniform(-1100, 1100), R.uniform(14, 62)), R.uniform(.9, 1.7), R.choice([(1., .55, .22), (1., .55, .22), (1., .80, .55), (.75, .87, 1.), (1., .16, .08)]), R.uniform(25, 70))
    soft((-14, 30, H+22), (0, 0, H+1.5), 7, 4, 700, (1., .70, .42)); soft((26, -20, H+22), (0, 0, H+1.5), 18, 12, 40, (.62, .76, 1.)); soft((30, 26, H-6), (0, 0, H), 14, 10, 14, (.70, .78, 1.)); SC["view"] = "AgX"; SC["look"] = "AgX - Medium High Contrast"; SC["ev"] = 1.15; camera((0, 0, H*100+95), 38, 4, 3150, 60, 5.6, focus=(120, 60, H*100+60), shift=(.0, .0))
def port():
    """a Plus over a port at blue hour"""
    R = random.Random(11); POWER.update(light=14., light_green=9., light_red=9., violet_light=6.); sky([(0, (.80, .40, .22)), (.035, (.50, .32, .32)), (.12, (.17, .23, .42)), (.4, (.05, .10, .27)), (1, (.02, .045, .15))], 1.0, .03); n = Net("sea"); plane("sea", 60000, 60000, (0, 0, -300), n.done(n.bsdf((.01, .018, .03), .09, 0, n.bump(n.noise(.0004, 6., .6), 900.))))
    dark = plain("steel", (.05, .055, .07)); C = [plain("box"+str(i), c) for i, c in enumerate([(.22, .05, .035), (.04, .09, .17), (.20, .19, .17), (.05, .13, .10), (.23, .11, .03)])]; quay = lambda x, y, z: (-3600+x, y, -300+z); block("quay", (900, 9000, 30), quay(-300, 0, 10), dark)
    for i in range(330): block("container", (24, 122, 26), quay(-110-26*R.randrange(12), -3000+126*R.randrange(48), 38+26*R.choice([0, 0, 1, 1, 2, 3])), R.choice(C))
    for y in (-1500, -700, 520, 1300):                                       # cranes: four legs, a beam, a mast and the boom over the water
        for a in (0, -180):
            for b in (-90, 90): block("leg", (14, 14, 420), quay(60+a, y+b, 230), dark)
            block("tie", (12, 190, 14), quay(60+a, y, 180), dark); block("tie", (12, 190, 16), quay(60+a, y, 435), dark)
        block("boom", (1000, 22, 24), quay(180, y, 445), dark); block("mast", (12, 12, 210), quay(40, y, 550), dark); block("house", (90, 60, 50), quay(-130, y, 480), dark)
        for k in range(7): lamp(quay(-250+k*140, y, 430), 4., (1., .82, .58), 45)
        lamp(quay(40, y, 660), 4., (1., .08, .05), 60)
    for i in range(150): lamp(quay(-R.uniform(0, 900), R.uniform(-3800, 3800), R.uniform(50, 230)), R.uniform(2.5, 4.5), R.choice([(1., .52, .20), (1., .60, .28), (1., .85, .62), (.8, .9, 1.)]), R.uniform(25, 80))
    e, props, I = drone("qn100", (0, 0, 0), 0, seed=5, tilt=(-4, 7), ground=False); turning(props, 160)
    soft((-18, 26, 10), (0, 0, 0), 9, 9, 230, (1., .68, .42)); soft((24, 14, 22), (0, 0, 0), 26, 26, 20, (.62, .74, 1.)); soft((16, 2, -20), (0, 0, 0), 20, 20, 5, (1., .75, .6)); SC["view"] = "AgX"; SC["look"] = "AgX - Medium High Contrast"; SC["ev"] = .5; camera((20, 0, 0), 33, -3, 2600, 105, 3.5, focus=(120, 60, 0), shift=(.03, .03))
def indoors():
    """the Nano in the aisle of a store"""
    R = random.Random(8); POWER.update(light=8., light_green=3., violet_light=3.); world((.6, .7, .9), .05); n = Net("floor"); w = n.noise(.004, 5.); plane("floor", 600, 80, (-250, 0, -13), n.done(n.bsdf(n.mix(n.ramp(w, .3, .7), (.20, .20, .19), (.27, .265, .25)), n.ramp(n.noise(.02, 5.), .3, .7, .10, .26), 0, n.bump(n.noise(.02, 3.), .15)))); plane("roof", 600, 160, (-250, 0, 47), plain("roof", (.10, .10, .11)), (math.pi, 0, 0)); block("end", (2, 160, 70), (-440, 0, 18), plain("end", (.34, .35, .37)))
    blue, beam = plain("post", (.03, .07, .20), .4), plain("beam", (.55, .16, .02), .4); card = [plain("card"+str(i), c, .75) for i, c in enumerate([(.38, .25, .14), (.45, .31, .19), (.31, .20, .11), (.52, .50, .46), (.12, .16, .22)])]
    for s in (1, -1):
        for x in range(-420, 60, 27):
            for d in (16, 27): block("post", (1, 1, 58), (x, s*d, 16), blue)
        for z in (-8, 7, 22, 36):
            for d in (16, 27): block("beam", (480, .5, 1.3), (-180, s*d, z), beam)
            x = -420.
            while x < 40: a = R.uniform(4.5, 9); h = R.uniform(5, 11); R.random() < .86 and block("card", (a, R.uniform(7, 10), h), (x+a/2, s*(20.5+R.uniform(-.8, .8)), z+.7+h/2), R.choice(card), R.uniform(-4, 4)); x += a+R.uniform(.3, 1.6)
    for x in range(-420, 60, 34): soft((x, .01, 44), (x, 0, 0), 1.8, 16, 190, (1., .95, .86), 170)
    e, props, I = drone("qn020", (0, 0, 0), -22, seed=4, tilt=(3, 5), ground=False); turning(props, 130); soft((9, -14, 9), (0, 0, 0), 9, 6, 60, (1., .95, .88)); SC["view"] = "AgX"; SC["look"] = "AgX - Medium High Contrast"; SC["ev"] = 1.8; camera((4, 0, 3), 7, 11, 500, 62, 4., focus=(35, 0, 8), shift=(.04, .0))

SHOTS = {
    "nano":       lambda: hero("qn020", 165, az=34, el=25, seed=4, f=34, dist=500),
    "micro":      lambda: hero("qn035", 250, az=34, el=17, seed=2, f=26, dist=690),
    "mini":       lambda: hero("qn060", 370, az=34, el=24, seed=3, dist=1060, look=(4, 0, 34), f=26, blades={3: 40}),
    "plus":       lambda: hero("qn100", 640, az=34, el=19, seed=5, dist=1720, look=(0, 0, 50)),
    "pro":        lambda: hero("qn210", 1050, az=38, el=13, seed=9, look=(20, 25, 150), dist=3300, ev=.35),
    "nano-detail":  lambda: detail("qn020", 165, (46, 3, 10), 24, 12, 235, 7, seed=4, ev=.1),
    "micro-detail": lambda: detail("qn035", 250, (50, 66, 4), 62, 14, 330, 7, seed=2, ev=.1),
    "mini-detail":  lambda: detail("qn060", 370, (134, 3, 1), 24, 9, 330, 7, seed=3, ev=0.),
    "plus-detail":  lambda: detail("qn100", 640, (134, 176, 24), 60, 15, 560, 7, seed=5, ev=.05),
    "pro-detail":   lambda: detail("qn210", 1050, (215, 0, -80), 30, 4, 820, 8, seed=9, ev=.05),
    "family": family, "nest-dusk": dusk, "port-blue-hour": port, "nano-indoors": indoors,
}

# ---------------------------------------------------------------- picture
def finish(src, dst):
    """What a camera adds: a little fall-off to the corners, a little grain. Then JPEG"""
    im = bpy.data.images.load(src); w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4); y, x = np.mgrid[0:h, 0:w]; r = np.hypot(x/w-.5, (y/h-.5)*h/w)/.6; a[..., :3] *= (1-.16*r**2.4)[..., None]; q = a[..., :3]; q += LIFT*q**.5*(1-q)**5+.012*(1-q)
    g = np.random.default_rng(7).normal(0, 1, (h, w)).astype(np.float32); g = (g+np.roll(g, 1, 0)+np.roll(g, 1, 1)+np.roll(g, (1, 1), (0, 1)))/2; l = a[..., :3].mean(-1); a[..., :3] += (g*.0085*(1-.6*l))[..., None]
    o = bpy.data.images.new("o", w, h); o.pixels.foreach_set(np.clip(a, 0, 1).ravel()); o.filepath_raw = dst; o.file_format = "JPEG"; o.save(quality=88)
def render():
    P = bpy.context.preferences.addons["cycles"].preferences; P.compute_device_type = "METAL"; P.get_devices()
    for d in P.devices: d.use = d.type == "METAL"
    r = SC.render; r.engine = "CYCLES"; c = SC.cycles; c.device = "GPU"; c.samples = SPP; c.use_adaptive_sampling = True; c.adaptive_threshold = .012; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.max_bounces = 14; c.transmission_bounces = 14; c.transparent_max_bounces = 16; c.sample_clamp_indirect = 6; c.caustics_reflective = False; c.caustics_refractive = False; c.blur_glossy = .6
    r.resolution_x, r.resolution_y = SC.get("size", (2400, 1600)); r.resolution_percentage = int(100*SCALE); v = SC.view_settings; v.view_transform = SC.get("view", "Khronos PBR Neutral"); v.look = SC.get("look", "None"); v.exposure = SC.get("ev", 0.); r.image_settings.file_format = "PNG"; r.image_settings.color_depth = "16"; r.filepath = os.path.join(OUT, SHOT+"_raw.png")
    SC.cycles.use_auto_tile = True; SC.cycles.tile_size = 1024      # less memory at a time
    bpy.ops.render.render(write_still=True); finish(r.filepath, os.path.join(OUT, SHOT+".jpg")); os.remove(r.filepath); print("written", SHOT)
if __name__ == "__main__": SHOTS[SHOT](); render()
