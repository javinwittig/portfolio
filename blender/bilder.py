"""Freigestellte Bilder für den Lebenslauf.  blender -b -P bilder.py -- <ordner mit den unverpackten Modellen> <zielordner> <name> <drehung>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from werkzeug import *
Q, Z, N, DREH = argumente()[:4]; sc = start()
bpy.ops.import_scene.gltf(filepath=os.path.join(Q, N + '.glb')); m = bpy.data.materials.new('m'); m.use_nodes = True; t = m.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
def bild(x, farbe): n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(os.path.join(Q, f'{N}_{x}.webp')); n.image.colorspace_settings.name = 'sRGB' if farbe else 'Non-Color'; return n
t.links.new(bild('a', 1).outputs[0], b.inputs['Base Color']); s = t.nodes.new('ShaderNodeSeparateColor'); t.links.new(bild('o', 0).outputs[0], s.inputs[0]); t.links.new(s.outputs[1], b.inputs['Roughness']); t.links.new(s.outputs[2], b.inputs['Metallic']); nm = t.nodes.new('ShaderNodeNormalMap'); t.links.new(bild('n', 0).outputs[0], nm.inputs['Color']); t.links.new(nm.outputs[0], b.inputs['Normal'])
fell = bpy.data.materials.new('fell'); fell.use_nodes = True; fb = next(n for n in fell.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); fc = fell.node_tree.nodes.new('ShaderNodeVertexColor'); fell.node_tree.links.new(fc.outputs[0], fb.inputs['Base Color']); fb.inputs['Roughness'].default_value = .8
dk = plast('dk', '#0b1512', rough=.2); orte = [o for o in bpy.data.objects if o.name.startswith('ort_')]; taste = bpy.data.objects.get('taste')
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
    if o.name.startswith('k_'): bpy.data.objects.remove(o); continue
    o.data.materials.clear(); o.data.materials.append(dk if o.name.endswith('_anzeige') else fell if o.name.endswith('_fell') else m)
if taste:
    for p in orte: c = taste.copy(); sc.collection.objects.link(c); c.location = p.location
    bpy.data.objects.remove(taste)
if N == 'ekg':                     # Kurve auf dem Bildschirm, im Browser zeichnet sie das Programm
    a = next(o for o in bpy.data.objects if o.name.endswith('_anzeige')); p = [a.matrix_world @ Vector(c) for c in a.bound_box]; x0, x1 = min(q.x for q in p), max(q.x for q in p); y = min(q.y for q in p) - .002; z0, z1 = min(q.z for q in p), max(q.z for q in p); g = bpy.data.materials.new('kurve'); g.use_nodes = True; h = next(n for n in g.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); h.inputs['Base Color'].default_value = (0, 0, 0, 1); h.inputs['Emission Color'].default_value = (.08, 1, .3, 1); h.inputs['Emission Strength'].default_value = 1.6
    schlag = [(0, 0), (.18, 0), (.24, .1), (.3, 0), (.38, 0), (.42, -.12), (.48, .95), (.54, -.28), (.59, 0), (.7, 0), (.78, .2), (.87, 0)]; k = bpy.data.curves.new('kurve', 'CURVE'); k.dimensions = '3D'; k.bevel_depth = .0034; sp = k.splines.new('POLY'); pk = [((i + u) / 3, v) for i in range(3) for u, v in schlag] + [(1, 0)]; sp.points.add(len(pk) - 1)
    for q, (u, v) in zip(sp.points, pk): q.co = (x0 + (x1 - x0) * (.05 + .9 * u), y, z0 + (z1 - z0) * (.42 + .4 * v), 1)
    ko = bpy.data.objects.new('kurve', k); sc.collection.objects.link(ko); k.materials.append(g)
wurzel = bpy.data.objects.new('w', None); sc.collection.objects.link(wurzel)
for o in bpy.data.objects:
    if o.type in ('MESH', 'CURVE') and not o.parent: o.parent = wurzel
wurzel.rotation_euler = [math.radians(float(x)) for x in DREH.split(',')]; bpy.context.view_layer.update(); pk = [o.matrix_world @ Vector(c) for o in bpy.data.objects if o.type == 'MESH' for c in o.bound_box]; mi = Vector([min(p[i] for p in pk) for i in range(3)]); ma = Vector([max(p[i] for p in pk) for i in range(3)]); c = (mi + ma) / 2; g = max((ma.x - mi.x) / 1.316, ma.z - mi.z) * float(os.environ.get("RAND", 1.2))
sc.render.film_transparent = True; ab = g / 2 / math.tan(math.radians(9)); kd = Vector((0, -math.cos(.16), math.sin(.16))) * ab
import werkzeug
sc.render.image_settings.color_mode = 'RGBA'; werkzeug.vorschau(os.path.join(Z, N), [(c + kd, c)], (480, 365), 18 / math.tan(math.radians(9)) / 1.316, 64, None, c, warm=True)
print('FERTIG', N)
