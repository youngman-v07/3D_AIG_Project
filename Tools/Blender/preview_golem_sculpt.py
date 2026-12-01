import os
import sys

import bpy
from mathutils import Vector

# 본 작업 전 미리보기: 관절 위치에 캡슐(메타볼)을 이어 하나의 몸을 만들고, 보로노이 무늬로 돌판 홈만 파서 한 장 렌더한다.

ARM = Vector((2.2, 4.5, 0.75))      # 골렘 로컬 좌표(Y 위, Z 앞). 지금 관절 위치 기준
ELBOW = Vector((2.32, 2.19, 0.93))
WRIST = Vector((2.36, 1.0, 1.06))
HIP = Vector((0.85, 2.09, -1.39))
KNEE = Vector((0.88, 1.21, -0.57))
HOCK = Vector((0.95, 0.75, -1.55))
BIG = 1.3                            # 골렘 오른팔(-X 쪽)만 크게


def capsules():
    caps = [
        (Vector((-0.6, 2.2, -1.35)), Vector((0.6, 2.2, -1.35)), 0.75),
        (Vector((0, 2.4, -1.0)), Vector((0, 2.7, 0.2)), 1.0),
        (Vector((-0.9, 3.6, 0.5)), Vector((0.9, 3.6, 0.5)), 1.15),
        (Vector((0, 3.5, -0.6)), Vector((0, 4.0, 0.4)), 1.0),
        (Vector((0, 3.9, 1.4)), Vector((0, 4.0, 1.75)), 0.55),
        (Vector((0, 3.55, 1.6)), Vector((0, 3.5, 1.95)), 0.35),
    ]
    for sx in (-1, 1):
        k = BIG if sx < 0 else 1.0
        m = Vector((sx, 1, 1))
        a, e, w = ARM * 1, ELBOW * 1, WRIST * 1
        a.x *= sx; e.x *= sx; w.x *= sx
        caps += [
            (a + Vector((0, 0.2, -0.1)), a + Vector((-sx * 0.3, 0.1, 0)), 0.95 * k),
            (a, e, 0.6 * k),
            (e, w, 0.85 * k),
            (w, w + Vector((0, -0.35, 0.1)), 0.75 * k),
        ]
        for fx in (-0.45, 0.0, 0.45):
            caps.append((w + Vector((fx * k, -0.45, 0.25)), w + Vector((fx * k, -0.9, 0.45)), 0.22 * k))
        caps.append((w + Vector((-sx * 0.6 * k, -0.3, 0.2)), w + Vector((-sx * 0.6 * k, -0.7, 0.45)), 0.2 * k))
        h, kn, hk = HIP * 1, KNEE * 1, HOCK * 1
        h.x *= sx; kn.x *= sx; hk.x *= sx
        foot = Vector((sx * 1.0, 0.25, -1.05))
        caps += [(h, kn, 0.55), (kn, hk, 0.45), (hk, foot, 0.4), (foot, foot + Vector((0, 0, 0.5)), 0.3)]
    return caps


def main():
    out = sys.argv[sys.argv.index("--") + 1:][0]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    mb = bpy.data.metaballs.new("Body")
    mb.resolution = 0.06
    mb.threshold = 0.6
    obj = bpy.data.objects.new("Body", mb)
    bpy.context.scene.collection.objects.link(obj)
    for a, b, r in capsules():
        el = mb.elements.new(type="CAPSULE")
        el.co = (a + b) / 2
        el.radius = r * 1.6
        el.size_x = max((b - a).length / 2, 0.01)
        el.rotation = (b - a).to_track_quat("X", "Z") if (b - a).length > 0.01 else el.rotation
    bpy.context.view_layer.update()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(obj)
    body = bpy.data.objects.new("BodyMesh", mesh)
    bpy.context.scene.collection.objects.link(body)

    tex = bpy.data.textures.new("Plates", "VORONOI")
    tex.distance_metric = "DISTANCE"
    tex.weight_1, tex.weight_2 = -1.0, 1.0   # F2-F1: 판 가장자리에서 0이 되어 홈이 생긴다
    tex.noise_scale = 0.85
    # 세기를 크게 주면 판 안쪽 값이 1로 포화돼 판 윗면이 평평해지고 가장자리만 홈으로 남는다.
    tex.noise_intensity = 8.0
    rem = body.modifiers.new("Remesh", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = 0.035
    disp = body.modifiers.new("Plates", "DISPLACE")
    disp.texture = tex
    disp.texture_coords = "OBJECT"
    disp.mid_level = 0.0
    disp.strength = 0.12
    dec = body.modifiers.new("Decimate", "DECIMATE")
    dec.ratio = 0.12

    mat = bpy.data.materials.new("Stone")
    mat.diffuse_color = (0.42, 0.4, 0.38, 1)
    body.data.materials.append(mat)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.render.resolution_x, scene.render.resolution_y = 640, 480
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 9.0
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    # 골렘 좌표는 Y가 위라서 Blender의 Z 위로 세운다. 그러면 골렘 앞(+Z)은 월드 -Y를 향한다. 정면 3/4에서 본다.
    body.rotation_euler = (1.5708, 0, 0)
    bpy.context.view_layer.update()
    target = Vector((0, 0, 2.6))
    cam.location = target + Vector((7, -12, 3))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    tris = sum(len(p.vertices) - 2 for p in body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)
    print(f"REPORT preview tris={tris}")


main()
