import bpy
from mathutils import Vector
OUT = r"D:/BossRaid_Arena/.superpowers/knight_new/"
sc = bpy.context.scene; cam = sc.camera
for name, d in (("head", (.45, -1, .06)), ("headside", (1, -.12, .04))):
    d = Vector(d).normalized(); sc.render.resolution_x, sc.render.resolution_y = 900, 900
    cam.data.ortho_scale = 1.35
    cam.location = Vector((0, -.05, 3.36)) + d * 25; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    sc.render.filepath = OUT + f"A_{name}.png"; bpy.ops.render.render(write_still=True)
