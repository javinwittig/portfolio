"""Baut die Werkstatt.  Aufruf: blender -b --factory-startup -P szene.py -- <tuch.npz> <ziel.blend>"""
import bpy, sys, os, math, random
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *
HERE = os.path.dirname(os.path.abspath(__file__))
TUCH, ZIEL = sys.argv[sys.argv.index('--') + 1:][:2]
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
GR = {}                                   # Gruppen: jede bekommt später eine eigene Textur


def G(group, *obs):
    for o in obs:
        GR.setdefault(group, []).append(o)
        o['gruppe'] = group
    return obs[0]


R = lambda a, b: random.uniform(a, b)
# Farben
ROT, ROT2 = '#c8321f', '#8f1f14'
PETROL, PETROL2 = '#2f5450', '#1b3431'
birke = plywood('Multiplex')
rotlack = plywood('Multiplex rot', (ROT, ROT2), axis_face=2, layers=7, thick=.5)
brett_m = plywood('Multiplex Brett', None, axis_face=2, layers=5, thick=.2)
tisch_m = wood('Eiche', '#b48a5c', '#7d5633', 0, 4.2, (.42, .62), .35)
nuss = wood('Nussbaum', '#7a4d2f', '#35200f', 0, 8, (.3, .5), .2)
kiefer = wood('Kiefer', '#dbb27c', '#a8743f', 2, 6, (.5, .7))
roh = wood('Kugel roh', '#e3c79c', '#bb9058', 2, 5, (.55, .75))
messing = metal('Messing', '#d9a84e', '#6d4a1c', .2, .16)
stahl = metal('Stahl', '#b9bcbd', '#6d6a66', .28, .2, (60, 2, 60), .35)
dunkel = metal('Gusseisen', '#4a4b4c', '#2a2623', .45, .2)
wandfarbe = paint('Wandfarbe', PETROL, PETROL2, .62, .18, 2.2, '#9a8a68')
emaille = paint('Emaille aussen', '#20302c', '#131c1a', .16, .02, 3)
emaille_i = paint('Emaille innen', '#efe9da', '#d9cfb8', .25, .02, 3)
gummi = paint('Gummi', '#262523', '#191817', .7, .1)
weiss = paint('Papier', '#e9e2d2', '#cdbf9f', .8, .05)
ocker = paint('Ocker', '#d39a2c', '#a26f16', .4)
blau = paint('Lack blau', '#2f5f86', '#1c3c58', .35, .1, 5, '#caa678')
gruen = paint('Lack gruen', '#5a7a43', '#3a5229', .35, .1, 5, '#caa678')

# ------------------------------------------------------------- Tisch + Wand
y = -4.6
for i in range(6):
    w = 1.55
    cut = R(-5, 5)
    for a, b in ((-14.5, cut), (cut, 14.5)):
        o = box(f'Bohle{i}', (b - a - .02, w - .025, .5), ((a + b) / 2, y + w / 2, -.25 + R(-.012, .012)), mat=tisch_m, b=.035)
        G('tisch', o)
    y += w
for x_ in (-7.25, 7.25):
    G('tisch', box('Zarge', (14.49, .3, 1.6), (x_, -4.2, -1.32), mat=tisch_m, b=.03))
x = -24.4
while x < 24:
    G('wand', box('Paneel', (1.23, .2, 21), (x + .62, 5.35 + R(-.015, .015), 8), mat=wandfarbe, b=.06, seg=2))
    x += 1.25

# ------------------------------------------------------------- Schneidematte
def matte():
    m = M('Schneidematte')
    c = m.sep(m.co)
    def grid(v, step, w):
        f = m.math('ABSOLUTE', m.math('SUBTRACT', m.math('FRACT', m.math('ADD', m.math('DIVIDE', v, step), 100.5)), .5))
        return m.math('LESS_THAN', f, w / step)
    g = m.math('MAXIMUM', grid(c[0], 1., .013), grid(c[1], 1., .013))
    g2 = m.math('MAXIMUM', grid(c[0], .2, .006), grid(c[1], .2, .006))
    inside = m.math('MULTIPLY', m.math('LESS_THAN', m.math('ABSOLUTE', c[0]), 4.61), m.math('LESS_THAN', m.math('ABSOLUTE', c[1]), 2.61))
    n = m.noise(m.map(), 1.3, 6, .65)
    base = m.mix(m.step(n, .4, .75), '#2d5a49', '#24483c')
    k = m.math('MULTIPLY', inside, m.math('MAXIMUM', g, m.math('MULTIPLY', g2, .35)))
    k = m.math('MULTIPLY', k, m.math('SUBTRACT', 1., m.math('MULTIPLY', m.step(m.noise(m.map(), 6, 5, .7), .5, .7), .6)))
    col = m.mix(m.math('MULTIPLY', k, .75), base, '#c9d3a8')
    cuts = m.noise(m.map((.35, 9, 1)), 7, 2, .5)
    cut = m.step(cuts, .7, .715)
    col = m.mix(m.math('MULTIPLY', cut, .5), col, '#172c25')
    m.bump(m.math('SUBTRACT', m.math('MULTIPLY', m.noise(m.map(), 60, 2, .5), .4), cut), .2, .01)
    return m.out(col, m.math('MULTIPLY_ADD', n, .2, .5))
G('matte', box('Matte', (9.8, 5.8, .06), (.15, -.55, .03), (0, 0, -.045), matte(), .02, 2))

# ------------------------------------------------------------- Buchstaben
HB = 1.32
font = bpy.data.fonts.load(os.path.join(HERE, 'schrift', 'DelaGothicOne-Regular.ttf'))
def letter(ch, h=HB, d=.5):
    cu = bpy.data.curves.new('T', 'FONT')
    cu.body, cu.font, cu.size = ch, font, 1
    cu.resolution_u = 10
    o = bpy.data.objects.new('B_' + ch, cu)
    sc.collection.objects.link(o)
    bpy.context.view_layer.update()
    s = h / CAP
    cu.size = s
    cu.extrude, cu.bevel_depth, cu.bevel_resolution = d / 2 - .035, .035, 3
    cu.offset = -.03
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    o = bpy.data.objects.new('B_' + ch, me)
    sc.collection.objects.link(o)
    co = np.array([v.co for v in me.vertices])
    lo, hi = co.min(0), co.max(0)
    me.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -lo[1], 0)))
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005)
    bm.to_mesh(me); bm.free()
    _ = [setattr(p, 'use_smooth', True) for p in me.polygons]
    me.set_sharp_from_angle(angle=math.radians(30))
    me.materials.clear(); me.materials.append(rotlack)
    return o, hi[0] - lo[0]
_c = bpy.data.curves.new('m', 'FONT'); _c.body, _c.font, _c.size = 'I', font, 1
_o = bpy.data.objects.new('m', _c); sc.collection.objects.link(_o); bpy.context.view_layer.update()
CAP = _o.dimensions.y; bpy.data.objects.remove(_o)

def zeile(word, z, y0, gap, x0=0):
    ls = [letter(c) for c in word]
    tot = sum(w for _, w in ls) + gap * (len(ls) - 1)
    x = x0 - tot / 2
    for i, (o, w) in enumerate(ls):
        o.rotation_euler = (math.radians(90), 0, R(-.055, .055))
        o.location = (x + w / 2, y0 + R(-.07, .07), z)
        o.name = f'buchstabe_{word}_{i}_{word[i]}'
        G('name', o)
        x += w + gap
    return tot
w2 = zeile('WITTIG', .062, -.2, .1)
w1 = zeile('JAVIN', .062 + HB + .2, -.16, .12, .12)
print('BREITE', w1, w2)
G('name', box('brett', (max(w1, w2) + .5, .95, .2), (.05, -.18, .062 + HB + .1), (0, 0, .008), brett_m, .02, 2))

# ------------------------------------------------------------- Planetenmodell
OX, OY = -9.55, .5
planeten = [  # Zeile im Datensatz, Radius (Erde), Einstrahlung (Erde), vom Modell erkannt
    (1849, 1.458, 1.44, 1), (2784, 1.12, 1.40, 1), (3283, 1.29, 1.20, 1), (3329, 1.60, .81, 0), (4765, 1.06, .75, 1),
    (579, 1.03, .67, 1), (4946, 1.55, .67, 0), (699, 1.16, .60, 1), (6097, 1.045, .373, 1), (5079, 1.17, .30, 1)]
farben = [
    planet('P1849', ['#7e2a17', '#d0672c', '#e8b56a', '#b1431f', '#f0d3a0', '#8b3018'], freq=1.6),
    planet('P2784', ['#e7d9b4', '#c98a3a', '#e9c98a', '#8d5a2b'], mode='swirl'),
    planet('P3283', ['#1f5b6b', '#2c7f86', '#d9c48a', '#5f7d3c', '#efe7cf'], mode='land'),
    roh,
    planet('P4765', ['#274e8c', '#3f7fb5', '#e8e6d8', '#4a7e4a', '#c7b27a'], mode='land', freq=1.2),
    planet('P579', ['#c94f35', '#e9e1cd', '#c94f35', '#efe6d2', '#a83a26'], swirl=.3, freq=1.9),
    roh,
    planet('P699', ['#16384a', '#2e6f7d', '#8fc0b4', '#e6ead8'], mode='swirl', freq=1.3),
    planet('P6097', ['#3a2f55', '#6d5a8c', '#c9b4c4', '#54436f', '#e4d8d2'], swirl=.7, freq=1.3),
    planet('P5079', ['#dfe8e6', '#9fc0cc', '#f4f4ec', '#6f9db3', '#e8efec'], swirl=.9, freq=1.1)]
G('modell', lathe('Sockel', [(0, 0), (1.12, 0), (1.18, .05), (1.18, .13), (1.1, .2), (1.02, .22), (1.0, .27), (.92, .33), (.55, .37), (0, .37)], 96, nuss, (OX, OY, 0)))
G('modell', lathe('Sockelring', [(1.02, .215), (1.055, .215), (1.055, .25), (1.02, .25)], 96, messing, (OX, OY, 0)))
G('modell', lathe('Saeule', [(0, .36), (.3, .36), (.3, .41), (.16, .45), (.12, .52), (.12, .8), (.15, .83), (.15, .88), (.085, .92), (.085, 2.55), (.13, 2.58), (.13, 2.64), (.2, 2.72), (.24, 2.84), (.2, 2.86), (.0, 2.86)], 48, messing, (OX, OY, 0)))
def zahnrad(name, teeth, r, x_, y_, z_, sp=5):
    o = gear(name, teeth, r, .07, .06, .075, messing, (OX + x_, OY + y_, z_), (0, 0, 0), sp)
    return G('modell', o)
zahnrad('rad_haupt', 44, .74, 0, 0, .62, 6)
zahnrad('rad_a', 20, .37, .74 + .37 - .06, 0, .62, 4)
zahnrad('rad_b', 26, .46, -.35, -(.74 + .46 - .06) * .95, .62, 5)
for x_, y_ in ((1.05, 0), (-.35, -1.083)):
    G('modell', lathe('Achse', [(0, 0), (.1, 0), (.1, .06), (.05, .1), (.05, .74), (.075, .75), (.075, .79), (0, .8)], 24, messing, (OX + x_, OY + y_, 0)))
F = .135
sizes = [p[1] * F for p in planeten]
rad = [.8]
for a, b in zip(sizes, sizes[1:]):
    rad.append(rad[-1] + a + b + .025)
print('BAHNEN', [round(r, 3) for r in rad])
winkel = [2.1, 5.2, .6, 3.6, 1.3, 4.6, 2.8, 5.75, .15, 4.05]
for i, (p, r, s, a) in enumerate(zip(planeten, rad, sizes, winkel)):
    zl = 1.0 + (9 - i) * .135                     # Höhe des Arms an der Säule: außen unten
    zp = 2.62 + (r - .8) * .16                    # flache Schale: außen etwas höher
    parts = [lathe('Huelse', [(.088, zl - .055), (.135, zl - .055), (.145, zl), (.135, zl + .055), (.088, zl + .055)], 32, messing)]
    parts.append(tube('Arm', [(.1, 0, zl), (r - .16, 0, zl), (r - .05, 0, zl + .02), (r, 0, zl + .13), (r, 0, zp - s + .02)], .021, messing, 8))
    parts.append(tube('Gegen', [(-.1, 0, zl), (-.42, 0, zl)], .021, messing, 8))
    parts.append(lathe('Gewicht', [(0, -.07), (.05, -.055), (.07, 0), (.05, .055), (0, .07)], 20, messing, (-.44, 0, zl)))
    parts.append(lathe('Teller', [(0, zp - s - .02), (.05, zp - s - .015), (.045, zp - s + .012), (0, zp - s + .02)], 20, messing, (r, 0, 0)))
    arm = join(parts, f'arm_{i}')
    apply_tf(arm, True)
    arm.location, arm.rotation_euler = (OX, OY, 0), (0, 0, a)
    G('modell', arm)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=28, radius=s)
    k = bpy.context.object
    k.name = f'planet_{i}'
    k.data.materials.append(farben[i])
    for f in k.data.polygons: f.use_smooth = True
    k.location = (OX + r * math.cos(a), OY + r * math.sin(a), zp)
    k.rotation_euler = (R(-.4, .4), R(-.4, .4), R(0, 6))
    k['arm'] = i
    G('planeten', k)
glas = M('Gluehglas'); glas.bsdf.inputs['Emission Color'].default_value = rgb('#ffc070'); glas.bsdf.inputs['Emission Strength'].default_value = 6
glas = glas.out('#fff0d8', .3)
sonne = lathe('sonne', [(0, -.34)] + [(.36 * math.cos(t), .36 * math.sin(t)) for t in np.linspace(-1.2, 1.5708, 22)][:-1] + [(0, .36)], 48, glas, (OX, OY, 3.17))
sonne['gruppe'] = 'licht'

# ------------------------------------------------------------- Farbdosen, Pinsel, Kugeln zum Trocknen
def dose(x_, y_, r, h, farbe, name):
    G('klein', lathe(name, [(0, 0), (r * .97, 0), (r, .02), (r, .05), (r * .97, .07), (r * .97, h - .09), (r * 1.02, h - .06), (r * 1.02, h), (r * .9, h), (r * .88, h - .05), (r * .88, h - .2), (0, h - .2)], 48, stahl, (x_, y_, 0), (0, 0, R(0, 6))))
    lack = paint('Lack ' + name, farbe[0], farbe[1], .12, .02, 2)
    G('klein', lathe('Farbe', [(0, h - .19), (r * .89, h - .185)], 48, lack, (x_, y_, 0)))
    # Farbnase am Rand
    G('klein', tube('Nase', [(0, 0, h + .005), (.0, -.03, h - .03), (.0, -.035, h - .2), (0, -.03, h - .2 - R(.05, .25))], .045, lack, 6, loc=(x_ + r * .3, y_ - r * .96, 0), rot=(0, 0, .3)))
dose(-5.35, -2.75, .42, .62, (ROT, ROT2), 'DoseRot')
dose(-6.35, -3.15, .34, .5, ('#2c7f86', '#17474d'), 'DosePetrol')
dose(-4.75, 2.6, .55, .8, ('#d39a2c', '#9d6a14'), 'DoseOcker')
def pinsel(loc, rot, L=2.1, farbe=ROT, holz=kiefer):
    ps = [lathe('Stiel', [(0, 0), (.03, .02), (.045, .2), (.05, L * .35), (.075, L * .62), (.06, L * .72), (.0, L * .72)], 20, holz)]
    ps.append(lathe('Zwinge', [(.062, L * .7), (.075, L * .7), (.08, L * .8), (.085, L * .86), (.06, L * .86)], 20, stahl))
    haar = M('Borsten'); z = haar.sep(haar.co)[2]
    st = haar.noise(haar.map((60, 60, 2)), 3, 3, .6)
    c = haar.mix(haar.step(haar.math('MULTIPLY_ADD', st, .25, z), L * .97, L * 1.0), haar.ramp(st, [(.3, '#8a6a42'), (.7, '#3e2c1a')]), farbe)
    haar.bump(st, .8, .02); haar = haar.out(c, .5)
    ps.append(lathe('Haar', [(.07, L * .85), (.1, L * .93), (.085, L * 1.02), (.03, L * 1.1), (0, L * 1.12)], 24, haar))
    for p in ps: G('klein', p); p.location = loc; p.rotation_euler = rot
pinsel((-7.05, -3.35, .06), (0, math.radians(74.5), .62), 2.0, ROT)
ks = box('Klotz', (1.5, .62, .42), (-12.7, -3.5, .21), (0, 0, .28), kiefer, .03); G('klein', ks)
for i, (dx, s, m_) in enumerate(((-.48, .17, roh), (.02, .21, farben[0]), (.5, .15, roh))):
    c, s_ = math.cos(.28), math.sin(.28)
    G('klein', tube('Spiess', [(0, 0, 0), (R(-.05, .05), 0, 1.0)], .018, kiefer, 6, loc=(-12.7 + dx * c, -3.5 + dx * s_, .3)))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=s, location=(-12.7 + dx * c, -3.5 + dx * s_, 1.36 + s * .5))
    k = bpy.context.object; k.data.materials.append(m_); [setattr(f, 'use_smooth', True) for f in k.data.polygons]; G('klein', k)

# ------------------------------------------------------------- Lineal, Bleistift, Messer, Kreppband, Schrauben
def lineal():
    m = M('Stahllineal'); c = m.sep(m.co)
    def tick(step, w, h):
        f = m.math('ABSOLUTE', m.math('SUBTRACT', m.math('FRACT', m.math('ADD', m.math('DIVIDE', c[0], step), 100.5)), .5))
        return m.math('MULTIPLY', m.math('LESS_THAN', f, w / step), m.math('GREATER_THAN', c[1], .21 - h))
    t = m.math('MAXIMUM', tick(.1, .006, .09), m.math('MAXIMUM', tick(.5, .007, .14), tick(1., .009, .19)))
    b = m.noise(m.map((1, 40, 40)), 4, 3, .6)
    return m.out(m.mix(t, '#c3c6c6', '#1d1c1b'), m.math('MULTIPLY_ADD', b, .2, .22), m.math('SUBTRACT', 1., t))
G('klein', box('Lineal', (5.2, .42, .025), (.9, -2.72, .075), (0, 0, .07), lineal(), .006, 1))
def stift(loc, rot, L, mat_):
    bm = bmesh.new()
    prof = [(.055, 0), (.055, L * .84)]
    g1 = lathe('Stift', prof, 6, mat_, smooth=20)
    g2 = lathe('Spitze', [(.054, L * .838), (.018, L * .96)], 24, roh)
    g3 = lathe('Mine', [(.018, L * .958), (.004, L)], 12, dunkel)
    g4 = lathe('Ende', [(0, -.005), (.05, -.005), (.055, .0)], 6, roh)
    bm.free()
    for g in (g1, g2, g3, g4): G('klein', g); g.location, g.rotation_euler = loc, rot
stift((3.0, -3.25, .055), (0, math.radians(90), .55), 1.75, ocker)
stift((-3.5, -3.75, .055), (0, math.radians(90), -.16), 1.35, blau)
G('klein', lathe('Krepp', [(.3, 0), (.46, 0), (.47, .02), (.47, .26), (.46, .28), (.3, .28), (.29, .26), (.29, .02), (.3, 0)], 64, weiss, (5.35, -2.5, 0), (0, 0, 0)))
G('klein', box('Radier', (.62, .3, .18), (4.5, -3.55, .09), (0, 0, -.5), weiss, .04))
for i in range(11):
    x_, y_ = (R(3.3, 5.0), R(-4.0, -2.9)) if i < 5 else (R(-10.6, -7.6), R(-4.2, -3.5))
    pr = [(0, 0), (.02, .03), (.028, .06)]
    for k in range(9): pr += [(.043, .08 + k * .03), (.03, .095 + k * .03)]
    pr += [(.04, .36), (.095, .41), (.095, .425), (0, .425)]
    o = lathe('Schraube', pr, 18, messing if i % 3 else stahl, (x_, y_, .15 if abs(x_) < 5 and y_ > -3.42 else .095), (math.radians(90), 0, R(0, 6.28)), 30)
    G('klein', o)
def span(loc, rot, n=2.6, w=.2, r0=.05):
    bm = bmesh.new(); prev = None
    for k in range(46):
        t = k / 45 * n * 2 * math.pi; r = r0 + .0125 * t
        a = bm.verts.new((r * math.cos(t), -w / 2 + .1 * t / 6, r * math.sin(t))); b = bm.verts.new((r * math.cos(t), w / 2 + .1 * t / 6, r * math.sin(t)))
        if prev: bm.faces.new((prev[0], prev[1], b, a))
        prev = (a, b)
    o = from_bm('Span', bm, kiefer, loc, rot, 80)
    o.modifiers.new('s', 'SOLIDIFY').thickness = .006; apply_mods(o); [setattr(f, 'use_smooth', True) for f in o.data.polygons]
    o.data.set_sharp_from_angle(angle=math.radians(50)); G('klein', o)
for loc, rz, n in (((5.7, -3.75, .235), .6, 2.4), ((6.15, -3.45, .2), -1.2, 1.9), ((-10.9, -3.75, .22), 2.1, 2.1), ((-4.2, -3.95, .2), 1.1, 1.9), ((12.4, -3.4, .235), -.4, 2.3)):
    span(loc, (0, 0, rz), n)
# Becher mit Pinseln hinten
bx, by = 4.9, 3.1
G('klein', lathe('Becher', [(0, .03), (.46, .03), (.5, 0), (.52, .03), (.52, 1.25), (.545, 1.28), (.5, 1.3), (.48, 1.25), (.48, .08), (0, .08)], 48, emaille_i, (bx, by, 0)))
for a, t, L, f, h in ((.4, .2, 2.3, '#2c7f86', kiefer), (2.2, .17, 2.6, ROT, nuss), (4.0, .22, 2.2, '#d39a2c', kiefer), (5.3, .12, 2.5, '#e6e0d0', nuss)):
    pinsel((bx - .2 * math.cos(a), by - .2 * math.sin(a), .1), (0, t, a), L, f, h)
# Bücher / Holzblöcke hinten links
for i, (s, z, r, m_) in enumerate((((1.9, 1.35, .34), .17, .12, blau), ((1.7, 1.25, .26), .47, -.08, ocker), ((1.5, 1.2, .3), .75, .2, gruen))):
    G('klein', box('Buch', s, (-12.3, 3.2, z), (0, 0, r), m_, .02, 2))
    G('klein', box('Seiten', (s[0] - .06, s[1] - .02, s[2] - .1), (-12.3 + .06 * math.cos(r), 3.2 - .035, z), (0, 0, r), weiss, .005, 1))

# ------------------------------------------------------------- Wandregal und Werkzeug
RZ = 5.35
G('regal', box('Regal', (8.4, 1.3, .22), (8.4, 4.55, RZ), mat=nuss, b=.03))
for x_ in (5.2, 11.4):
    G('regal', box('Winkel', (.14, 1.0, .14), (x_, 4.65, RZ - .2), mat=dunkel, b=.02)); G('regal', box('Winkel', (.14, .14, 1.0), (x_, 5.15, RZ - .62), mat=dunkel, b=.02))
def glasdose(x_, r, h, m_, d):
    G('regal', lathe('Dose', [(0, 0), (r, 0), (r, h), (r * .8, h + .06), (r * .8, h + .1), (0, h + .1)], 40, m_, (x_, 4.5, RZ + .11)))
    G('regal', lathe('Deckel', [(r * .84, h + .08), (r * .84, h + .28), (0, h + .28)], 40, d, (x_, 4.5, RZ + .11)))
glasdose(5.1, .42, .9, ocker, dunkel); glasdose(6.1, .36, .7, weiss, messing); glasdose(6.95, .4, 1.1, gruen, dunkel)
G('regal', box('Kiste', (1.9, 1.0, 1.0), (8.6, 4.5, RZ + .61), (0, 0, .05), birke, .03))
for i, (w, h, m_) in enumerate(((.28, 1.5, blau), (.22, 1.35, weiss), (.34, 1.6, nuss), (.25, 1.4, ocker), (.3, 1.55, gruen))):
    G('regal', box('Buch', (w, 1.0, h), (10.2 + i * .33, 4.55, RZ + .11 + h / 2), (0, 0, 0), m_, .02, 2))
# Säge
bm = bmesh.new()
pts = [(-1.7, .0), (1.1, -.35), (1.1, .55), (-1.7, .35)]
top = [(1.1, .55), (-1.7, .35), (-1.7, 0)]
teeth = [(-1.7 + 2.8 * k / 56, -.35 * k / 56 - (.05 if k % 2 else 0)) for k in range(57)]
vs = [bm.verts.new((a, 0, b)) for a, b in teeth + [(1.1, .55), (-1.7, .35)]]
f = bm.faces.new(vs); ex = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, .025, 0), verts=[v for v in ex['geom'] if isinstance(v, bmesh.types.BMVert)])
G('regal', from_bm('Saege', bm, stahl, (-9.0, 5.1, 5.9), (0, .18, 0), 20))
G('regal', tube('Griff', [(1.0, 0, -.25), (1.25, 0, -.42), (1.75, 0, -.3), (1.72, 0, .1), (1.62, 0, .5), (1.2, 0, .55), (1.0, 0, .3)], .13, nuss, 10, True, (-9.0, 5.06, 5.9), (0, .18, 0)))
G('regal', box('Winkelholz', (.3, .22, 1.3), (-5.9, 5.05, 5.7), (0, .06, 0), nuss, .02)); G('regal', box('Winkelstahl', (1.9, .03, .34), (-4.9, 5.05, 6.2), (0, .06, 0), stahl, .005, 1))
G('regal', tube('Kabel', [(.62 * math.cos(t) + .04 * math.sin(5 * t), .05 * math.sin(3 * t), .78 * math.sin(t) + .03 * math.cos(4 * t)) for t in np.linspace(0, 6 * math.pi, 40)], .05, gummi, 6, False, (-12.4, 5.0, 5.9)))
for x_, z_ in ((-9.9, 6.35), (-5.85, 6.45), (-12.4, 6.72)):
    G('regal', lathe('Nagel', [(0, 0), (.06, 0), (.06, .02), (.025, .03), (.025, .35)], 14, dunkel, (x_, 4.88, z_), (math.radians(-90), 0, 0)))

# ------------------------------------------------------------- Tuch (nur Stoff, darunter ist nichts)
TX, TY = 8.6, .55
d = np.load(TUCH); v, n = d['v'], int(d['n'])
me = bpy.data.meshes.new('tuch')
faces = [(r * n + c, r * n + c + 1, (r + 1) * n + c + 1, (r + 1) * n + c) for r in range(n - 1) for c in range(n - 1)]
v[:, 2] = np.maximum(v[:, 2] - .045, .012)
me.from_pydata(v.tolist(), [], faces); me.validate()
uv = me.uv_layers.new(name='UVMap')
for l in me.loops:
    r, c = divmod(l.vertex_index, n); uv.data[l.index].uv = (c / (n - 1), r / (n - 1))
t = bpy.data.objects.new('tuch', me); sc.collection.objects.link(t); t.location = (TX, TY, 0)
for f in me.polygons: f.use_smooth = True
if sum(f.normal.z for f in me.polygons) < 0: me.flip_normals()
sm = t.modifiers.new('g', 'CORRECTIVE_SMOOTH' if False else 'SMOOTH'); sm.factor, sm.iterations = .5, 5; apply_mods(t)
def leinen():
    m = M('Leinen')
    uvn = m.n('TexCoord').outputs['UV']; c = m.sep(uvn)
    def line(v_, p, w): return m.math('SUBTRACT', 1., m.step(m.math('ABSOLUTE', m.math('SUBTRACT', v_, p)), 0, w))
    s = m.noise(m.map((1, 1, 1)), .7, 7, .62)
    col = m.mix(m.step(s, .38, .72), '#d6ccb8', '#b5a78c')
    fl = m.noise(uvn, 9, 8, .75); col = m.mix(m.math('MULTIPLY', m.step(fl, .66, .74), .28), col, '#7d6a4c')
    hem = None
    for v_ in (c[0], c[1]):
        for p in (.0, 1.):
            q = m.math('LESS_THAN', m.math('ABSOLUTE', m.math('SUBTRACT', v_, p)), .014); hem = q if hem is None else m.math('MAXIMUM', hem, q)
    col = m.mix(m.math('MULTIPLY', hem, .3), col, '#8f7f60')
    fold = None
    for v_ in (c[0], c[1]):
        for p in (.25, .5, .75):
            q = line(v_, p, .006); fold = q if fold is None else m.math('MAXIMUM', fold, q)
    col = m.mix(m.math('MULTIPLY', fold, .16), col, '#8a7a5c')
    m.bsdf.inputs['Sheen Weight'].default_value = .3
    m.bump(m.math('ADD', m.math('MULTIPLY', fold, .7), m.math('MULTIPLY', hem, 1.2)), .5, .03)
    return m.out(col, .92)
t.data.materials.clear(); t.data.materials.append(leinen()); G('tuch', t)

# ------------------------------------------------------------- Pendelleuchte (Drehpunkt = Kabelansatz)
LX, LY, LZ = 1.6, -1.6, 7.0
pr = [(.17, -.42), (.24, -.5), (.34, -.62), (.6, -.78), (.95, -1.0), (1.18, -1.28), (1.22, -1.36), (1.24, -1.37), (1.24, -1.4), (1.21, -1.4)]
schirm = [lathe('schirm_a', pr, 96, emaille), lathe('schirm_i', [(1.21, -1.4), (1.195, -1.36), (1.155, -1.28), (.92, -1.02), (.58, -.81), (.32, -.65), (.15, -.55), (0, -.55)], 96, emaille_i),
          lathe('Fassung', [(0, 0), (.07, 0), (.08, -.1), (.13, -.14), (.15, -.2), (.15, -.4), (.2, -.43), (.2, -.5), (.13, -.52), (.13, -.72), (0, -.72)], 40, messing)]
schirm[1].data.flip_normals()
for o in schirm: G('lampe', o); o.location = (LX, LY, LZ)
birne = lathe('birne', [(0, -.7), (.1, -.72), (.12, -.8), (.24, -.95), (.28, -1.08), (.24, -1.22), (.12, -1.32), (0, -1.35)], 32, glas, (LX, LY, LZ)); birne['gruppe'] = 'licht'

# ------------------------------------------------------------- Licht
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (.2, .25, .32, 1); bg.inputs[1].default_value = .7
def area(name, loc, target, size, power, col):
    l = bpy.data.lights.new(name, 'AREA'); l.shape, l.size, l.size_y, l.energy, l.color = 'RECTANGLE', *size, power, col
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
area('fenster', (-17, -8, 11), (0, 0, 1), (7, 9), 4200, (.66, .8, 1.0))
area('gegenlicht', (16, 1, 12), (4, 1, 1), (5, 5), 1100, (1., .82, .62))
sp = bpy.data.lights.new('lampe_licht', 'SPOT'); sp.energy, sp.color, sp.spot_size, sp.spot_blend, sp.shadow_soft_size = 5200, (1., .74, .44), math.radians(118), .35, .22
o = bpy.data.objects.new('lampe_licht', sp); sc.collection.objects.link(o); o.location = (LX, LY, LZ - 1.2)
cam = bpy.data.cameras.new('cam'); cam.sensor_fit = 'VERTICAL'; cam.angle = math.radians(31)
co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
co.location = (0, -17.5, 5.6); co.rotation_euler = (Vector((0, .3, 2.35)) - co.location).to_track_quat('-Z', 'Y').to_euler()
print('POLY', {g: sum(len(o.data.polygons) for o in obs) for g, obs in GR.items()})
bpy.ops.wm.save_as_mainfile(filepath=ZIEL)
