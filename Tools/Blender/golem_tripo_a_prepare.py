import os
import sys

import bmesh
import bpy
from mathutils import Vector

# A단계 (원본 살리기): Tripo GLB에서 왼쪽 골렘만 남기고, 게임 크기로 맞추고, 청록 면에 발광 재질만 따로 준다(지우지 않음).
# 삼각형은 모양을 가장 잘 지키는 Collapse로만 줄이고 UV·텍스처는 그대로 둔다.

FIST_SPAN = 6.44          # 지금 뼈대의 양 주먹 바깥쪽 사이 폭(m)
TRI_TARGET = 45000
CYAN_MIN_GB = 0.38
CYAN_MAX_R = 0.32
CYAN_GAP = 0.15
BODY_MAT = "M_GolemTripo"  # 새 이름으로 두어 Unity가 기존 돌 재질로 바꿔 끼우지 않고 Tripo 텍스처를 쓰게 한다
GLOW_MAT = "M_GolemGlow"


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    glb, blend_out, preview_dir = args[:3]
    # 4번째 인자 "full"이면 줄이지 않은 원본 그대로 렌더한다(비교용).
    keep_full = len(args) > 3 and args[3] == "full"
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bpy.ops.import_scene.gltf(filepath=glb)
    obj = [o for o in bpy.data.objects if o.type == "MESH"][0]
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj.parent = None
    obj.name = "GolemTripo"
    body = obj.data.materials[0]
    body.name = BODY_MAT
    glow = bpy.data.materials.get(GLOW_MAT) or bpy.data.materials.new(GLOW_MAT)
    glow.diffuse_color = (0.1, 0.9, 0.95, 1)
    obj.data.materials.append(glow)

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    # 텍스처 이음새마다 갈라진 조각을 붙인다. UV 이음새는 정점 위치만 합치므로 텍스처는 그대로다.
    span = max(v.co.length for v in bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=span * 1e-4)

    xs = sorted(v.co.x for v in bm.verts)
    lo_x, hi_x = xs[0], xs[-1]
    bins = 200
    counts = [0] * bins
    for x in xs:
        counts[min(bins - 1, int((x - lo_x) / (hi_x - lo_x) * bins))] += 1
    gap_bin = min(range(int(bins * 0.3), int(bins * 0.7)), key=lambda i: counts[i])
    gap_x = lo_x + (gap_bin + 0.5) / bins * (hi_x - lo_x)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x > gap_x], context="VERTS")

    img = next(i for i in bpy.data.images if "basecolor" in i.name.lower())
    w, h = img.size
    px = img.pixels[:]
    uv = bm.loops.layers.uv.active
    glow_faces = 0
    for f in bm.faces:
        u = sum(l[uv].uv.x for l in f.loops) / len(f.loops)
        v = sum(l[uv].uv.y for l in f.loops) / len(f.loops)
        i = (min(h - 1, max(0, int(v % 1.0 * h))) * w + min(w - 1, max(0, int(u % 1.0 * w)))) * 4
        r, g, b = px[i], px[i + 1], px[i + 2]
        if g > CYAN_MIN_GB and b > CYAN_MIN_GB and r < CYAN_MAX_R and g - r > CYAN_GAP:
            f.material_index = 1
            glow_faces += 1
    bm.to_mesh(obj.data)
    bm.free()

    pts = [v.co for v in obj.data.vertices]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    scale = FIST_SPAN / (hi.x - lo.x)
    for v in obj.data.vertices:
        p = v.co
        v.co = Vector(((p.x - (lo.x + hi.x) / 2) * scale, (p.y - (lo.y + hi.y) / 2) * scale, (p.z - lo.z) * scale))
    obj.data.update()

    before = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    dec = obj.modifiers.new("Collapse", "DECIMATE")
    dec.ratio = 1.0 if keep_full else min(1.0, TRI_TARGET / before)
    dec.use_collapse_triangulate = True
    deps = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(deps))
    obj.modifiers.clear()
    old = obj.data
    obj.data = mesh
    bpy.data.meshes.remove(old)
    after = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    print(f"REPORT tris {before} -> {after} glow_faces={glow_faces} size=({(hi.x-lo.x)*scale:.2f},{(hi.y-lo.y)*scale:.2f},{(hi.z-lo.z)*scale:.2f})")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    if preview_dir != "-":
        render(preview_dir, "a_full" if keep_full else "a_low")


def render(out_dir, tag):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "TEXTURE"
    scene.render.resolution_x, scene.render.resolution_y = 600, 600
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    obj = bpy.data.objects["GolemTripo"]
    # bound_box는 크기를 바꾸기 전 값이 남아 있을 수 있어 정점에서 직접 잰다.
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    cam_data.ortho_scale = max(hi - lo) * 1.2
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    # 실제 몸 범위 가운데를 보게 한다. 3/4 앞에서 본다(골렘 앞은 -Y).
    target = (lo + hi) / 2
    cam.location = target + Vector((12, -14, 6))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(out_dir, f"{tag}.png")
    print(f"DBG target={tuple(round(x, 2) for x in target)} ortho={cam_data.ortho_scale:.2f} cam={tuple(round(x, 2) for x in cam.location)} res={scene.render.resolution_percentage} scene={scene.name} cams={[o.name for o in scene.objects if o.type == 'CAMERA']}")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


if __name__ == "__main__":
    main()
