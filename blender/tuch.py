"""Simuliert das Tuch. Darunter liegen nur erfundene Platzhalter, die nicht gespeichert werden.
Aufruf: blender -b --factory-startup -P tuch.py -- <ziel.npz> <biegesteifigkeit> <aufloesung>"""
import bpy, sys, math, time
import numpy as np
out, bend, res = sys.argv[sys.argv.index('--') + 1:][:3]
bend, res = float(bend), int(res)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def collider(ob):
    ob.modifiers.new('b', 'BEVEL').width = .12
    ob.modifiers['b'].segments = 3
    ob.modifiers.new('c', 'COLLISION')
    ob.collision.thickness_outer = .05
    ob.collision.cloth_friction = 12

bpy.ops.mesh.primitive_cube_add(size=1, location=(-.45, .1, 1.05)); o = bpy.context.object
o.scale = (1.7, 1.5, 2.1); o.rotation_euler.z = .3; bpy.ops.object.transform_apply(location=False); collider(o)
bpy.ops.mesh.primitive_cylinder_add(radius=.55, depth=3.1, location=(.35, .45, 1.55)); collider(bpy.context.object)
bpy.ops.mesh.primitive_uv_sphere_add(radius=.72, location=(1.05, -.45, .72)); collider(bpy.context.object)
bpy.ops.mesh.primitive_plane_add(size=30); collider(bpy.context.object)
bpy.context.object.modifiers.remove(bpy.context.object.modifiers['b'])

bpy.ops.mesh.primitive_grid_add(x_subdivisions=res, y_subdivisions=res, size=8.8, location=(.1, .05, 3.35), rotation=(0, 0, .42))
c = bpy.context.object
m = c.modifiers.new('cloth', 'CLOTH'); s = m.settings
s.quality = 7; s.mass = .45; s.air_damping = 1.2
s.tension_stiffness = s.compression_stiffness = 22; s.shear_stiffness = 9; s.bending_stiffness = bend
s.tension_damping = s.compression_damping = 12; s.bending_damping = 1.5
m.collision_settings.collision_quality = 3; m.collision_settings.distance_min = .03
m.collision_settings.use_self_collision = True; m.collision_settings.self_distance_min = .03
FR = 95
sc.frame_end = FR; m.point_cache.frame_end = FR
t = time.time()
for f in range(1, FR + 1):
    sc.frame_set(f)
    if time.time() - t > 100: print('Abbruch bei Frame', f); break
me = c.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
v = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', v)
v = v.reshape(-1, 3) @ np.array(c.matrix_world.to_3x3()).T + np.array(c.matrix_world.translation)
np.savez(out, v=v.astype('f4'), n=res + 1)
print('TUCH', out, v.min(0), v.max(0), 'sek', round(time.time() - t, 1))
