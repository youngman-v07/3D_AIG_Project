import os
import sys

import bmesh
import bpy
from mathutils import Vector

# 1단계: Tripo GLB에서 왼쪽(정면) 골렘만 남기고, 게임 크기로 맞추고, AI가 만든 청록 결정 면을 지운다.
# 입력: GLB 경로, 출력 .blend 경로, 미리보기 폴더(또는 -)

FIST_SPAN = 6.44          # 지금 뼈대의 양 주먹 바깥쪽 사이 폭(m): 손목 x ±2.36 + 주먹 반폭 0.86
CYAN_MIN_GB = 0.38        # 결정 판정: 초록·파랑이 이 값보다 밝고
CYAN_MAX_R = 0.32         # 빨강은 이 값보다 어둡고
CYAN_GAP = 0.15           # 초록이 빨강보다 이만큼 이상 밝아야 청록으로 본다
CRYSTAL_MIN_FACES = 25    # 이보다 작은 청록 덩어리는 결정이 아니라 점·균열로 본다
CRYSTAL_MIN_THICKNESS = 0.3  # 덩어리 상자의 가장 얇은 축이 가장 긴 축의 이 비율 이상이어야 입체(결정)로 본다
CRYSTAL_GROW = 4          # 결정 덩어리를 이만큼 이웃 면으로 넓혀 그늘진 옆면까지 지운다


def main():
    glb, blend_out, preview_dir = sys.argv[sys.argv.index("--") + 1:][:3]
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bpy.ops.import_scene.gltf(filepath=glb)
    obj = [o for o in bpy.data.objects if o.type == "MESH"][0]
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj.parent = None
    obj.name = "GolemHigh"

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    # Tripo 메쉬는 텍스처 이음새마다 갈라져 있어서 먼저 붙인다. 안 붙이면 이음새가 전부 구멍으로 잡혀 메우기가 몸을 찢는다.
    span = max(v.co.length for v in bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=span * 1e-4)

    # 두 골렘 사이의 빈 X 구간을 찾아 오른쪽 골렘을 지운다.
    xs = sorted(v.co.x for v in bm.verts)
    lo_x, hi_x = xs[0], xs[-1]
    bins = 200
    counts = [0] * bins
    for x in xs:
        counts[min(bins - 1, int((x - lo_x) / (hi_x - lo_x) * bins))] += 1
    mid = range(int(bins * 0.3), int(bins * 0.7))
    gap_bin = min(mid, key=lambda i: counts[i])
    gap_x = lo_x + (gap_bin + 0.5) / bins * (hi_x - lo_x)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x > gap_x], context="VERTS")

    # 청록 결정 면 지우기: 면의 UV 평균 위치에서 기본색 텍스처를 읽는다.
    img = next(i for i in bpy.data.images if "basecolor" in i.name.lower())
    w, h = img.size
    px = img.pixels[:]
    uv_layer = bm.loops.layers.uv.active
    crystal = []
    for f in bm.faces:
        u = sum(l[uv_layer].uv.x for l in f.loops) / len(f.loops)
        v = sum(l[uv_layer].uv.y for l in f.loops) / len(f.loops)
        x = min(w - 1, max(0, int(u % 1.0 * w)))
        y = min(h - 1, max(0, int(v % 1.0 * h)))
        i = (y * w + x) * 4
        r, g, b = px[i], px[i + 1], px[i + 2]
        if g > CYAN_MIN_GB and b > CYAN_MIN_GB and r < CYAN_MAX_R and g - r > CYAN_GAP:
            crystal.append(f)
    crystal = crystal_regions(set(crystal))
    removed = len(crystal)
    bmesh.ops.delete(bm, geom=crystal, context="FACES")
    # 결정이 빠진 자리 구멍을 메운다. 아주 큰 구멍(바깥 테두리 같은 것)은 없으니 모두 채운다.
    boundary = [e for e in bm.edges if e.is_boundary]
    if boundary:
        bmesh.ops.holes_fill(bm, edges=boundary, sides=0)
    # 결정 사이에 떨어져 남은 작은 부스러기를 지운다.
    islands = []
    seen = set()
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, island = [f], []
        seen.add(f.index)
        while stack:
            cur = stack.pop()
            island.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.index not in seen:
                        seen.add(nf.index)
                        stack.append(nf)
        islands.append(island)
    biggest = max(len(i) for i in islands)
    small = [f for i in islands if len(i) < biggest * 0.002 for f in i]
    bmesh.ops.delete(bm, geom=small, context="FACES")
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.to_mesh(obj.data)
    bm.free()

    # 크기와 위치: 주먹 폭을 지금 뼈대에 맞추고, 바닥에 세우고, 좌우 가운데로.
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    scale = FIST_SPAN / (hi.x - lo.x)
    for v in obj.data.vertices:
        p = v.co
        v.co = Vector(((p.x - (lo.x + hi.x) / 2) * scale, (p.y - (lo.y + hi.y) / 2) * scale, (p.z - lo.z) * scale))
    obj.data.update()
    dims = (hi - lo) * scale
    tris = len(obj.data.polygons)
    print(f"REPORT gap_x={gap_x:.4f} crystal_faces_removed={removed} islands={len(islands)} tris={tris} size=({dims.x:.2f},{dims.y:.2f},{dims.z:.2f})")

    obj.data.materials.clear()
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    if preview_dir != "-":
        render(obj, preview_dir)


def crystal_regions(cyan):
    # 청록 면을 이어진 덩어리로 묶고, 부피가 있는 덩어리(결정)만 고른다. 표면에 얇게 깔린 덩어리(돌판 사이 균열)는 남긴다.
    picked = []
    seen = set()
    for start in cyan:
        if start in seen:
            continue
        seen.add(start)
        stack, region = [start], []
        while stack:
            f = stack.pop()
            region.append(f)
            for v in f.verts:
                for nf in v.link_faces:
                    if nf in cyan and nf not in seen:
                        seen.add(nf)
                        stack.append(nf)
        if len(region) < CRYSTAL_MIN_FACES:
            continue
        pts = [v.co for f in region for v in f.verts]
        size = Vector((max(p.x for p in pts) - min(p.x for p in pts),
                       max(p.y for p in pts) - min(p.y for p in pts),
                       max(p.z for p in pts) - min(p.z for p in pts)))
        if min(size) < CRYSTAL_MIN_THICKNESS * max(size):
            continue
        picked.extend(region)
    # 결정 옆면 중 그늘져서 청록으로 안 읽힌 면까지 지우도록 몇 겹 넓힌다.
    grown = set(picked)
    for _ in range(CRYSTAL_GROW):
        ring = {nf for f in grown for v in f.verts for nf in v.link_faces}
        grown |= ring
    return list(grown)


def render(obj, out_dir):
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
    # 정면과 3/4를 한 장씩. 골렘 앞은 -Y.
    for name, off in (("front", Vector((0, -20, 0))), ("threequarter", Vector((12, -14, 6)))):
        cam.location = target + off
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out_dir, f"s1_{name}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


main()
