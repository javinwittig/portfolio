"""blender -b szene.blend -P vorschau.py -- <ziel.png> <breite> <hoehe> <samples> [camx camy camz tx ty tz fov]"""
import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; sc = bpy.context.scene
p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
for d in p.devices: d.use = d.type == 'OPTIX'
sc.render.engine = 'CYCLES'; sc.cycles.device = 'GPU'; sc.cycles.samples = int(a[3]); sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPTIX'
sc.render.resolution_x, sc.render.resolution_y = int(a[1]), int(a[2]); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
if len(a) > 4:
    c = sc.camera; v = list(map(float, a[4:])); c.location = v[:3]; c.rotation_euler = (Vector(v[3:6]) - c.location).to_track_quat('-Z', 'Y').to_euler(); c.data.angle = math.radians(v[6])
sc.render.filepath = a[0]; bpy.ops.render.render(write_still=True)
