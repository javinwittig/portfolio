"""Nebelmoor mit versunkener Rakete.  blender -b -P welt.py -- <bauen|probe|platte|karte|umgebung|gras|packen> <zielordner> [webordner]
Gleiche Maße wie im Browser: x nach rechts, z nach oben, -y zur Kamera. Der Wasserspiegel liegt bei z = WASSER."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from werkzeug import *
MODUS, OUT = argumente()[:2]
sc = start(); random.seed(7); rng = np.random.default_rng(7)
WASSER, KAM, BLICK = -1.5, Vector((0, -7, .3)), math.radians(3.6)
FOV, SEITEN = math.radians(40), 2.2
BILD = os.path.join(HIER, 'bilder'); sin, cos, pi = math.sin, math.cos, math.pi
O = bpy.context.scene.collection.objects


# ---------------------------------------------------------------- Boden
def rausch2(x, y, s, saat):
    """Weiches Wertrauschen mit vier Oktaven, 0..1"""
    g = np.random.default_rng(saat).random((64, 64)); aus = 0; amp = .5; tot = 0
    for o in range(4):
        u, v = x * s * 2 ** o + 17.3 * o, y * s * 2 ** o + 9.1 * o; i, j = np.floor(u).astype(int), np.floor(v).astype(int); a, b = u - i, v - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
        h = lambda p, q: g[p % 64, q % 64]
        aus = aus + amp * ((h(i, j) * (1 - a) + h(i + 1, j) * a) * (1 - b) + (h(i, j + 1) * (1 - a) + h(i + 1, j + 1) * a) * b); tot += amp; amp *= .5
    return aus / tot


def hoehe(x, y):
    """Bodenhöhe über dem Wasser: flache Inseln, in der Mitte eine offene Wasserfläche."""
    x, y = np.asarray(x, float), np.asarray(y, float); t = y + 7
    n = rausch2(x, y * 1.6, .085, 3) * .75 + rausch2(x, y, .4, 5) * .25
    offen = np.exp(-((x - 1.0 - .08 * t) / (2.2 + t * .20)) ** 2)            # Fahrrinne
    ufer = np.clip((np.abs(x - 1) - 3.2 - t * .1) / 9, 0, 1) * .16
    return (n - .6 - offen * .16 + ufer + np.clip((t - 60) / 60, 0, 1) * .25) * 1.1


def boden():
    ys = -7 + 4 * (1.06 ** np.arange(0, 66)); n = 220; vs, fs = [], []
    for y in ys:
        b = (y + 7) * 1.15 + 6; xs = np.linspace(-b, b, n); hs = np.clip(hoehe(xs, np.full(n, y)), -.5, .5); vs += [(a, y, WASSER + c) for a, c in zip(xs, hs)]
    for j in range(len(ys) - 1):
        for i in range(n - 1): a = j * n + i; fs.append((a, a + 1, a + n + 1, a + n))
    me = bpy.data.meshes.new('boden'); me.from_pydata(vs, [], fs); o = bpy.data.objects.new('boden', me); O.link(o)
    for p in me.polygons: p.use_smooth = True
    m = M('erde'); v = m.map((1, 1, 1)); n = m.noise(v, 1.3, 8, .65); c = m.ramp(n, [(.3, '#2a1c11'), (.55, '#5a4028'), (.75, '#8a6a45')]); m.bump(m.noise(v, 9, 8, .7), .9, .08); me.materials.append(m.out(c, .85)); return o


def wasser():
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 150, WASSER)); o = bpy.context.object; o.name = 'wasser'; m = M('wasser'); p = m.n('NewGeometry').outputs['Position']
    def w(sx, sy, s, d=3): q = m.n('Mapping'); m.link(p, q.inputs[0]); q.inputs['Scale'].default_value = (sx, sy, 1); return m.noise(q.outputs[0], s, d, .5)
    h = m.math('ADD', m.math('MULTIPLY', w(.5, 1.6, 1.4), .55), m.math('MULTIPLY', w(1, 3.4, 4.2), .14)); m.bump(h, .22, .05)
    m.bsdf.inputs['IOR'].default_value = 1.6; o.data.materials.append(m.out('#120b06', .045)); return o


# ---------------------------------------------------------------- Pflanzen
def halm_mat(n, a, b, c):
    m = M(n); r = m.n('ObjectInfo').outputs['Random']; g = m.n('NewGeometry'); isl = g.outputs['Random Per Island']; f = m.math('ADD', m.math('MULTIPLY', r, .5), m.math('MULTIPLY', isl, .5)); col = m.ramp(f, [(.1, a), (.5, b), (.9, c)]); z = m.step(m.sep(m.co)[2], 0, .35)
    mat = m.out(m.mix(z, '#2c1d10', col), .7); t = m.n('BsdfTranslucent'); m.link(col, t.inputs[0]); mi = m.n('MixShader'); mi.inputs[0].default_value = .42; aus = next(n for n in m.t.nodes if n.type == 'OUTPUT_MATERIAL'); m.link(m.bsdf.outputs[0], mi.inputs[1]); m.link(t.outputs[0], mi.inputs[2]); m.link(mi.outputs[0], aus.inputs[0]); return mat


def bueschel(n, hoch, breit, dick, mat, saat, bogen=.5, seg=6):
    r = random.Random(saat); vs, fs = [], []
    for _ in range(n):
        a = r.uniform(0, 2 * pi); d = breit * math.sqrt(r.random()); x, y = d * cos(a), d * sin(a); h = hoch * r.uniform(.45, 1.); nei = r.uniform(.05, 1) * bogen; ri = a + r.uniform(-.9, .9); q = r.uniform(0, 2 * pi); w = dick * r.uniform(.6, 1.2); b = len(vs); knick = r.uniform(.5, .8) if r.random() < .16 else 9
        px, pz = 0., 0.; wi = nei * .25
        for i in range(seg + 1):
            u = i / seg; ww = w * (1 - u) ** .7 + .0004; bx, by = x + px * cos(ri), y + px * sin(ri); vs += [(bx - ww * cos(q), by - ww * sin(q), pz), (bx + ww * cos(q), by + ww * sin(q), pz)]
            wi += nei / seg * (1.3 if u < knick else 6); px += sin(wi) * h / seg; pz += cos(wi) * h / seg
        for i in range(seg): j = b + 2 * i; fs.append((j, j + 1, j + 3, j + 2))
    me = bpy.data.meshes.new('gras'); me.from_pydata(vs, [], fs); me.materials.append(mat); return me


def dolde(hoch, saat, mat, dick=.006):
    """Vertrocknete Doldenblüte: gebogener Stiel, Strahlen, kleine Köpfchen."""
    r = random.Random(saat); bm = bmesh.new()
    def rohr(pts, r0, r1, n=5):
        ringe = []
        for i, p in enumerate(pts):
            u = i / (len(pts) - 1); d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); a = d.orthogonal().normalized(); b = d.cross(a); rr = r0 + (r1 - r0) * u; ringe.append([bm.verts.new(p + (a * cos(2 * pi * k / n) + b * sin(2 * pi * k / n)) * rr) for k in range(n)])
        for a, b in zip(ringe, ringe[1:]):
            for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    def kopf(p, d, g):
        n = r.randint(9, 15); a0 = d.orthogonal().normalized(); b0 = d.cross(a0)
        for k in range(n):
            a = 2 * pi * k / n + r.uniform(-.2, .2); e = p + (a0 * cos(a) + b0 * sin(a)) * g * r.uniform(.6, 1) + d * g * r.uniform(.5, .9); rohr([p, p.lerp(e, .6) + d * g * .1, e], dick * .22, dick * .16, 3)
            if r.random() < .85: bmesh.ops.create_icosphere(bm, subdivisions=1, radius=g * r.uniform(.09, .17), matrix=Matrix.Translation(e) @ Matrix.Diagonal((1, 1, .5, 1)))
    nx, ny = r.uniform(-.25, .25), r.uniform(-.25, .25); st = [Vector((nx * u * u * hoch + .012 * sin(u * 9 + saat), ny * u * u * hoch, u * hoch)) for u in (i / 9 for i in range(10))]; rohr(st, dick, dick * .5); d = (st[-1] - st[-2]).normalized(); kopf(st[-1], d, hoch * r.uniform(.05, .09))
    for _ in range(r.randint(1, 4)):
        i = r.randint(4, 8); a = r.uniform(0, 2 * pi); l = hoch * r.uniform(.12, .3); s = Vector((cos(a) * .6, sin(a) * .6, .9)).normalized(); p = [st[i] + (s * u + Vector((0, 0, u * u * .25))) * l for u in (0, .35, .7, 1)]; rohr(p, dick * .5, dick * .3, 4); kopf(p[-1], (p[-1] - p[-2]).normalized(), hoch * r.uniform(.03, .06))
    me = bpy.data.meshes.new('dolde'); bm.to_mesh(me); bm.free(); me.materials.append(mat); return me


def pflanzen():
    GR = halm_mat('gras', '#5b3f22', '#a07a4a', '#cda873'); DO = halm_mat('dolde', '#24160c', '#3a2514', '#5a3d22')
    g = [bueschel(90, h, b, .0075, GR, i, bo) for i, (h, b, bo) in enumerate(((.55, .3, .5), (.7, .26, .4), (.42, .36, .7), (.85, .22, .35), (.6, .4, .6)))]; duenn = [bueschel(26, h, .2, .006, GR, 20 + i, .5) for i, h in enumerate((.6, .8, .5))]; do = [dolde(h, 40 + i, DO, .007) for i, h in enumerate((1.3, 1.6, 1.05, 1.45, 1.8, 1.2, .9))]
    def setze(me, x, y, z, s, neig=.12): o = bpy.data.objects.new('p', me); O.link(o); o.location = (x, y, z); o.scale = (s, s, s * rng.uniform(.8, 1.2)); o.rotation_euler = (rng.normal(0, neig), rng.normal(0, neig), rng.uniform(0, 6.3))
    n = 26000; t = 6.5 + 75 * rng.random(n) ** 1.7; x = (rng.random(n) * 2 - 1) * (t * .95 + 2); y = t - 7; h = hoehe(x, y); wahl = rng.random(n); zahl = 0
    for i in range(n):
        if h[i] > .0 and wahl[i] < .42 + h[i] * 4: setze(g[i % 5], x[i], y[i], WASSER + min(h[i], .5) - .03, rng.uniform(.6, 1.15) * (1 + t[i] * .006)); zahl += 1
        elif h[i] > -.09 and wahl[i] < .12: setze(duenn[i % 3], x[i], y[i], WASSER - .04, rng.uniform(.5, 1.)); zahl += 1
    m = 1500; t = 7.5 + 40 * rng.random(m) ** 1.6; x = (rng.random(m) * 2 - 1) * (t * .85 + 1); y = t - 7; h = hoehe(x, y); kl = rausch2(x, y, .22, 11)
    for i in range(m):
        if h[i] > -.06 and kl[i] > .5 and abs(x[i]) > 1.2 + t[i] * .1: setze(do[i % 7], x[i], y[i], WASSER + min(max(h[i], -.02), .5) - .03, rng.uniform(.75, 1.25)); zahl += 1
    print('PFLANZEN', zahl)


# ---------------------------------------------------------------- Rakete
def verwittern(mat, unten=None, stark=1.):
    """Legt Schmutz, Rost und Ablauf-Schlieren über ein vorhandenes Material."""
    m = M.__new__(M); m.mat = mat; m.t = mat.node_tree; m.bsdf = next(n for n in m.t.nodes if n.type == 'BSDF_PRINCIPLED'); m._co = None; s = m.bsdf.inputs['Base Color']
    if s.is_linked: c = s.links[0].from_socket
    else: r = m.n('RGB'); r.outputs[0].default_value = s.default_value; c = r.outputs[0]
    pos = m.n('NewGeometry').outputs['Position']; q = m.n('Mapping'); m.link(pos, q.inputs[0]); q.inputs['Scale'].default_value = (1.7, 1.7, .16); schl = m.noise(q.outputs[0], 1.6, 6, .62); gr = m.noise(pos, .5, 8, .66); fe = m.noise(pos, 3.6, 8, .7)
    c = m.mix(.55 * stark, c, '#86583a'); c = m.mix(m.math('MULTIPLY', m.step(schl, .4, .68), .8 * stark), c, '#3b2413', 'MULTIPLY'); c = m.mix(m.math('MULTIPLY', m.step(gr, .5, .62), .62 * stark), c, '#5a3a22'); c = m.mix(m.step(m.math('ADD', fe, m.math('MULTIPLY', m.math('SUBTRACT', gr, .5), .8)), .66, .7), c, '#2a180d')
    z = m.sep(pos)[2]; nass = m.math('SUBTRACT', 1., m.step(m.math('ADD', z, m.math('MULTIPLY', m.math('SUBTRACT', fe, .5), 1.2)), WASSER + .15, WASSER + 1.1)); c = m.mix(m.math('MULTIPLY', nass, .85), c, '#1c120a')
    ob = m.math('MULTIPLY', m.step(m.sep(m.n('NewGeometry').outputs['Normal'])[2], .35, .9), m.step(fe, .36, .6)); c = m.mix(m.math('MULTIPLY', ob, .55 * stark), c, '#a3835c')       # Staub und Moos auf der Oberseite
    m.link(c, s); m.set(m.bsdf.inputs['Roughness'], m.math('SUBTRACT', m.math('MULTIPLY_ADD', fe, .3, .5), m.math('MULTIPLY', nass, .35))); m.set(m.bsdf.inputs['Metallic'], 0.)
    for l in list(m.bsdf.inputs['Normal'].links): m.t.links.remove(l)
    m.bump(m.math('ADD', m.math('MULTIPLY', fe, .5), m.math('MULTIPLY', gr, .9)), .75, .09); return mat


def rakete():
    F = 44 / 365; ga = Matrix.Scale(F, 4) @ Matrix.Translation((24.12, -29.79, -315)); namen = ['Circle', 'Circle.001', 'Circle.002', 'Circle.003', 'Circle.008']; obs = []
    with bpy.data.libraries.load(os.path.join(HIER, 'rakete.blend')) as (a, b): b.objects = [n for n in namen if n in a.objects]
    for im in bpy.data.images:
        n = 'rakete_image-100.png' if im.name.startswith('image-1000') else 'rakete_artemis2-.png' if im.name.startswith('artemis2') else None
        if n: im.filepath = os.path.join(BILD, n); im.source = 'FILE'; im.reload(); im.colorspace_settings.name = 'sRGB'
    GRAU = plast('duese', '#6c6259', '#3c332c', .6)
    teile = [o for o in b.objects if o]
    for o in teile: O.link(o)
    bpy.context.view_layer.update()
    for o in teile:
        w = o.matrix_world.copy(); o.modifiers.clear(); o.parent = None; o.data = o.data.copy(); o.data.transform(ga @ w); o.matrix_world = Matrix.Identity(4)
        if not o.data.materials or not o.data.materials[0]: o.data.materials.clear(); o.data.materials.append(GRAU)
        for sl in o.material_slots: sl.material = sl.material or GRAU
        for p in o.data.polygons: p.use_smooth = True
        o.data.set_sharp_from_angle(angle=.7); obs.append(o)
    R = 16.5 * F; kern = next(o for o in obs if o.name.startswith('Circle') and max(v.co.z for v in o.data.vertices) > 30 and min(v.co.z for v in o.data.vertices) < 1); haupt = [kern]
    # Hülle verfeinern, Beulen drücken, Löcher reißen
    s = kern.modifiers.new('s', 'SUBSURF'); s.subdivision_type = 'SIMPLE'; s.levels = s.render_levels = 4; apply_mods(kern); me = kern.data; co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    wi, z = np.arctan2(co[:, 1], co[:, 0]), co[:, 2]; r = np.hypot(co[:, 0], co[:, 1]); n1 = rausch2(np.cos(wi) * 3 + 9, z * .5 + np.sin(wi) * 3, .55, 21); n2 = rausch2(np.cos(wi) * 6 + 3, z + np.sin(wi) * 6, 1.4, 22); d = -.16 * np.clip((n1 - .55) / .2, 0, 1) - .035 * (n2 - .5); f = np.where(r > .3, 1 + d / np.maximum(r, .3), 1); co[:, 0] *= f; co[:, 1] *= f; me.vertices.foreach_set('co', co.ravel()); me.update()
    loecher = [(-2.75, 25.2, 1.3, 1.5), (-.62, 13.2, 1.1, 1.5), (-2.6, .3, 1.7, .8), (-2.72, 9.5, .9, .8), (-.72, 23.8, .7, 1.0)]; mitte = np.empty(len(me.polygons) * 3, 'f4'); me.polygons.foreach_get('center', mitte); mitte = mitte.reshape(-1, 3); pw, pz = np.arctan2(mitte[:, 1], mitte[:, 0]), mitte[:, 2]; weg = np.zeros(len(pw), bool); za = rausch2(pw * 4 + 30, pz * 2, .9, 31)
    for a, h, b, c in loecher: dw = (pw - a + pi) % (2 * pi) - pi; weg |= (dw * R / b) ** 2 + ((pz - h) / c) ** 2 + (za - .5) * 1.9 < .62
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(weg)[0]], context='FACES'); bm.to_mesh(me); bm.free(); q = kern.modifiers.new('d', 'SOLIDIFY'); q.thickness = .09; apply_mods(kern)
    INN, ROST = plast('innen', '#1c120b', '#0c0704', .9), plast('rost', '#4a2c18', '#24140a', .8); extra = []
    ring = lambda z, rr, h, mat, dick=.06: lathe('ring', [(rr - dick, z), (rr, z), (rr, z + h), (rr - dick, z + h), (rr - dick, z)], 96, mat)
    for i in range(22): extra.append(ring(.4 + i * 1.25, R - .16, .07, ROST, .16))                                            # Spanten innen
    for i in range(36): a = 2 * pi * i / 36; extra.append(box('str', (.05, .1, 27.4), ((R - .24) * cos(a), (R - .24) * sin(a), 14), (0, 0, a), ROST, 0))
    extra.append(zyl('kernrohr', .55, 27, (0, 0, 14), mat=INN, b=0))
    AUS = plast('aussen', '#8a5a34', '#4c2c17', .7)
    for i in range(108):
        a = 2 * pi * i / 108
        if abs((a + R90 + .12 + pi) % (2 * pi) - pi) > .72: extra.append(box('rip', (.075, .045, 3.3), ((R + .02) * cos(a), (R + .02) * sin(a), 20.4), (0, 0, a), AUS, .012, 1))   # Zwischentank
    for z in (.25, 7.2, 18.6, 22.2, 27.6): extra.append(ring(z, R + .055, .16, AUS, .12))
    for a0, rr in ((-pi / 2 + .82, .17), (-pi / 2 - 1.05, .12)):          # Leitungsschacht und Treibstoffleitung
        x, y = (R + rr * .8) * cos(a0), (R + rr * .8) * sin(a0); extra.append(zyl('leitung', rr, 26.5, (x, y, 14), mat=AUS, b=.05, seg=24)); extra += [box('sch', (rr * 3.1, rr * 2.3, .14), (x, y, 2.2 + i * 1.45), (0, 0, a0 + R90), ROST, .02, 1) for i in range(18)]
    for q1 in (-1, 1):
        for q2 in (-1, 1): extra.append(lathe('glocke', [(.28, 0), (.3, -.5), (.42, -.9), (.62, -1.5), (.76, -2.2), (.83, -2.9), (.79, -2.9), (.7, -2.2), (.55, -1.5), (.25, -.6)], 48, ROST, (q1 * .95, q2 * .95, .2)))
    # Schriftzug, aufgemalt und abgeblättert
    fm = M('farbe'); pos = fm.co; n = fm.noise(pos, 1.5, 10, .7); fl = fm.noise(pos, 7, 6, .7); fm.set(fm.bsdf.inputs['Alpha'], fm.math('SUBTRACT', 1., fm.step(fm.math('ADD', n, fm.math('MULTIPLY', fm.math('SUBTRACT', fl, .5), .45)), 0.645, .67))); FA = fm.out(fm.mix(fm.step(fl, .4, .7), '#efe2cb', '#c9b391'), .7)
    t = text('JAVIN WITTIG', 3.55, 0, mat=FA, art='breit', abstand=1.03); apply_tf(t, True); bm = bmesh.new(); bm.from_mesh(t.data)
    for ax in (0, 1):
        lo, hi = min(v.co[ax] for v in bm.verts), max(v.co[ax] for v in bm.verts)
        for i in range(1, int((hi - lo) / .12) + 1): no = [0, 0, 0]; no[ax] = 1; c = [0, 0, 0]; c[ax] = lo + i * .12; bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=c, plane_no=no)
    lo, hi = min(v.co.x for v in bm.verts), max(v.co.x for v in bm.verts); print('SCHRIFT', hi - lo); k = 26.2 / (hi - lo)
    for v in bm.verts: a = -pi / 2 - .12 - v.co.y * k / R; v.co = Vector(((R + .1) * cos(a), (R + .1) * sin(a), 16.0 + (v.co.x - (lo + hi) / 2) * k))
    bm.normal_update(); bm.to_mesh(t.data); bm.free(); sw = t.modifiers.new('s', 'SHRINKWRAP'); sw.target = kern; sw.wrap_method = 'NEAREST_SURFACEPOINT'; sw.wrap_mode = 'ABOVE_SURFACE'; sw.offset = .035; apply_mods(t)
    fertig = set()
    for o in obs + extra:
        for sl in o.material_slots:
            if sl.material and sl.material.name not in fertig: fertig.add(sl.material.name); verwittern(sl.material, stark=.55 if sl.material in (INN, ROST) else 1.)
    # Rechter Booster abgebrochen, der andere bleibt am Rumpf
    boost = next(o for o in obs if o.name.startswith('Circle.001')); nase = next(o for o in obs if o.name.startswith('Circle.003')); dues = next(o for o in obs if o.name.startswith('Circle.008')); rest = [o for o in obs if o not in (boost, nase, dues)]
    def haelfte(o, seite):
        k = o.copy(); k.data = o.data.copy(); O.link(k); bm = bmesh.new(); bm.from_mesh(k.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y * seite < 0], context='VERTS'); bm.to_mesh(k.data); bm.free(); return k
    dran = [haelfte(o, 1) for o in (boost, nase, dues)]; ab = [haelfte(o, -1) for o in (boost, nase, dues)]
    for o in (boost, nase, dues): bpy.data.objects.remove(o)
    haupt = join(rest + extra + [t] + dran, 'wrack'); teil = join(ab, 'booster')
    # Lage: Heck links im Wasser, Spitze rechts oben im Dunst. Modell: Achse z, Schrift zeigt nach -y
    def lage(o, wo, richtung, roll=0): z = Vector(richtung).normalized(); x = Vector((0, -1, 0)); x = (x - z * x.dot(z)).normalized(); y = z.cross(x); r = Matrix((x, y, z)).transposed().to_4x4() @ Matrix.Rotation(R90 + roll, 4, 'Z'); o.matrix_world = Matrix.Translation(wo) @ r
    lage(haupt, (-19.6, 32.5, WASSER + .5), (cos(math.radians(15.5)), .12, sin(math.radians(15.5)))); lage(teil, (19, 47, WASSER - .3), (.8, .5, .3), .6)
    # Kabel hängen herunter
    kb = []; mw = haupt.matrix_world
    for i in range(16):
        h = rng.uniform(5, 34); a = -pi / 2 + rng.uniform(.2, 1.1); p = mw @ Vector((R * cos(a) * 1.02, R * sin(a) * 1.02, h)); l = rng.uniform(1, max(1.2, min(5.5, p.z - WASSER))); q = p + Vector((rng.uniform(-.6, 1.6), rng.uniform(-.4, 0), -l * rng.uniform(.2, .75))); m_ = (p + q) / 2 + Vector((0, 0, -l * .5)); kb.append(tube('kb', [p, p.lerp(m_, .55) + Vector((0, 0, -.1)), m_, q] if i % 3 else [p, p + Vector((.05, -.05, -l * .5)), p + Vector((.12, -.05, -l))], rng.uniform(.018, .045), ROST, 6))
    join(kb, 'kabel'); return haupt


# ---------------------------------------------------------------- Licht, Dunst, Kamera
def himmel():
    w = sc.world; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); a = t.nodes.new('ShaderNodeOutputWorld'); b = t.nodes.new('ShaderNodeBackground'); c = t.nodes.new('ShaderNodeTexCoord'); s = t.nodes.new('ShaderNodeSeparateXYZ'); r = t.nodes.new('ShaderNodeValToRGB'); t.links.new(c.outputs['Generated'], s.inputs[0]); t.links.new(s.outputs[2], r.inputs[0])
    e = r.color_ramp.elements; e[0].position, e[0].color = 0, rgb('#dcb48c'); e[1].position, e[1].color = 1, rgb('#b08a6a'); x = e.new(.25); x.color = rgb('#cfa57d')
    t.links.new(r.outputs[0], b.inputs[0]); b.inputs[1].default_value = 1.; t.links.new(b.outputs[0], a.inputs[0])
    l = bpy.data.lights.new('sonne', 'SUN'); l.energy, l.angle, l.color = float(os.environ.get('SONNE', 7)), math.radians(9), (1, .83, .64); o = bpy.data.objects.new('sonne', l); O.link(o); o.rotation_euler = Vector(eval(os.environ.get('RICHT', '(.72, .12, -.62)'))).to_track_quat('-Z', 'Y').to_euler()


def dunst():
    def kasten(n, h, dichte, farbe):
        o = box(n, (300, 210, h), (0, 97, WASSER + h / 2 - .01), b=0); o.data.materials.clear(); m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); a = t.nodes.new('ShaderNodeOutputMaterial'); v = t.nodes.new('ShaderNodeVolumeScatter'); v.inputs['Color'].default_value = rgb(farbe); v.inputs['Density'].default_value = dichte; v.inputs['Anisotropy'].default_value = .35; t.links.new(v.outputs[0], a.inputs['Volume']); o.data.materials.append(m); return o
    d = float(os.environ.get('DUNST', .72)); kasten('d1', 60, .0095 * d, '#f6e0c6'); kasten('d2', 2.6, .008 * d, '#f8e6d0'); kasten('d3', 1.1, .014 * d, '#f9e9d6')


def kamera():
    c = bpy.data.objects.new('kam', bpy.data.cameras.new('kam')); O.link(c); sc.camera = c; c.location = KAM; c.rotation_euler = (R90 + BLICK, 0, 0); c.data.sensor_fit = 'VERTICAL'; c.data.angle = FOV; c.data.clip_end = 500; return c


def rendern(pfad, w, h, spp, exr=False, roh=False):
    r = sc.render; r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100; c = sc.cycles; c.samples = spp; c.use_denoising = not roh; c.denoiser = 'OPENIMAGEDENOISE'; c.max_bounces = 6; c.volume_bounces = 2; c.transparent_max_bounces = 16; c.use_adaptive_sampling = not roh; c.adaptive_threshold = .02; r.use_persistent_data = False
    sc.view_settings.view_transform = 'Raw' if roh else 'AgX'; sc.view_settings.look = 'None' if roh else 'AgX - Medium High Contrast'; r.image_settings.file_format = 'OPEN_EXR' if exr else 'PNG'
    if exr: r.image_settings.color_depth = '16'
    r.filepath = pfad; bpy.ops.render.render(write_still=True); print('BILD', os.path.basename(pfad))


def karte():
    """Rot: 8 / Abstand, Grün: Wasser. Für Tiefenverschiebung und Wellen im Browser."""
    for o in list(bpy.data.objects):
        if o.name in ('d1', 'd2', 'd3'): bpy.data.objects.remove(o)
    bpy.data.objects['wasser'].pass_index = 1; m = bpy.data.materials.new('karte'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); a, e, c, d, i, q = (t.nodes.new('ShaderNode' + n) for n in ('OutputMaterial', 'Emission', 'CombineXYZ', 'CameraData', 'ObjectInfo', 'Math')); q.operation = 'DIVIDE'; q.inputs[0].default_value = 8
    t.links.new(d.outputs['View Z Depth'], q.inputs[1]); t.links.new(q.outputs[0], c.inputs[0]); t.links.new(i.outputs['Object Index'], c.inputs[1]); t.links.new(c.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], a.inputs[0]); bpy.context.view_layer.material_override = m
    t = sc.world.node_tree; next(n for n in t.nodes if n.type == 'BACKGROUND').inputs[1].default_value = 0


def vordergrund():
    """Gräser und Dolden als freigestellte Karten für den Bildrand, ohne Dunst."""
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    GR = halm_mat('gras2', '#4a311a', '#8a6539', '#bd9661'); DO = halm_mat('dolde2', '#1d120a', '#342012', '#5a3d22'); himmel(); r = np.random.default_rng(int(os.environ.get('SAAT', 1)))
    def setze(me, x, y, s): o = bpy.data.objects.new('p', me); O.link(o); o.location = (x, y, 0); o.scale = (s,) * 3; o.rotation_euler = (r.normal(0, .09), r.normal(0, .09), r.uniform(0, 6.3))
    b = [bueschel(130, h, w, .0055, GR, 60 + i, .5, 9) for i, (h, w) in enumerate(((.62, .2), (.8, .16), (.5, .26)))]; d = [dolde(h, 80 + i, DO, .0062) for i, h in enumerate((1.15, 1.45, .95, 1.3, 1.65, 1.05))]
    for i in range(30): u = r.random(); setze(b[i % 3], -1.0 + 2.0 * u, r.uniform(-.25, .25), r.uniform(.7, 1.1) * (1.05 - .5 * u))
    for i in range(15): u = r.random() ** 1.3; setze(d[i % 6], -.95 + 1.8 * u, r.uniform(-.25, .25), r.uniform(.8, 1.12) * (1.02 - .42 * u))
    c = bpy.data.objects.new('kam', bpy.data.cameras.new('kam')); O.link(c); sc.camera = c; c.location = (0, -9, .88); c.rotation_euler = (R90, 0, 0); c.data.type = 'ORTHO'; c.data.ortho_scale = 2.4; sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'


def lade(n):
    im = bpy.data.images.load(os.path.join(OUT, n)); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; a = np.empty(w * h * 4, 'f4'); im.pixels.foreach_get(a); return a.reshape(h, w, 4)


def schrumpf(a, k): h, w = a.shape[0] // k * k, a.shape[1] // k * k; return a[:h, :w].reshape(h // k, k, w // k, k, 4).mean((1, 3))


def webp(a, pfad, q, alpha=False):
    h, w = a.shape[:2]; im = bpy.data.images.new('w', w, h, alpha=alpha); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED' if alpha else 'NONE'; im.pixels.foreach_set(np.clip(a, 0, 1).astype('f4').ravel()); im.file_format = 'WEBP'; im.filepath_raw = pfad; im.save(quality=q)


def packen(ziel):
    """Fertige Renderings abstimmen und als Webdateien schreiben."""
    c = lade('platte.png')[..., :3]; L = (c * (.3, .59, .11)).sum(-1, keepdims=True); H, W = c.shape[:2]; y = np.linspace(0, 1, H)[:, None, None]; x = np.linspace(-1, 1, W)[None, :, None]     # Zeile 0 ist unten
    N = .66 + (L - .66) * (1.32 + .22 * np.clip(1 - y * 2.2, 0, 1)); N = N * (1 - .13 * np.clip(1 - y * 2.4, 0, 1)) + .04 * np.clip(1 - np.hypot(x + .75, (y - .95) * 1.1), 0, 1); N = np.where(N > .86, .86 + (N - .86) * .5, N); N = np.where(N < .16, .16 * np.exp((N - .16) / .16), N)
    c = (L + (c - L) * .95) * (N / np.maximum(L, .02)) * (1., .985, .955)      # Kontrast nur über die Helligkeit, sonst kippen dunkle Stellen ins Rote
    c = np.dstack([c, np.ones((H, W))]); webp(c, os.path.join(ziel, 'platte.webp'), 86); webp(schrumpf(c, 2), os.path.join(ziel, 'platte_klein.webp'), 84)
    k = lade('karte.exr'); t = np.sqrt(np.clip(k[..., 0], 0, 1)); webp(schrumpf(np.dstack([t, np.clip(k[..., 1], 0, 1), t * 0, t * 0 + 1]), 2), os.path.join(ziel, 'karte.webp'), 92)
    e = schrumpf(lade('umgebung.exr'), 2); h, w = e.shape[:2]; im = bpy.data.images.new('e', w, h, float_buffer=True); im.colorspace_settings.name = 'Linear Rec.709'; im.pixels.foreach_set(e.astype('f4').ravel()); im.file_format = 'HDR'; im.filepath_raw = os.path.join(ziel, 'umgebung.hdr'); im.save(); print('UMGEBUNG', e[..., :3].mean((0, 1)), e[..., :3].max())
    for i in (1, 2):
        g = lade(f'gras_{i}.png'); a = g[..., 3:]; f = g[..., :3]; L = (f * (.3, .59, .11)).sum(-1, keepdims=True); f = L + (f - L) * .7; v = a[..., 0] > .02
        for _ in range(3): m = np.zeros_like(f); n = np.zeros(v.shape); [(m.__iadd__(np.roll(f * v[..., None], s_, ax)), n.__iadd__(np.roll(v, s_, ax))) for ax in (0, 1) for s_ in (-1, 1)]; neu = (~v) & (n > 0); f[neu] = m[neu] / n[neu][:, None]; v |= neu       # Rand auffüllen, sonst dunkle Säume
        webp(np.dstack([f, a]), os.path.join(ziel, f'gras_{i}.webp'), 84, True)


PLATTE = os.path.join(OUT, 'welt.blend')
if MODUS == 'packen': packen(argumente()[2])
elif MODUS == 'bauen': boden(); wasser(); pflanzen(); rakete(); himmel(); dunst(); kamera(); bpy.ops.wm.save_as_mainfile(filepath=PLATTE)
elif MODUS == 'gras': vordergrund(); sc.view_settings.exposure = -.3; rendern(os.path.join(OUT, f"gras_{os.environ.get('SAAT', 1)}.png"), 1536, 1184, 128)
else:
    bpy.ops.wm.open_mainfile(filepath=PLATTE); sc = bpy.context.scene; O = sc.collection.objects; geraet(sc)
    bpy.data.objects.remove(bpy.data.objects['sonne']); himmel(); sc.view_settings.exposure = float(os.environ.get('HELL', -.02))
    if 'DUNST' in os.environ: [bpy.data.objects.remove(bpy.data.objects[n]) for n in ('d1', 'd2', 'd3')]; dunst()
    if MODUS == 'probe': rendern(os.path.join(OUT, f"welt_{os.environ.get('NAME', 'probe')}.png"), 880, 400, 64)
    elif MODUS == 'platte': rendern(os.path.join(OUT, 'platte.png'), 3840, 1746, 200)
    elif MODUS == 'karte': karte(); rendern(os.path.join(OUT, 'karte.exr'), 1920, 873, 24, True, True)
    elif MODUS == 'umgebung':
        c = sc.camera; c.location = (0, -.4, .3); c.rotation_euler = (R90, 0, 0); c.data.type = 'PANO'; c.data.panorama_type = 'EQUIRECTANGULAR'; sc.view_settings.exposure = 0; rendern(os.path.join(OUT, 'umgebung.exr'), 1024, 512, 160, True, False)
print('FERTIG')
