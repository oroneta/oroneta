"""Schematic writer: wires, labels, symbols and the finished .kicad_sch file."""
# Copied from the ARIS hardware tools (https://github.com/aris-radio/hardware) and adapted by Oroneta, 2026-12-24. CERN-OHL-S-2.0.
import math, os, sys, uuid
from .ksym import Library, dump, get, parse

HERE = os.path.dirname(os.path.abspath(__file__)); SHARED = os.path.dirname(os.path.dirname(HERE)) + "/shared"; ROOT = os.environ["ORO"]          # ORO: folder of the board
SHARE = os.environ.get("KICAD_SHARE", "/Applications/KiCad/KiCad.app/Contents/SharedSupport")
LIB = Library(SHARE + "/symbols")
NAME, SHEET, PAPER = "", "", '"A3"'
uid = lambda *a: str(uuid.uuid5(uuid.UUID(SHEET), "/".join(map(str, a))))
C4, R4 = "Capacitor_SMD:C_0402_1005Metric", "Resistor_SMD:R_0402_1005Metric"
C6 = "Capacitor_SMD:C_0603_1608Metric"


def footprint(lib_id):
    """Copies a KiCad footprint into lib/oro.pretty without its silkscreen: the boards carry only the marks they need."""
    lib, name = lib_id.split(":"); target = "%s/lib/oro.pretty/%s.kicad_mod" % (ROOT, name)
    if True:
        f = parse(open("%s/%s.pretty/%s.kicad_mod" % (SHARED if lib == "oro" else SHARE + "/footprints", lib, name), encoding="utf-8").read())
        silk = lambda x: isinstance(x, list) and x[0].startswith("fp_") and (get(x, "layer") or ["", ""])[1] in ('"F.SilkS"', '"B.SilkS"')
        f = [x for x in f if not silk(x)]
        for x in f:
            if isinstance(x, list) and x[0] == "property" and get(x, "layer")[1] == '"F.SilkS"': get(x, "layer")[1] = '"F.Fab"'
            if isinstance(x, list) and x[0] == "model":
                if name in MODELS: x[1] = '"${KIPRJMOD}/lib/3d/%s.step"' % MODELS[name]
                x[1] = x[1].replace("UFQFPN-32-1EP_5x5mm_P0.5mm_EP3.5x3.5mm", "QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm")       # KiCad has no model of the first
        os.makedirs(os.path.dirname(target), exist_ok=True); t = dump(f) + "\n"
        for old, new in FIX.get(name, ()): t = t.replace(old, new)
        open(target, "w", encoding="utf-8").write(t)
    return "oro:" + name


FIX = {}                                                                # footprint: [(text, new text)], for a board that needs another hole
MODELS = {"HOPERF_RFM9XW_SMD": "RFM95W", "JST_SH_SM05B-SRSS-TB_1x05-1MP_P1.00mm_Horizontal": "JST_SH5", "JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal": "JST_SH3"}


def begin(name):
    global NAME, SHEET
    NAME, SHEET = name, str(uuid.uuid5(uuid.NAMESPACE_URL, "oroneta/hardware/" + name))


out, libs, pos, count = [], {}, {}, [0]
f = lambda v: ("%.4f" % v).rstrip("0").rstrip(".")
n = lambda: count.__setitem__(0, count[0] + 1) or count[0]


def wire(*pts):
    for a, b in zip(pts, pts[1:]):
        out.append('(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid "%s"))' % (*map(f, a + b), uid("w", n())))


def junction(p): out.append('(junction (at %s %s) (diameter 0) (color 0 0 0 0) (uuid "%s"))' % (f(p[0]), f(p[1]), uid("j", n())))


def label(net, p, angle):
    just = "right" if angle in (180, 270) else "left"
    out.append('(label "%s" (at %s %s %d) (effects (font (size 1.27 1.27)) (justify %s bottom)) (uuid "%s"))' % (net, f(p[0]), f(p[1]), angle, just, uid("l", n())))


def text(s, x, y, size=2.5):
    out.append('(text "%s" (exclude_from_sim no) (at %s %s 0) (effects (font (size %s %s) bold) (justify left bottom)) (uuid "%s"))' % (s, f(x), f(y), size, size, uid("t", n())))


def symbol(ref, lib_id, value, x, y, rot=0, fp="", mpn="", lcsc="", origin="", dnp=False, bom=True, hide_ref=False, ds=None):
    if not lib_id.startswith("power:"): x, y = (round(round(v / 1.27) * 1.27, 4) for v in (x, y))
    folder = SHARED if lib_id.startswith("oro:") else None
    s = libs.setdefault(lib_id, LIB.symbol(lib_id, folder))
    pins = LIB.pins(s)
    if fp: fp = footprint(fp)
    c, sn = round(math.cos(math.radians(rot))), round(math.sin(math.radians(rot)))
    pos[ref] = {k: (x + v[2] * c - v[3] * sn, y - (v[2] * sn + v[3] * c), (v[4] + 180 + rot) % 360) for k, v in pins.items()}
    props = {p[1].strip('"'): p for p in s if p[0] == "property"}
    two = len(pins) == 2 and lib_id.split(":")[0] == "Device"
    def place(key, dy):
        if two and rot % 180 == 0: return (x + 2.54, y + dy * 1.27, "left") if "LED" not in lib_id and "D_" not in lib_id else (x, y + dy * 3.0, None)
        if two: return (x, y + dy * 2.9, None)
        ys = [v[3] for v in pins.values()]
        i = 0 if dy < 0 else 2.2
        if ref[0] == "U": return (x - 2.0, y - min(ys) - 1.0 + i, "right")
        if ref[0] == "Q": return (x + 4.2, y - 1.0 + i, "left")
        if ref[0] == "X": return (x + 2.2, y + 4.4 + i, "left")
        if ref[0:2] == "SW": return (x, y - 3.4 if dy < 0 else y + 2.6, None)
        at = next(q for q in props[key] if q[0] == "at")
        return (x + float(at[1]), y - float(at[2]), None)
    def prop(k, v, px, py, hide, just=None):
        ang = 90 if two and rot % 180 else 0
        return '(property "%s" "%s" (at %s %s %d) (effects (font (size 1.27 1.27))%s%s))' % (k, v, f(px), f(py), ang, " (justify %s)" % just if just else "", " hide" if hide else "")
    a, b = place("Reference", -1), place("Value", 1)
    power = lib_id.startswith("power:")
    datasheet = ds if ds is not None else (props.get("Datasheet", [0, 0, '"~"'])[2].strip('"') or "~")
    out.append('(symbol (lib_id "%s") (at %s %s %d) (unit 1) (exclude_from_sim no) (in_bom %s) (on_board yes) (dnp %s) (uuid "%s")\n  %s\n  %s\n  %s\n  %s\n  %s\n  %s\n  (instances (project "%s" (path "/%s" (reference "%s") (unit 1)))))' % (
        lib_id, f(x), f(y), rot, "yes" if bom and not power else "no", "yes" if dnp else "no", uid("s", ref),
        prop("Reference", ref, a[0], a[1], power or hide_ref, a[2]), prop("Value", value, b[0], b[1], lib_id == "power:PWR_FLAG", b[2]),
        prop("Footprint", fp, x, y, True), prop("Datasheet", datasheet, x, y, True), " ".join(prop(k, v, x, y, True) for k, v in (("MPN", mpn), ("LCSC", lcsc), ("Origin", origin)) if v),
        " ".join('(pin "%s" (uuid "%s"))' % (k, uid("p", ref, k)) for k in pins), NAME, SHEET, ref))
    return pos[ref]


def tap(p, ang, net, stub=2.54):
    """Ends a pin that points towards ang with a power symbol, a label or a no-connect mark."""
    if net is None:
        out.append('(no_connect (at %s %s) (uuid "%s"))' % (f(p[0]), f(p[1]), uid("n", n()))); return
    q = (p[0] + stub * round(math.cos(math.radians(ang))), p[1] - stub * round(math.sin(math.radians(ang))))
    if stub: wire(p, q)
    if net == "GND": symbol("#PWR%03d" % n(), "power:GND", "GND", *q, rot=(ang + 90) % 360)
    elif net[0] == "+": symbol("#PWR%03d" % n(), "power:" + net, net, *q, rot=(ang - 90) % 360)
    else: label(net, q, ang)


def comp(ref, lib_id, value, x, y, nets, rot=0, stub=2.54, **kw):
    pins = symbol(ref, lib_id, value, x, y, rot, **kw)
    done, types = {}, {k: v[1] for k, v in LIB.pins(libs[lib_id]).items()}
    for want, ang in (("+3V3", 90), ("+3V0", 90), ("GND", 270)):         # neighbouring supply pins share one symbol
        row = sorted({(p[0], p[1]) for k, p in pins.items() if p[2] == ang and nets.get(k, nets.get("*")) == want})
        if ref[0] == "U" and len(row) > 1:
            ends = [(a, b - 2.54 if ang == 90 else b + 2.54) for a, b in row]
            for a, b in zip(row, ends): wire(a, b); done[a] = want
            wire(*ends)
            for e in ends[1:-1]: junction(e)
            tap(ends[0], ang, want, 0)
    for k, (px, py, ang) in pins.items():
        net = nets.get(k, nets.get("*", "?"))
        if net == "?": sys.exit("%s pin %s has no net" % (ref, k))
        if net == "-" or (net is None and types[k] == "no_connect"): continue
        if (px, py) in done: assert done[(px, py)] == net, (ref, k); continue
        done[(px, py)] = net
        tap((px, py), ang, net, stub)


def cap(ref, val, x, y, a, b="GND", fp=C4, **kw): comp(ref, "Device:C", val, x, y, {"1": a, "2": b}, stub=1.27, fp=fp, **kw)
def res(ref, val, x, y, a, b, fp=R4, **kw): comp(ref, "Device:R", val, x, y, {"1": a, "2": b}, stub=1.27, fp=fp, **kw)


def end(title, rev, date):
    with open(ROOT + "/fp-lib-table", "w") as fh:
        fh.write('(fp_lib_table\n  (version 7)\n  (lib (name "oro")(type "KiCad")(uri "${KIPRJMOD}/lib/oro.pretty")(options "")(descr "Oroneta parts"))\n)\n')
    import shutil; [shutil.copy("%s/3d/%s.step" % (SHARED, m), ROOT + "/lib/3d/") for f, m in MODELS.items() if os.path.exists("%s/lib/oro.pretty/%s.kicad_mod" % (ROOT, f))]; shutil.copy(SHARED + "/oro.kicad_sym", ROOT + "/lib/oro.kicad_sym")
    with open(ROOT + "/sym-lib-table", "w") as fh: fh.write('(sym_lib_table\n  (version 7)\n  (lib (name "oro")(type "KiCad")(uri "${KIPRJMOD}/lib/oro.kicad_sym")(options "")(descr "Oroneta parts"))\n)\n')
    with open("%s/%s.kicad_sch" % (ROOT, NAME), "w", encoding="utf-8") as fh:
        fh.write('(kicad_sch (version 20231120) (generator "eeschema") (generator_version "8.0")\n(uuid "%s")\n(paper %s)\n(title_block (title "%s") (date "%s") (rev "%s") (company "Oroneta") (comment 1 "CERN-OHL-S-2.0") (comment 2 "Designed and checked by tools only: never built or measured"))\n(lib_symbols\n%s)\n%s\n(sheet_instances (path "/" (page "1"))))\n' % (
            SHEET, PAPER, title, date, rev, "\n".join(dump(s) for s in libs.values()), "\n".join(out)))
    print(NAME, len([p for p in pos if p[0] != "#"]), "parts")
