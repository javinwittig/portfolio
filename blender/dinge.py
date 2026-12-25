"""Alles, was herunterfällt.  blender -b -P dinge.py -- <vorschau|backen> <zielordner> <name>
Vorn ist -Y. k_… sind Kollisionskörper, 'griff' ist die Lage der Hand am Gegenstand."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from werkzeug import *
from stoffe import *


# Dieselben Aufrufe wie im Werkzeugkasten, aber gealtert
def lack(name, farbe, dunkel=None, rough=.38, kratzer=.5, unter='#8f867a', korn=.05): return altlack(name, farbe, unter, rough, korn=.06 + korn)
def plast(name, farbe, dunkel=None, rough=.42, korn=.06): return altplast(name, farbe, rough=rough, korn=.06 + korn)
def alu(name='alu', farbe='#b9b1a6', dunkel=None, rough=.3, strich=None): return blank(name, farbe, rough)
def stahl(name='stahl'): return blank(name, '#8f877d', .3)
def gummi(name='gummi'): return schwarzgummi(name)


MODUS, OUT, NAME = argumente()[:3]
start(); BILD = os.path.join(HIER, 'bilder')
AX, QX = (0, R90, 0), (R90, 0, R90)
sin, cos, pi = math.sin, math.cos, math.pi


def griff(punkt, art='oben', neig=25, kontakt=(0, -.05, .2), dreh=0):
    """Der Arm kommt von unten. platte: Hand steht hinter einer Platte, Finger nach oben, Daumen vorn. teller: liegt auf der Handfläche, Finger zur Kamera. stab: Handfläche nach rechts um einen senkrechten Stab."""
    p = math.radians(neig)
    if art == 'platte': x, z = Vector((1, 0, 0)), Vector((0, -sin(p), cos(p)))
    elif art == 'teller': x, z = Vector((-cos(p), -sin(p), 0)), Vector((sin(p), -cos(p), 0))
    else: x, z = Vector((0, -sin(p), cos(p))), Vector((0, -cos(p), -sin(p)))
    y = z.cross(x); r = Matrix((x, y, z)).transposed() @ Matrix.Rotation(math.radians(dreh), 3, 'Y')
    m = marker('griff', Vector(punkt) - r @ Vector(kontakt)); m.rotation_mode = 'QUATERNION'; m.rotation_quaternion = r.to_quaternion(); return m


def auflegen(ob, ziel, abstand=.0012, raster=.012, richtung='NEGATIVE_Z'):
    """Schmiegt eine flache Schrift an eine gewölbte Fläche."""
    apply_tf(ob, True); bm = bmesh.new(); bm.from_mesh(ob.data)
    for ax in (0, 1):
        lo, hi = min(v.co[ax] for v in bm.verts), max(v.co[ax] for v in bm.verts); n = int((hi - lo) / raster)
        for i in range(1, n + 1):
            no = [0, 0, 0]; no[ax] = 1; co = [0, 0, 0]; co[ax] = lo + i * raster; bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    bm.to_mesh(ob.data); bm.free(); z = max(v.co.z for v in ob.data.vertices)
    m = ob.modifiers.new('s', 'SHRINKWRAP'); m.target = ziel; m.wrap_method = 'PROJECT'; m.use_project_z = True; m.use_negative_direction = True; m.use_positive_direction = False; m.offset = abstand; apply_mods(ob)
    for p in ob.data.polygons: p.use_smooth = True
    return ob


def flach(s, groesse, mat, art='breit', loc=(0, 0, 0), rot=(0, 0, 0)):
    return text(s, groesse, 0, loc, rot, mat, art)


# ================================================================ Kajak
def kajak():
    L, W = .8, .135
    breite = lambda t: W * max(0, 1 - abs(t) ** 2.15) ** .82 + .004
    kiel = lambda t: -.052 + .075 * abs(t) ** 2.6
    deck = lambda t: .03 + .05 * math.exp(-((t - .02) / .3) ** 2) + .012 * (1 - abs(t)) + .02 * abs(t) ** 2.6
    ringe = []
    for i in range(61):
        t = -1 + 2 * i / 60; t = math.copysign(abs(t) ** .9, t); b, k, d = breite(t), kiel(t), deck(t); kante = k + (d - k) * .38; r = []
        for j in range(40):
            a = 2 * pi * j / 40; c, s = cos(a), sin(a); y = b * math.copysign(abs(c) ** .72, c)
            z = kante + (d - kante) * abs(s) ** 1.25 if s >= 0 else kante - (kante - k) * abs(s) ** .55
            r.append((t * L, y, z))
        ringe.append(r)
    m = M('rumpf'); c = m.sep(m.co); x, y, z = c[0], c[1], c[2]
    n = m.noise(m.map((1, 1, 1)), 3, 6, .6)
    # Lackierung: Babyblau, weiße Schrägstreifen, dunkelblaue Spitzen
    sch = m.math('MULTIPLY_ADD', y, .55, m.math('ABSOLUTE', x)); f = m.mix(m.math('MULTIPLY', m.step(n, .45, .8), .18), '#8fcdf2', '#79bbe6')
    f = m.mix(m.math('MULTIPLY', m.step(sch, .385, .3862), m.math('SUBTRACT', 1., m.step(sch, .425, .4262))), f, '#ffffff')
    f = m.mix(m.math('MULTIPLY', m.step(sch, .443, .4442), m.math('SUBTRACT', 1., m.step(sch, .458, .4592))), f, '#ffffff'); f = m.mix(m.step(sch, .64, .6412), f, '#16305e')
    naht = m.math('MULTIPLY', m.step(m.math('ABSOLUTE', m.math('SUBTRACT', z, m.math('MULTIPLY_ADD', m.math('POWER', m.math('ABSOLUTE', m.math('DIVIDE', x, L)), 2.6), .054, -.0065))), .0045, .003), 1.)
    kr = m.math('MULTIPLY', m.step(m.noise(m.map((5, 60, 60)), 1.7, 3, .55), .68, .7), m.math('SUBTRACT', 1., m.step(z, -.04, -.005))); f = m.mix(m.math('MULTIPLY', kr, .7), f, '#e9f3f8')
    f = m.mix(m.math('MULTIPLY', m.math('SUBTRACT', 1., naht), .55), f, '#5d86a0')
    algen = m.math('SUBTRACT', 1., m.step(m.math('ADD', z, m.math('MULTIPLY', m.math('SUBTRACT', m.noise(m.map((1, 1, 1)), 9, 7, .65), .5), .05)), -.045, -.008)); f = m.mix(m.math('MULTIPLY', algen, .5), f, '#6f6a4c')
    RUMPF = alt(m, f, .22, 0., kante='#dfe9ea', kante_metall=0., kante_rau=.5, abrieb=.6, kratzer=.8, schmutz=.75, staub=.2, korn=.03, fein=70, radius=.007)
    k = loft('rumpf', ringe, RUMPF, smooth=62)
    ov = lambda a, b, z, n=48, x0=0: [(x0 + a * cos(2 * pi * i / n), b * sin(2 * pi * i / n), z) for i in range(n)]
    loch = loft('loch', [ov(.115, .066, .2), ov(.115, .066, .06), ov(.118, .075, .02), ov(.11, .07, -.02), ov(.08, .05, -.034)]); schneiden(k, loch)
    carb = plast('carbon', '#1b1c1f', '#2c2e32', .3, .02); DU = plast('schaum', '#26282c', '#3a3d42', .85, .3)
    deckz = lambda x: deck(x / L)
    rand = [tube('su', [(p[0], p[1], .0) for p in ov(.12, .07, 0, 40)], .0075, carb, 10, True)]
    for o in rand:
        for v in o.data.vertices:
            t = v.co.x / L; b, ki, d = breite(t), kiel(t), deck(t); ka = ki + (d - ki) * .38; v.co.z += ka + (d - ka) * max(0, 1 - (abs(v.co.y) / b) ** (2 / .72)) ** .625 + .004
    s = [k] + rand + [box('sitz', (.09, .1, .02), (-.03, 0, -.018), mat=DU, b=.009), box('lehne', (.016, .09, .045), (-.085, 0, .01), (0, -.25, 0), DU, .007), box('knie', (.05, .13, .012), (.07, 0, .045), mat=DU, b=.005)]
    for q in (-1, 1): s.append(tube('gr', [(q * .735, 0, deckz(.735) - .002), (q * .755, 0, deckz(.755) + .022), (q * .775, 0, deckz(.775) - .001)], .004, carb))
    s.append(auflegen(flach('JAVIN', .07, altplast('w', '#f4efe4', rough=.35, kratzer=.8), loc=(-.265, 0, .3), rot=(0, 0, 0)), k))
    # Ausstattung: Halteschlaufen aus Seil, Schrauben am Süllrand, Sitzgurte, Schaumblöcke, Spritzwasserkante
    SEIL = altplast('seil', '#a8946f', rough=.9, korn=.6, fein=240)
    for q in (-1, 1): s += [tube('se', [(q * .72, -.02, deckz(.72) - .004), (q * .745, -.03, deckz(.75) + .012), (q * .79, 0, deckz(.78) + .02), (q * .745, .03, deckz(.75) + .012), (q * .72, .02, deckz(.72) - .004)], .0042, SEIL, 8), zyl('kn', .009, .014, (q * .72, 0, deckz(.72) + .004), (R90, 0, 0), SEIL, .003, 14), zyl('oe', .008, .004, (q * .72, 0, deckz(.72)), mat=alu('oese', '#a88f5c'), b=.001, seg=20)]
    for i in range(14):
        a = 2 * pi * i / 14; x, y = .131 * cos(a), .0805 * sin(a); t = x / L; b, ki, d = breite(t), kiel(t), deck(t); ka = ki + (d - ki) * .38; s.append(schraube((x, y, ka + (d - ka) * max(0, 1 - (abs(y) / b) ** (2 / .72)) ** .625 - .001), (0, 0, 0), .0038, stahl('sts')))
    s += [box('fuss', (.012, .075, .05), (.1, 0, -.012), (0, .3, 0), DU, .004), tube('g1', [(-.06, -.05, .022), (-.02, -.03, .008), (.03, -.045, .02), (.075, -.05, .035)], .004, gummi('gurt'), 8), tube('g2', [(-.06, .05, .022), (-.02, .03, .008), (.03, .045, .02), (.075, .05, .035)], .004, gummi('gurt'), 8), box('sch', (.014, .012, .006), (-.0, 0, .004), mat=plast('schnalle', '#26221f'), b=.002)]
    s.append(auflegen(flach('ULM', .034, altplast('w2', '#16305e', rough=.4, kratzer=.8), loc=(.545, -.0, .3), rot=(0, 0, 0)), k))
    # Paddel: Schaft und zwei verdrehte, gewölbte Blätter
    OR, ALU = altplast('blattfarbe', '#e6dcc9', '#8f867a', .3, abrieb=.6, kratzer=.9), alu()
    def blatt(q):
        rs = []; bl, bb = .165, .052
        for i in range(19):
            u = i / 18; w = bb * (sin(min(1, u * 1.5 + .12) * R90) ** .8) * (1 if u < .8 else math.sqrt(max(.03, 1 - ((u - .8) / .2) ** 2.4))); th = .0045 * (1 - .55 * u); zz = .02 * u ** 1.6 - .004
            r = []
            for j in range(20):
                a = 2 * pi * j / 20; yy = w * cos(a); r.append((u * bl, yy + .006 * u, zz + th * sin(a) + .35 * yy ** 2 / bb * .5))
            rs.append(r)
        b = loft('blatt', rs[:16], OR, smooth=60); b = join([b, loft('spitze', rs[15:], ALU, smooth=60)], 'blatt')
        b.rotation_euler = (0 if q > 0 else math.radians(60), 0, 0 if q > 0 else pi); b.location = (q * .27, 0, 0); return b
    pad = [zyl('schaft', .0095, .58, (0, 0, 0), AX, carb, .001, 20), blatt(1), blatt(-1)] + [zyl('tape', .0105, .05, (q * .13, 0, 0), AX, plast('tp', '#f4f3ef', rough=.6), .001, 20) for q in (-1, 1)]
    bpy.context.view_layer.update(); p = join([apply_tf(x, True) for x in pad], 'paddel'); p.rotation_euler = (0, math.radians(3.5), math.radians(10)); p.location = (.3, .0, .098)
    s += [p] + [tube('gurt', [(x, y0 + dy, z0) for dy, z0 in ((-.055, deckz(x) - .012), (-.02, .0965 + (x - .3) * -.06 + .012), (.012, .0965 + (x - .3) * -.06 + .013), (.05, deckz(x) - .012))], .004, DU, 8) for x, y0 in ((.44, .024), (.2, -.018))]
    o = knoten('kajak', s)
    koll('a', [(x, y, z) for x in (-.4, .4) for y in (-.12, .12) for z in (-.045, .055)]); koll('b', [(.4, -.12, -.03), (.4, .12, -.03), (.4, 0, .06), (.8, 0, .03), (.78, 0, .06)]); koll('c', [(-.4, -.12, -.03), (-.4, .12, -.03), (-.4, 0, .06), (-.8, 0, .03), (-.78, 0, .06)]); kbox('d', (.9, .03, .03), (.3, 0, .1), (0, .06, .17))
    griff((-.06, 0, -.05), 'teller', 6, (0, -.05, .31)); return [o], dict(gr=2048, kam=[((-.9, -1.7, 1.1), (0, 0, 0)), ((.5, -.8, .55), (.15, 0, 0))])


# ================================================================ SAP
def sap():
    polys = json.load(open(os.path.join(BILD, 'sap.json'))); f = .95 / 412.38; H = 204 * f
    pt = lambda p: (p[0] * f - .475, H / 2 - p[1] * f)
    m = M('blau'); y = m.sep(m.co)[2]; g = m.math('DIVIDE', m.math('ADD', y, H / 2), H); nd = m.ramp(g, [(0, '#0062ad'), (.45, '#007fc4'), (.8, '#009ad9'), (1, '#00b1eb')])
    BL = alt(m, nd, .2, 0., kante='#5a4a3c', abrieb=.75, kratzer=.45, schmutz=.6, staub=.16, rost=.7, korn=.05, fein=36, kante_rau=.55, radius=.008); WE = altplast('we', '#f3ede1', '#6a5a4a', .22, abrieb=.5, kratzer=.5, schmutz=.7, staub=.14, rost=.35, korn=.04, fein=36)
    q = [(-.475, H / 2), (-.475, -H / 2), (-.475 + 208.413 * f, -H / 2), (.475, H / 2)]
    b = prisma('koerper', q, .115, rot=(R90, 0, 0), mat=BL, b=0); bevel(b, .014, 5, 20); s = [b, ]
    for seite in (1, -1):
        cu = bpy.data.curves.new('sap', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = .009; cu.bevel_depth = .003; cu.bevel_resolution = 3
        for p in polys:
            p = [a for i, a in enumerate(p) if i == 0 or math.dist(a, p[i - 1]) > .02]
            if math.dist(p[0], p[-1]) < .02: p = p[:-1]
            sp = cu.splines.new('POLY'); sp.points.add(len(p) - 1); sp.use_cyclic_u = True
            for a, c in zip(sp.points, p): a.co = (*pt(c), 0, 1)
        o = bpy.data.objects.new('l', cu); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
        o = bpy.data.objects.new('l', me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(WE)
        for p in me.polygons: p.use_smooth = True
        me.set_sharp_from_angle(angle=.6)
        if seite > 0: o.location, o.rotation_euler = (0, -.063, 0), (R90, 0, 0)
        else: o.location, o.rotation_euler, o.scale = (0, .063, 0), (R90, 0, pi), (.0001, .0001, .0001)
        if seite > 0: s.append(o)
        else: bpy.data.objects.remove(o)
    s += [schraube((x, .0575, z), (-R90, 0, 0), .016, stahl('st%d' % i)) for i, (x, z) in enumerate(((-.42, .18), (-.42, -.18), (.36, .18), (-.03, -.18)))] + [platte('rs', .3, .13, .008, .02, (-.2, .06, 0), (-R90, 0, 0), alu(), .003), text('1. PLATZ', .046, .002, (-.2, .0645, 0), (R90, 0, pi), plast('gv', '#23292e', rough=.5), 'breit')]
    ST2 = guss('rahmen')      # Rückseite: angeschweißte Streben, vorn versenkte Schrauben in den Ecken
    s += [box('st', (.62, .022, .03), (-.16, .066, z), mat=ST2, b=.004) for z in (.13, -.14)] + [box('st2', (.03, .022, .3), (x, .07, 0), mat=ST2, b=.004) for x in (-.4, .02)] + [zyl('nh', .005, .3, (x + q * .016, .062, 0), mat=ST2, b=0, seg=8) for x in (-.4, .02) for q in (-1, 1)]
    s += [schraube((x, -.0565, z), (R90, 0, 0), .0085, stahl('sv')) for x, z in ((-.452, .213), (-.452, -.213), (.405, .213), (-.02, -.213))]
    s += [prisma('rd', [(a, b_) for a, b_ in ((-.476, H / 2 + .001), (.4775, H / 2 + .001), (.471, H / 2 - .0055), (-.4705, H / 2 - .0055))], .121, rot=(R90, 0, 0), mat=ST2, b=.0012, seg=1), prisma('rd2', [(-.477, H / 2), (-.4712, H / 2), (-.4712, -H / 2), (-.477, -H / 2)], .121, rot=(R90, 0, 0), mat=ST2, b=.0012, seg=1)]
    o = knoten('sap', s); koll('a', [(x, y, z) for x, z in q for y in (-.07, .06)]); griff((-.2, .078, -H / 2), 'platte', 4, (0, -.052, .235)); return [o], dict(gr=1024, kam=[((-.5, -1.7, .5), (0, 0, 0)), ((.9, 1.3, .5), (0, 0, 0))])


# ================================================================ EKG-Gerät
def ekg():
    WE, DU, GR = altlack('wei', '#d9cfb9', '#6f655a', .42, abrieb=.6, rost=.3), plast('dg', '#2c2b2a'), plast('gr', '#aaa292')
    k = platte('k', .66, .44, .25, .055, (0, 0, 0), (R90, 0, 0), WE, 0, rs=8); bevel(k, .028, 5, 50)
    schneiden(k, box('v', (.6, .03, .345), (0, -.128, .012), b=0)); schneiden(k, box('schacht', (.2, .06, .018), (-.17, -.115, -.183), b=0)); schneiden(k, box('v2', (.41, .06, .3), (-.088, -.115, .02), b=0)); bevel(k, .003, 2, 60); s = [k]
    fr = platte('fr', .595, .34, .02, .02, (0, -.112, .012), (R90, 0, 0), DU, .005); schneiden(fr, platte('fe', .374, .27, .05, .012, (-.088, -.12, .02), (R90, 0, 0), b=0)); bevel(fr, .003, 2, 60); s.append(fr)
    s.append(platte('hg', .4, .29, .01, .01, (-.088, -.104, .02), (R90, 0, 0), plast('sw', '#08090b', rough=.3), 0))
    # Bedienfeld
    s += [zyl('dr', .037, .028, (.2, -.135, .115), (R90, 0, 0), GR, .005, 48), zyl('dr2', .046, .006, (.2, -.124, .115), (R90, 0, 0), DU, .002, 48), box('ma', (.005, .006, .024), (.2, -.149, .13), mat=plast('or', '#b8452a'), b=.001, seg=1)]
    for i, c in enumerate(('#4f7a55', '#cfc6b3', '#cfc6b3', '#cfc6b3', '#cfc6b3', '#a83a2c')): s.append(platte('ta', .046, .026, .014, .008, (.172 + (i % 2) * .057, -.126, .038 - (i // 2) * .038), (R90, 0, 0), plast('t%d' % i, c, rough=.5), .003))
    hz = prisma('hz', [(.0165 * 16 * sin(a) ** 3 / 16, .0165 * (13 * cos(a) - 5 * cos(2 * a) - 2 * cos(3 * a) - cos(4 * a)) / 16) for a in (2 * pi * i / 40 for i in range(40))], .005, (.2, -.123, -.103), (R90, 0, 0), plast('ro', '#a83a2c'), 0); s.append(hz)
    # Lüftungsschlitze, Gehäuseschrauben, Teilungsfuge, Seitengriffmulden, Rillen am Drehknopf, Kippschalter
    for q in (-1, 1): s += [box('lu', (.006, .012, .13), (q * .3285, -.02 + i * .024, .1), mat=DU, b=.002, seg=1) for i in range(6)] + [schraube((q * .331, y, z), (0, q * R90, 0), .009, stahl('gs')) for y in (-.085, .1) for z in (-.17, .185)]
    s += [loft('fg', [[(x * f, y, z * f) for x, z in umriss(.66, .44, .055, 8)] for f, y in ((.99, .036), (1.003, .036), (1.003, .042), (.99, .042))], DU, zu=False, smooth=30)] + [schraube((x, -.1175, z), (R90, 0, 0), .0062, stahl('gs')) for x in (-.284, .284) for z in (-.143, .166)]
    s += [box('kr', (.0035, .024, .006), (.2 + .0365 * cos(a), -.137, .115 + .0365 * sin(a)), (0, -a, 0), DU, .001, 1) for a in (2 * pi * i / 22 for i in range(22))] + [text(t_, .0125, .0012, (.2 + .058 * cos(a), -.1235, .115 + .058 * sin(a)), (R90, 0, 0), plast('wt3', '#c9bfab'), 'normal') for t_, a in (('0', 3.6), ('1', 2.5), ('2', R90), ('3', .64), ('4', -.45))]
    s += [zyl('ks', .012, .008, (.272, -.124, .065), (R90, 0, 0), stahl('gs'), .002, 6), zyl('kh', .0038, .026, (.272, -.139, .069), (R90 - .35, 0, 0), alu(), .0012, 12)]
    s += [text('EKG', .026, .002, (-.235, -.1235, -.1435), (R90, 0, 0), plast('wt', '#e9ecec'), 'breit'), text('25 mm/s', .017, .0015, (.048, -.1235, -.1435), (R90, 0, 0), plast('wt2', '#aeb6ba'), 'normal')]
    for q in (-1, 1): s += [box('fu', (.09, .2, .024), (q * .22, 0, -.227), mat=gummi(), b=.008), zyl('ge', .026, .03, (q * .24, 0, .222), AX, DU, .005, 32)]
    s += [tube('bg', [(-.24, 0, .222), (-.24, 0, .295), (-.215, 0, .33), (.215, 0, .33), (.24, 0, .295), (.24, 0, .222)], .012, DU, 12, smooth_path=False), zyl('gg', .02, .34, (0, 0, .33), AX, gummi('g2'), .006, 32)]
    for i in range(4): s += [zyl('bu', .015, .02, (.333, -.06 + i * .04, -.09), AX, plast('b%d' % i, ('#a8382c', '#c9a23a', '#4f7a55', '#1b1a19')[i], rough=.45), .003, 24)]
    s += [tube('ka', [(.345, -.06 + i * .04, -.09), (.4, -.06 + i * .04, -.1), (.405 - i * .012, -.03 + i * .02, -.19), (.39 + i * .008, .02 - i * .03, -.225)], .0055, plast('kk%d' % i, ('#a8382c', '#c9a23a', '#4f7a55', '#1b1a19')[i], rough=.5)) for i in range(4)]
    # Papierstreifen rollt aus dem Schacht
    rs = []
    for i in range(30):
        u = i / 29; a = u * 2.6; y, z = -.095 - .02 - .06 * sin(min(a, 1.4)) - u * .06, -.183 - .03 * (1 - cos(min(a, 1.4))) - .012 * u; rs.append([(-.17 + x, y, z + t) for x, t in ((-.09, .0008), (.09, .0008), (.09, -.0008), (-.09, -.0008))])
    pa = loft('pa', rs, None, smooth=60); uv = pa.data.uv_layers.new(name='Bild')
    for l in pa.data.loops: c = pa.data.vertices[l.vertex_index].co; uv.data[l.index].uv = (.02 + (-c.y - .1) * 2.4, (c.x + .26) / .18)
    pa.data.materials.append(bildmat('papier', os.path.join(BILD, 'ekg_papier.png'), .7, dreck=0)); s.append(pa)
    o = knoten('ekg', s)
    a = platte('an', .374, .27, .002, .012, (0, 0, 0), (R90, 0, 0), plast('an', '#0a2018'), 0); apply_tf(a, True); bild_uv(a, .374, .27, 'xz'); a['bild_uv'] = 1; a.location = (-.088, -.1115, .02); a.name = 'ekg_anzeige'
    kbox('a', (.66, .25, .46), (0, 0, -.005)); kbox('griff', (.46, .036, .036), (0, 0, .33)); griff((.09, 0, -.239), 'teller', 6, (0, -.05, .31)); return [o], dict(gr=2048, extra=[a], kam=[((-.7, -1.6, .55), (0, 0, 0)), ((.9, -1.2, .3), (0, 0, 0))])


# ================================================================ Planet
def planet_():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=.235); o = bpy.context.object; o.data.uv_layers[0].name = 'UVMap'
    for p in o.data.polygons: p.use_smooth = True
    m = M('welt'); v = m.map((1, 1, 1)); z = m.math('ABSOLUTE', m.math('DIVIDE', m.sep(m.co)[2], .235)); P = lambda a, b: m.math('MULTIPLY', a, b); V = lambda a, w: P(m.math('SUBTRACT', a, .5), w)
    def verzerrt(basis, s, w, saat=0.): q = m.n('VectorMath', operation='ADD'); m.link(basis, q.inputs[0]); c = m.n('CombineXYZ'); [m.link(V(m.noise(m.map((1, 1, 1), (saat + i * 3.1, i * 1.7, saat)), s, 6, .6), w), c.inputs[i]) for i in range(3)]; m.link(c.outputs[0], q.inputs[1]); return q.outputs[0]
    v1 = verzerrt(m.co, 5, .16); h = m.noise(v1, 5.4, 14, .58); fein = m.noise(v, 30, 10, .66); ader = m.math('ABSOLUTE', V(m.noise(verzerrt(m.co, 9, .07, 5.), 13, 8, .6), 2.)); grat = m.math('POWER', m.math('SUBTRACT', 1., ader), 6.)
    vo = m.n('TexVoronoi', feature='F1'); m.link(m.co, vo.inputs['Vector']); vo.inputs['Scale'].default_value = 13; dk = vo.outputs['Distance']; krater = m.math('SUBTRACT', m.math('MULTIPLY', m.math('SUBTRACT', m.step(dk, .16, .24), m.step(dk, .24, .36)), 1.), m.math('SUBTRACT', 1., m.step(dk, .05, .2))); krater = P(krater, m.step(m.noise(v, 4, 2, .5), .52, .6))
    land = m.step(h, .508, .516); hl = m.math('ADD', h, m.math('ADD', V(fein, .12), P(grat, .07)))
    meer = m.ramp(h, [(.3, '#0d1d26'), (.43, '#16353f'), (.49, '#2c5f62'), (.512, '#7d9c86')]); boden = m.ramp(hl, [(.5, '#b59a6c'), (.545, '#7f7446'), (.59, '#8a5c36'), (.65, '#5c3521'), (.7, '#8d7a66'), (.76, '#e6dccb')])
    c = m.mix(land, meer, boden); c = m.mix(P(P(grat, land), .35), c, '#2f1c10'); eis = m.step(m.math('ADD', z, m.math('ADD', V(fein, .16), V(h, .5))), .8, .845); c = m.mix(eis, c, '#e9e6dc')
    wv = m.n('Mapping'); m.link(verzerrt(m.co, 3.2, .3, 9.), wv.inputs[0]); wv.inputs['Scale'].default_value = (1, 1, 2.6); wo = m.noise(wv.outputs[0], 6.5, 14, .66, .9); wk = P(m.step(wo, .53, .72), .96)
    sv = m.n('VectorMath', operation='ADD'); m.link(wv.outputs[0], sv.inputs[0]); sv.inputs[1].default_value = (-.006, -.004, .016); schatten = m.step(m.noise(sv.outputs[0], 6.5, 14, .66, .9), .53, .72); c = m.mix(P(schatten, .55), c, '#1a1410', 'MULTIPLY'); c = m.mix(wk, c, '#f3ece0')
    rel = m.math('ADD', P(m.math('MAXIMUM', hl, .508), 1.5), m.math('ADD', P(P(krater, land), .05), P(wk, .2))); m.bump(rel, 1., .04)
    r = m.mix(land, (.2, .2, .2, 1), (.82, .82, .82, 1)); r = m.mix(m.math('MAXIMUM', wk, eis), r, (.75, .75, .75, 1)); o.data.materials.append(m.out(c, r)); o.name = o.data.name = 'planet'
    ob = koll('ball', [(x * .235, y * .235, z * .235) for x, y, z in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]); griff((0, 0, -.235), 'teller', 10, (0, -.05, .215)); return [o], dict(gr=(2048, 1024), uv=False, rand=.002, kam=[((-.3, -1.2, .4), (0, 0, 0))])


# ================================================================ Tischtennis
def schlaeger():
    HO = plywood('holz', None, 1, 5., .024, '#c79c66', '#6d4526'); ROT = altplast('rot', '#a52a20', '#c9705c', .42, abrieb=.5, kratzer=.35, staub=.55, schmutz=.6, korn=.12, fein=150)
    nm = M('sw'); nc = nm.sep(nm.co); no = lambda a: nm.math('SUBTRACT', nm.math('PINGPONG', nm.math('ADD', a, 5.), .0045), .00225); nr = nm.math('SQRT', nm.math('ADD', nm.math('POWER', no(nc[0]), 2.), nm.math('POWER', no(nc[2]), 2.))); SW = alt(nm, '#1f1d1c', .5, 0., kante='#4a443d', kante_metall=0., kante_rau=.7, abrieb=.4, staub=.5, hoehe=nm.math('MULTIPLY', nm.math('SUBTRACT', 1., nm.step(nr, .0011, .0017)), .5)); SCHW = plast('schwamm', '#f0c22e', '#d9a71c', .9, .3); BAND = plast('band', '#2b2724', rough=.7)
    def um(b, h0, n=56):
        p = []
        for i in range(n + 1):
            a = math.radians(-58 + 296 * i / n); p.append((b * cos(a), h0 + b * 1.04 * sin(a)))
        return p + [(-.03, -.14), (.03, -.14)]
    z0 = .1; s = [prisma('blatt', um(.17, z0), .016, rot=(R90, 0, 0), mat=HO, b=.003, seg=2, winkel=60)]
    bel = [p for p in um(.168, z0)[:-2]]; ka = -.045; bel = [p for p in bel if p[1] > ka]; bel = [(-.105, ka), (.105, ka)] + bel if False else bel
    for q, f in ((-1, ROT), (1, SW)): s += [prisma('sch', bel, .007, (0, q * .0115, 0), (R90, 0, 0), SCHW, .001, 1, 60), prisma('bel', bel, .004, (0, q * .0168, 0), (R90, 0, 0), f, .0018, 2, 60)]
    kr = [p for p in um(.1712, z0)[:-2]]; s.append(loft('band', [[(x * k, y, z0 + (z - z0) * k) for x, z in kr] for k, y in ((.985, -.0192), (1.004, -.0192), (1.004, .0192), (.985, .0192))], BAND, zu=False, zyklisch=False, smooth=30))
    gs = []
    for i in range(12):
        u = i / 11; z = -.045 - .2 * u; w = .056 + .012 * u ** 2 + .004 * math.exp(-(u / .12) ** 2); gs.append([(x, y, z) for x, y in umriss(w, .052 + .006 * u * u, .022, 6)])
    m = M('griffholz'); x = m.sep(m.co)[0]; col, f = grain(m, '#9a6635', '#5c3417', 2, 5.); st = m.step(m.math('ABSOLUTE', x), .012, .0125); c2 = m.mix(st, '#16305e', col); st2 = m.math('MULTIPLY', m.step(m.math('ABSOLUTE', x), .0085, .009), m.math('SUBTRACT', 1., st)); c2 = m.mix(st2, c2, '#e9d9b4'); k = loft('gr', gs, alt(m, c2, .42, 0., kante='#c9a06a', kante_metall=0., kante_rau=.5, abrieb=.8, kratzer=.6, schmutz=.8, staub=.2), smooth=50); bevel(k, .005, 3, 60); s.append(k)
    s += [zyl('ni', .0036, .003, (x, -.0268, z), (R90, 0, 0), alu('niete', '#a88f5c'), .001, 14) for x in (-.02, .02) for z in (-.06, -.225)]
    s += [zyl('li', .017, .004, (0, -.0275, -.085), (R90, 0, 0), alu(), .001, 32), text('TSV', .013, .001, (0, -.0296, -.085), (R90, 0, 0), plast('dd', '#16305e'), 'breit')]
    o = knoten('schlaeger', s); koll('a', [(x, y, z) for x, z in bel[::4] for y in (-.027, .027)]); kbox('griff', (.06, .054, .21), (0, 0, -.145)); griff((-.028, .0, -.185), 'stab', 12, (0, -.04, .285)); return [o], dict(gr=1024, kam=[((-.4, -1.2, .3), (0, 0, 0)), ((.7, -.5, .4), (0, 0, -.05))])


# ================================================================ Hubschrauber (gelötet)
def hubschrauber():
    mk = M('kupfer'); pt = mk.step(mk.noise(mk.map((1, 1, 1)), 26, 8, .7), .55, .68); CU = alt(mk, mk.mix(mk.math('MULTIPLY', pt, .7), '#a9613a', '#5d8574'), .36, 1., kante='#e0a47c', abrieb=.5, kratzer=.4, schmutz=.6, staub=.12, korn=.08); ZINN = blank('zinn', '#b9b3a9', .24); ST = stahl(); GELB = plast('ge', '#b98d3a'); SW = plast('sw', '#1b1c1f', '#2b2d31')
    m = M('platine'); c = m.sep(m.co); g = lambda a: m.math('PINGPONG', m.math('ADD', a, 5.), .0125); r = m.math('SQRT', m.math('ADD', m.math('POWER', m.math('SUBTRACT', .0125, g(c[0])), 2.), m.math('POWER', m.math('SUBTRACT', .0125, g(c[1])), 2.)))
    ring = m.math('SUBTRACT', 1., m.step(r, .0078, .0084)); lo = m.math('SUBTRACT', 1., m.step(r, .0036, .0042)); f = m.mix(ring, '#1d6b45', '#d9a45e'); f = m.mix(lo, f, '#0a0f0c'); PL = alt(m, m.mix(.35, f, '#3b3a22', 'MULTIPLY'), .42, m.math('SUBTRACT', ring, lo, clamp=True), kante='#a59a7c', kante_metall=0., abrieb=.4, staub=.3, hoehe=m.math('SUBTRACT', m.math('MULTIPLY', ring, .3), lo))
    s = []; dr = lambda p, r=.0055, sm=True, mt=CU: s.append(tube('dr', p, r, mt, 8, smooth_path=sm)); ku = lambda p, r=.011: s.append(lathe('ku', [(r * sin(a) * 1., -r * .85 * cos(a)) for a in (pi * i / 10 for i in range(11))], 20, ZINN, p))
    s.append(platte('pl', .36, .15, .008, .008, (0, 0, -.05), mat=PL, b=.0015))
    for y in (-.066, .066):     # Kabine aus Kupferdraht
        dr([(.17, y, -.046), (.2, y * .9, .0), (.17, y * .8, .075), (.09, y * .7, .115), (-.02, y * .7, .115), (-.12, y * .85, .06), (-.165, y, -.046)])
        for p in ((.17, y, -.044), (-.165, y, -.044), (.09, y * .7, .115), (-.02, y * .7, .115)): ku(p)
        dr([(.09, y * .7, .115), (.09, y * 1.05, .03), (.09, y, -.046)]); dr([(-.02, y * .7, .115), (-.02, y * 1.05, .03), (-.02, y, -.046)]); ku((.09, y, -.044)); ku((-.02, y, -.044))
        # Kufen
        dr([(.24, y * 1.6, -.135), (.2, y * 1.6, -.16), (-.18, y * 1.6, -.16)], .007)
        for x in (.1, -.1): dr([(x, y * .8, -.054), (x, y * 1.3, -.09), (x, y * 1.6, -.16)], .006); ku((x, y * 1.6, -.158), .012); ku((x, y * .8, -.056), .012)
    for x, z, w in ((.17, .075, .8), (.09, .115, .7), (-.02, .115, .7), (.2, .0, .9)): dr([(x, -.066 * w, z), (x, .066 * w, z)], .005, False)
    # Batterie, Motor, Bauteile
    s += [zyl('ba', .034, .15, (.035, 0, -.008), AX, altlack('bat', '#26221e', rost=.6), .005, 40), zyl('ba2', .0345, .05, (.085, 0, -.008), AX, altlack('bat2', '#a8702c', rost=.5), .003, 40), zyl('ba3', .012, .008, (.114, 0, -.008), AX, ST, .002, 24), box('mo', (.06, .056, .07), (-.075, 0, .0), mat=alu(), b=.012), zyl('mo2', .017, .014, (-.075, 0, .04), mat=GELB, b=.003)]
    s += [zyl('ma', .0075, .135, (-.0, 0, .175), mat=ST, b=.001, seg=20), zyl('ma2', .02, .02, (0, 0, .122), mat=GELB, b=.003, seg=32), zyl('el', .014, .03, (.14, .035, -.03), mat=plast('elko', '#23408c'), b=.003, seg=28), zyl('el2', .0125, .001, (.14, .035, -.0145), mat=ST, b=0, seg=24)]
    for i in range(3): s += [zyl('wi', .0065, .024, (-.12 + i * .02, -.05, -.036), (R90, 0, 0), plast('wid', '#d8c39a'), .002, 16)] + [zyl('wr', .0068, .003, (-.12 + i * .02, -.05 + k * .006, -.036), (R90, 0, 0), plast('wr%d%d' % (i, k), ('#c8201c', '#6b3a22', '#f08a1c')[(i + k) % 3]), 0, 16) for k in (-1, 0, 1)]
    dr([(-.1, .02, .0), (-.06, .045, .03), (-.0, .03, .06), (.03, .035, .03)], .004, mt=plast('ro', '#c8201c')); dr([(-.1, -.02, .0), (-.05, -.05, .02), (.0, -.045, -.01), (-.03, -.035, -.02)], .004, mt=SW)
    s += [lathe('led', [(0, .022), (.007, .0205), (.0105, .015), (.011, 0), (.0125, 0), (.0125, -.004), (0, -.004)], 24, plast('led', '#e2231a', '#b01510', .12, 0), (.183, 0, -.03), AX)]
    # Chip, Keramikkondensatoren, Leiterbahnen aus Draht, Batteriehalter, Schild
    s += [box('ic', (.052, .02, .012), (-.12, .03, -.038), mat=plast('ic', '#1a1918'), b=.002)] + [box('icb', (.004, .006, .014), (-.139 + i * .0125, .03 + q * .0125, -.043), mat=ZINN, b=0) for i in range(4) for q in (-1, 1)] + [zyl('kk', .009, .004, (.135, -.045, -.034), (R90, 0, .5), plast('kk', '#a8743a'), .0015, 20), zyl('kk2', .007, .004, (.152, -.03, -.035), (R90, 0, 1.2), plast('kk', '#a8743a'), .0015, 20)]
    for x in (-.034, .104): s.append(loft('hb', [[(x + d, .0375 * cos(a) * f, -.008 + .0375 * sin(a) * f) for a in (pi * (1.02 + .96 * i / 16) for i in range(17))] for d, f in ((-.006, 1), (-.006, 1.05), (.006, 1.05), (.006, 1))], alu('halter', '#9c948a'), zu=False, smooth=40, zyklisch=False))
    for i, (x0, y0, x1, y1) in enumerate(((-.12, .04, .1, .06), (-.05, -.058, .12, -.052), (.0, .062, .15, .02))): dr([(x0, y0, -.0555), ((x0 + x1) / 2, y0, -.0562), ((x0 + x1) / 2 + .02, y1, -.0562), (x1, y1, -.0555)], .0022); ku((x0, y0, -.055), .006); ku((x1, y1, -.055), .006)
    # Heckausleger: zwei Drähte mit Zickzack
    dr([(-.12, -.0561, .06), (-.12, .0561, .06)], .0055, False); [ku((-.12, y * .85, .06)) for y in (-.066, .066)]; dr([(-.12, 0, .06), (-.36, 0, .062), (-.56, 0, .075)], .0058); dr([(-.165, 0, -.046), (-.36, 0, .015), (-.56, 0, .06)], .0058); zz = [(-.165 - i * .042, 0, (.063 if i % 2 else -.043 + i * .0125)) for i in range(9)]; dr(zz, .0038, False)
    for i, p in enumerate(zz): ku(p, .0085)
    ku((-.12, 0, .06), .012); ku((-.165, 0, -.046), .012); s += [prisma('le', [(-.52, .06), (-.6, .165), (-.635, .165), (-.6, .06)], .006, rot=(R90, 0, 0), mat=PL, b=.001, seg=1), zyl('hm', .013, .03, (-.585, -.018, .075), (R90, 0, 0), GELB, .003, 24)]
    o = knoten('hubschrauber', s)
    r = [zyl('na', .024, .024, (0, 0, .245), mat=GELB, b=.004, seg=32), zyl('na2', .009, .04, (0, 0, .25), mat=ST, b=.002, seg=20)]; me = alu('messing', '#d8b25a', '#94702c', .28)
    for q in (0, pi): b = prisma('bl', [(.0, -.017), (.03, -.024), (.4, -.024), (.415, -.012), (.415, .018), (.4, .024), (.03, .02), (0, .017)], .0045, (0, 0, .247), (math.radians(7), 0, q), me, .001, 1); b.rotation_euler = (math.radians(7) * (1 if q == 0 else 1), 0, q); r.append(b); r.append(schraube((.055 * cos(q), 0, .25), (0, 0, 0), .007, ST))
    rot = knoten('rotor', r, (0, 0, .245)); h = [zyl('hn', .008, .014, (-.585, -.036, .075), (R90, 0, 0), ST, .002, 20)] + [box('hb', (.016, .003, .085), (-.585 + .042 * sin(a), -.038, .075 + .042 * cos(a)), (0, a, 0), me, .001, 1) for a in (0, pi)]; hr = knoten('heckrotor', h, (-.585, -.038, .075))
    kbox('a', (.38, .15, .2), (0, 0, .02)); kbox('b', (.42, .21, .03), (.02, 0, -.15)); kbox('c', (.42, .03, .08), (-.38, 0, .05)); kbox('d', (.05, .05, .13), (0, 0, .19)); griff((.0, 0, -.167), 'teller', 8, (0, -.05, .28)); return [o, rot, hr], dict(gr=2048, ao=.25, kam=[((.6, -1.2, .45), (-.1, 0, .03)), ((-.9, -.9, .5), (-.1, 0, .03))])


# ================================================================ Koffer: altes Leder, Messing, Riemen
def leder(name, farbe, dunkel, narbe=1., abrieb=.8):
    m = M(name); v = m.map((1, 1, 1)); vo = m.n('TexVoronoi', feature='DISTANCE_TO_EDGE'); q = m.n('VectorMath', operation='ADD'); m.link(m.co, q.inputs[0]); w = m.n('CombineXYZ'); [m.link(m.math('MULTIPLY', m.math('SUBTRACT', m.noise(m.map((1, 1, 1), (i * 3., 1, 2)), 40, 3, .5), .5), .016), w.inputs[i]) for i in range(3)]; m.link(w.outputs[0], q.inputs[1]); m.link(q.outputs[0], vo.inputs['Vector']); vo.inputs['Scale'].default_value = 175
    fu = m.math('SUBTRACT', 1., m.step(vo.outputs['Distance'], .0, .14)); n = m.noise(v, 6, 8, .66); c = m.mix(m.step(n, .35, .7), farbe, dunkel); c = m.mix(m.math('MULTIPLY', fu, .45), c, '#23130a'); fl = m.step(m.noise(v, 2.2, 7, .6), .55, .66); c = m.mix(m.math('MULTIPLY', fl, .35), c, '#2a180d', 'MULTIPLY')
    return alt(m, c, .46, 0., kante='#b98a58', kante_metall=0., kante_rau=.7, abrieb=abrieb, kratzer=.75, schmutz=.8, staub=.3, korn=.1, fein=90, radius=.012, hoehe=m.math('MULTIPLY', fu, -.42 * narbe))


def band(pts, breite, dick, mat, innen=(0, 0, 0), name='band', glatt=True):
    """Flacher Riemen entlang eines Wegs, die flache Seite zeigt vom Punkt innen weg."""
    pts = [Vector(p) for p in pts]; fe = []
    for i in range(len(pts) - 1) if glatt else ():
        a, b, c, d = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for k in range(6): u = k / 6; fe.append(.5 * ((2 * b) + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    fe = fe + pts[-1:] if glatt else pts; rs = []
    for i, p in enumerate(fe):
        t = (fe[min(i + 1, len(fe) - 1)] - fe[max(i - 1, 0)]).normalized(); n = p - Vector(innen); n = (n - t * n.dot(t)).normalized(); q = t.cross(n); rs.append([p + q * (a * breite / 2) + n * (b * dick) for a, b in ((-1, 0), (-1, .7), (-.86, 1), (0, 1.12), (.86, 1), (1, .7), (1, 0))])
    return loft(name, rs, mat, smooth=50)


def koffer():
    B, H, T = .8, .54, .115; LE, RI, FU = leder('leder', '#7a4824', '#54301a'), leder('riemen', '#4a2a16', '#2f1a0e', .7), plast('futter', '#7d6a4a', rough=.95); MS = alt(M('messing'), '#a3823f', .34, 1., kante='#e0c284', abrieb=.7, kratzer=.7, schmutz=.8, staub=.15, rost=0, korn=.08); GD = plast('dg', '#1c1512'); FA = altplast('faden', '#c9ad7d', rough=.9, schmutz=.5)
    def haelfte(q):
        k = platte('sch', B, H, T * 2, .075, (0, 0, 0), (R90, 0, 0), LE, 0, rs=12); bevel(k, .03, 6, 50); schneiden(k, box('halb', (2, .4, 2), (0, -q * .2, 0), b=0)); s = [k]
        rd = umriss(B, H, .075, 12); s.append(loft('wulst', [[(x * f, q * y, z * g) for x, z in rd] for f, g, y in ((.985, .98, .003), (1.009, 1.013, .003), (1.0125, 1.0185, .007), (1.0125, 1.0185, .014), (1.009, 1.013, .018), (.985, .98, .018))], RI, zu=False, smooth=45))
        # Naht entlang des Randes, vorn und auf der Wulst
        nl = umriss(B - .062, H - .062, .05, 10); lg = [0]
        for a, b in zip(nl, nl[1:] + nl[:1]): lg.append(lg[-1] + math.dist(a, b))
        n = int(lg[-1] / .0125)
        for i in range(n): d = lg[-1] * i / n; j = max(x for x in range(len(nl)) if lg[x] <= d); a, b = nl[j], nl[(j + 1) % len(nl)]; u = (d - lg[j]) / max(1e-6, lg[j + 1] - lg[j]); s.append(box('na', (.0082, .0022, .0026), (a[0] + (b[0] - a[0]) * u, q * (T + .0004), a[1] + (b[1] - a[1]) * u), (0, -math.atan2(b[1] - a[1], b[0] - a[0]), 0), FA, .0008, 1))
        # Messingecken mit Nieten
        for x in (-1, 1):
            for z in (-1, 1):
                e = platte('ek', B + .007, H + .007, T * 2 + .007, .078, (0, 0, 0), (R90, 0, 0), MS, 0, rs=12); bevel(e, .032, 6, 50); i = platte('ei', B - .002, H - .002, T * 2 - .002, .074, (0, 0, 0), (R90, 0, 0), None, 0, rs=12); bevel(i, .03, 5, 50); schneiden(e, i); w = prisma('ew', [(0, 0), (-x * .105, 0), (0, -z * .105)][::x * z], .4, (0, 0, 0), (R90, 0, 0), b=0); w.location = (x * (B / 2 + .01), 0, z * (H / 2 + .01)); h = box('eh', (1, .4, 1), (0, q * (.2 + T * .3), 0), b=0); schneiden(e, w, art='INTERSECT'); schneiden(e, h, art='INTERSECT'); bevel(e, .0014, 2, 45); s.append(e)
                s += [lathe('ni', [(0, .0035), (.003, .003), (.0048, .0012), (.0052, 0), (0, 0)], 14, MS, (x * (B / 2 - a), q * (T + .003), z * (H / 2 - b)), (-q * R90, 0, 0)) for a, b in ((.03, .052), (.052, .03), (.036, .034))]
        return s
    hi, vo = haelfte(1), haelfte(-1)
    # Riemen mit Schnallen
    for x in (-.235, .235):
        y0, z0 = T + .003, H / 2 + .006; weg = umriss(y0 * 2 + .002, z0 * 2, .034, 8); ecke = lambda q: [(x, q * a, c) for a, c in [(0, z0)] + [p for p in weg if p[0] > 0 and p[1] > 0][::-1] + [(y0 + .001, .1), (y0 + .001, -.1)] + [p for p in weg if p[0] > 0 and p[1] < 0][::-1] + [(0, -z0)]]
        hi.append(band(ecke(1), .046, .0062, RI, glatt=False)); vo.append(band(ecke(-1), .046, .0062, RI, glatt=False))
        for q in (-1, 1): vo += [box('nr', (.0022, .0022, .0085), (x + q * .0185, -y0 - .0076, -.2 + i * .0128), mat=FA, b=.0007, seg=1) for i in range(31)]
        ys = -y0 - .011; vo += [tube('sn', [(x - .032, ys, .185), (x + .032, ys, .185), (x + .032, ys, .235), (x - .032, ys, .235)], .0045, MS, 10, True, smooth_path=False), zyl('st', .0036, .07, (x, ys, .185), AX, MS, .001, 14), box('do', (.0055, .005, .052), (x, ys - .005, .211), mat=MS, b=.0018), band([(x, -y0 - .006, .275), (x, -y0 - .012, .232), (x, -y0 - .0085, .18), (x, -y0 - .0075, .08), (x, -y0 - .0075, .035)], .042, .0052, RI, (x, 0, .1)), box('sl', (.058, .012, .02), (x, -y0 - .0075, .12), mat=RI, b=.004)] + [zyl('lo', .0035, .002, (x, -y0 - .0135, .06 + i * .021), (R90, 0, 0), GD, 0, 12) for i in range(3)]
    # Schlösser und Griff
    for x in (-.12, .12): vo += [platte('ss', .068, .05, .007, .007, (x, -.03, H / 2 + .005), (0, 0, 0), MS, .002), platte('sp', .05, .062, .006, .008, (x, -T - .003, H / 2 - .055), (R90, 0, 0), MS, .002), zyl('sk', .013, .009, (x, -T - .008, H / 2 - .05), (R90, 0, 0), MS, .002, 28), box('sl', (.003, .003, .011), (x, -T - .0125, H / 2 - .052), mat=GD, b=0), box('kl', (.026, .008, .044), (x, -T - .007, H / 2 - .012), mat=MS, b=.003)] + [schraube((x + a, -T - .0062, H / 2 - .055 + b), (R90, 0, 0), .0032, MS) for a in (-.019, .019) for b in (-.024, .024)]
    zg = H / 2 + .062; gr = []
    for i in range(27):
        u = -1 + i / 13; x = u * .118; z = zg - .05 * max(0, abs(u) - .62) ** 1.6 / .38 ** 1.6; d = .0135 + .0055 * (1 - u * u); gr.append([(x + (.6 * (zg - z) if u > 0 else -.6 * (zg - z)) * 0, d * cos(a), z + d * .92 * sin(a)) for a in (2 * pi * j / 20 for j in range(20))])
    hi += [loft('gr', gr, RI, smooth=60)] + [box('nr', (.0075, .0024, .0022), (-.085 + i * .0117, -.0, zg - .0178), mat=FA, b=.0007, seg=1) for i in range(15)]
    for q in (-1, 1): hi += [tube('ri', [(q * .118 + .0165 * cos(a), 0, H / 2 + .0225 + .0165 * sin(a)) for a in (2 * pi * i / 14 for i in range(14))], .0036, MS, 8, True), platte('hp', .05, .042, .006, .008, (q * .118, 0, H / 2 + .004), mat=MS, b=.002), box('hb', (.022, .012, .014), (q * .118, 0, H / 2 + .011), mat=MS, b=.004)]
    # Aufkleber, angestoßen und verblichen
    def kleber(n, form, w, h, x, z, dr):
        k = prisma('kl', form, .0016, (0, 0, 0), (0, 0, 0), None, .0005, 1); bild_uv(k, w, h); m = M('k_' + n); t = m.n('TexImage'); t.image = bpy.data.images.load(os.path.join(BILD, n + '.png'), check_existing=True); t.extension = 'EXTEND'; u = m.n('UVMap'); u.uv_map = 'Bild'; m.link(u.outputs[0], t.inputs[0])
        nz = m.noise(m.map((1, 1, 1)), 13, 9, .7); riss = m.step(m.noise(m.map((1, 1, 1), (4, 2, 1)), 24, 9, .75), .62, .66); c = m.mix(.3, t.outputs[0], '#c9a274', 'MULTIPLY'); c = m.mix(m.math('MULTIPLY', m.step(nz, .42, .75), .4), c, '#a08560'); c = m.mix(riss, c, '#d9c6a2'); k.data.materials.append(alt(m, c, .6, 0., kante='#d9c6a2', kante_metall=0., kante_rau=.8, abrieb=1., kratzer=.8, schmutz=.5, staub=.2, korn=.1, radius=.004)); k.location, k.rotation_euler = (x, -T - .0006, z), (R90, math.radians(dr), 0); vo.append(k)
    kr = lambda r, n=56: [(r * cos(2 * pi * i / n), r * sin(2 * pi * i / n)) for i in range(n)]
    kleber('taiwan', kr(.098), .196, .196, -.105, .07, 9); kleber('indien', umriss(.235, .147, .012), .235, .147, .07, -.115, -7)
    sch = [(-.0755, .102 - .008), (-.07, .102), (.07, .102), (.0755, .094)] + [(.0755 * cos(a) ** .9 if a < R90 else -.0755 * abs(cos(a)) ** .9, -.04 - .062 * sin(a)) for a in (pi * i / 24 for i in range(25))]; kleber('paris', sch[::-1], .151, .204, .105, .085, 6)
    kleber('warschau', umriss(.14, .173, .008), .14, .173, -.32, -.1, -8); kleber('krakau', [((.093 if i % 2 else .087) * cos(2 * pi * i / 72), (.093 if i % 2 else .087) * sin(2 * pi * i / 72)) for i in range(72)], .1885, .1885, -.105, -.14, 12)
    a = knoten('koffer', hi + vo); griff((.02, 0, -H / 2 - .012), 'teller', 6, (0, -.05, .32)); return [a], dict(gr=2048, rand=.0025, kam=[((-.6, -1.7, .5), (0, 0, 0)), ((.9, 1.2, .5), (0, 0, 0))])


# ================================================================ Biber: ausgestopft wirkendes Präparat mit echtem Fell und Medaille
def verschmelzen(obs, voxel=.0065, glatt=14):
    """Fügt Grundkörper zu einer durchgehenden, weichen Form zusammen."""
    o = join([apply_tf(x, True) for x in obs], 'form'); m = o.modifiers.new('r', 'REMESH'); m.mode, m.voxel_size = 'VOXEL', voxel; m.use_smooth_shade = True; g = o.modifiers.new('g', 'SMOOTH'); g.factor, g.iterations = .6, glatt; apply_mods(o); return o


def fell(o, n, laenge, richtung, farben, saat, name, frei=None, breite=.0021, abst=.42):
    """Einzelne Haarbüschel als gebogene Streifen mit Farbe je Punkt."""
    r = np.random.default_rng(saat); me = o.data; me.calc_loop_triangles(); tr = np.array([t.vertices[:] for t in me.loop_triangles]); co = np.array([v.co[:] for v in me.vertices]); no = np.array([v.normal[:] for v in me.vertices]); a, b, c = co[tr[:, 0]], co[tr[:, 1]], co[tr[:, 2]]; fl = np.linalg.norm(np.cross(b - a, c - a), axis=1); wahl = r.choice(len(tr), n, p=fl / fl.sum()); u, v = r.random(n), r.random(n); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
    P = a[wahl] + (b - a)[wahl] * u[:, None] + (c - a)[wahl] * v[:, None]; N = no[tr[wahl, 0]] * (1 - u - v)[:, None] + no[tr[wahl, 1]] * u[:, None] + no[tr[wahl, 2]] * v[:, None]; N /= np.linalg.norm(N, axis=1)[:, None]; vs, fs, cs, ns = [], [], [], []
    F = [np.array(rgb(x)[:3]) for x in farben]; fleck = rausch3(P * 14, saat); fein = rausch3(P * 60, saat + 1)
    for i in range(n):
        p, nn = P[i], N[i]
        if frei and frei(p, nn): continue
        d = np.array(richtung(p, nn), float); d -= nn * d.dot(nn); l = np.linalg.norm(d); d = d / l if l > 1e-5 else np.cross(nn, (1, 0, 0)); st = np.cross(nn, d); d = d + st * (r.normal(0, .16) + (fein[i] - .5) * .9); d /= np.linalg.norm(d); L = laenge(p) * r.uniform(.7, 1.25); w = breite * r.uniform(.7, 1.3); j = len(vs); hell = .55 + .9 * fleck[i] * r.uniform(.8, 1.2)
        for k, (t, h, ww) in enumerate(((0, -.04, 1), (.35, abst * .42, .95), (.72, abst * .55, .66), (1, abst * .42, 0))):
            q = p + d * L * t + nn * L * h; fa = (F[0] * (1 - t) + F[1] * t if t < .75 else F[1] * (1 - (t - .75) * 4 * .8) + F[2] * (t - .75) * 4 * .8) * hell
            for sg in ((-1, 1) if ww else (0,)): vs.append(q + st * w * ww * sg * .5); cs.append((*np.clip(fa, 0, 1), 1)); nv = nn * .8 + d * .35 + st * sg * .25; ns.append(nv / np.linalg.norm(nv))
        fs += [(j + 2, j + 3, j + 1, j), (j + 4, j + 5, j + 3, j + 2), (j + 6, j + 5, j + 4)]
    m = bpy.data.meshes.new(name); m.from_pydata([tuple(x) for x in vs], [], fs); at = m.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.array(cs, 'f4').ravel()); m.color_attributes.active_color = at
    for q in m.polygons: q.use_smooth = True
    m.normals_split_custom_set_from_vertices([tuple(x) for x in ns]); k = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(k); ma = bpy.data.materials.get('fell') or bpy.data.materials.new('fell'); ma.use_nodes = True; t = ma.node_tree; at_ = t.nodes.new('ShaderNodeVertexColor'); at_.layer_name = 'Color'; bs = next(x for x in t.nodes if x.type == 'BSDF_PRINCIPLED'); t.links.new(at_.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = .55; m.materials.append(ma); print('FELL', name, len(m.polygons)); return k


def rausch3(p, saat):
    g = np.random.default_rng(saat).random((32, 32, 32)); i = np.floor(p).astype(int); f = p - i; f = f * f * (3 - 2 * f); h = lambda a, b, c: g[(i[:, 0] + a) % 32, (i[:, 1] + b) % 32, (i[:, 2] + c) % 32]; x, y, z = f.T
    return ((h(0, 0, 0) * (1 - x) + h(1, 0, 0) * x) * (1 - y) + (h(0, 1, 0) * (1 - x) + h(1, 1, 0) * x) * y) * (1 - z) + ((h(0, 0, 1) * (1 - x) + h(1, 0, 1) * x) * (1 - y) + (h(0, 1, 1) * (1 - x) + h(1, 1, 1) * x) * y) * z


def biber():
    def ei(rx, ry, rz, loc, rot=(0, 0, 0), mat=None, seg=32): bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = (rx, ry, rz); [setattr(p, 'use_smooth', True) for p in o.data.polygons]; mat and o.data.materials.append(mat); return o
    def haut(n, a, b, rough=.7):
        m = M(n); s = m.n('Mapping'); m.link(m.co, s.inputs[0]); s.inputs['Scale'].default_value = (1, 1, .16); f = m.noise(s.outputs[0], 90, 4, .6); g = m.noise(m.map((1, 1, 1)), 12, 6, .6); return alt(m, m.mix(m.step(m.math('ADD', m.math('MULTIPLY', f, .7), m.math('MULTIPLY', g, .3)), .35, .65), a, b), rough, 0., kante=b, kante_metall=0., kante_rau=.7, abrieb=.2, kratzer=.0, schmutz=.5, staub=.1, korn=.3, hoehe=m.math('MULTIPLY', f, .5))
    BR, LE_, NA = haut('braun', '#3d2615', '#6b4526'), altplast('haut', '#3a2a20', '#6a5140', .55, korn=.5, fein=160, schmutz=.8), altplast('nase', '#15100d', '#2e2520', .35, korn=.5, fein=220, abrieb=.2); ZA = altplast('zahn', '#c8792e', '#e0a45a', .3, kratzer=.8, schmutz=.9); AU = altplast('auge', '#0b0705', rough=.08, korn=0, abrieb=0, kratzer=0, schmutz=.0, staub=0); KR = altplast('kralle', '#2b211a', '#7a6a55', .4)
    # Körper: Birne, Schultern, Schenkel, Arme
    t = [ei(.142, .128, .15, (0, .012, -.075)), ei(.112, .105, .13, (0, -.004, .05)), ei(.085, .085, .06, (0, -.012, .125))]
    for q in (-1, 1): t += [ei(.062, .088, .088, (q * .098, -.028, -.125), (.2, 0, q * .2)), ei(.045, .046, .062, (q * .098, -.03, .062), (.5, 0, 0)), ei(.029, .056, .03, (q * .095, -.082, .015), (-.35, 0, q * .5)), ei(.022, .034, .021, (q * .062, -.13, .0), (-.1, 0, q * .7))]
    k = verschmelzen(t); k.data.materials.clear(); k.data.materials.append(BR); k0 = k.copy(); k0.data = k.data.copy(); bpy.context.scene.collection.objects.link(k0); s = [k]
    # Hände und Füße mit Krallen und Schwimmhaut
    for q in (-1, 1):
        s.append(ei(.0185, .02, .013, (q * .042, -.152, -.004), (0, 0, q * .5), LE_, 20))
        for i in range(5): w = q * (.95 - i * .38) + 0; a = Vector((q * .042, -.156, -.004)); d = Vector((-q * .55 + (i - 2) * .33, -.75, -.28 - .08 * abs(i - 2))).normalized(); s += [tube('fi', [a + d * .008, a + d * .021 + Vector((0, 0, .003)), a + d * .034 + Vector((0, 0, -.004))], .0052, LE_, 8), tube('kr', [a + d * .031 + Vector((0, 0, -.003)), a + d * .041 + Vector((0, 0, -.0075)), a + d * .047 + Vector((0, 0, -.0145))], .0026, KR, 6)]
        fu = Vector((q * .092, -.118, -.196)); s.append(ei(.036, .058, .017, fu, (.06, 0, q * -.22), LE_, 28)); ze = []
        for i in range(5):
            a = q * .18 + (i - 2) * .27; e = fu + Vector((sin(a) * .098, -cos(a) * .098, -.006)); ze.append(e); s += [tube('ze', [fu + Vector((sin(a) * .03, -cos(a) * .03, .006)), fu + Vector((sin(a) * .068, -cos(a) * .068, .006)), e], .0098, LE_, 10), tube('kr', [e + Vector((0, 0, .002)), e + Vector((sin(a) * .014, -cos(a) * .014, .001)), e + Vector((sin(a) * .024, -cos(a) * .024, -.009))], .0042, KR, 8)]
        s += [loft('sw', [[fu + (ze[i] - fu) * f + Vector((0, 0, h)) for f, h in ((.3, .003), (.9, -.001))] + [fu + (ze[i + 1] - fu) * f + Vector((0, 0, h)) for f, h in ((.9, -.004), (.3, -.003))] if u == 0 else [fu + ((ze[i] + ze[i + 1]) / 2 - fu) * f + Vector((0, 0, h)) for f, h in ((.3, .0), (.82, -.002), (.82, -.005), (.3, -.005))] for u in (0, 1)], LE_, smooth=60) for i in range(4)]
    # Schwanz: flache Kelle mit Schuppen
    m = M('schwanz'); q_ = m.n('Mapping'); m.link(m.co, q_.inputs[0]); q_.inputs['Scale'].default_value = (1.0, .62, 0); vo = m.n('TexVoronoi', feature='DISTANCE_TO_EDGE'); m.link(q_.outputs[0], vo.inputs['Vector']); vo.inputs['Scale'].default_value = 74; ri = m.math('SUBTRACT', 1., m.step(vo.outputs['Distance'], .02, .16)); SCH = alt(m, m.mix(ri, m.mix(m.noise(m.map((1, 1, 1)), 11, 6, .6), '#4d3b2e', '#2c2019'), '#120c08'), .5, 0., kante='#7a6553', kante_metall=0., kante_rau=.6, abrieb=.5, schmutz=.6, korn=.3, hoehe=m.math('MULTIPLY', ri, -1.1))
    um = [(0, 0), (.036, .015), (.058, .06), (.078, .13), (.086, .2), (.078, .265), (.05, .31), (0, .328), (-.05, .31), (-.078, .265), (-.086, .2), (-.078, .13), (-.058, .06), (-.036, .015)]; fein = []
    for i in range(len(um)): a, b, c, d = um[i - 1], um[i], um[(i + 1) % len(um)], um[(i + 2) % len(um)]; fein += [tuple(.5 * (2 * b[j] + (c[j] - a[j]) * u + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * u * u + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * u ** 3) for j in (0, 1)) for u in (0, .25, .5, .75)]
    rs = []
    for f, h in ((.86, -.0085), (.97, -.0055), (1, 0), (.97, .006), (.86, .0105), (.5, .015), (.12, .0165)): rs.append([(x * f, .15 + (y - .15) * f, h + .05 * (max(0, y - .05) / .28) ** 2 * .5) for x, y in fein])
    sw = loft('sw', rs, SCH, smooth=60); sw.location, sw.rotation_euler = (0, .085, -.188), (.05, 0, 0); s.append(sw)
    # Medaille am Band
    GO = alt(M('gold'), '#b98d35', .3, 1., kante='#f0d28a', abrieb=.8, kratzer=.7, schmutz=.9, rost=0, staub=.08, korn=.08); B1, B2 = altplast('bl', '#2c4a78', rough=.9, korn=.5, fein=260), altplast('bw', '#d9cdb6', rough=.9, korn=.5, fein=260)
    for q in (-1, 1):
        w = [(q * .004, .098, .135), (q * .06, .085, .14), (q * .108, .02, .13), (q * .112, -.055, .105), (q * .082, -.112, .066), (q * .042, -.142, .028), (q * .006, -.158, -.022)]; s += [band(w, .024, .0024, B1, (0, .0, .06)), band([Vector(p) * 1.0 + (Vector(p) - Vector((0, 0, .06))).normalized() * .0012 for p in w], .008, .0024, B2, (0, .0, .06))]
    mz = (0, -.166, -.066); s += [zyl('me', .042, .008, mz, (R90, 0, 0), GO, .0025, 64), lathe('mr', [(.0345, 0), (.036, .0022), (.0385, .0022), (.0395, 0)], 64, GO, (0, -.17, -.066), (R90, 0, 0)), lathe('mr2', [(.029, 0), (.0296, .001), (.0302, 0)], 56, GO, (0, -.17, -.066), (R90, 0, 0)), text('1.', .036, .003, (0, -.1712, -.067), (R90, 0, 0), GO, 'breit'), tube('oe', [(.0085 * cos(a), -.166, -.0195 + .0085 * sin(a)) for a in (2 * pi * i / 12 for i in range(12))], .0018, GO, 6, True)] + [zyl('pe', .0014, .001, (.0325 * cos(a), -.1703, -.066 + .0325 * sin(a)), (R90, 0, 0), GO, 0, 8) for a in (2 * pi * i / 40 for i in range(40))]
    # Kopf
    kt = [ei(.08, .092, .072, (0, -.018, .19)), ei(.062, .06, .05, (0, -.078, .172)), ei(.043, .034, .03, (0, -.122, .176)), ei(.07, .06, .05, (0, .02, .15))]
    for q in (-1, 1): kt += [ei(.033, .04, .034, (q * .043, -.075, .158)), ei(.018, .022, .014, (q * .046, -.066, .213))]
    h = verschmelzen(kt, .005, 10); h.data.materials.clear(); h.data.materials.append(BR); h0 = h.copy(); h0.data = h.data.copy(); bpy.context.scene.collection.objects.link(h0); hs = [h]
    hs += [ei(.0185, .012, .0125, (0, -.1535, .186), (.25, 0, 0), NA, 28)] + [ei(.0045, .005, .0036, (q * .0095, -.1655, .1835), (0, 0, q * .5), AU, 12) for q in (-1, 1)] + [tube('ml', [(-.034, -.128, .148), (-.017, -.147, .1535), (0, -.1515, .16), (.017, -.147, .1535), (.034, -.128, .148)], .0028, NA, 6), ei(.028, .024, .0155, (0, -.112, .135), (0, 0, 0), BR, 20)]
    for q in (-1, 1):
        z = platte('za', .0118, .034, .0072, .0032, (q * .0063, -.1435, .1375), (R90 + .1, 0, q * .06), ZA, .0016); hs += [z, ei(.0088, .0088, .0088, (q * .0535, -.079, .2105), (0, 0, 0), AU, 24), tube('li', [(q * .0535 + .0092 * cos(a) * .8, -.0815 + (-.0045 if True else 0), .2105 + .0092 * sin(a)) for a in (2 * pi * i / 14 for i in range(14))], .0018, NA, 6, True)]
        oh = lathe('oh', [(0, .0), (.012, .001), (.019, .005), (.0215, .011), (.0205, .0125), (.016, .008), (.009, .005), (0, .004)], 28, LE_, (q * .058, .012, .238), (0, 0, 0)); oh.rotation_euler = (1.05, 0, q * .6); hs.append(oh)
        for i in range(7): a = Vector((q * (.022 + .004 * (i % 3)), -.143 + .004 * (i % 2), .169 + .005 * (i // 2) - .006)); d = Vector((q * (1 - .06 * i), -.32 + .1 * i, .22 - .1 * i)); hs.append(tube('bh', [a, a + d * .03, a + d * .06 + Vector((0, 0, -.006)), a + d * .085 + Vector((0, .002, -.019))], .00055, AU, 3))
    K_ = knoten('biber', s); H_ = knoten('biber_kopf', hs, (0, 0, .11))
    ruecken = ['#2f1c0f', '#6b4425', '#b98d58']; nh = lambda p, n: (0, .0, -1) if True else 0
    def ri_k(p, n): return (p[0] * 2.2, .25 if p[1] > 0 else -.12, -1)
    f1 = fell(k0, 15500, lambda p: .03 + .012 * max(0, p[1] * 8), ri_k, ruecken, 1, 'biber_fell', lambda p, n: (abs(p[0]) < .078 and p[1] < -.125 and -.03 < p[2] < .02 and n[1] < -.6) or (p[1] < -.13 and abs(p[2] + .0) < .02 and abs(p[0]) < .075))
    def ri_h(p, n): return (p[0] * 3, 1, -.35 - .6 * max(0, p[1] * 6))
    def frei_h(p, n): return (p[1] < -.139 and p[2] > .172 and abs(p[0]) < .02) or any((p[0] - q * .0535) ** 2 + (p[1] + .082) ** 2 + (p[2] - .2105) ** 2 < .0122 ** 2 for q in (-1, 1))
    f2 = fell(h0, 11500, lambda p: .0105 + .016 * min(1, max(0, (p[1] + .13) / .13)), ri_h, ruecken, 2, 'biber_kopf_fell', frei_h, .0016, .36); f2.data.transform(Matrix.Translation((0, 0, -.11))); f2.location = (0, 0, .11); bpy.data.objects.remove(k0); bpy.data.objects.remove(h0)
    griff((0, .0, -.21), 'teller', 14, (0, -.05, .24)); return [K_, H_], dict(gr=2048, ao=.12, extra=[f1, f2], kam=[((-.45, -1.2, .35), (0, 0, .03)), ((.8, .9, .5), (0, .05, .03))])


# ================================================================ Geheime Kiste
def kiste():
    SW = altlack('kiste', '#2b2825', '#8a8074', .5, abrieb=.95, kratzer=.7, rost=.75, staub=.3, korn=.3); GD = plast('gd', '#111214', '#1f2124', .45); ST, ALU2 = stahl(), alu(); GE = plast('gelb', '#c9973a'); WE = altplast('ws', '#d9cdb6', '#2b2825', .7, abrieb=.9, kratzer=.95, schmutz=.8); ME = alu('messing', '#d6ae4f', '#8f6b26', .27, (9, 9, 9)); RO = altplast('rot', '#a8321f', '#2b2825', .7, abrieb=.9, kratzer=.9)
    B, T, H = .66, .4, .4; s = []
    u = platte('un', B, T, .235, .05, (0, 0, -.0855), mat=SW, b=0, rs=8); bevel(u, .018, 4, 50); o = platte('ob', B, T, .14, .05, (0, 0, .113), mat=SW, b=0, rs=8); bevel(o, .022, 4, 50); s += [u, o, platte('fu', B - .012, T - .012, .02, .045, (0, 0, .037), mat=GD, b=.003, rs=8), platte('ra', B + .02, T + .02, .022, .058, (0, 0, .024), mat=SW, b=.007, rs=8), platte('ra2', B + .02, T + .02, .018, .058, (0, 0, .053), mat=SW, b=.006, rs=8)]
    for q in (-1, 1):
        for y in (-1, 1): s += [zyl('fs', .03, .02, (q * .26, y * .14, -.205), mat=gummi(), b=.005, seg=28)]
    for x in (-.15, .15): s += [box('ve', (.09, .022, .1), (x, -.215, .035), mat=GD, b=.007), box('ve2', (.07, .014, .035), (x, -.226, .066), (.18, 0, 0), GD, .005), zyl('ve3', .007, .1, (x, -.215, .08), AX, ST, .001, 16)]
    # Bügel, Schloss, Siegelband
    s += [platte('la', .05, .05, .008, .01, (0, -.214, .06), (R90, 0, 0), ST, .002), platte('la2', .05, .05, .008, .01, (0, -.214, .014), (R90, 0, 0), ST, .002), box('sk', (.086, .034, .076), (0, -.246, -.062), mat=ME, b=.009), tube('sb', [(-.026, -.246, -.03), (-.026, -.246, .015), (-.018, -.246, .034), (0, -.246, .042), (.018, -.246, .034), (.026, -.246, .015), (.026, -.246, -.03)], .0072, ST, 12), zyl('sl', .011, .004, (0, -.264, -.058), (R90, 0, 0), GD, .001, 24), box('sl2', (.005, .004, .02), (0, -.265, -.071), mat=GD, b=0), zyl('st', .005, .06, (0, -.225, .036), (R90, 0, 0), ST, 0, 12)]
    s += [text('GEHEIM', .098, .0016, (0, -.2005 if False else -.2008, -.124), (R90, 0, 0), WE, 'schmal', abstand=1.12)] if False else []
    s += [text('GEHEIM', .072, .0016, (.0, -.2006, .125), (R90, 0, 0), WE, 'breit', abstand=1.02)]
    for x, t in ((-.165, 'JUGEND'), (.168, 'FORSCHT')): s.append(text(t, .037, .0016, (x, -.2006, -.062), (R90, 0, 0), WE, 'breit'))
    s += [text('NICHT ÖFFNEN', .0235, .0016, (-.165, -.2006, -.106), (R90, 0, 0), RO, 'breit'), text('WETTBEWERB LÄUFT', .0158, .0016, (.168, -.2006, -.106), (R90, 0, 0), RO, 'breit')]
    # gestreiftes Siegelband über den Deckel
    m = M('siegel'); c = m.sep(m.co); st = m.step(m.math('FRACT', m.math('MULTIPLY', m.math('ADD', c[0], m.math('ADD', c[1], c[2])), 16.)), .49, .51); SB = alt(m, m.mix(st, '#b98d35', '#1a1816'), .55, 0., kante='#6a5b44', kante_metall=0., abrieb=.9, kratzer=.9, staub=.4)
    for x in (.345,):
        w = .032; pf = [(-.2065, -.02), (-.2065, .163), (-.198, .179), (-.182, .1858), (.182, .1858), (.198, .179), (.2065, .163), (.2065, -.02)]; pf = [(y * 1.0, z + (.0 if abs(y) > .19 else .0)) for y, z in pf]
        s.append(loft('sb', [[(x - w - .07 + e, y * f, z + g) for e, f, g in ((0, 1.006, .0012), (w * 1.6, 1.006, .0012), (w * 1.6, 1., 0), (0, 1., 0))] for y, z in pf], SB, smooth=60))
    for q in (-1, 1): s += [box('gh', (.03, .03, .05), (q * .11, 0, .196), mat=GD, b=.007)]
    s += [tube('gb', [(-.11, 0, .205), (-.108, 0, .235), (-.08, 0, .247), (.08, 0, .247), (.108, 0, .235), (.11, 0, .205)], .0135, GD, 12), zyl('gg', .019, .13, (0, 0, .247), AX, gummi('g3'), .005, 28)]
    # Nieten, Kantenschutz, Schweißnähte und eine Kette rundherum
    for x in (-1, 1):
        s += [lathe('ni', [(0, .005), (.004, .0042), (.0068, .002), (.0075, 0), (0, 0)], 14, ST, (x * (.17 + i * .045), -.2, z), (R90, 0, 0)) for i in range(3) for z in (.166, -.178)]
        for y in (-1, 1): s += [platte('ks', .062, .062, .045, .03, (x * (B / 2 - .021), y * (T / 2 - .021), -.182), mat=guss('ecke'), b=.006), platte('ks2', .058, .058, .03, .03, (x * (B / 2 - .0265), y * (T / 2 - .0265), .165), mat=guss('ecke'), b=.008)]
    KE = guss('kette', '#6a6159', rost=.8, abrieb=.85)
    def glied(p, rot): ob = tube('kg', [Vector((.0165 * cos(a) + (.0095 if cos(a) > 0 else -.0095), .0115 * sin(a), 0)) for a in (2 * pi * i / 16 for i in range(16))], .0042, KE, 6, True, smooth_path=False); ob.location, ob.rotation_euler = p, rot; return ob
    weg_ = [Vector((x, y, 0)) for x, y in umriss(B + .054, T + .062, .05, 5)]; lg = [0]
    for a, b_ in zip(weg_, weg_[1:] + weg_[:1]): lg.append(lg[-1] + (b_ - a).length)
    n = int(lg[-1] / .0375); n += n % 2
    for i in range(n):
        d_ = lg[-1] * i / n; j = max(k_ for k_ in range(len(weg_)) if lg[k_] <= d_); a, b_ = weg_[j], weg_[(j + 1) % len(weg_)]; p = a.lerp(b_, (d_ - lg[j]) / max(1e-6, lg[j + 1] - lg[j])); w_ = math.atan2((b_ - a).y, (b_ - a).x); p.z = -.012 - .012 * abs(sin(3 * pi * i / n)) + (.0 if p.y > 0 else -.006 * cos(p.x * 9)); s.append(glied(p, (R90 * (i % 2) + .35, 0, w_)))
    k = knoten('kiste', s); kbox('a', (B + .02, T + .02, .39), (0, 0, -.01)); kbox('griff', (.25, .036, .036), (0, 0, .247)); griff((0, 0, -.216), 'teller', 6, (0, -.05, .26)); return [k], dict(gr=2048, kam=[((-.6, -1.6, .55), (0, 0, 0)), ((.9, -1.1, .8), (0, 0, 0))])


# ================================================================ Hackpad (nach dem echten Gehäuse)
def hackpad():
    GE = altplast('geh', '#37393a', '#6d6a64', .5, abrieb=.7, kratzer=.6, staub=.3); pm_ = M('pcb'); pc = pm_.sep(pm_.co); bahn = pm_.math('MULTIPLY', pm_.step(pm_.math('ABSOLUTE', pm_.math('SUBTRACT', pm_.math('FRACT', pm_.math('MULTIPLY', pm_.math('ADD', pc[0], pm_.math('MULTIPLY', pm_.step(pm_.noise(pm_.map((1, 1, 1)), 7, 0, 0), .45, .55), .02)), 46.)), .5)), .36, .39), .5); PL = alt(pm_, pm_.mix(bahn, '#2c4a3a', '#4f7a5c'), .38, 0., kante='#b9a06a', abrieb=.3, staub=.25, hoehe=bahn); GO, ST = alu('gold', '#d9b45c', '#94702c', .3, (9, 9, 9)), alu('chrom', '#dfe2e4', '#a3a9ad', .14, (3, 3, 3)); SW = plast('sw', '#141518', '#232529', .4); W, H = .46, .72
    k = platte('ge', W, H, .085, .012, rot=(R90, 0, 0), mat=GE, b=0); bevel(k, .008, 4, 40)
    schneiden(k, platte('au', .355, .43, .08, .008, (0, -.045, .095), (R90, 0, 0), b=0)); schneiden(k, platte('au2', .15, .16, .08, .008, (-.11, -.045, -.29), (R90, 0, 0), b=0)); bevel(k, .0025, 2, 60); s = [k]
    s += [box('pl', (.42, .008, .68), (0, -.008, 0), mat=PL, b=0), zyl('na', .001, .001, (0, 0, 0), mat=PL, b=0, seg=8)]
    for x in (-.2, .2):
        for z in (-.33, .33): s.append(lathe('sch', [(0, .008), (.009, .0065), (.0155, .002), (.0165, 0), (0, 0)], 28, ST, (x, -.0425, z), (R90, 0, 0)))
    # XIAO-Board
    s += [platte('xi', .1, .135, .01, .008, (-.11, -.017, -.285), (R90, 0, 0), SW, .001), platte('xi2', .062, .066, .012, .006, (-.11, -.027, -.262), (R90, 0, 0), ST, .003), box('us', (.045, .016, .038), (-.11, -.026, -.348), mat=ST, b=.006)] + [zyl('pi', .0045, .012, (-.11 + q * .042, -.022, -.235 - i * .017), (R90, 0, 0), GO, .001, 12) for q in (-1, 1) for i in range(7)]
    # Anzeige über den Tasten
    s += [box('ol', (.2, .012, .085), (.02, -.03, .262), mat=SW, b=.003), box('ol2', (.21, .006, .1), (.02, -.0225, .262), mat=plast('ob', '#1d3f8f', '#16306e', .4), b=.001)] + [zyl('hp', .005, .02, (.02 - .0375 + i * .025, -.018, .302), (R90, 0, 0), GO, .001, 12) for i in range(4)]
    tp = [((i % 3 - 1) * .112, -.02, .152 - (i // 3) * .112) for i in range(9)]
    for x, y, z in tp: s += [box('sw', (.084, .024, .084), (x, -.022, z), mat=SW, b=.004), box('sx', (.034, .03, .034), (x, -.03, z), mat=plast('sx', '#a0522d', rough=.4), b=.003)]
    # Dioden, Lötpunkte, Schraubensenkungen, Kratzkante am USB, abgerissenes Kabel
    for x, y, z in tp: s += [zyl('di', .0042, .015, (x + .05, -.016, z - .03), mat=plast('di', '#a85a35', rough=.2), b=.001, seg=12), zyl('dr', .0044, .003, (x + .05, -.016, z - .0255), mat=SW, b=0, seg=12), zyl('dd', .0011, .036, (x + .05, -.016, z - .03), mat=ST, b=0, seg=6)] + [lathe('lp', [(0, .003), (.003, .0022), (.0048, 0), (0, 0)], 10, ST, (x + .05, -.0125, z - .03 + q * .018), (R90, 0, 0)) for q in (-1, 1)]
    s += [box('uk', (.036, .013, .04), (-.11, -.026, -.385), mat=ST, b=.005), box('uk2', (.05, .026, .06), (-.11, -.026, -.425), mat=gummi('usb'), b=.008), tube('kb', [(-.11, -.026, -.45), (-.112, -.028, -.5), (-.095, -.03, -.56), (-.05, -.028, -.6), (-.0, -.022, -.59), (.03, -.02, -.56)], .0075, gummi('kabel'), 8)] + [box('kr', (.046, .029, .004), (-.11, -.026, -.44 + i * .009), mat=gummi('usb'), b=.001, seg=1) for i in range(3)]
    s += [tube('li', [(.03, -.02, -.56), (.045 + .01 * i, -.02 + .006 * (i - 1), -.543), (.052 + .012 * i, -.02 + .012 * (i - 1), -.52)], .0018, plast('ad%d' % i, ('#a8382c', '#cfc6b3', '#4f7a55')[i]), 6) for i in range(3)]
    s += [text('JAVIN', .034, .002, (.085, -.0432, -.285), (R90, 0, 0), plast('w', '#dfe6e6'), 'breit')]
    o = knoten('hackpad', s); m = altplast('kappe', '#e2dccd', '#f5efe2', .42, abrieb=.4, kratzer=.5, schmutz=.8, staub=.2, korn=.2); rs = []
    for u, y, r in ((0, 0, .012), (.25, -.012, .014), (.8, -.034, .018), (.95, -.039, .02), (1, -.0405, .021)): b = .104 - .03 * min(1, u * 1.1) - (.004 if u == 1 else 0); rs.append([(a, y, c) for a, c in umriss(b, b, r, 6)])
    t = loft('taste', rs, m, smooth=50); bevel(t, .002, 2, 60)
    for v in t.data.vertices:
        if v.co.y < -.036: v.co.y += .005 * max(0, 1 - (v.co.x ** 2 + v.co.z ** 2) / .0013)
    ta = knoten('taste', [t]); ta.location = (2, 0, 0); mk = [marker(f'ort_{i}', (x, -.034, z)) for i, (x, y, z) in enumerate(tp)]
    a = box('hackpad_anzeige', (.18, .001, .064), (0, 0, 0), b=0); bild_uv(a, .18, .064, 'xz'); a['bild_uv'] = 1; a.data.materials.append(SW); a.location = (.02, -.0368, .264)
    if MODUS == 'vorschau':
        for q in mk: c = ta.copy(); bpy.context.scene.collection.objects.link(c); c.location = q.location
    kbox('a', (W, .13, H), (0, -.018, 0)); griff((.1, .043, -H / 2), 'platte', 4, (0, -.052, .235)); return [o, ta], dict(gr=2048, extra=[a] + mk, ao=.12, kam=[((-.5, -1.5, .5), (0, 0, 0)), ((.4, -.7, -.3), (-.05, 0, -.1))])


# ================================================================ Javins eigene Rakete (aus artemis-2-launch-3d)
def rakete():
    q = os.environ.get('RAKETE') or os.path.join(HIER, 'rakete.blend'); namen = ['Circle', 'Circle.001', 'Circle.002', 'Circle.003', 'Circle.008']
    with bpy.data.libraries.load(q) as (a, b): b.objects = [n for n in namen if n in a.objects]
    obs = [o for o in b.objects if o]; f = 1.02 / 367
    for im in bpy.data.images:
        n = 'rakete_image-100.png' if im.name.startswith('image-1000') else 'rakete_artemis2-.png' if im.name.startswith('artemis2') else None
        if n: im.filepath = os.path.join(BILD, n); im.source = 'FILE'; im.reload(); im.colorspace_settings.name = 'sRGB'
    ST = alu('duese', '#8d8f92', '#55585c', .35, (6, 6, 6)); ga = Matrix.Scale(f, 4) @ Matrix.Translation((24.12, -29.79, -497))
    for o in obs:
        bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update(); s = []
    for o in obs:
        w = o.matrix_world.copy(); apply_mods(o) if o.modifiers else None; o.parent = None
        for u in list(o.data.uv_layers)[1:]: o.data.uv_layers.remove(u)
        if o.data.uv_layers: o.data.uv_layers[0].name = 'Quelle'
        o.matrix_world = ga @ w
        if not o.data.materials or not o.data.materials[0]: o.data.materials.clear(); o.data.materials.append(ST)
        for i, sl in enumerate(o.material_slots):
            if sl.material is None: sl.material = ST; continue
            t = sl.material.node_tree
            for n in t.nodes:
                if n.type == 'TEX_IMAGE' and not n.inputs[0].is_linked: u = t.nodes.new('ShaderNodeUVMap'); u.uv_map = 'Quelle'; t.links.new(u.outputs[0], n.inputs[0])
                if n.type == 'TEX_COORD':
                    u = t.nodes.new('ShaderNodeUVMap'); u.uv_map = 'Quelle'
                    for l in list(n.outputs['UV'].links): t.links.new(u.outputs[0], l.to_socket)
        for p in o.data.polygons: p.use_smooth = True
        o.data.set_sharp_from_angle(angle=.7); s.append(o)
        print('TEIL', o.name, [round(x, 3) for x in o.dimensions], [round(x, 3) for x in (ga @ w).translation], [m.material.name for m in o.material_slots])
    # Triebwerke ergänzt, damit man sie auch von unten ansehen kann
    for x, y, r in ((-.0, .0, .0),): pass
    fertig = set()
    for o in s:
        for sl in o.material_slots:
            if sl.material.name in fertig or sl.material == ST: continue
            fertig.add(sl.material.name); q_ = M.__new__(M); q_.mat = sl.material; q_.t = sl.material.node_tree; q_.bsdf = next(n for n in q_.t.nodes if n.type == 'BSDF_PRINCIPLED'); q_._co = None; bc = q_.bsdf.inputs['Base Color']
            for l in list(q_.bsdf.inputs['Normal'].links): q_.t.links.remove(l)
            if bc.is_linked: f_ = bc.links[0].from_socket
            else: rg = q_.n('RGB'); rg.outputs[0].default_value = bc.default_value; f_ = rg.outputs[0]
            zz_ = q_.sep(q_.co)[2]; fu_ = q_.n('Mapping'); q_.link(q_.co, fu_.inputs[0]); fu_.inputs['Scale'].default_value = (1, 1, .12); f_ = q_.mix(.3, f_, '#8a6242'); st_ = q_.math('MULTIPLY', q_.step(q_.noise(fu_.outputs[0], 40, 6, .65), .46, .7), .55); f_ = q_.mix(st_, f_, '#6b4a30', 'MULTIPLY'); ru = q_.math('SUBTRACT', 1., q_.step(q_.math('ADD', zz_, q_.math('MULTIPLY', q_.noise(fu_.outputs[0], 30, 5, .6), .25)), -.42, -.2)); f_ = q_.mix(q_.math('MULTIPLY', ru, .85), f_, '#1c140e')
            alt(q_, f_, .5, 0., kante='#c9bda9', kante_metall=0., abrieb=.4, kratzer=.4, schmutz=.8, staub=.18, korn=.18, fein=120, radius=.003, weit=.015)
    RR = 16.5 * f; AN = altlack('anbau', '#9a6a3c'); WA = altplast('waende', '#d3c8b4')
    for a in (-1.15, 2.0): s += [zyl('lt', .0045, .6, ((RR + .003) * cos(a), (RR + .003) * sin(a), -.195), mat=AN, b=.001, seg=14)] + [box('kl', (.014, .009, .005), ((RR + .004) * cos(a), (RR + .004) * sin(a), -.47 + i * .052), (0, 0, a + R90), AN, .001, 1) for i in range(11)]
    s += [box('rp', (.0022, .0016, .07), ((RR + .0004) * cos(a), (RR + .0004) * sin(a), .068), (0, 0, a), AN, 0) for a in (2 * pi * i / 64 for i in range(64))] + [lathe('rg', [(RR - .002, 0), (RR + .0022, 0), (RR + .0022, .004), (RR - .002, .004)], 64, AN, (0, 0, z)) for z in (-.47, -.29, .028, .106)]
    for qx in (-1, 1):
        for qy in (-1, 1): s.append(lathe('tw', [(.006, 0), (.0065, -.008), (.009, -.016), (.0135, -.03), (.0165, -.046), (.0175, -.058), (.0165, -.058), (.0125, -.034), (.005, -.014), (0, -.012)], 28, ST, (qx * .021, qy * .021, -.487)))
    s += [zyl('sk', RR * .98, .012, (0, 0, -.486), mat=ST, b=.002, seg=48)]
    o = knoten('rakete', s); bb = [Vector(c) for c in o.bound_box]; print('MASSE', [round(min(b[i] for b in bb), 3) for i in range(3)], [round(max(b[i] for b in bb), 3) for i in range(3)])
    kbox('a', (.09, .19, .56), (0, 0, -.23)); kbox('b', (.09, .09, .34), (0, 0, .2)); kbox('c', (.03, .03, .17), (0, 0, .43)); griff((-.045, 0, -.02), 'stab', 8, (0, -.05, .23)); return [o], dict(gr=2048, kam=[((-1.6, -1.2, .3), (0, 0, 0)), ((.9, -.5, -.5), (0, 0, -.3))])


# ================================================================ Finger um den Gegenstand schließen
FL, KN = (.15, .105, .088), ((-.108, .318), (-.036, .34), (.036, .334), (.108, .306)); 
def fingerpose(name, teile):
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new()
    for o in teile: t = o.data.copy(); t.transform(o.matrix_world); bm.from_mesh(t); bpy.data.meshes.remove(t)
    baum = BVHTree.FromBMesh(bm); bm.free(); g = bpy.data.objects['griff'].matrix_world @ Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))); R, T = Matrix.Rotation, Matrix.Translation     # Hand im Browser: Finger +Y, Handfläche +Z
    def wurzel(f, opp, sp):
        if f < 4: return T((*KN[f], 0)) @ R(-(f - 1.5) * sp, 4, 'Z')
        return T((.112, .112, .018)) @ R(-(.95 - .33 * opp), 4, 'Z') @ R(-(.75 + .85 * opp), 4, 'Y') @ T((0, .03, 0))
    def trifft(f, w, ab, opp):
        m = g @ wurzel(f, opp, .06)
        for i in range(3):
            m = m @ R(w[i], 4, 'X')
            if i >= ab:
                for u in (.2, .5, .8, 1.02 if i == 2 else .95):
                    for q in (-.012, .012):
                        if baum.find_nearest(m @ Vector((q, FL[i] * u, .004)), .0195 if i < 2 else .0175)[0]: return True
            m = m @ T((0, FL[i], 0))
        return False
    erg = []
    for f in range(5):
        gr, w = ((1.1, 1.2, 1.), [-.35, 0., 0.]) if f == 4 else ((1.45, 1.55, 1.05), [-.32, .04, .04])
        for j in range(3):
            while w[j] < gr[j]:
                w[j] += .03
                if trifft(f, w, j, .95): w[j] -= .03; break
        erg.append([round(x, 3) for x in w])
    return dict(w=erg, opp=.95, sp=.06)


teile, opt = dict(kajak=kajak, sap=sap, ekg=ekg, planet=planet_, schlaeger=schlaeger, hubschrauber=hubschrauber, koffer=koffer, biber=biber, kiste=kiste, hackpad=hackpad, rakete=rakete)[NAME]()
extra = opt.get('extra', []); hilfen = [bpy.data.objects['griff']]
for o in teile: print('TEIL', o.name, sum(len(p.vertices) - 2 for p in o.data.polygons))
if MODUS == 'vorschau': vorschau(os.path.join(OUT, NAME), opt['kam'][:int(os.environ.get('SICHTEN', 1))], (1000, 760), 62, 48, None, warm=True)
else:
    bpy.context.view_layer.update(); json.dump(fingerpose(NAME, teile), open(os.path.join(OUT, NAME + '_griff.json'), 'w'))
    backen(NAME, teile, OUT, opt['gr'], uv=opt.get('uv', True), rand=opt.get('rand', .004), ao_weite=opt.get('ao', .4), extra=[e for e in extra if e.type == 'MESH'])
    ausgeben(NAME, teile, OUT, extra + hilfen)
print('FERTIG', NAME)
