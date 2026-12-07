import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

# 수치는 설계서(docs/superpowers/specs/2026-11-29-arena-colosseo-design.md) 초기값. 바꾸고 다시 실행하면 된다.
FLOOR_A = 45.0          # 바닥 타원 반축 X (m). 돌진 최대 15m보다 커야 중앙 돌진이 벽에 닿지 않는다
FLOOR_B = 43.5          # 바닥 타원 반축 Y (m)
WALL_H = 9.0            # 캐릭터와 관중석을 나누는 안쪽 벽 높이
STEP_DEPTH = 0.75       # 객석 한 줄의 깊이
STEP_RISE = 0.5         # 객석 한 줄의 높이
ROWS_FRONT = 12         # 1층 앞 구역
MID_WALK_D = 1.5        # 1층 중간 통로 폭
MID_WALL_H = 1.0        # 중간 통로 뒤 턱 높이
ROWS_BACK = 12          # 1층 뒤 구역
DECK_WALK_D = 2.5       # 2층 회랑 앞 통로 폭
DECK_H = 6.0            # 2층 회랑 높이
DECK_RECESS = 1.8       # 회랑 기둥 뒤로 들어간 깊이
ROWS_UPPER = 16         # 2층 객석
WALKWAY_D = 2.0         # 관중석 상단 뒤 통로 폭 (아치 띠가 올라간다)
BAYS = 121              # 바깥 둘레가 늘어도 상단 아치 하나 크기가 그대로이도록 맞춘 칸 수
PILLAR_FRAC = 0.25      # 한 칸 중 기둥이 차지하는 비율
ARCH_DEPTH = 1.0
SEGMENTS = 128
COLLIDER_SEGMENTS = 96
COLLIDER_WALL_T = 0.4   # 벽 윗면 폭이 에이전트 지름(1m)보다 좁아야 위에 NavMesh가 생기지 않는다
COLLIDER_INSET = 0.45   # 벽 장식(받침돌·정문 기둥)이 튀어나온 만큼 충돌 벽을 안으로 당긴다

MID_D = ROWS_FRONT * STEP_DEPTH
LOW_D = MID_D + MID_WALK_D + ROWS_BACK * STEP_DEPTH
LOW_H = WALL_H + (ROWS_FRONT + ROWS_BACK) * STEP_RISE + MID_WALL_H
DECK_D = LOW_D + DECK_WALK_D
TOP_D = DECK_D + ROWS_UPPER * STEP_DEPTH
TOP_H = LOW_H + DECK_H + ROWS_UPPER * STEP_RISE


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

    def steps(count):
        nonlocal d, h
        for _ in range(count):
            d += STEP_DEPTH
            pts.append((d, h))
            h += STEP_RISE
            pts.append((d, h))

    steps(ROWS_FRONT)
    d += MID_WALK_D
    pts.append((d, h))
    h += MID_WALL_H
    pts.append((d, h))
    steps(ROWS_BACK)
    # 2층 객석은 회랑 위로 튀어나오고, 회랑 뒷벽은 그만큼 안으로 들어간다.
    pts += [(DECK_D + DECK_RECESS, LOW_H), (DECK_D + DECK_RECESS, LOW_H + DECK_H - 0.6),
            (DECK_D, LOW_H + DECK_H - 0.6), (DECK_D, LOW_H + DECK_H)]
    d, h = DECK_D, LOW_H + DECK_H
    steps(ROWS_UPPER)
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


def build_base(materials):
    bm = bmesh.new()
    floor = floor_disc(bm, SEGMENTS)
    stone = revolve(bm, stands_profile(), SEGMENTS)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    stone = [f for f in bm.faces if f.is_valid and f not in set(floor)]
    bmesh.ops.recalc_face_normals(bm, faces=stone)
    floor_set = set(floor)
    for f in bm.faces:
        f.material_index = 0 if f in floor_set else 1
    obj = link_mesh("Arena_Render", bm)
    for mat in materials:
        obj.data.materials.append(mat)
    return obj


def build_render(detail):
    materials = [make_material(name, rgb) for name, rgb in detail.COLORS.items()]
    arena = build_base(materials)
    parts = [arena]
    for name, bm in detail.build_layers():
        obj = link_mesh(name, bm)
        for mat in materials:
            obj.data.materials.append(mat)
        tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        print(f"REPORT layer={name} tris={tris}")
        parts.append(obj)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = arena
    bpy.ops.object.join()
    return arena


def build_collider(detail):
    bm = bmesh.new()
    floor_disc(bm, COLLIDER_SEGMENTS)
    inner = -COLLIDER_INSET
    wall = revolve(bm, [(inner, 0.0), (inner, WALL_H), (COLLIDER_WALL_T, WALL_H), (COLLIDER_WALL_T, 0.0)], COLLIDER_SEGMENTS)
    bmesh.ops.recalc_face_normals(bm, faces=wall)
    detail.brazier_colliders(bm)
    return link_mesh("Arena_Collider", bm)


def build_gates(detail):
    """build_render 뒤에 부른다. 문 부품은 Unity에서 움직여야 해서 아레나에 합치지 않고 원점을 따로 둔다."""
    materials = [make_material(name, rgb) for name, rgb in detail.COLORS.items()]
    gates = []
    for name, bm, pivot in detail.GATE_PARTS:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.translate(bm, verts=bm.verts, vec=-pivot)
        obj = link_mesh(name, bm)
        obj.location = pivot
        for mat in materials:
            obj.data.materials.append(mat)
        gates.append(obj)
    return gates


def turn_around(obj):
    # FBX 축 변환 뒤 Unity에서 플레이어가 +Z를 볼 때 정면에 정문, 왼쪽에 높은 창 벽이 오도록 180도 돌린다.
    for v in obj.data.vertices:
        v.co.x, v.co.y = -v.co.x, -v.co.y
    obj.location.x, obj.location.y = -obj.location.x, -obj.location.y
    obj.data.update()


def report(render, collider):
    mesh = render.data
    tris = sum(len(p.vertices) - 2 for p in mesh.polygons)
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    floor_down = sum(p.material_index == 0 and p.normal.z < 0.9 for p in mesh.polygons)
    print(f"REPORT tris={tris} size_x={max(xs)-min(xs):.2f} size_y={max(ys)-min(ys):.2f} "
          f"height={max(zs):.2f} stands_top={TOP_H:.2f} floor_not_up={floor_down}")
    print(f"REPORT collider_tris={sum(len(p.vertices)-2 for p in collider.data.polygons)}")


def render_previews(out_dir):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.show_cavity = True
    # Unity는 뒷면을 그리지 않으므로, 법선이 뒤집힌 면이 미리보기에서도 구멍으로 보이게 한다.
    scene.display.shading.show_backface_culling = True
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    bpy.data.objects["Arena_Collider"].hide_render = True
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    shots = [
        ("top", "ORTHO", (0, 0, 200), (0, 0, 0)),
        ("side", "ORTHO", (0, -200, 27), (0, 0, 27)),
        ("player_view", "PERSP", (0, 31, 4.6), (0, -10, 13)),
        ("gate", "PERSP", (10, -21, 3.2), (-1.5, -43, 5.4)),
        ("outside", "PERSP", (130, -130, 105), (0, 0, 12)),
    ]
    for name, kind, loc, target in shots:
        cam_data.type = kind
        cam_data.ortho_scale = 175
        cam_data.lens = 24 if name in ("player_view", "gate") else 35
        cam.location = loc
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out_dir, f"preview_{name}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    bpy.data.objects["Arena_Collider"].hide_render = False


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    fbx_path, preview_dir, blend_out = args
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import colosseo_detail as detail
    import build_emperor_box
    for obj in list(bpy.data.objects):
        if obj.name in ("Arena_Render", "Arena_Collider", "Cube") or obj.name.startswith(("Gate_", "EmperorBox")):
            bpy.data.objects.remove(obj)
    detail.SEAT_REMOVED = build_emperor_box.removed_aisles(detail)
    render = build_render(detail)
    box_points = build_emperor_box.add_emperor_box(render, sys.modules[__name__], detail)
    gates = build_gates(detail)
    collider = build_collider(detail)
    # Unity가 앉는 자리와 낙하 시작점을 찾을 수 있게 빈 오브젝트로 남긴다.
    markers = []
    for name, point in (("EmperorBoxSeat", box_points["seat"]), ("EmperorBoxJump", box_points["jump"])):
        marker = bpy.data.objects.new(name, None)
        marker.location = point
        bpy.context.scene.collection.objects.link(marker)
        markers.append(marker)
    for obj in (render, collider, *gates):
        turn_around(obj)
    for marker in markers:
        marker.location.x, marker.location.y = -marker.location.x, -marker.location.y
    report(render, collider)
    for obj in gates:
        tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        # 이미 180도 돌린 값이라 되돌려서 fire_unity와 같은 좌표로 찍는다.
        print(f"REPORT gate={obj.name} tris={tris} unity={-obj.location.x:.2f},{obj.location.z:.2f},{-obj.location.y:.2f}")
    for marker in markers:
        print(f"REPORT marker={marker.name} unity={-marker.location.x:.2f},{marker.location.z:.2f},{-marker.location.y:.2f}")
    for fire in detail.FIRES:
        # Blender (x, y, z)를 180도 돌린 뒤 FBX로 내보내면 Unity에서 (x, z, y)가 된다.
        print(f"REPORT fire_unity={fire.x:.2f},{fire.z:.2f},{fire.y:.2f}")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in (render, collider, *gates, *markers):
        obj.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=fbx_path, use_selection=True, object_types={"MESH", "EMPTY"},
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        bake_space_transform=True, mesh_smooth_type="FACE", use_mesh_modifiers=True,
    )
    if preview_dir != "-":
        render_previews(preview_dir)
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)


if __name__ == "__main__":
    main()
