"""Werkzeugkasten: Formen und prozedurale Materialien für die Werkstatt-Szene."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix


# ---------------------------------------------------------------- Formen
def _finish(ob, mat=None, smooth=35):
    if mat:
        ob.data.materials.clear()
        ob.data.materials.append(mat)
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
        ob.data.set_sharp_from_angle(angle=math.radians(smooth))
    return ob


def from_bm(name, bm, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), smooth=35):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    return _finish(ob, mat, smooth)


def bevel(ob, w, seg=3, angle=30):
    m = ob.modifiers.new('bevel', 'BEVEL')
    m.width, m.segments, m.limit_method, m.angle_limit = w, seg, 'ANGLE', math.radians(angle)
    m.harden_normals = False
    apply_mods(ob)
    for p in ob.data.polygons:
        p.use_smooth = True
    ob.data.set_sharp_from_angle(angle=math.radians(50))
    return ob


def apply_mods(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear()
    ob.data = me


def box(name, size, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, b=.03, seg=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    ob = from_bm(name, bm, mat, loc, rot)
    return bevel(ob, b, seg) if b else ob


def lathe(name, pts, seg=64, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), smooth=38):
    """Drehkörper aus (radius, höhe)-Punkten."""
    bm = bmesh.new()
    rings = []
    for r, z in pts:
        if r < 1e-5:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z))
                          for a in (2 * math.pi * i / seg for i in range(seg))])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            q = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
            q = list(dict.fromkeys(q))
            if len(q) > 2:
                bm.faces.new(q)
    return from_bm(name, bm, mat, loc, rot, smooth)


def tube(name, pts, r, mat=None, res=8, closed=False, loc=(0, 0, 0), rot=(0, 0, 0), smooth_path=True):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth, cu.bevel_resolution, cu.use_fill_caps = r, max(1, res // 2), True
    if smooth_path:
        sp = cu.splines.new('BEZIER')
        sp.bezier_points.add(len(pts) - 1)
        for bp, p in zip(sp.bezier_points, pts):
            bp.co = p
            bp.handle_left_type = bp.handle_right_type = 'AUTO'
    else:
        sp = cu.splines.new('POLY')
        sp.points.add(len(pts) - 1)
        for bp, p in zip(sp.points, pts):
            bp.co = (*p, 1)
    sp.use_cyclic_u = closed
    cu.resolution_u = 8
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(ob)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler = loc, rot
    return _finish(ob, mat, 45)


def gear(name, teeth, r, th, hole, depth, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), spokes=5):
    bm = bmesh.new()
    n = teeth * 6
    prof = [0, .35, 1, 1, .35, 0]
    outer, inner = [], []
    for z in (-th / 2, th / 2):
        o, i_ = [], []
        for k in range(n):
            a = 2 * math.pi * k / n
            rr = r - depth + depth * prof[k % 6]
            o.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
            ri = r - depth - (r - depth) * .2 if spokes else hole
            i_.append(bm.verts.new((ri * math.cos(a), ri * math.sin(a), z)))
        outer.append(o)
        inner.append(i_)
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new((outer[0][k], outer[0][j], outer[1][j], outer[1][k]))
        bm.faces.new((inner[0][k], inner[1][k], inner[1][j], inner[0][j]))
        bm.faces.new((outer[1][k], outer[1][j], inner[1][j], inner[1][k]))
        bm.faces.new((outer[0][k], inner[0][k], inner[0][j], outer[0][j]))
    ob = from_bm(name, bm, mat, smooth=28)
    parts = [ob]
    if spokes:
        ri = (r - depth) * .8
        parts.append(lathe(name + 'hub', [(hole, -th * .8), (r * .24, -th * .8), (r * .24, th * .8), (hole, th * .8)], 32, mat))
        for k in range(spokes):
            a = 2 * math.pi * k / spokes
            m = (ri + r * .2) / 2
            parts.append(box(name + 's', (ri - r * .15, r * .1, th * .7), (m * math.cos(a), m * math.sin(a), 0), (0, 0, a), mat, .006, 1))
    ob = join(parts, name)
    ob.location, ob.rotation_euler = loc, rot
    return ob


def join(obs, name=None):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    if name:
        ob.name = name
    return ob


def apply_tf(ob, loc=False):
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=loc, rotation=True, scale=True)
    return ob


# ---------------------------------------------------------------- Materialien
def rgb(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c) + (1,)


class M:
    """Kleiner Helfer, um Node-Materialien lesbar zu schreiben."""

    def __init__(s, name):
        s.mat = bpy.data.materials.new(name)
        s.mat.use_nodes = True
        s.t = s.mat.node_tree
        s.bsdf = next(n for n in s.t.nodes if n.type == 'BSDF_PRINCIPLED')
        s._co = None

    def n(s, kind, **kw):
        nd = s.t.nodes.new('ShaderNode' + kind)
        for k, v in kw.items():
            setattr(nd, k, v)
        return nd

    def link(s, a, b):
        s.t.links.new(a, b)

    def set(s, sock, v):
        if hasattr(v, 'links') or hasattr(v, 'is_output'):
            s.link(v, sock)
        else:
            sock.default_value = v

    @property
    def co(s):
        if not s._co:
            s._co = s.n('TexCoord').outputs['Object']
        return s._co

    def map(s, scale=(1, 1, 1), loc=(0, 0, 0), rnd=False):
        m = s.n('Mapping')
        s.link(s.co, m.inputs[0])
        m.inputs['Scale'].default_value = scale
        m.inputs['Location'].default_value = loc
        if rnd:   # jedes Objekt bekommt ein eigenes Stück Material
            r = s.n('ObjectInfo').outputs['Random']
            c = s.n('CombineXYZ')
            for i, f in enumerate((37., 23., 11.)):
                s.link(s.math('MULTIPLY', r, f), c.inputs[i])
            s.link(c.outputs[0], m.inputs['Location'])
        return m.outputs[0]

    def noise(s, vec, scale=5, detail=4, rough=.55, dist=0):
        nd = s.n('TexNoise')
        s.link(vec, nd.inputs['Vector'])
        for k, v in (('Scale', scale), ('Detail', detail), ('Roughness', rough), ('Distortion', dist)):
            nd.inputs[k].default_value = v
        return nd.outputs[0]

    def math(s, op, a, b=0., c=0., clamp=False):
        nd = s.n('Math', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            s.set(nd.inputs[i], v)
        return nd.outputs[0]

    def sep(s, vec):
        nd = s.n('SeparateXYZ')
        s.link(vec, nd.inputs[0])
        return nd.outputs

    def step(s, v, lo, hi):
        nd = s.n('MapRange', interpolation_type='SMOOTHSTEP')
        s.set(nd.inputs[0], v)
        nd.inputs[1].default_value, nd.inputs[2].default_value = lo, hi
        nd.inputs[3].default_value, nd.inputs[4].default_value = 0, 1
        return nd.outputs[0]

    def ramp(s, v, stops):
        nd = s.n('ValToRGB')
        s.set(nd.inputs[0], v)
        e = nd.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for el, (p, c) in zip(e, stops):
            el.position, el.color = p, rgb(c) if isinstance(c, str) else (c, c, c, 1)
        return nd.outputs[0]

    def mix(s, f, a, b, mode='MIX'):
        nd = s.n('Mix', data_type='RGBA', blend_type=mode)
        s.set(nd.inputs[0], f)
        s.set(nd.inputs[6], rgb(a) if isinstance(a, str) else a)
        s.set(nd.inputs[7], rgb(b) if isinstance(b, str) else b)
        return nd.outputs[2]

    def edges(s, r=.05):
        """Maske: 1 an Kanten, 0 auf Flächen (über den Bevel-Node)."""
        bv = s.n('Bevel', samples=8)
        bv.inputs[0].default_value = r
        d = s.n('VectorMath', operation='DOT_PRODUCT')
        s.link(bv.outputs[0], d.inputs[0])
        s.link(s.n('NewGeometry').outputs['Normal'], d.inputs[1])
        return s.math('SUBTRACT', 1., d.outputs['Value'])

    def bump(s, h, strength=.3, dist=.02):
        nd = s.n('Bump')
        nd.inputs['Strength'].default_value = strength
        nd.inputs['Distance'].default_value = dist * 1.6
        s.link(h, nd.inputs['Height'])
        s.link(nd.outputs[0], s.bsdf.inputs['Normal'])

    def out(s, color=None, rough=None, metal=None):
        for k, v in (('Base Color', color), ('Roughness', rough), ('Metallic', metal)):
            if v is not None:
                s.set(s.bsdf.inputs[k], rgb(v) if isinstance(v, str) else v)
        return s.mat


def grain(m, light, dark, axis=0, freq=9., rnd=True):
    """Holzmaserung. axis = Faserrichtung."""
    st = [1.6, 1.6, 1.6]; st[axis] = .12
    big = m.noise(m.map(st, rnd=rnd), 1.1, 2, .5, .5)
    rings = m.math('SINE', m.math('MULTIPLY', big, freq * 6.28))
    rings = m.math('MULTIPLY_ADD', rings, .5, .5)
    rings = m.math('POWER', rings, 1.8)
    sf = [26, 26, 26]; sf[axis] = .7
    fib = m.noise(m.map(sf, rnd=rnd), 2.2, 3, .6)
    f = m.math('MULTIPLY_ADD', rings, .42, m.math('MULTIPLY', fib, .62))
    return m.ramp(f, [(.18, light), (.85, dark)]), f


def wood(name, light, dark, axis=0, freq=9., rough=(.45, .68), wear=0.):
    m = M(name)
    col, f = grain(m, light, dark, axis, freq)
    blot = m.noise(m.map((.6, .6, .6), rnd=True), 1.4, 5, .6)
    col = m.mix(m.math('MULTIPLY', m.step(blot, .42, .75), .35), col, dark, 'MULTIPLY')
    if wear:
        e = m.step(m.edges(.06), .02, .3)
        col = m.mix(m.math('MULTIPLY', e, wear), col, light)
    r = m.math('MULTIPLY_ADD', f, rough[1] - rough[0], rough[0])
    m.bump(f, .6, .03)
    return m.out(col, r)


def plywood(name, paint=None, axis_face=1, layers=9., thick=1., light='#dcb887', dark='#a87a4a'):
    """Multiplex: Schichten an den Kanten. Mit paint wird die Fläche lackiert, die Kanten sind abgestoßen."""
    m = M(name)
    face, f = grain(m, light, '#c39a66', 0, 5.)
    c = m.sep(m.co)[axis_face]
    t = m.math('FRACT', m.math('MULTIPLY_ADD', c, layers / thick, .5 + 50))
    fib = m.noise(m.map((9, 9, 9)), 3., 4, .6)
    lay = m.step(m.math('MULTIPLY_ADD', fib, .12, t), .46, .56)
    side = m.mix(lay, light, dark)
    side = m.mix(m.math('MULTIPLY', m.step(fib, .55, .7), .4), side, '#6f4a28')
    nrm = m.sep(m.n('NewGeometry').outputs['Normal'])
    obj_n = m.n('TexCoord').outputs['Normal']
    isface = m.step(m.math('ABSOLUTE', m.sep(obj_n)[axis_face]), .55, .8)
    if paint:
        dirt = m.noise(m.map((1, 1, 1), rnd=True), 2.2, 6, .62)
        pc = m.mix(m.math('MULTIPLY', m.step(dirt, .45, .8), .3), paint[0], paint[1])
        e = m.math('ADD', m.edges(.075), m.math('MULTIPLY', m.math('SUBTRACT', m.noise(m.map((1, 1, 1), rnd=True), 7., 6, .7), .5), .55))
        chip = m.step(e, .1, .13)
        spot = m.step(m.noise(m.map((1, 1, 1), rnd=True), 3.4, 8, .72), .655, .67)
        chip = m.math('MAXIMUM', chip, spot)
        roll = m.noise(m.map((1, 1, 1)), 34., 3, .6)
        face = m.mix(chip, pc, face)
        h = m.math('SUBTRACT', m.math('MULTIPLY', roll, .35), chip)
        rf = m.mix(chip, (.3, .3, .3, 1), (.7, .7, .7, 1))
    else:
        h, rf = f, (.58, .58, .58, 1)
    m.bump(h, .8, .035)
    return m.out(m.mix(isface, side, face), m.mix(isface, (.72, .72, .72, 1), rf))


def metal(name, col, dark, rough=.25, var=.2, brushed=None, tarnish=.5):
    m = M(name)
    s = m.noise(m.map((1, 1, 1), rnd=True), 2.6, 6, .65)
    sc = brushed or (14, 14, 14)
    fine = m.noise(m.map(sc), 3., 4, .7)
    e = m.step(m.edges(.03), .02, .25)
    t = m.math('MULTIPLY', m.step(s, .4, .75), tarnish)
    t = m.math('MULTIPLY', t, m.math('SUBTRACT', 1., e))
    r = m.math('ADD', m.math('MULTIPLY_ADD', fine, var, rough - var * .4), m.math('MULTIPLY', t, .25))
    m.bump(fine, .05, .004)
    return m.out(m.mix(t, col, dark), r, 1.)


def paint(name, col, dark, rough=.35, bump=.12, scale=5., under=None):
    m = M(name)
    n = m.noise(m.map((1, 1, 1), rnd=True), scale, 6, .62)
    c = m.mix(m.math('MULTIPLY', m.step(n, .4, .78), .45), col, dark)
    if under:
        e = m.math('ADD', m.edges(.04), m.math('MULTIPLY', m.math('SUBTRACT', m.noise(m.map((1, 1, 1), rnd=True), 9, 6, .7), .5), .4))
        c = m.mix(m.step(e, .16, .19), c, under)
    m.bump(m.noise(m.map((1, 1, 1)), 22, 4, .6), bump, .01)
    return m.out(c, m.math('MULTIPLY_ADD', n, .25, rough - .1))


def planet(name, bands, axis=(0, 0, 1), swirl=.5, freq=1., mode='bands', rough=.32):
    """Handbemalte Kugel mit sichtbarem Pinselstrich."""
    m = M(name)
    v = m.map((1, 1, 1), rnd=True)
    if mode == 'bands':
        z = m.sep(m.co)[2]
        w = m.noise(m.map((2.2, 2.2, 7), rnd=True), 2.4, 5, .6, .8)
        f = m.math('MULTIPLY_ADD', z, 3.1 * freq, m.math('MULTIPLY_ADD', w, swirl, .5 - swirl / 2))
    elif mode == 'land':
        f = m.noise(v, 5.5 * freq, 7, .58, .3)
    else:
        f = m.noise(m.map((3, 3, 8), rnd=True), 2.0 * freq, 6, .6, 2.2)
    n = len(bands)
    nd = m.n('ValToRGB')
    m.link(f, nd.inputs[0])
    e = nd.color_ramp.elements
    while len(e) < n:
        e.new(.5)
    lo, hi = (.0, 1.) if mode == 'bands' else (.36, .66)
    for i, (el, c) in enumerate(zip(e, bands)):
        el.position, el.color = lo + (hi - lo) * i / (n - 1), rgb(c)
    nd.color_ramp.interpolation = 'B_SPLINE' if mode != 'land' else 'LINEAR'
    st = m.noise(m.map((9, 9, 42), rnd=True), 2.6, 3, .6)
    c = m.mix(m.math('MULTIPLY', m.step(st, .5, .72), .28), nd.outputs[0], '#1c1a18', 'MULTIPLY')
    m.bump(st, .3, .008)
    return m.out(c, m.math('MULTIPLY_ADD', st, .3, rough - .12))
