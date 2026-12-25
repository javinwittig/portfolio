"""Szene aufsetzen, zusätzliche Formen, Vorschau-Render, Texturen backen, GLB schreiben."""
import bpy, bmesh, math, os, sys, json, struct
import numpy as np
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bausteine import *

HIER = os.path.dirname(os.path.abspath(__file__))
R90 = math.pi / 2


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; geraet(sc)
    sc.world = bpy.data.worlds.new('w')
    return sc


def geraet(sc):
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'OPTIX'; p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'


# ---------------------------------------------------------------- Formen
def schrift(art='breit'):
    n = f'greifer-{art}.ttf'
    return bpy.data.fonts.get(n) or bpy.data.fonts.load(os.path.join(HIER, 'schrift', n))


def text(s, groesse, tiefe=.002, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, art='schmal', fase=0, ausr='CENTER', abstand=1., aufl=4):
    """Buchstaben als echte Geometrie, liegt in der XY-Ebene und steht nach +Z heraus."""
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.font = schrift(art); cu.size = groesse
    cu.extrude = tiefe / 2; cu.bevel_depth = fase; cu.bevel_resolution = 2; cu.offset = -fase
    cu.align_x = ausr; cu.align_y = 'CENTER'; cu.space_character = abstand; cu.resolution_u = aufl
    ob = bpy.data.objects.new('t_' + s[:8], cu); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob)
    ob = bpy.data.objects.new('t_' + s[:8], me); bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler = loc, rot
    from bausteine import _finish
    return _finish(ob, mat, 30)


def umriss(w, d, r, seg=6):
    """Rechteck mit runden Ecken als Punktliste."""
    r = min(r, w / 2 - 1e-4, d / 2 - 1e-4); pts = []
    for cx, cy, a0 in ((w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180), (w / 2 - r, -d / 2 + r, 270)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def prisma(name, pts, h, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, b=.006, seg=3, winkel=40):
    """Extrudiert einen Umriss (XY) nach Z, mittig, mit Fase."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, -h / 2)) for x, y in pts]; f = bm.faces.new(vs)
    e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, vec=(0, 0, h), verts=[v for v in e['geom'] if isinstance(v, bmesh.types.BMVert)])
    ob = from_bm(name, bm, mat, loc, rot, 30)
    return bevel(ob, b, seg, winkel) if b else ob


def platte(name, w, d, h, r=.02, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, b=.006, seg=3, rs=6):
    return prisma(name, umriss(w, d, r, rs), h, loc, rot, mat, b, seg)


def zyl(name, r, h, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, b=.006, seg=48, loch=0):
    """Zylinder mit runden Kanten, mittig, Achse Z."""
    z = h / 2; k = [(b * (1 - math.sin(a)), b * (1 - math.cos(a))) for a in (0, .52, 1.05, R90)]
    p = [(r - x, -z + y) for x, y in reversed(k)] if b else [(r, -z)]
    p = [(r - b + b * math.sin(a), -z + b - b * math.cos(a)) for a in (0, .52, 1.05, R90)] if b else [(r, -z)]
    q = [(x, -y) for x, y in reversed(p)]
    if loch: p = [(loch, -z)] + p; q = q + [(loch, z), (loch, -z)]
    else: p = [(0, -z)] + p; q = q + [(0, z)]
    return lathe(name, p + q, seg, mat, loc, rot, 40)


def schraube(loc, rot=(0, 0, 0), r=.014, mat=None, kopf=.6):
    """Zylinderkopfschraube mit Innensechskant, steht nach +Z heraus."""
    h = r * kopf; k = zyl('schr', r, h, mat=mat, b=r * .16, seg=20)
    s = prisma('six', [(r * .55 * math.cos(i * math.pi / 3), r * .55 * math.sin(i * math.pi / 3)) for i in range(6)], h, (0, 0, h * .45), b=0)
    schneiden(k, s); k.location, k.rotation_euler = Vector(loc) + euler(rot) @ Vector((0, 0, h / 2)), rot
    return k


def euler(r):
    from mathutils import Euler
    return Euler(r).to_matrix()


def schneiden(ob, *werkz, art='DIFFERENCE'):
    bpy.context.view_layer.update()
    for w in werkz:
        m = ob.modifiers.new('b', 'BOOLEAN'); m.operation, m.object, m.solver = art, w, 'EXACT'
        apply_mods(ob); bpy.data.objects.remove(w)
    for p in ob.data.polygons: p.use_smooth = True
    ob.data.set_sharp_from_angle(angle=math.radians(35))
    return ob


def loft(name, ringe, mat=None, zu=True, smooth=40, zyklisch=True):
    """Verbindet gleich lange Punktringe zu einer Haut."""
    bm = bmesh.new(); vs = [[bm.verts.new(p) for p in r] for r in ringe]; n = len(vs[0])
    for a, b in zip(vs, vs[1:]):
        for i in range(n if zyklisch else n - 1):
            j = (i + 1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
    if zu:
        bm.faces.new(vs[0]); bm.faces.new(vs[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return from_bm(name, bm, mat, smooth=smooth)


def spiegeln(ob, achse=0):
    k = ob.copy(); k.data = ob.data.copy(); bpy.context.scene.collection.objects.link(k)
    m = Matrix.Identity(4); m[achse][achse] = -1
    bpy.context.view_layer.update(); k.matrix_world = m @ ob.matrix_world
    apply_tf(k, True); k.data.flip_normals(); return k


def kopie(ob, loc=None, rot=None, schieben=None):
    k = ob.copy(); k.data = ob.data.copy(); bpy.context.scene.collection.objects.link(k)
    if loc: k.location = loc
    if rot: k.rotation_euler = rot
    if schieben: k.location = Vector(k.location) + Vector(schieben)
    return k


def bild_uv(ob, w, h, ebene='xy'):
    """Eigene UV-Ebene 'Bild' für Aufkleber und Drucke (0..1 über w x h, um den Ursprung)."""
    uv = ob.data.uv_layers.get('Bild') or ob.data.uv_layers.new(name='Bild'); a, b = ('xyz'.index(c) for c in ebene)
    for l in ob.data.loops:
        c = ob.data.vertices[l.vertex_index].co; uv.data[l.index].uv = (c[a] / w + .5, c[b] / h + .5)
    return ob


def bildmat(name, pfad, rough=.4, bump=0, dreck=.12, rand=None):
    m = M(name); t = m.n('TexImage'); t.image = bpy.data.images.load(pfad, check_existing=True); t.extension = 'EXTEND'
    u = m.n('UVMap'); u.uv_map = 'Bild'; m.link(u.outputs[0], t.inputs[0])
    n = m.noise(m.map((1, 1, 1)), 6, 6, .65); c = m.mix(m.math('MULTIPLY', m.step(n, .5, .75), dreck), t.outputs[0], '#8a7f70', 'MULTIPLY')
    if rand:
        e = m.math('ADD', m.edges(.02), m.math('MULTIPLY', m.math('SUBTRACT', m.noise(m.map((1, 1, 1)), 30, 5, .7), .5), .5)); c = m.mix(m.step(e, .2, .26), c, rand)
    return m.out(c, m.math('MULTIPLY_ADD', n, .2, rough - .1))


# ---------------------------------------------------------------- Materialien
def lack(name, farbe, dunkel, rough=.38, kratzer=.5, unter='#c9c7c2', korn=.05):
    """Pulverlack: feine Orangenhaut, abgestoßene Kanten, ein paar Kratzer."""
    m = M(name); v = m.map((1, 1, 1))
    n = m.noise(v, 2.4, 6, .62); c = m.mix(m.math('MULTIPLY', m.step(n, .42, .8), .4), farbe, dunkel)
    roh = m.math('MULTIPLY', m.math('SUBTRACT', m.noise(v, 11, 7, .72), .5), .55)
    kante = m.step(m.math('ADD', m.edges(.012), roh), .175, .2)
    st = m.noise(m.map((3, 55, 3)), 1.6, 3, .55); fl = m.step(m.noise(v, 3.1, 4, .6), .56, .66)
    kr = m.math('MULTIPLY', m.math('MULTIPLY', m.step(st, .69, .705), fl), kratzer)
    ab = m.math('MAXIMUM', m.math('MULTIPLY', kante, kratzer), kr, clamp=True)
    c = m.mix(ab, c, unter)
    m.bump(m.math('SUBTRACT', m.math('MULTIPLY', m.noise(v, 90, 2, .5), .4), m.math('MULTIPLY', ab, .6)), korn, .006)
    return m.out(c, m.math('ADD', m.math('MULTIPLY_ADD', n, .22, rough - .11), m.math('MULTIPLY', ab, .12)))


def gummi(name='gummi', farbe='#232426', rough=.72):
    m = M(name); v = m.map((1, 1, 1)); n = m.noise(v, 5, 6, .65)
    c = m.mix(m.math('MULTIPLY', m.step(n, .5, .8), .5), farbe, '#4a4b4c'); m.bump(m.noise(v, 70, 3, .6), .12, .004)
    return m.out(c, m.math('MULTIPLY_ADD', n, .2, rough - .1))


def alu(name='alu', farbe='#c9cbcc', dunkel='#8d9194', rough=.32, strich=(3, 60, 60)):
    m = M(name); v = m.map((1, 1, 1)); n = m.noise(v, 2.2, 5, .6); f = m.noise(m.map(strich), 2.6, 4, .65)
    c = m.mix(m.math('MULTIPLY', m.step(n, .45, .8), .5), farbe, dunkel); m.bump(f, .05, .003)
    return m.out(c, m.math('ADD', m.math('MULTIPLY_ADD', f, .22, rough - .11), m.math('MULTIPLY', m.step(n, .5, .8), .1)), 1.)


def stahl(name='stahl'): return alu(name, '#a9adb0', '#6d7276', .26, (14, 14, 14))


def plast(name, farbe, dunkel=None, rough=.42, korn=.06):
    m = M(name); v = m.map((1, 1, 1)); n = m.noise(v, 3.2, 6, .6)
    c = m.mix(m.math('MULTIPLY', m.step(n, .45, .8), .35), farbe, dunkel or farbe); m.bump(m.noise(v, 120, 2, .5), korn, .004)
    return m.out(c, m.math('MULTIPLY_ADD', n, .2, rough - .1))


# ---------------------------------------------------------------- Vorschau
def _flaeche(name, loc, ziel, w, h, watt, farbe=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy, l.color = w, h, watt, farbe
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(ziel) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o


def vorschau(pfad, kameras, groesse=(1100, 800), linse=60, spp=48, boden=None, mitte=(0, 0, 0), warm=False):
    """kameras: Liste aus (Position, Ziel). Schreibt pfad_0.png, pfad_1.png, …"""
    sc = bpy.context.scene; w = sc.world; w.use_nodes = True
    bg = next((n for n in w.node_tree.nodes if n.type == 'BACKGROUND'), None) or w.node_tree.nodes.new('ShaderNodeBackground')
    ot = next((n for n in w.node_tree.nodes if n.type == 'OUTPUT_WORLD'), None) or w.node_tree.nodes.new('ShaderNodeOutputWorld'); w.node_tree.links.new(bg.outputs[0], ot.inputs[0])
    bg.inputs[0].default_value = (.62, .42, .27, 1) if warm else (.82, .86, .9, 1); bg.inputs[1].default_value = .62 if warm else .5
    hilf = [_flaeche('k', Vector(mitte) + Vector((-2.4, -2.2, 3.4)), mitte, 1.6, 1.6, 230 if warm else 190, (1, .84, .66) if warm else (1, .96, .9)), _flaeche('r', Vector(mitte) + Vector((3, 1.4, 2)), mitte, .7, 2.6, 160 if warm else 110, (1, .86, .7) if warm else (1, 1, 1))]
    if boden is not None:
        bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, boden)); b = bpy.context.object; b.data.materials.append(plast('b', '#dcdedd', rough=.7, korn=0)); hilf.append(b)
    c = bpy.data.objects.new('kam', bpy.data.cameras.new('kam')); sc.collection.objects.link(c); sc.camera = c; c.data.lens = linse; hilf.append(c)
    sc.render.resolution_x, sc.render.resolution_y = groesse; sc.cycles.samples = spp; sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.render.image_settings.file_format = 'PNG'
    vers = [o for o in bpy.data.objects if o.name.startswith('k_')]
    for o in vers: o.hide_render = True
    for i, (p, z) in enumerate(kameras):
        c.location = p; c.rotation_euler = (Vector(z) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f'{pfad}_{i}.png'; bpy.ops.render.render(write_still=True)
    for o in vers: o.hide_render = False
    for o in hilf: bpy.data.objects.remove(o)


# ---------------------------------------------------------------- Zusammenfassen, abwickeln, backen
def knoten(name, obs, ursprung=(0, 0, 0)):
    """Fügt Teile zu einem Knoten zusammen, setzt den Drehpunkt und glättet die Normalen nach Fläche."""
    bpy.context.view_layer.update()
    for o in obs:
        if not o.data.uv_layers.get('Bild'): o.data.uv_layers.new(name='Bild')
        if o.data.users > 1: o.data = o.data.copy()
        m = Matrix.Translation(-Vector(ursprung)) @ o.matrix_world; o.data.transform(m); o.matrix_world = Matrix.Identity(4)
        if m.determinant() < 0: o.data.flip_normals()
    o = join(obs, name); o.data.name = name
    w = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); w.keep_sharp = True; w.weight = 60; apply_mods(o)
    o.location = ursprung; bpy.context.view_layer.update(); return o


def koll(name, ob_oder_pts, eltern=None):
    """Konvexer Kollisionskörper, nur Punkte zählen."""
    if isinstance(ob_oder_pts, (list, tuple)):
        bm = bmesh.new(); [bm.verts.new(p) for p in ob_oder_pts]; bmesh.ops.convex_hull(bm, input=bm.verts); o = from_bm('k_' + name, bm, smooth=0)
    else:
        o = ob_oder_pts; o.name = 'k_' + name; apply_tf(o, True)
        bm = bmesh.new(); bm.from_mesh(o.data); r = bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.delete(bm, geom=list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)}), context='VERTS'); bm.to_mesh(o.data); bm.free()
    o.hide_render = True; return o


def kbox(name, size, loc=(0, 0, 0), rot=(0, 0, 0)): return koll(name, box('x', size, loc, rot, b=0))


LEER = -100.
def _px(im, rand):
    a = np.empty(im.size[0] * im.size[1] * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], 4); voll = a[..., 0] > LEER + 1
    for _ in range(rand):
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            neu = np.roll(voll, d, ax) & ~voll; a[neu] = np.roll(a, d, ax)[neu]; voll |= neu
    a[~voll] = np.median(a[voll][::97], 0) if voll.any() else 0
    return a
_srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.clip(x, 1e-9, None) ** (1 / 2.4) - .055)


def _schreib(a, pfad, q):
    h, w = a.shape[:2]; a = np.clip(a, 0, 1).astype('f4'); a[..., 3] = 1
    im = bpy.data.images.new('s', w, h, alpha=False); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(a.ravel()); im.file_format = 'WEBP'; im.filepath_raw = pfad; im.save(quality=q); bpy.data.images.remove(im)


def backen(name, obs, ziel, gr=1024, n_teil=1, ao_einzeln=False, ao_weite=.6, rand=.004, extra=(), winkel=60, uv=True, q=(86, 82, 84), nur_ao=False):
    """Wickelt alle Knoten gemeinsam ab und schreibt _a (Farbe), _n (Normalen), _o (AO, Rauheit, Metall)."""
    sc = bpy.context.scene
    w, h = gr if isinstance(gr, tuple) else (gr, gr)
    for o in obs:
        l = o.data.uv_layers.get('UVMap') or o.data.uv_layers.new(name='UVMap'); o.data.uv_layers.active = l; l.active_render = True
    def wahl(xs):
        bpy.ops.object.select_all(action='DESELECT')
        for o in xs: o.select_set(True)
        bpy.context.view_layer.objects.active = xs[0]
    wahl(obs)
    if uv:
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(winkel), island_margin=0, area_weight=.3, scale_to_bounds=False)
        bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=rand, rotate=True, shape_method='AABB')
        bpy.ops.object.mode_set(mode='OBJECT')
    mats = {s.material for o in obs for s in o.material_slots if s.material}
    def bild(t, bw, bh, farbe):
        im = bpy.data.images.new(t, bw, bh, alpha=False, float_buffer=True); im.colorspace_settings.name = 'Linear Rec.709' if farbe else 'Non-Color'; im.pixels.foreach_set(np.full(bw * bh * 4, LEER, 'f4'))
        for m in mats:
            tr = m.node_tree; n = tr.nodes.get('BAKE') or tr.nodes.new('ShaderNodeTexImage'); n.name = 'BAKE'; n.image = im
            for x in tr.nodes: x.select = False
            n.select = True; tr.nodes.active = n
        return im
    def emi(art):
        for m in mats:
            t = m.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); aus = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
            if art == 'zurueck': t.links.new(b.outputs[0], aus.inputs[0]); continue
            e = t.nodes.get('EMI') or t.nodes.new('ShaderNodeEmission'); e.name = 'EMI'
            def wert(s, d):
                if s.is_linked: t.links.new(s.links[0].from_socket, d); return
                for l in list(d.links): t.links.remove(l)
                v = s.default_value; d.default_value = (tuple(v) if hasattr(v, '__len__') else (v, v, v, 1)) if hasattr(d.default_value, '__len__') else v
            if art == 'farbe': wert(b.inputs['Base Color'], e.inputs[0])
            else:
                c = t.nodes.get('ORM') or t.nodes.new('ShaderNodeCombineXYZ'); c.name = 'ORM'; wert(b.inputs['Roughness'], c.inputs[1]); wert(b.inputs['Metallic'], c.inputs[2]); t.links.new(c.outputs[0], e.inputs[0])
            t.links.new(e.outputs[0], aus.inputs[0])
    kw = dict(use_clear=False, margin=0); pf = os.path.join(ziel, name); sc.render.bake.use_selected_to_active = False
    fest = [o for o in bpy.data.objects if o.type == 'MESH' and o not in obs and o not in extra]
    for o in fest: o.hide_render = True
    rp = max(6, int(w * rand * .9))
    if not nur_ao:
        im = bild('a', w, h, True); emi('farbe'); sc.cycles.samples = 24; bpy.ops.object.bake(type='EMIT', **kw); a = _px(im, rp); a[..., :3] = _srgb(a[..., :3]); _schreib(a, pf + '_a.webp', q[0])
        im = bild('o', w, h, False); emi('orm'); sc.cycles.samples = 16; bpy.ops.object.bake(type='EMIT', **kw); orm = _px(im, rp); emi('zurueck')
    else: orm = np.ones((h, w, 4), 'f4')
    aow, aoh = w // 2, h // 2; im = bild('ao', aow, aoh, False); sc.world.light_settings.distance = ao_weite; sc.cycles.samples = 96
    if ao_einzeln:
        for o in obs:
            for x in obs: x.hide_render = x is not o
            wahl([o]); bpy.ops.object.bake(type='AO', **kw)
        for x in obs: x.hide_render = False
        wahl(obs)
    else: bpy.ops.object.bake(type='AO', **kw)
    ao = _px(im, rp // 2 + 1)[..., 0]; ao = (ao + np.roll(ao, 1, 0) + np.roll(ao, 1, 1) + np.roll(ao, (1, 1), (0, 1))) / 4 if False else ao
    orm[..., 0] = ao.repeat(2, 0).repeat(2, 1)
    klein = orm[:h // 2 * 2, :w // 2 * 2].reshape(h // 2, 2, w // 2, 2, 4).mean((1, 3)); _schreib(klein, pf + '_o.webp', q[2])
    if not nur_ao:
        im = bild('n', w // n_teil, h // n_teil, False); sc.cycles.samples = 16; bpy.ops.object.bake(type='NORMAL', **kw); _schreib(_px(im, rp), pf + '_n.webp', q[1])
    for o in fest: o.hide_render = False
    print('BACKEN', name, w, h, 'Dreiecke', sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons))


def ausgeben(name, obs, ziel, extra=()):
    """GLB nur mit Geometrie: Knoten, Kollisionskörper (k_…) und leere Marker."""
    for o in bpy.data.objects: o.hide_render = False
    alle = list(obs) + list(extra)
    for o in alle:
        if o.type != 'MESH': continue
        o.data.materials.clear()
        for n in [l.name for l in o.data.uv_layers]:
            if o.name.startswith('k_') or (n == 'Bild' and not o.get('bild_uv')) or (n == 'UVMap' and o.get('bild_uv')): o.data.uv_layers.remove(o.data.uv_layers[n])
    bpy.ops.object.select_all(action='DESELECT')
    for o in alle: o.select_set(True)
    pf = os.path.join(ziel, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=pf, export_format='GLB', use_selection=True, export_materials='NONE', export_apply=True, export_animations=False, export_yup=True, export_extras=False, export_normals=True, export_texcoords=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False)
    _quant(pf)


def _quant(pfad):
    """Normalen auf 8 Bit, UVs auf 16 Bit (KHR_mesh_quantization)."""
    d = open(pfad, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); alt = d[28 + n:]; art = {}
    for m in j.get('meshes', []):
        for p in m['primitives']:
            for k, i in p['attributes'].items(): art[i] = k
    neu = bytearray()
    for i, a in enumerate(j['accessors']):
        v = j['bufferViews'][a['bufferView']]; roh = alt[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
        if art.get(i) == 'NORMAL':
            f = np.frombuffer(roh, '<f4').reshape(-1, 3); q = np.zeros((len(f), 4), 'i1'); q[:, :3] = np.round(np.clip(f, -1, 1) * 127); roh = q.tobytes(); a.update(componentType=5120, normalized=True); v['byteStride'] = 4
        elif art.get(i) == 'TEXCOORD_0':
            roh = np.round(np.clip(np.frombuffer(roh, '<f4'), 0, 1) * 65535).astype('<u2').tobytes(); a.update(componentType=5123, normalized=True); v['byteStride'] = 4; a.pop('min', None); a.pop('max', None)
        while len(neu) % 4: neu.append(0)
        v['byteOffset'] = len(neu); v['byteLength'] = len(roh); neu += roh
    while len(neu) % 4: neu.append(0)
    j['buffers'] = [dict(byteLength=len(neu))]
    for k in ('extensionsUsed', 'extensionsRequired'): j[k] = sorted(set(j.get(k, []) + ['KHR_mesh_quantization']))
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
    open(pfad, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(neu)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(neu), b'BIN\0') + bytes(neu)); print('GLB', os.path.basename(pfad), 28 + len(t) + len(neu))


def marker(name, loc, rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(o); o.location, o.rotation_euler = loc, rot; return o


def argumente(): return sys.argv[sys.argv.index('--') + 1:]
