"""Roboterarm mit Fünf-Finger-Hand.  blender -b -P arm.py -- <vorschau|backen> <zielordner> [arm|hand]
Jedes Glied hat seinen Drehpunkt im Ursprung und zeigt nach +Z, die Handfläche nach -Y. …_glut sind die Glutlinien."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from werkzeug import *
from stoffe import *
MODUS, OUT = argumente()[:2]; WAS = (argumente() + ['', ''])[2]
start(); sin, cos, pi = math.sin, math.cos, math.pi
L1, L2A, L2B, LH = 2.2, .95, .6, .13           # Oberarm, Unterarm bis Rolle, Rolle bis Handgelenk, Gelenk bis Flansch
FL = (.15, .105, .088)                          # Fingerglieder
FX = [(-.108, .318), (-.036, .34), (.036, .334), (.108, .306)]
QX, AX = (R90, 0, R90), (0, R90, 0)             # Umriss in YZ mit Dicke nach X / Zylinder entlang X

DU, GU, BL, GM = dunkelmetall(), guss(), blank(), schwarzgummi()
PA = dunkelmetall('panzer', '#57504a', .33, abrieb=.85, rost=.12, staub=.2)
KU = alt(M('kupfer'), '#8a5230', .34, 1., kante='#d39a6c', abrieb=.5, schmutz=.85, rost=0, staub=.1, korn=.05)
MS = alt(M('messing'), '#8d6c38', .36, 1., kante='#d9b777', abrieb=.6, schmutz=.8, rost=0, staub=.12, korn=.06)
KA = [altplast('kabel%d' % i, c, rough=.55, staub=.35) for i, c in enumerate(('#191716', '#3d2015', '#2c2a28'))]
GR = altplast('gravur', '#b9aa96', rough=.6, schmutz=.9, abrieb=.0)
GLUT = bpy.data.materials.new('glut'); GLUT.use_nodes = True; _b = next(n for n in GLUT.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); _b.inputs['Base Color'].default_value = (0, 0, 0, 1); _b.inputs['Emission Color'].default_value = (1, .3, .05, 1); _b.inputs['Emission Strength'].default_value = float(os.environ.get('GLUT', 2.5))


# ---------------------------------------------------------------- Bausteine des Arms
def huelle(*kreise, n=32):
    """Konvexe Hülle um Kreise (x, y, r)."""
    p = [(x + r * cos(2 * pi * i / n), y + r * sin(2 * pi * i / n)) for x, y, r in kreise for i in range(n)]
    p = sorted(set((round(a, 6), round(b, 6)) for a, b in p)); kreuz = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    def halb(pts):
        h = []
        for q in pts:
            while len(h) > 1 and kreuz(h[-2], h[-1], q) <= 1e-9: h.pop()
            h.append(q)
        return h[:-1]
    return halb(p) + halb(p[::-1])


def polar(r, a, z=0): return Vector((r * cos(a), r * sin(a), z))


def ring_schrauben(n, r, z, sr, achse='z', seite=1, mat=None, a0=0, mitte=(0, 0, 0)):
    aus = []
    for i in range(n):
        a = a0 + 2 * pi * i / n; u, v = r * cos(a), r * sin(a)
        p, q = ((u, v, z), (0, 0, 0)) if achse == 'z' else ((z * seite, u, v), (0, R90 * seite, 0)); aus.append(schraube(Vector(mitte) + Vector(p), q, sr, mat or BL))
    return aus


def oval(w, d, e, n=44):
    """Superellipse, Halbachsen w und d."""
    return [(w * math.copysign(abs(cos(a)) ** (2 / e), cos(a)), d * math.copysign(abs(sin(a)) ** (2 / e), sin(a))) for a in (2 * pi * i / n for i in range(n))]


def panzer(profil, dick, mat, fenster=(), fase=.004, e=2.6, ver=(0, 0)):
    """Gewölbte Panzerschale. profil: (z, halbe Breite, halbe Tiefe, Versatz y). fenster: Schneidkörper."""
    zs = [p[0] for p in profil]; ringe = []; n = max(10, int((zs[-1] - zs[0]) / .028))
    for i in range(n + 1):
        z = zs[0] + (zs[-1] - zs[0]) * i / n; w, d, y0 = (float(np.interp(z, zs, [p[k] for p in profil])) for k in (1, 2, 3)); ringe.append([(x + ver[0], y + y0 + ver[1], z) for x, y in oval(w, d, e)])
    k = loft('pz', ringe, mat, zu=False, smooth=60); q = k.modifiers.new('g', 'SMOOTH'); q.factor, q.iterations = .4, 3; s = k.modifiers.new('s', 'SOLIDIFY'); s.thickness, s.offset, s.use_rim = dick, -1, True; apply_mods(k)
    if fenster: schneiden(k, *fenster)
    bevel(k, fase, 3, 38); return k


def nut(pts, b, t, mat=None): return [tube('n', pts, b, mat, 6)]


def zylinder(a, b, r, mat=None, stange=None, anteil=.58, auge=True, schlauch=None):
    """Hydraulikzylinder zwischen zwei Punkten."""
    a, b = Vector(a), Vector(b); d = b - a; l = d.length; q = d.to_track_quat('Z', 'X').to_euler(); rot = tuple(q); at = lambda u: a + d * u; s = []
    s += [zyl('hz', r, l * anteil, at(.06 + anteil / 2), rot, mat or DU, r * .16, 28), zyl('hk', r * 1.16, r * .9, at(.06 + anteil), rot, BL, r * .16, 28), zyl('hf', r * 1.12, r * .7, at(.075), rot, GU, r * .14, 28), zyl('hr', r * .5, l * (1 - anteil), at(.55 + anteil / 2 - .02), rot, stange or BL, r * .04, 20)]
    s += [zyl('hb', r * 1.05, r * .22, at(u), rot, GU, r * .07, 28) for u in (.2, .34, .48)]
    if auge: s += [zyl('ha', r * .82, r * 1.3, p, AX, GU, r * .16, 24) for p in (a, b)] + [zyl('hs', r * .36, r * 1.7, p, AX, BL, r * .06, 16) for p in (a, b)]
    if schlauch: s.append(tube('sl', [at(.12)] + [Vector(p) for p in schlauch], r * .3, GM, 8)); s.append(zyl('sf', r * .42, r * .5, at(.12) + (Vector(schlauch[0]) - at(.12)).normalized() * r, tuple((Vector(schlauch[0]) - at(.12)).to_track_quat('Z', 'X').to_euler()), MS, r * .06, 6))
    return s


def gelenkkappe(x, r, seite, mitte=(0, 0, 0), dick=.05, mat=None, n=8):
    """Gestufte Gelenkkappe an einer Achse entlang X mit Schraubenkranz, Rippen und Lager."""
    m = Vector(mitte); X = lambda d: m + Vector((seite * (x + d), 0, 0)); s = [zyl('g1', r, dick, X(dick / 2), AX, mat or PA, .006, 64), zyl('g2', r * .8, .014, X(dick + .004), AX, GU, .003, 56), zyl('g3', r * .74, .012, X(dick + .012), AX, DU, .003, 56), zyl('g4', r * .3, .026, X(dick + .018), AX, BL, .004, 40), zyl('g5', r * .19, .03, X(dick + .02), AX, GU, .003, 6)]
    s += ring_schrauben(n, r * .9, x + dick - .003, r * .062, 'x', seite, mitte=mitte)
    for i in range(24): a = 2 * pi * i / 24; s.append(box('rp', (.01, r * .3, r * .035), X(dick + .02) + Vector((0, r * .52 * cos(a), r * .52 * sin(a))), (a, 0, 0), DU, r * .01, 1))
    return s


def glut(name, obs):
    for o in obs: o.data.materials.clear(); o.data.materials.append(GLUT)
    return knoten(name, obs)


def buendel(pts, n, r, mats, saat=1, schlag=.35):
    """Kabelbündel, leicht verdrillt."""
    rn = random.Random(saat); s = []; pts = [Vector(p) for p in pts]
    for k in range(n):
        a0 = 2 * pi * k / n + rn.uniform(-.3, .3); w = r * (1.15 if n > 2 else .9) * (0 if n == 1 else 1) * (1 + .55 * (n > 4)); pp = []
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); u = d.orthogonal().normalized(); v = d.cross(u); a = a0 + i * schlag; pp.append(p + (u * cos(a) + v * sin(a)) * w + Vector([rn.uniform(-1, 1) * r * .4 for _ in range(3)]))
        s.append(tube('kb', pp, r * rn.uniform(.8, 1.1), mats[k % len(mats)], 6))
    return s


def schelle(p, rot, w, d, mat=None): return [platte('sch', w, d, .02, min(w, d) * .3, p, rot, mat or DU, .003), ]


K, G = {}, {}
# ---------------------------------------------------------------- Oberarm: vorn sieht man nur die obere Hälfte
s = [zyl('kern', .075, L1 - .3, (0, 0, L1 / 2), mat=GU, b=.01, seg=40)]
for q in (-1, 1):
    b = prisma('ho', huelle((0, .1, .11), (0, L1, .125)), .036, (q * .152, 0, 0), QX, PA, 0)
    for z, h, w in ((.45, .26, .085), (.85, .3, .088), (1.28, .3, .09), (1.7, .26, .094)): schneiden(b, prisma('t', umriss(w * 1.25, h, .035, 6), .12, (q * .152, 0, z), QX, b=0))
    bevel(b, .007, 3, 38); s.append(b); s += [schraube((q * .171, y, z), (0, q * R90, 0), .0105, BL) for z in (.65, 1.065, 1.49, 1.9) for y in (-.062, .062)]
    s += gelenkkappe(.168, .118, q, (0, 0, L1), .045)
s += [box('quer', (.27, .05, .05), (0, 0, z), mat=GU, b=.01) for z in (.65, 1.065, 1.49)]
s += zylinder((-.07, -.085, .5), (-.07, -.1, 1.95), .042, schlauch=[(-.12, -.15, .7), (-.1, -.17, 1.1), (-.05, -.16, 1.5)]) + zylinder((.07, -.085, .7), (.07, -.1, 1.98), .034, PA) + zylinder((0, .1, .5), (0, .105, 1.9), .05)
s.append(panzer([(.55, .19, .15, .0), (.9, .205, .175, -.005), (1.4, .2, .17, -.004), (1.78, .182, .15, 0)], .014, PA, [box('f1', (.2, .3, .5), (0, -.2, 1.0), b=0), platte('f2', .16, .34, .3, .05, (0, -.18, 1.52), (R90, 0, 0), b=0), box('f3', (.24, .4, .9), (0, .26, 1.2), b=0), box('sp', (.6, .6, .008), (0, 0, 1.31), b=0)] + [platte('f5', .29, .014, .06, .006, (q * .2, 0, 1.1), (0, R90, 0), b=0) for q in (-1, 1)] + [platte('f4', .03, .2, .8, .014, (0, y, z), (0, R90, 0), b=0) for y in (-.06, 0, .06) for z in (.78, 1.58)]))
s += buendel([(.06, .15, .3), (.08, .17, .8), (.07, .175, 1.3), (.05, .165, 1.8), (.05, .19, 2.05), (.045, .2, 2.2)], 5, .0115, KA, 3)
s += [platte('ks', .1, .06, .03, .02, (.07, .17, z), mat=DU, b=.004) for z in (.62, 1.05, 1.48, 1.86)]
K['oberarm'] = knoten('oberarm', s)
G['oberarm'] = glut('oberarm_glut', [platte('g', .28, .009, .006, .003, (q * .193, 0, 1.1), (0, R90, 0), b=0) for q in (-1, 1)])

# ---------------------------------------------------------------- Unterarm
s = []
for q in (-1, 1):     # Ellenbogengabel
    b = prisma('ga', huelle((0, 0, .13), (0, .26, .085)), .038, (q * .118, 0, 0), QX, PA, 0); schneiden(b, prisma('t', umriss(.07, .1, .03, 6), .12, (q * .118, 0, .19), QX, b=0)); bevel(b, .007, 3, 38); s.append(b); s += [zyl('lr', .112, .012, (q * .096, 0, 0), AX, BL, .003, 56, .06), zyl('lr2', .135, .008, (q * .1405, 0, 0), AX, MS, .002, 64, .1)] + ring_schrauben(10, .118, .143, .0085, 'x', q)
s += [zyl('achse', .062, .25, (0, 0, 0), AX, BL, .005, 40), lathe('hals', [(0, .1), (.085, .1), (.1, .13), (.1, .17), (.075, .2), (.068, .26), (.068, .8), (.075, .84), (0, .84)], 48, GU)]
for i in range(15): s.append(lathe('rp', [(.066, 0), (.0775, .004), (.0775, .014), (.066, .018)], 48, DU, (0, 0, .29 + i * .033)))       # gerippter Kern
# Muskelzylinder rund um den Kern
for i, (a, r, ln) in enumerate(((-90, .026, .78), (-38, .023, .8), (-142, .023, .8), (28, .021, .76), (152, .021, .76), (90, .028, .78))):
    a = math.radians(a); s += zylinder(polar(.107, a, .2 + .02 * (i % 2)), polar(.083, a, ln + .02), r, PA if i % 2 else DU, KU if i in (1, 2) else BL, .56, True)
# Panzer: vorn und hinten offen, dazwischen Rippen und Fugen
prof = [(.2, .142, .122, 0), (.3, .166, .15, -.004), (.42, .17, .156, -.006), (.58, .155, .14, -.004), (.74, .13, .118, 0), (.83, .117, .106, 0)]
wz = [platte('w1', .13, .36, .3, .045, (0, -.17, .5), (R90, 0, 0), b=0), platte('w2', .1, .2, .3, .04, (0, .17, .4), (R90, 0, 0), b=0), box('n1', (.5, .5, .006), (0, 0, .645), b=0), box('n2', (.006, .2, .3), (0, .13, .72), b=0)]
for q in (-1, 1): wz += [platte('w3', .036, .15, .2, .017, (q * .17, y, .4), (0, R90, 0), b=0) for y in ()] + [platte('w4', .1, .02, .2, .009, (q * .16, .035, z), (0, R90, 0), b=0) for z in (.34, .38, .42, .46, .5)] + [platte('w5', .2, .012, .1, .005, (q * .175, -.055, .43), (0, R90, 0), b=0)]
s.append(panzer(prof, .011, PA, wz, .0035))
s.append(panzer([(.655, .128, .117, 0), (.74, .1135, .103, 0), (.79, .106, .096, 0)], .01, DU, [platte('w', .05, .08, .3, .015, (0, -.1, .73), (R90, 0, 0), b=0)], .003))
for q in (-1, 1): s += [schraube(polar(1, 0) * 0 + Vector((q * x, y, z)), (0, q * R90, 0), .0085, BL) for x, y, z in ((.158, -.02, .27), (.1665, -.02, .56), (.1385, .0, .69))]
s += [platte('dt', .105, .07, .009, .012, (0, -.152, .285), (R90 - .16, 0, 0), DU, .003), text('HAND NR. 2', .0195, .0018, (0, -.1578, .286), (R90 - .16, 0, 0), GR, 'breit')] + [schraube((x, -.156, z), (R90 - .16, 0, 0), .0045, BL) for x in (-.044, .044) for z in (.262, .31)]
s += buendel([(.05, .19, -.12), (.075, .2, .02), (.085, .175, .16), (.065, .165, .3), (.02, .115, .5), (.02, .1, .7), (.02, .085, .86)], 5, .0105, KA, 5) + buendel([(-.045, .2, -.1), (-.075, .2, .05), (-.08, .17, .2), (-.04, .14, .36)], 3, .009, [GM, KA[1]], 8)
s += [lathe('lg', [(.06, .82), (.104, .82), (.108, .826), (.108, .85), (.098, .858), (.098, .9), (.106, .908), (.106, .94), (.1, .947), (.06, .947)], 72, PA)] + [box('rn', (.012, .007, .03), polar(.1, 2 * pi * i / 36, .879), (0, 0, 2 * pi * i / 36), BL, .0015, 1) for i in range(36)] + ring_schrauben(12, .084, .946, .006)
K['unterarm'] = knoten('unterarm', s)
G['unterarm'] = glut('unterarm_glut', [platte('g', .18, .008, .006, .003, (q * .1495, -.055, .43), (0, R90 + q * .03, 0), b=0) for q in (-1, 1)] + [lathe('g', [(.0985, .8605), (.1025, .8615), (.1025, .8655), (.0985, .8665)], 72)])

# ---------------------------------------------------------------- Rolle: dreht sich um die Unterarmachse, vorn das Handgelenk
s = [lathe('fl', [(0, 0), (.094, 0), (.1, .005), (.1, .03), (.092, .04), (.086, .046), (.086, .06), (0, .06)], 72, DU), lathe('ke', [(0, .05), (.044, .05), (.044, .5), (0, .5)], 40, GU)] + ring_schrauben(10, .092, .036, .0055)
s += [lathe('rp', [(.043, 0), (.0515, .003), (.0515, .011), (.043, .014)], 40, GM, (0, 0, .3 + i * .0205)) for i in range(9)]
wz = [platte('w', .05, .17, .3, .02, (0, -.09, .17), (R90, 0, 0), b=0)] + [platte('w2', .03, .13, .3, .013, (0, .09, .16), (R90, 0, 0), b=0)] + [platte('w3', .014, .12, .3, .006, (q * .09, y, .17), (R90, 0, R90), b=0) for q in (-1, 1) for y in (-.022, .022)]
s.append(panzer([(.062, .094, .09, 0), (.12, .0955, .088, 0), (.2, .087, .079, 0), (.285, .074, .068, 0)], .009, PA, wz, .003))
for i in range(5):     # Zugstangen für die Finger
    a = math.radians(-90 + (i - 2) * 38 + 180); s += zylinder(polar(.062, a, .09), polar(.05, a, .515), .0098, BL if i % 2 else DU, KU, .5, False); s.append(zyl('mu', .0085, .016, polar(.0515, a, .49), mat=MS, b=.001, seg=6))
s += [lathe('sp', [(.045, .295), (.07, .295), (.0735, .3), (.0735, .312), (.07, .317), (.045, .317)], 56, BL), lathe('sp2', [(.04, .49), (.062, .49), (.066, .495), (.066, .512), (.06, .52), (.04, .52)], 56, DU)]
s += buendel([(-.02, -.062, .06), (-.02, -.071, .16), (-.016, -.066, .3), (-.014, -.064, .42), (-.01, -.07, .53), (-.006, -.058, .64)], 4, .0056, KA, 11, .3)
for q in (-1, 1):
    b = prisma('ga', huelle((0, .6, .053), (0, .5, .05)), .02, (q * .071, 0, 0), QX, PA, .004, 3); s.append(b); s += [zyl('gd', .046, .01, (q * .085, 0, .6), AX, DU, .002, 48), zyl('gd2', .032, .008, (q * .092, 0, .6), AX, BL, .002, 40), schraube((q * .095, 0, .6), (0, q * R90, 0), .013, GU)] + ring_schrauben(6, .039, .089, .0042, 'x', q, mitte=(0, 0, .6))
s.append(box('qu', (.15, .085, .035), (0, 0, .515), mat=GU, b=.012)); K['rolle'] = knoten('rolle', s)
G['rolle'] = glut('rolle_glut', [lathe('g', [(.0715, .3005), (.0752, .3025), (.0752, .3095), (.0715, .3115)], 72)] + [platte('g', .007, .106, .005, .002, (q * .0785, y, .17), (R90, 0, R90), b=0) for q in (-1, 1) for y in (-.022, .022)])

# ---------------------------------------------------------------- Kreuzgelenk
s = [zyl('w', .047, .118, (0, 0, 0), AX, BL, .005, 48), zyl('w1', .05, .03, (0, 0, 0), AX, MS, .004, 48), box('w2', (.092, .074, .06), (0, 0, .04), mat=GU, b=.013), lathe('w3', [(0, .06), (.05, .06), (.058, .066), (.058, .086), (.052, .092), (.052, .1), (.062, .104), (.062, .124), (0, .124)], 56, PA)] + ring_schrauben(8, .052, .123, .0048)
s += [tube('sn', [(x, y, -.05), (x * 1.05, y * 1.25, .01), (x, y * 1.1, .07), (x * .9, y * .8, .12)], .0032, KU, 6) for x in (-.03, -.01, .01, .03) for y in (.05,)]
K['gelenk'] = knoten('gelenk', s)

# ---------------------------------------------------------------- Hand
s = [zyl('h', .058, .03, (0, 0, .016), mat=DU, b=.004, seg=56), lathe('h2', [(.05, .028), (.064, .03), (.066, .034), (.066, .044), (.06, .048), (.045, .05)], 56, BL)]
aussen = [(-.062, .042), (.066, .042), (.112, .086), (.13, .17), (.136, .255), (.128, .282), (.06, .305), (-.04, .312), (-.12, .296), (-.137, .262), (-.13, .16), (-.1, .085)]
k = prisma('hk', aussen, .03, (0, 0, 0), (R90, 0, 0), GU, 0); [schneiden(k, platte('au', .017, .13, .1, .007, (x, 0, .2), (R90, 0, a), b=0)) for x, a in ((-.068, 0), (0, 0), (.068, 0))]; bevel(k, .007, 3, 25); s.append(k)
def strahl(x0, z0, x1, z1, mat, b0=.03, b1=.05, y=.016, h0=.02, h1=.027):
    """Mittelhandknochen: läuft vom Handgelenk zum Knöchel, oben gewölbt mit Mittelgrat."""
    rs = []; d = Vector((x1 - x0, 0, z1 - z0)); q = Vector((d.z, 0, -d.x)).normalized()
    for i in range(15):
        u = i / 14; f = .5 - .5 * cos(pi * u); b = (b0 + (b1 - b0) * f) / 2 * (1 - .1 * sin(pi * u)); h = h0 + (h1 - h0) * f + .006 * sin(pi * u); m = Vector((x0, 0, z0)) + d * u; pr = [(-1, 0), (-1, .5), (-.72, .86), (-.3, 1.0), (.3, 1.0), (.72, .86), (1, .5), (1, 0)]; rs.append([tuple(m + q * (a * b) + Vector((0, y + c * h, 0))) for a, c in pr])
    k = loft('mh', rs, mat, smooth=28); bevel(k, .0026, 3, 30); return k
for i, (x, z) in enumerate(FX):
    x0 = x * .62; s.append(strahl(x0, .118, x, z - .024, PA)); s += [zyl('kn', .0262, .043, (x, 0, z), AX, GU, .003, 36), zyl('kn1', .0275, .008, (x, 0, z), AX, BL, .0015, 36), box('kb', (.044, .036, .03), (x, .0, z - .03), mat=DU, b=.006)]
    s += [tube('sh', [(x * .98, .05, z - .012), (x * .92, .053, z - .05), (x * .8 , .051, .19), (x0 * .9, .046, .12), (x0 * .55, .043, .055)], .0032, BL, 6), box('sf', (.014, .008, .016), (x * .955, .0505, z - .038), (0, x * .8, 0), MS, .0025, 2)]
    s += [schraube((x * .97 + q * .0165, .0405, z - .052), (-R90, 0, 0), .0042, BL) for q in (-1, 1)]
# Handrücken: aufgeschraubte Platte über der Handwurzel
rp = [(-.052, .055), (.056, .055), (.09, .09), (.1, .135), (.088, .172), (.03, .186), (-.03, .188), (-.088, .176), (-.1, .138), (-.086, .088)]
k = prisma('rp', rp, .016, (0, .052, 0), (R90, 0, 0), PA, 0); [schneiden(k, platte('sl', .008, .05, .1, .0038, (-.045 + i * .03, .052, .15), (R90, 0, 0), b=0)) for i in range(4)]; bevel(k, .0045, 3, 25); s.append(k)
s += [schraube((x, .0595, z), (-R90, 0, 0), .0062, BL) for x, z in ((-.074, .16), (.076, .156), (-.062, .082), (.066, .082))] + [text('02', .036, .0022, (.0, .0608, .096), (R90, 0, pi), GR, 'breit')]
s += [platte('sk', .02, .13, .022, .008, (q * .1325, 0, .195), (R90, 0, -q * .06), DU, .004) for q in (-1, 1)] + [schraube((q * .1415, 0, z), (0, q * R90, 0), .0058, BL) for q in (-1, 1) for z in (.15, .235)]
# Handfläche: genarbte Polster
def polster(w, d, h, loc, rot=0, r=.018, e=(R90, 0, 0)):
    rs = []
    for u, f in ((0, 1), (.45, 1.0), (.75, .93), (.93, .8), (1, .62)): rs.append([(x * f, y * f, h * u) for x, y in umriss(w, d, r, 6)])
    k = loft('po', rs, GM, smooth=60); k.rotation_euler = (R90, 0, 0); apply_tf(k); k.location = loc; k.rotation_euler = (0, rot, 0); return k
s += [polster(.058, .034, .017, (x, -.013, z - .044), 0, .014) for x, z in FX] + [polster(.066, .125, .024, (-.082, -.013, .155), .1, .026), polster(.07, .11, .03, (.07, -.013, .13), -.32, .03), polster(.1, .032, .015, (.0, -.013, .073), 0, .014)]
s += [lathe('pr', [(.012, .0), (.034, .0), (.036, .002), (.036, .008), (.033, .01), (.02, .01), (.018, .006), (.012, .006)], 48, DU, (-.008, -.012, .185), (R90, 0, 0)), zyl('pk', .012, .006, (-.008, -.017, .185), (R90, 0, 0), GU, .001, 24)]
DW = (.112, -.018, .112)     # Daumenwurzel
s += [zyl('dw', .032, .062, (DW[0] - .014, DW[1] + .002, DW[2]), (0, math.radians(50), 0), PA, .005, 40), zyl('dw2', .034, .008, (DW[0] - .004, DW[1] + .0, DW[2] + .0085), (0, math.radians(50), 0), BL, .001, 40)] + zylinder((.045, -.03, .068), (.1, -.03, .1), .009, DU, BL, .5, False)
K['hand'] = knoten('hand', s)
gl = [lathe('g', [(.0215, .0085), (.0285, .0085), (.0285, .0105), (.0215, .0105)], 48, None, (-.008, -.012, .185), (R90, 0, 0)), lathe('g', [(.0655, .0365), (.0675, .037), (.0675, .041), (.0655, .0415)], 56)]
for i, (x, z) in enumerate(FX):
    if i < 3: xa, xb = (x + FX[i + 1][0]) / 2, (x + FX[i + 1][0]) / 2 * .72; zb = (z + FX[i + 1][1]) / 2 - .04; gl.append(tube('g', [(xa, .0165, zb), (xa * .86 + xb * .14, .0165, .25), (xb, .0165, .2)], .0035, None, 4))
G['hand'] = glut('hand_glut', gl)


def glied(nr, l, b, t, letzter=False):
    """Fingerglied: Gelenktrommel mit Kappen, gefräste Wangen, Zugstange, Panzer auf dem Rücken, Polster innen."""
    s = []; r = t * .5; e = l - (.014 if letzter else 0)
    for q in (-1, 1):
        w = prisma('wa', huelle((0, 0, r * .96), (0, e, r * (.55 if letzter else .84)), n=28), .0075, (q * (b / 2 - .00375), 0, 0), QX, DU, 0); ln = l * (.3 if letzter else .42)
        schneiden(w, prisma('ta', umriss(t * .3, ln, t * .13, 5), .03, (q * b / 2, -t * .02, l * .5), QX, b=0)); bevel(w, .0016, 2, 38); s.append(w)
        s += [zyl('ka', r * .82, .004, (q * (b / 2 + .0012), 0, 0), AX, BL, .001, 36), zyl('kb', r * .46, .006, (q * (b / 2 + .0024), 0, 0), AX, PA, .0012, 28), zyl('kc', r * .2, .0075, (q * (b / 2 + .0028), 0, 0), AX, MS, .0006, 6)]
    s += [zyl('tr', r * .93, b * .5, (0, 0, 0), AX, GU, .002, 36), zyl('tr1', r * .98, b * .12, (0, 0, 0), AX, BL, .001, 36), box('ke', (b * .52, t * .46, l * .62), (0, -t * .02, l * .5), mat=GU, b=.003, seg=2)]
    s += [zyl('zs', .0042, l * .7, (x, t * .2, l * .48), mat=KU if x > 0 else BL, b=.0006, seg=12) for x in (-b * .17, b * .17)]
    z0, z1 = l * .19, l * (.985 if letzter else .83); rs = []
    for i in range(11):    # Rückenpanzer mit Grat, am Ansatz höher
        u = i / 10; z = z0 + (z1 - z0) * u; f = (1 - .1 * u) if not letzter else 1 - .12 * u - .62 * max(0, u - .55) ** 1.5; hh = t * (.46 - .1 * u + .05 * sin(pi * u)) - (.011 * u * u if letzter else 0); w = b * .5 * f; y0 = t * .16
        rs.append([(-w, y0, z), (-w, y0 + hh * .42, z), (-w * .74, y0 + hh * .86, z), (-w * .26, y0 + hh, z), (w * .26, y0 + hh, z), (w * .74, y0 + hh * .86, z), (w, y0 + hh * .42, z), (w, y0, z)])
    k = loft('rp', rs, PA, smooth=26)
    if not letzter: schneiden(k, box('sp', (b * 1.2, t * .1, .0028), (0, t * .56, z0 + (z1 - z0) * .24), b=0), platte('nu', .0062, l * .34, .012, .003, (0, t * .62, l * .56), (R90, 0, 0), b=0))
    bevel(k, .0017, 3, 24); s.append(k); s += [schraube((q * b * .27, t * .16 + t * .43, z0 + (z1 - z0) * (.11 if not letzter else .2)), (-R90, 0, 0), .0032, BL) for q in (-1, 1)]
    if letzter:            # Kuppe mit Rillen
        rs = []
        for i in range(17):
            u = i / 16; z = l * .16 + (l * 1.045 - l * .16) * u; f = math.sqrt(max(.015, 1 - max(0, (u - .52) / .48) ** 2.2)) * (.8 + .2 * min(1, u * 4)); ri = .0011 * (1 if i % 2 else -1) * (.25 < u < .9); rs.append([(x * f, (y - (ri if y < 0 else 0)) * f - t * .2, z) for x, y in oval(b * .41, t * .4, 2.7, 32)])
        s.append(loft('ku', rs, GM, smooth=70))
    else:
        for z, h in ((.33, .22), (.6, .26)): s.append(polster(b * .74, l * h, .012, (0, -t * .3, l * (z + .02)), 0, .008))
    if nr == 1: s += [tube('se', [(0, t * .5, -.012), (0, t * .66, .006), (0, t * .6, l * .2)], .0032, BL, 6), box('kl', (b * .5, t * .3, .014), (0, t * .32, l * .1), mat=GU, b=.003, seg=2)]
    gl = [lathe('g', [(r * .62, .0), (r * .74, .0), (r * .74, .0012), (r * .62, .0012)], 40, None, (q * (b / 2 + .0032), 0, 0), (0, q * R90, 0)) for q in (-1, 1)]
    if not letzter: gl.append(platte('g', .0046, l * .31, .003, .002, (0, t * .575, l * .56), (R90, 0, 0), b=0))
    G[f'glied_{nr}'] = glut(f'glied_{nr}_glut', gl); return knoten(f'glied_{nr}', s)


for i, (l, b, t) in enumerate(((FL[0], .058, .05), (FL[1], .054, .046), (FL[2], .05, .042))): K[f'glied_{i + 1}'] = glied(i + 1, l, b, t, i == 2)
for n, o in K.items(): print('TEIL', n, sum(len(p.vertices) - 2 for p in o.data.polygons), 'Glut', sum(len(p.vertices) - 2 for p in G[n].data.polygons) if n in G else 0)

if MODUS == 'vorschau':
    T, RX, RY, RZ = Matrix.Translation, *(lambda a, x=x: Matrix.Rotation(math.radians(a), 4, x) for x in 'XYZ'); nach = {}
    def setze(n, m):
        for o in (K[n], G.get(n)):
            if o: c = o.copy(); bpy.context.scene.collection.objects.link(c); c.matrix_world = m
    m = T((.35, .3, -1.85)) @ RY(-9) @ RX(4); setze('oberarm', m); m = m @ T((0, 0, L1)) @ RY(0) @ RX(-28); m = m @ RX(4); setze('unterarm', m); m = m @ T((0, 0, L2A)) @ RZ(float(os.environ.get('ROLL', 25))); setze('rolle', m); m = m @ T((0, 0, L2B)) @ RX(24); setze('gelenk', m); m = m @ T((0, 0, LH)) @ RZ(8); setze('hand', m); mh = m
    def finger(mm, kr):
        for i in range(3): mm = mm @ RX(kr[i]); setze(f'glied_{i + 1}', mm); mm = mm @ T((0, 0, FL[i]))
    for i, (x, z) in enumerate(FX): finger(m @ T((x, 0, z)) @ Matrix.Rotation(math.radians((i - 1.5) * 5), 4, 'Y'), (16 + i * 3, 26, 18))
    finger(m @ T(DW) @ Matrix.Rotation(math.radians(48), 4, 'Y') @ RZ(-55) @ T((0, 0, .03)), (8, 14, 12))
    for o in list(K.values()) + list(G.values()): o.hide_render = True
    bpy.context.view_layer.update(); hm = mh @ Vector((0, 0, .25)); el = m
    kams = dict(ganz=((.1, -7.2, .6), (0, 0, .55), 72), hand=(tuple(hm + Vector((-.5, -1.9, .3))), tuple(hm), 80), ruecken=(tuple(hm + Vector((.9, 1.7, .4))), tuple(hm + Vector((0, 0, -.05))), 80), arm=(tuple(mh @ Vector((0, 0, -.75)) + Vector((-1.2, -2.2, .1))), tuple(mh @ Vector((0, 0, -.8))), 70))
    n = os.environ.get('SICHT', 'ganz'); p, z, li = kams[n]; vorschau(os.path.join(OUT, 'arm_' + n), [(p, z)], (900, 900), li, 48, None, (0, 0, .6), warm=True)
else:
    obs = list(K.values())
    for i, o in enumerate(obs): o.location = (i * 3, 0, 0)
    bpy.context.view_layer.update(); W = dict(arm=(['oberarm', 'unterarm'], .4, 3072), hand=([n for n in K if n not in ('oberarm', 'unterarm')], .14, 3072))
    for n in ([WAS] if WAS else W): backen(n, [K[k] for k in W[n][0]], OUT, W[n][2], ao_einzeln=True, ao_weite=W[n][1], rand=.0025, extra=tuple(G.values()))
    for o in obs: o.location = (0, 0, 0)
    for n in ([WAS] if WAS else W): ausgeben(n, [K[k] for k in W[n][0]], OUT, [G[k] for k in W[n][0] if k in G])
print('FERTIG')
