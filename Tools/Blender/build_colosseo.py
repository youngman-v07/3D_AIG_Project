import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

# 수치는 설계서(docs/superpowers/specs/2026-11-29-arena-colosseo-design.md) 초기값. 바꾸고 다시 실행하면 된다.
FLOOR_A = 45.0          # 바닥 타원 반축 X (m). 돌진 최대 15m보다 커야 중앙 돌진이 벽에 닿지 않는다
FLOOR_B = 43.5          # 바닥 타원 반축 Y (m)
WALL_H = 6.0            # 캐릭터와 관중석을 나누는 안쪽 벽 높이
TIERS = 3
STEPS_PER_TIER = 6
STEP_DEPTH = 0.75       # 단 하나의 깊이 4.5m = 6 x 0.75
STEP_RISE = 0.5         # 단 하나의 높이 +3m = 6 x 0.5
WALKWAY_D = 2.0         # 관중석 상단 뒤 통로 폭 (아치 띠가 올라간다)
BAYS = 90               # 바닥을 넓혀도 아치 하나 크기가 그대로이도록 둘레에 맞춰 늘린다
PILLAR_FRAC = 0.25      # 한 칸 중 기둥이 차지하는 비율
ARCH_DEPTH = 1.0
ARCH_TOP_EXTRA = 0.6    # 아치 꼭대기 위 띠 두께
SPRING_ABOVE_TOP = 2.5  # 관중석 상단에서 아치 시작점까지 높이
ARCH_SAMPLES = 12
SEGMENTS = 192
COLLIDER_SEGMENTS = 96
COLLIDER_WALL_T = 1.0

TOP_D = TIERS * STEPS_PER_TIER * STEP_DEPTH
TOP_H = WALL_H + TIERS * STEPS_PER_TIER * STEP_RISE


def ring_point(theta, d, h):
    # 타원 바닥 가장자리에서 바깥으로 d만큼 떨어진 점. 정확한 오프셋 곡선은 아니지만 단 폭이 고르게 보인다.
    return Vector(((FLOOR_A + d) * math.cos(theta), (FLOOR_B + d) * math.sin(theta), h))


def revolve(bm, profile, segments):
    rings = []
    for i in range(segments):
        theta = 2 * math.pi * i / segments
        rings.append([bm.verts.new(ring_point(theta, d, h)) for d, h in profile])
    faces = []
    n = len(profile)
    for i in range(segments):
        a, b = rings[i], rings[(i + 1) % segments]
        for j in range(n):
            k = (j + 1) % n
            faces.append(bm.faces.new((a[j], b[j], b[k], a[k])))
    return faces


def floor_disc(bm, segments):
    center = bm.verts.new((0.0, 0.0, 0.0))
    rim = [bm.verts.new(ring_point(2 * math.pi * i / segments, 0.0, 0.0)) for i in range(segments)]
    # 반시계 감기 → 법선 +Z
    return [bm.faces.new((center, rim[i], rim[(i + 1) % segments])) for i in range(segments)]


def stands_profile():
    pts = [(0.0, 0.0), (0.0, WALL_H)]
    d, h = 0.0, WALL_H
    for _ in range(TIERS * STEPS_PER_TIER):
        d += STEP_DEPTH
        pts.append((d, h))
        h += STEP_RISE
        pts.append((d, h))
    pts.append((TOP_D + WALKWAY_D, TOP_H))
    pts.append((TOP_D + WALKWAY_D, 0.0))
    return pts


def box_between(bm, t0, t1, d0, d1, h0, h1):
    corners = [(t0, d0), (t1, d0), (t1, d1), (t0, d1)]
    lo = [bm.verts.new(ring_point(t, d, h0)) for t, d in corners]
    hi = [bm.verts.new(ring_point(t, d, h1)) for t, d in corners]
    faces = [bm.faces.new(lo[::-1]), bm.faces.new(hi)]
    for i in range(4):
        j = (i + 1) % 4
        faces.append(bm.faces.new((lo[i], lo[j], hi[j], hi[i])))
    return faces


def arch_bays(bm):
    faces = []
    d0 = TOP_D + WALKWAY_D - ARCH_DEPTH
    d1 = TOP_D + WALKWAY_D
    spring_h = TOP_H + SPRING_ABOVE_TOP
    perimeter = 2 * math.pi * ((FLOOR_A + FLOOR_B) / 2 + (d0 + d1) / 2)
    radius = (1 - PILLAR_FRAC) * perimeter / BAYS / 2
    top_h = spring_h + radius + ARCH_TOP_EXTRA
    step = 2 * math.pi / BAYS
    half_pillar = step * PILLAR_FRAC / 2
    for k in range(BAYS):
        tc = k * step
        faces += box_between(bm, tc - half_pillar, tc + half_pillar, d0, d1, TOP_H, top_h)
        ta, tb = tc + half_pillar, tc + step - half_pillar
        curve_in, curve_out, top_in, top_out = [], [], [], []
        for i in range(ARCH_SAMPLES + 1):
            x = -1 + 2 * i / ARCH_SAMPLES
            t = ta + (tb - ta) * i / ARCH_SAMPLES
            h = spring_h + radius * math.sqrt(max(0.0, 1 - x * x))
            curve_in.append(bm.verts.new(ring_point(t, d0, h)))
            curve_out.append(bm.verts.new(ring_point(t, d1, h)))
            top_in.append(bm.verts.new(ring_point(t, d0, top_h)))
            top_out.append(bm.verts.new(ring_point(t, d1, top_h)))
        for i in range(ARCH_SAMPLES):
            j = i + 1
            faces.append(bm.faces.new((curve_in[i], curve_in[j], top_in[j], top_in[i])))
            faces.append(bm.faces.new((curve_out[j], curve_out[i], top_out[i], top_out[j])))
            faces.append(bm.faces.new((curve_in[j], curve_in[i], curve_out[i], curve_out[j])))
            faces.append(bm.faces.new((top_in[i], top_in[j], top_out[j], top_out[i])))
        last = ARCH_SAMPLES
        faces.append(bm.faces.new((curve_in[0], top_in[0], top_out[0], curve_out[0])))
        faces.append(bm.faces.new((curve_in[last], curve_out[last], top_out[last], top_in[last])))
    return faces, top_h


def make_material(name, rgb):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1.0)
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb, 1.0)
    return mat


def link_mesh(name, bm):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_render():
    bm = bmesh.new()
    floor = floor_disc(bm, SEGMENTS)
    stone = revolve(bm, stands_profile(), SEGMENTS)
    arch_faces, top_h = arch_bays(bm)
    stone += arch_faces
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    stone = [f for f in bm.faces if f.is_valid and f not in set(floor)]
    bmesh.ops.recalc_face_normals(bm, faces=stone)
    for f in bm.faces:
        f.material_index = 0 if f in set(floor) else 1
    obj = link_mesh("Arena_Render", bm)
    obj.data.materials.append(make_material("Sand", (0.76, 0.64, 0.45)))
    obj.data.materials.append(make_material("Stone", (0.62, 0.60, 0.56)))
    return obj, top_h


def build_collider():
    bm = bmesh.new()
    floor_disc(bm, COLLIDER_SEGMENTS)
    wall = revolve(bm, [(0.0, 0.0), (0.0, WALL_H), (COLLIDER_WALL_T, WALL_H), (COLLIDER_WALL_T, 0.0)], COLLIDER_SEGMENTS)
    bmesh.ops.recalc_face_normals(bm, faces=wall)
    return link_mesh("Arena_Collider", bm)


def report(render, collider, top_h):
    mesh = render.data
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    # 안쪽 벽 면(d≈0, 0~WALL_H, 수직)의 법선이 경기장 중심을 향하는지
    bad_wall, wall_faces, floor_down = 0, 0, 0
    for p in mesh.polygons:
        c, n = p.center, p.normal
        if p.material_index == 0:
            floor_down += n.z < 0.9
            continue
        if abs(n.z) < 0.1 and c.z < WALL_H:
            d_norm = (c.x / FLOOR_A) ** 2 + (c.y / FLOOR_B) ** 2
            if d_norm < 1.01:
                wall_faces += 1
                bad_wall += (n.x * -c.x + n.y * -c.y) <= 0
    print(f"REPORT tris={tris} size_x={max(xs)-min(xs):.2f} size_y={max(ys)-min(ys):.2f} "
          f"height={max(zs):.2f} stands_top={TOP_H:.2f} arch_top={top_h:.2f}")
    print(f"REPORT inner_wall_faces={wall_faces} wrong_facing={bad_wall} floor_not_up={floor_down}")
    print(f"REPORT collider_tris={sum(len(p.vertices)-2 for p in collider.data.polygons)}")


def render_previews(out_dir):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.show_cavity = True
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    bpy.data.objects["Arena_Collider"].hide_render = True
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    shots = [
        ("top", "ORTHO", (0, 0, 120), (0, 0, 0)),
        ("side", "ORTHO", (0, -120, 11), (0, 0, 11)),
        ("player_view", "PERSP", (-14, 0, 3), (20, 0, 9)),
        ("outside", "PERSP", (75, -75, 55), (0, 0, 6)),
    ]
    for name, kind, loc, target in shots:
        cam_data.type = kind
        cam_data.ortho_scale = 90
        cam_data.lens = 24 if name == "player_view" else 35
        cam.location = loc
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out_dir, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    bpy.data.objects["Arena_Collider"].hide_render = False


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    fbx_path, preview_dir, blend_out = args
    for name in ("Arena_Render", "Arena_Collider", "Cube"):
        if name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[name])
    render, top_h = build_render()
    collider = build_collider()
    report(render, collider, top_h)
    bpy.ops.object.select_all(action="DESELECT")
    render.select_set(True)
    collider.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=fbx_path, use_selection=True, object_types={"MESH"},
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        bake_space_transform=True, mesh_smooth_type="FACE", use_mesh_modifiers=True,
    )
    if preview_dir != "-":
        render_previews(preview_dir)
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)


main()
