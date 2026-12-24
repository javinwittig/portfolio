"""Backt eine Gruppe in Texturen.  blender -b szene.blend -P backen.py -- <uv|gruppe|env|geo> <zielordner>"""
import bpy, sys, os, math
import numpy as np
GRP, OUT = sys.argv[sys.argv.index('--') + 1:][:2]
sc = bpy.context.scene
GROESSE = dict(tisch_l=(4096, 2560), tisch_r=(4096, 2560), wand=(4096, 1792), regal=(2048, 2048), matte=(2560, 1536), klein=(2048, 2048),
               name=(4096, 2048), modell=(2048, 2048), planeten=(2048, 2048), tuch=(2048, 2048), lampe=(1024, 1024))
LEER = -100.
SKALA = 3.0      # Lichtwert, der in der Lightmap dem Weiß entspricht
p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
for d in p.devices: d.use = d.type == 'OPTIX'
sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'
alle = [o for o in bpy.data.objects if o.type == 'MESH']
for o in alle:
    if o.get('gruppe') == 'tisch': o['gruppe'] = 'tisch_l' if o.location.x < 0 else 'tisch_r'
gr = lambda g: [o for o in bpy.data.objects if o.type == 'MESH' and o.get('gruppe') == g]
beweglich = [o for o in alle if o.name.startswith(('arm_', 'planet_')) or o.get('gruppe') == 'lampe' or o.name.startswith('birne')]


def uv_wahl(obs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def planar(obs, a, b, x0, x1, y0, y1):
    """Projektion von oben/vorn; Seitenflächen klappen leicht nach außen."""
    for o in obs:
        me, mw = o.data, o.matrix_world
        uv = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            for li in poly.loop_indices:
                c = mw @ me.vertices[me.loops[li].vertex_index].co
                k = 3 - a - b
                uv.data[li].uv = ((c[a] - x0) / (x1 - x0), (c[b] - y0) / (y1 - y0))


def abwickeln(g):
    obs = gr(g)
    if g == 'tuch': return
    for o in obs:
        if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
        o.data.uv_layers[0].name = 'UVMap'
    if g == 'planeten':
        for i, o in enumerate(obs):
            cx, cy = i % 2, i // 2
            for l in o.data.uv_layers[0].data:
                l.uv = (cx * .5 + .004 + l.uv[0] * .492, cy * .2 + .004 + l.uv[1] * .192)
        return
    uv_wahl(obs)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, area_weight=.2, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=.0025, rotate=g not in ('matte',), shape_method='CONCAVE' if g == 'name' else 'AABB')
    bpy.ops.object.mode_set(mode='OBJECT')


def tisch_uv(g):
    """Oberseiten groß und lückenlos, alles andere in einen Streifen am Rand."""
    x0, x1 = (-14.6, 5.2) if g == 'tisch_l' else (-5.2, 14.6)
    y0, y1 = -6.85, 4.75
    planar(gr(g), 0, 1, x0, x1, y0, y1)
    for o in gr(g):                     # Vorderkante nach unten klappen
        me = o.data
        for poly in me.polygons:
            if poly.normal.y < -.5 and (o.matrix_world @ poly.center).y < -4.2:
                for li in poly.loop_indices:
                    me.uv_layers['UVMap'].data[li].uv[1] = (-4.62 + (o.matrix_world @ me.vertices[me.loops[li].vertex_index].co).z - y0) / (y1 - y0)


def neubild(name, w, h, farbe):
    im = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color' if not farbe else 'Linear Rec.709'
    im.pixels.foreach_set(np.full(w * h * 4, LEER, 'f4'))
    return im


def ziel(obs, im):
    for m in {s.material for o in obs for s in o.material_slots}:
        t = m.node_tree
        n = t.nodes.get('BAKE') or t.nodes.new('ShaderNodeTexImage'); n.name = 'BAKE'; n.image = im
        for x in t.nodes: x.select = False
        n.select = True; t.nodes.active = n


def als_emission(obs, art):
    """Verbindet Farbe bzw. Rauheit/Metall direkt mit dem Ausgang, damit sie verlustfrei gebacken werden."""
    for m in {s.material for o in obs for s in o.material_slots}:
        t = m.node_tree
        b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
        em = t.nodes.get('EMI') or t.nodes.new('ShaderNodeEmission'); em.name = 'EMI'
        def wert(sock, dst):
            if sock.is_linked: t.links.new(sock.links[0].from_socket, dst)
            else:
                for l in list(dst.links): t.links.remove(l)
                v = sock.default_value
                dst.default_value = (tuple(v) if hasattr(v, '__len__') else (v, v, v, 1)) if hasattr(dst.default_value, '__len__') else v
        if art == 'farbe': wert(b.inputs['Base Color'], em.inputs[0])
        else:
            c = t.nodes.get('ORM') or t.nodes.new('ShaderNodeCombineXYZ'); c.name = 'ORM'
            wert(b.inputs['Roughness'], c.inputs[1]); wert(b.inputs['Metallic'], c.inputs[2]); t.links.new(c.outputs[0], em.inputs[0])
        t.links.new(em.outputs[0], out.inputs[0])


def zurueck(obs):
    for m in {s.material for o in obs for s in o.material_slots}:
        t = m.node_tree
        t.links.new(next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED').outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])


def px(im, rand=14):
    """Liest das Bild und füllt die Ränder der Inseln selbst, ohne Nachbarn zu übermalen."""
    a = np.empty(im.size[0] * im.size[1] * 4, 'f4'); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], 4)
    voll = a[..., 0] > LEER + 1
    for _ in range(rand):
        for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            neu = np.roll(voll, d, ax) & ~voll
            a[neu] = np.roll(a, d, ax)[neu]; voll |= neu
    a[~voll] = np.median(a[voll][::97], 0) if voll.any() else 0
    return a


srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.clip(x, 1e-9, None) ** (1 / 2.4) - .055)


def speichern(a, name, q):
    h, w = a.shape[:2]
    a = np.clip(a, 0, 1).astype('f4'); a[..., 3] = 1
    im = bpy.data.images.new('s_' + name, w, h, alpha=False); im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(a.ravel()); im.file_format = 'WEBP'; im.filepath_raw = os.path.join(OUT, name + '.webp')
    im.save(quality=q); bpy.data.images.remove(im)


def halb(a, f=2):
    h, w = a.shape[:2]
    return a[:h // f * f, :w // f * f].reshape(h // f, f, w // f, f, 4).mean((1, 3))


def backen(g):
    obs = gr(g); w, h = GROESSE[g]
    uv_wahl(obs)
    for o in bpy.data.objects:
        if o.type == 'LIGHT': o.hide_render = o.name == 'lampe_licht'
    if g not in ('planeten', 'lampe'):
        for o in beweglich: o.hide_render = not (g == 'modell' and o.name.startswith('arm_'))
    if g == 'lampe':
        for o in alle: o.hide_render = not (o.get('gruppe') == 'lampe' or o.name.startswith('birne'))
        for o in bpy.data.objects:
            if o.type == 'LIGHT': o.hide_render = True
        bpy.data.lights['lampe_licht'].type = 'POINT'
    b = sc.render.bake; b.margin = 0; b.use_clear = False
    kw = dict(use_clear=False, margin=0)
    # Farbe
    im = neubild('f', w, h, True); ziel(obs, im); als_emission(obs, 'farbe'); sc.cycles.samples = 20
    bpy.ops.object.bake(type='EMIT', **kw); a = px(im); a[..., :3] = srgb(a[..., :3]); speichern(a, g + '_a', 88)
    # Rauheit + Metall, AO in Rot
    w2, h2 = w // 2, h // 2
    im = neubild('o', w2, h2, False); ziel(obs, im); als_emission(obs, 'orm'); bpy.ops.object.bake(type='EMIT', **kw); orm = px(im)
    zurueck(obs)
    im = neubild('ao', w2, h2, False); ziel(obs, im); sc.world.light_settings.distance = 1.2; sc.cycles.samples = 48
    bpy.ops.object.bake(type='AO', **kw); orm[..., 0] = px(im)[..., 0]; speichern(orm, g + '_o', 82)
    # Normalen
    nf = 1 if g in ('tuch', 'klein', 'modell') else 2
    im = neubild('n', w // nf, h // nf, False); ziel(obs, im); sc.cycles.samples = 12; bpy.ops.object.bake(type='NORMAL', **kw); speichern(px(im), g + '_n', 80)
    # Umgebungslicht
    if g != 'planeten':
        lw, lh = (w // 4, h // 4) if w > 2048 else (w // 2, h // 2)
        im = neubild('l', lw, lh, True); ziel(obs, im); sc.cycles.samples = 256; sc.cycles.use_denoising = False
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, **kw); a = px(im); print('LICHT', g, 'p50/p99', np.percentile(a[..., :3], (50, 99)).round(2))
        a[..., :3] = srgb(np.clip(a[..., :3] / SKALA, 0, 1)); speichern(a, g + '_l', 88)


def verkleinern(pfad):
    """Normalen auf 8 Bit, UVs auf 16 Bit (KHR_mesh_quantization). Das Tuch bleibt genau, weil es sich bewegt."""
    import json, struct
    d = open(pfad, 'rb').read(); n = struct.unpack('<I', d[12:16])[0]; j = json.loads(d[20:20 + n]); alt = d[28 + n:]
    art = {}
    for m in j['meshes']:
        for p in m['primitives']:
            for k, i in p['attributes'].items():
                if not m['name'].startswith('tuch'): art[i] = k
    neu = bytearray()
    for i, a in enumerate(j['accessors']):
        v = j['bufferViews'][a['bufferView']]; roh = alt[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
        if art.get(i) == 'NORMAL':
            f = np.frombuffer(roh, '<f4').reshape(-1, 3); q = np.zeros((len(f), 4), 'i1'); q[:, :3] = np.round(f * 127); roh = q.tobytes(); a.update(componentType=5120, normalized=True); v['byteStride'] = 4
        elif art.get(i) == 'TEXCOORD_0':
            roh = np.round(np.clip(np.frombuffer(roh, '<f4'), 0, 1) * 65535).astype('<u2').tobytes(); a.update(componentType=5123, normalized=True); v['byteStride'] = 4
            a.pop('min', None); a.pop('max', None)
        while len(neu) % 4: neu.append(0)
        v['byteOffset'] = len(neu); v['byteLength'] = len(roh); neu += roh
    while len(neu) % 4: neu.append(0)
    j['buffers'] = [dict(byteLength=len(neu))]
    for k in ('extensionsUsed', 'extensionsRequired'): j[k] = sorted(set(j.get(k, []) + ['KHR_mesh_quantization']))
    t = json.dumps(j, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
    open(pfad, 'wb').write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(neu)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(neu), b'BIN\0') + bytes(neu))
    print('GLB', len(d), '->', 28 + len(t) + len(neu))


def raum():
    """Einfacher Raum mit Sprossenfenster, nur für Spiegelungen im Messing."""
    from mathutils import Vector
    def em(n, c, s):
        m = bpy.data.materials.new(n); m.use_nodes = True; b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Emission Color'].default_value = (*c, 1); b.inputs['Emission Strength'].default_value = s; return m
    hell, warm, dkl = em('h', (.66, .8, 1), 7), em('w', (1, .78, .55), 3.5), em('d', (.12, .1, .085), .12)
    def pl(sz, loc, tgt, m, dx=0, dy=0):
        bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.scale = (*sz, 1); q = (Vector(tgt) - Vector(loc)).to_track_quat('Z', 'Y')
        o.rotation_euler = q.to_euler(); o.location = Vector(loc) + q @ Vector((dx, dy, 0)); o.data.materials.append(m)
    for i in range(2):
        for j in range(3): pl((3.1, 2.7), (-17, -8, 9), (0, 0, 2), hell, (i - .5) * 3.5, (j - 1) * 3.1)
    pl((4, 4), (16, 1, 12), (4, 1, 1), warm); pl((60, 40), (0, -26, 5), (0, 0, 5), dkl); pl((60, 60), (0, 0, 15), (0, 0, 0), dkl); pl((60, 60), (0, 0, -8), (0, 0, 0), dkl)


if GRP == 'uv':
    import time
    import bmesh
    for g, ax, vz in (('tisch_l', 2, -1), ('tisch_r', 2, -1), ('wand', 1, 1)):      # nie sichtbare Rückseiten
        for o in gr(g):
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal[ax] * vz > .05 or (o.name.startswith('Zarge') and f.normal.y > -.5)], context='FACES'); bm.to_mesh(o.data); bm.free()
    for g in GROESSE:
        t = time.time()
        tisch_uv(g) if g.startswith('tisch') else planar(gr(g), 0, 2, -24.5, 24.5, -2.6, 18.6) if g == 'wand' else abwickeln(g)
        print('UV', g, round(time.time() - t, 1), 's')
    bpy.ops.wm.save_mainfile()
elif GRP == 'env':
    raum(); c = sc.camera; c.data.type = 'PANO'; c.data.panorama_type = 'EQUIRECTANGULAR'
    c.location = (0, -3.4, 3.2); c.rotation_euler = (math.radians(90), 0, 0)
    for o in beweglich + [bpy.data.objects['lampe_licht']]: o.hide_render = True
    sc.render.resolution_x, sc.render.resolution_y = 512, 256; sc.cycles.samples = 512; sc.cycles.use_denoising = True
    sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'HDR'; sc.render.filepath = os.path.join(OUT, 'raum.hdr'); bpy.ops.render.render(write_still=True)
elif GRP == 'geo':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from bausteine import join
    neutral = bpy.data.materials.new('x')
    neu = {}
    def zusammen(obs, name):
        o = join(obs, name); neu[name] = o
    for g in ('tisch_l', 'tisch_r', 'wand', 'regal', 'matte', 'klein', 'lampe'): zusammen(gr(g), g)
    fest = [o for o in gr('modell') if not o.name.startswith(('arm_', 'rad_'))]; zusammen(fest, 'modell')
    for o in list(bpy.data.objects):
        if o.type == 'MESH':
            o.data.materials.clear()
            while len(o.data.uv_layers) > 1: o.data.uv_layers.remove(o.data.uv_layers[-1])
            for k in list(o.keys()):
                if k != 'cycles': del o[k]
        elif o.type != 'MESH': bpy.data.objects.remove(o)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'werkstatt.glb'), export_format='GLB', export_materials='NONE', export_apply=True, export_animations=False, export_yup=True, export_extras=False, export_normals=True, export_texcoords=True)
    verkleinern(os.path.join(OUT, 'werkstatt.glb'))
    print('GEO', sorted(o.name for o in bpy.data.objects))
else:
    backen(GRP)
print('FERTIG', GRP)
