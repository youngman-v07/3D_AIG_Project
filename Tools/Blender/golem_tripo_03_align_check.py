import os
import sys

import bpy
from mathutils import Vector

# 3단계 준비: 지금 관절 뼈대(원래 상자 골렘)를 새 몸과 겹쳐 그려 관절 위치가 몸 안에 맞게 들어가는지 본다.

blend_in, skeleton_blend, out_dir = sys.argv[sys.argv.index("--") + 1:][:3]
bpy.ops.wm.open_mainfile(filepath=blend_in)
with bpy.data.libraries.load(skeleton_blend, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n not in ("Camera", "Light")]
for o in dst.objects:
    bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.update()

low = bpy.data.objects["GolemLow"]
names = ["ArmPivot_L", "ElbowPivot_L", "WristPivot_L", "HipPivot_L", "KneePivot_L", "HockPivot_L", "TorsoPivot"]
for n in names:
    p = bpy.data.objects[n].matrix_world.translation
    print(f"REPORT pivot {n} ({p.x:.2f},{p.y:.2f},{p.z:.2f})")
pts = [v.co for v in low.data.vertices]
print("REPORT new body x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (
    min(p.x for p in pts), max(p.x for p in pts), min(p.y for p in pts), max(p.y for p in pts), min(p.z for p in pts), max(p.z for p in pts)))
old = [o.matrix_world @ v.co for o in dst.objects if o.type == "MESH" for v in o.data.vertices]
print("REPORT old body x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (
    min(p.x for p in old), max(p.x for p in old), min(p.y for p in old), max(p.y for p in old), min(p.z for p in old), max(p.z for p in old)))

red = bpy.data.materials.new("Old")
red.diffuse_color = (1, 0.2, 0.2, 0.35)
for o in dst.objects:
    if o.type == "MESH":
        o.data.materials.clear()
        o.data.materials.append(red)
grey = bpy.data.materials.new("New")
grey.diffuse_color = (0.7, 0.7, 0.7, 1)
low.data.materials.append(grey)

scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.color_type = "MATERIAL"
scene.display.shading.show_xray = True
scene.display.shading.xray_alpha = 0.6
scene.render.resolution_x, scene.render.resolution_y = 700, 500
cam_data = bpy.data.cameras.new("Cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 9.0
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
target = Vector((0, 0, 2.6))
for name, off in (("front", Vector((0, -20, 0))), ("side", Vector((20, 0, 0)))):
    cam.location = target + off
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(out_dir, f"s3_align_{name}.png")
    bpy.ops.render.render(write_still=True)
