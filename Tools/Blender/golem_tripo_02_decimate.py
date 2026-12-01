import os
import sys

import bpy
from mathutils import Vector

# 2단계: 고해상도 몸을 게임용으로 줄인다. 먼저 고르게 줄이고(Collapse), 평평한 면끼리 합쳐(Planar) 깎은 돌 같은 각진 면을 만든다.
# 고해상도 원본은 GolemHigh로 남겨 두어 나중에 틈의 어두움을 구울 때 쓴다.

COLLAPSE_TARGET = 60000
PLANAR_ANGLE_DEG = 4.0
BODY_BUDGET = 24000        # 결정·눈·코어 몫을 빼고 몸에 쓰는 삼각형


def tri_count(obj):
    deps = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(deps)
    return sum(len(p.vertices) - 2 for p in ev.data.polygons)


def main():
    blend_in, blend_out, preview_dir = sys.argv[sys.argv.index("--") + 1:][:3]
    bpy.ops.wm.open_mainfile(filepath=blend_in)
    high = bpy.data.objects["GolemHigh"]
    low = high.copy()
    low.data = high.data.copy()
    low.name = "GolemLow"
    bpy.context.scene.collection.objects.link(low)
    high.hide_render = True

    base = len(low.data.polygons)
    col = low.modifiers.new("Collapse", "DECIMATE")
    col.ratio = min(1.0, COLLAPSE_TARGET / base)
    planar = low.modifiers.new("Planar", "DECIMATE")
    planar.decimate_type = "DISSOLVE"
    planar.angle_limit = PLANAR_ANGLE_DEG * 3.14159 / 180
    tri = low.modifiers.new("Tri", "TRIANGULATE")
    after_planar = tri_count(low)
    if after_planar > BODY_BUDGET:
        # 아직 많으면 마지막에 한 번 더 고르게 줄인다.
        last = low.modifiers.new("Budget", "DECIMATE")
        last.ratio = BODY_BUDGET / after_planar
    final = tri_count(low)

    deps = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(low.evaluated_get(deps))
    low.modifiers.clear()
    old = low.data
    low.data = mesh
    bpy.data.meshes.remove(old)
    for p in low.data.polygons:
        p.use_smooth = False
    print(f"REPORT high={base} after_planar={after_planar} final={final}")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)

    if preview_dir != "-":
        scene = bpy.context.scene
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "SINGLE"
        scene.display.shading.show_cavity = True
        scene.render.resolution_x, scene.render.resolution_y = 800, 600
        cam_data = bpy.data.cameras.new("Cam")
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = 9.5
        cam = bpy.data.objects.new("Cam", cam_data)
        scene.collection.objects.link(cam)
        scene.camera = cam
        target = Vector((0, 0, 2.6))
        cam.location = target + Vector((12, -14, 6))
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(preview_dir, "s2_threequarter.png")
        bpy.ops.render.render(write_still=True)


main()
