"""검투사 무기 모델. 1단계: 스타일 A(로마식 사실형)·B(투박한 과장형)를 나란히 렌더해 비교한다.
실행: blender --background --python gladiator_weapons.py -- --preview <png 경로>
      blender --background --python gladiator_weapons.py -- --export <fbx 경로> --style A|B
단위 1 = 1m, Blender +Z 위. Unity 내보내기 시 FBX 축 변환으로 +Y 위가 된다."""
import math
import sys

import bpy
from mathutils import Vector

# 스타일별 굵기·크기 배율. 길이는 같게 두고 두께만 키워 B가 "같은 무기의 과장판"으로 읽히게 한다.
STYLES = {
    "A": dict(thick=1.0, blade=1.0, bevel=0.004, segments=16),
    "B": dict(thick=1.7, blade=1.35, bevel=0.02, segments=8),
}

COLORS = {
    "Iron": (0.42, 0.44, 0.47, 1),
    "Bronze": (0.62, 0.42, 0.18, 1),
    "Wood": (0.33, 0.2, 0.11, 1),
    "Leather": (0.25, 0.14, 0.08, 1),
    "Rope": (0.55, 0.47, 0.32, 1),
    "Red": (0.5, 0.08, 0.06, 1),
}


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = {"style": "A"}
    for i, a in enumerate(argv):
        if a in ("--preview", "--export", "--style", "--fit", "--legs"):
            out[a[2:]] = argv[i + 1]
    return out


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = COLORS[name]
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = COLORS[name]
        m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.8 if name in ("Iron", "Bronze") else 0.0
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.45 if name in ("Iron", "Bronze") else 0.8
    return m


def finish(obj, material, st, bevel=True):
    obj.data.materials.append(mat(material))
    if bevel and st["bevel"] > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = st["bevel"]
        mod.segments = 1 if st["segments"] <= 8 else 2
        mod.limit_method = "ANGLE"
    return obj


def cyl(name, r, length, z0, st, material, verts=None, loc_xy=(0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts or st["segments"], radius=r, depth=length,
                                        location=(loc_xy[0], loc_xy[1], z0 + length / 2))
    o = bpy.context.object
    o.name = name
    return finish(o, material, st)


def cone(name, r, length, z0, st, material, flat=1.0, loc_xy=(0, 0), down=False):
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=r, radius2=0, depth=length,
                                    location=(loc_xy[0], loc_xy[1], z0 + (-length / 2 if down else length / 2)),
                                    rotation=(math.pi if down else 0, 0, math.pi / 4))
    o = bpy.context.object
    o.name = name
    o.scale.y = flat
    bpy.ops.object.transform_apply(scale=True)
    return finish(o, material, st)


def box(name, size, loc, st, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    return finish(o, material, st)


def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    for o in objs:
        bpy.context.view_layer.objects.active = o
        for m in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.object
    o.name = name
    # 손잡이 지점을 원점으로 두어 Unity에서 손 위치에 바로 붙인다(창류는 아래에서 0.6m 지점을 쥔다).
    return o


# ---------- 무기 ----------
def spear(st, length=2.1, name="Spear"):
    t, b = st["thick"], st["blade"]
    parts = [
        cyl(name + "_Shaft", 0.025 * t, length, 0, st, "Wood"),
        cone(name + "_Blade", 0.06 * b, 0.32 * b, length, st, "Iron", flat=0.25),
        cyl(name + "_Socket", 0.032 * t, 0.1, length - 0.05, st, "Iron"),
        cone(name + "_Butt", 0.03 * t, 0.12, 0, st, "Iron", flat=1.0, down=True),
        cyl(name + "_Grip", 0.03 * t, 0.25, 0.5, st, "Leather"),
    ]
    o = join(parts, name)
    o.location.z -= 0.6
    bpy.ops.object.transform_apply(location=True)
    return o


def trident(st, name="Trident"):
    t, b = st["thick"], st["blade"]
    L = 1.9
    parts = [
        cyl(name + "_Shaft", 0.025 * t, L, 0, st, "Wood"),
        box(name + "_Bar", (0.34 * b, 0.04 * t, 0.05 * t), (0, 0, L + 0.02), st, "Bronze"),
        cyl(name + "_Grip", 0.03 * t, 0.25, 0.5, st, "Leather"),
    ]
    for x in (-0.15 * b, 0.0, 0.15 * b):
        h = 0.36 * b if x == 0 else 0.28 * b
        parts.append(cyl(name + "_Prong", 0.014 * t, h, L, st, "Bronze", loc_xy=(x, 0)))
        parts.append(cone(name + "_Tip", 0.03 * b, 0.09 * b, L + h, st, "Bronze", flat=0.35, loc_xy=(x, 0)))
    o = join(parts, name)
    o.location.z -= 0.6
    bpy.ops.object.transform_apply(location=True)
    return o


def shield(st, name="Shield"):
    """세로로 긴 스쿠툼. 앞면이 -Y(Blender) → Unity +Z(정면)를 향한다."""
    t, b = st["thick"], st["blade"]
    w, h, curve = 0.62 * b, 1.0 * b, 0.12
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=10, y_subdivisions=2, size=1)
    o = bpy.context.object
    o.name = name + "_Board"
    o.scale = (w, h, 1)
    bpy.ops.object.transform_apply(scale=True)
    o.rotation_euler = (math.pi / 2, 0, 0)
    bpy.ops.object.transform_apply(rotation=True)
    for v in o.data.vertices:
        v.co.y = curve * (2 * v.co.x / w) ** 2      # 몸을 감싸도록 좌우가 뒤로 휜다
    sol = o.modifiers.new("Thick", "SOLIDIFY")
    sol.thickness = 0.04 * t
    finish(o, "Red", st)
    parts = [o]
    rim = box(name + "_RimTop", (w * 1.02, 0.05 * t, 0.04 * t), (0, curve, h / 2), st, "Bronze")
    rim2 = box(name + "_RimBot", (w * 1.02, 0.05 * t, 0.04 * t), (0, curve, -h / 2), st, "Bronze")
    parts += [rim, rim2]
    bpy.ops.mesh.primitive_uv_sphere_add(segments=st["segments"] * 2, ring_count=st["segments"], radius=0.11 * b,
                                         location=(0, -0.02, 0))
    boss = bpy.context.object
    boss.name = name + "_Boss"
    boss.scale.y = 0.55
    bpy.ops.object.transform_apply(scale=True)
    parts.append(finish(boss, "Bronze", st))
    parts.append(box(name + "_Spine", (0.05 * t, 0.03 * t, h * 0.95), (0, -0.01, 0), st, "Bronze"))
    return join(parts, name)


def net(st, name="Net"):
    """왼쪽 어깨에 걸쳐 등 뒤로 늘어진 그물 + 단검. 그물은 와이어프레임으로 구멍을 낸다.
    원점이 어깨 꼭대기라 Unity에서 어깨 위치에 붙인다."""
    t = st["thick"]
    R = 0.3                                          # 어깨를 감싸는 반경
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=9, y_subdivisions=13, size=1)
    o = bpy.context.object
    o.name = name + "_Mesh"
    for v in o.data.vertices:
        u, w = v.co.x * 0.95, (v.co.y + 0.5) * 1.5   # u: 좌우 폭, w: 앞에서 뒤로 넘어가는 길이
        ang = min(w / R, math.pi)                    # 어깨 위를 반 바퀴 감고
        rest = max(0.0, w - math.pi * R)             # 남은 길이는 등 뒤로 늘어진다
        v.co = Vector((u, -R * math.cos(ang) + 0.04 * math.sin(u * 9), R * math.sin(ang) - rest - R))
    wf = o.modifiers.new("Wire", "WIREFRAME")
    wf.thickness = 0.014 * t
    finish(o, "Rope", st, bevel=False)
    parts = [o]
    for i in range(6):
        u = (i / 5 - 0.5) * 0.95
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.04 * t, location=(u, R, -(1.5 - math.pi * R) - R))
        parts.append(finish(bpy.context.object, "Iron", st, bevel=False))
    dag = [
        cyl(name + "_DaggerGrip", 0.02 * t, 0.12, 0, st, "Leather"),
        box(name + "_DaggerGuard", (0.09 * t, 0.025 * t, 0.02 * t), (0, 0, 0.13), st, "Bronze"),
        cone(name + "_DaggerBlade", 0.035 * st["blade"], 0.3 * st["blade"], 0.14, st, "Iron", flat=0.25),
    ]
    return [join(parts, name), join(dag, name + "_Dagger")]


def horn_helmet(st, name="HornHelmet"):
    """돌진 검투사의 소뿔 투구. 큐브 머리(0.5m)를 감싸는 상자형이라 원점은 머리 중심이다."""
    t, b = st["thick"], st["blade"]
    H = 0.56                                         # 머리보다 살짝 커서 겉을 덮는다
    parts = [box(name + "_Shell", (H, H, H * 0.8), (0, 0, 0.04), st, "Bronze")]
    parts.append(box(name + "_Visor", (H * 0.75, 0.03, 0.05), (0, -H / 2 - 0.01, 0.06), st, "Leather"))
    parts.append(box(name + "_Brow", (H * 1.04, 0.06, 0.07 * t), (0, -H / 2, 0.14), st, "Bronze"))
    parts.append(box(name + "_Crest", (0.06 * t, H * 1.1, 0.16 * b), (0, 0.02, H * 0.4 + 0.12), st, "Red"))
    for side in (-1, 1):
        bpy.ops.mesh.primitive_cone_add(vertices=st["segments"], radius1=0.075 * t, radius2=0.012, depth=0.45 * b)
        h = bpy.context.object
        h.name = name + "_Horn"
        h.location = (side * (H / 2 + 0.13), -0.05, 0.2)
        h.rotation_euler = (math.radians(-25), side * math.radians(60), 0)
        bpy.ops.object.transform_apply(location=True, rotation=True)
        parts.append(finish(h, "Iron", st))
    return join(parts, name)


def build(style):
    st = STYLES[style]
    return {
        "Shield": [shield(st), spear(st, length=1.4, name="ShortSpear")],
        "Spear": [spear(st, length=2.4, name="LongSpear")],
        "Trident": [trident(st)],
        "Net": net(st),
        "Charge": [horn_helmet(st)],
    }


# ---------- 미리보기 ----------
def label(text, loc, size=0.16):
    bpy.ops.object.text_add(location=loc, rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object
    o.data.body = text
    o.data.size = size
    o.data.align_x = "CENTER"
    o.data.materials.append(mat("Iron"))


def preview(path):
    clear()
    order = ["Shield", "Spear", "Trident", "Net", "Charge"]
    for row, style in enumerate(("A", "B")):
        sets = build(style)
        z = -row * 3.6
        label(f"Style {style}", (-1.6, 0, z + 0.5), 0.22)
        for col, key in enumerate(order):
            x = col * 1.6
            objs = sets[key]
            for k, o in enumerate(objs):
                o.location = (x + k * 0.55 - (0.27 if len(objs) > 1 else 0), 0, z + (1.0 if key == "Charge" else 0.6))
                o.rotation_euler = (0, 0, math.radians(-20))
            if row == 1:
                label(key, (x, 0, z - 1.2), 0.18)
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 10.5
    cam = bpy.data.objects.new("Cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = (2.6, -12, -1.4)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    scene = bpy.context.scene
    scene.camera = cam
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.shading.show_object_outline = True
    scene.world = bpy.data.worlds.new("W")
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1150
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


# 프리팹 큐브 치수(Unity 좌표 x, y위, z앞)를 Blender(x, -z, y)로 옮긴 몸 모형.
BODY_PARTS = {
    "Body": ((0, 0.5, 0), (1, 0.7, 0.8)),
    "Head": ((0, 1.0, 0.05), (0.5, 0.35, 0.5)),
    "ArmR": ((0.65, 0.45, 0.1), (0.3, 0.6, 0.3)),
    "ArmL": ((-0.65, 0.45, 0.1), (0.3, 0.6, 0.3)),
}
# 종류별 몸 배율(x, y, z). 실루엣만으로도 구분되게 방패는 넓고 단단하게, 창은 길쭉하게, 돌진은 크고 묵직하게.
BODY_SCALE = {
    "Shield": (1.2, 1.1, 1.15),
    "Spear": (0.95, 1.3, 0.95),
    "Trident": (1.0, 1.15, 1.0),
    "Net": (0.9, 1.0, 0.9),
    "Charge": (1.35, 1.2, 1.3),
}
# 무기 장착 위치(Unity 좌표, 몸 배율 적용 전)와 회전(도, Blender 축).
MOUNTS = {
    "Shield": [((-0.62, 0.5, 0.42), (0, 0, -15)), ((0.64, 0.21, 0.1), (80, 0, 0))],
    "Spear": [((0.64, 0.21, 0.1), (80, 0, 0))],
    "Trident": [((0.64, 0.21, 0.1), (80, 0, 0))],
    "Net": [((-0.65, 0.78, 0.1), (0, 0, 90)), ((0.65, 0.05, 0.25), (-80, 0, 0))],
    "Charge": [((0, 1.0, 0.05), (0, 0, 0))],
}


def u2b(p):
    return Vector((p[0], -p[2], p[1]))


# 다리 후보. 각 마디는 (크기 x·y·z, 아래끝 높이, 재질, 앞쪽 오프셋). 높이는 Unity y, 몸 y배율을 따른다.
# 몸통 아래끝(원래 0.15)을 다리 위끝까지 올린다.
LEG_STYLES = {
    "L0 none": [],
    # 2026-12-07 선택: 무릎 없는 짧은 블록 한 마디 + 앞면 청동 정강이 보호대.
    "L1 greave": [((0.34, 0.38, 0.38), 0.0, "Rock", 0.0),
                  ((0.36, 0.26, 0.05), 0.04, "Bronze", 0.2)],
}
LEGS = "L1 greave"
HIP_X = 0.27


def leg_top(style):
    return max((size[1] + y0 for size, y0, _, _ in LEG_STYLES[style]), default=0.15)


def rock_mat():
    m = bpy.data.materials.get("Rock") or bpy.data.materials.new("Rock")
    m.diffuse_color = (0.3, 0.28, 0.26, 1)
    return m


def place_gladiator(key, origin, sets, legs="L0 none"):
    sx, sy, sz = BODY_SCALE[key]
    lift = leg_top(legs) - 0.15                      # 몸통을 들어 올리는 높이(배율 전)
    for part, (pos, size) in BODY_PARTS.items():
        bpy.ops.mesh.primitive_cube_add(size=1, location=origin + u2b((pos[0] * sx, (pos[1] + lift) * sy, pos[2] * sz)))
        c = bpy.context.object
        c.scale = (size[0] * sx, size[2] * sz, size[1] * sy)
        c.data.materials.append(rock_mat())
    for side in (-1, 1):
        for size, y0, material, fwd in LEG_STYLES[legs]:
            center = (side * HIP_X * sx, (y0 + size[1] / 2) * sy, fwd * sz)
            bpy.ops.mesh.primitive_cube_add(size=1, location=origin + u2b(center))
            c = bpy.context.object
            c.scale = (size[0] * sx, size[2] * sz, size[1] * sy)
            c.data.materials.append(rock_mat() if material == "Rock" else mat(material))
    for o, (pos, rot) in zip(sets[key], MOUNTS[key]):
        o.location = origin + u2b((pos[0] * sx, (pos[1] + lift) * sy, pos[2] * sz))
        o.rotation_euler = tuple(math.radians(r) for r in rot)
        if key == "Charge":
            o.scale = (sx, sz, sy)                   # 투구는 머리의 자식으로 붙여 몸 배율을 따른다


def render_views(path, target, ortho, res, views):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.shading.show_object_outline = True
    scene.world = scene.world or bpy.data.worlds.new("W")
    scene.render.resolution_x, scene.render.resolution_y = res
    for yaw, tag in views:
        cam_data = bpy.data.cameras.new("Cam")
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho
        cam = bpy.data.objects.new("Cam", cam_data)
        scene.collection.objects.link(cam)
        a = math.radians(yaw)
        cam.location = target + Vector((math.sin(a) * 30, -math.cos(a) * 30, 5))
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.camera = cam
        scene.render.filepath = path.replace(".png", f"_{tag}.png")
        bpy.ops.render.render(write_still=True)


ORDER = ["Shield", "Spear", "Trident", "Net", "Charge"]


def fit_preview(path):
    clear()
    sets = build("B")
    for col, key in enumerate(ORDER):
        origin = Vector((col * 2.2, 0, 0))
        place_gladiator(key, origin, sets, LEGS)
        label(key, origin + Vector((0, 0, -0.7)), 0.2)
    render_views(path, Vector((4.4, 0, 1.0)), 12.0, (1800, 900), ((25, "front"), (155, "back"), (70, "side")))


def legs_preview(path):
    """다리 후보 행 × 검투사 5종 열."""
    clear()
    for row, legs in enumerate(LEG_STYLES):
        sets = build("B")
        z = -row * 3.0
        label(legs, Vector((-2.4, 0, z + 0.6)), 0.22)
        for col, key in enumerate(ORDER):
            place_gladiator(key, Vector((col * 2.3, 0, z)), sets, legs)
            if row == len(LEG_STYLES) - 1:
                label(key, Vector((col * 2.3, 0, z - 0.6)), 0.2)
    render_views(path, Vector((3.8, 0, -3.6)), 15.5, (1700, 1600), ((25, "front"), (65, "side")))


def leg_mesh(legs):
    """다리 한 짝. 걷기 흔들기의 축이 되도록 원점을 다리 위끝(엉덩이) 중앙에 둔다."""
    top = leg_top(legs)
    parts = []
    for size, y0, material, fwd in LEG_STYLES[legs]:
        bpy.ops.mesh.primitive_cube_add(size=1, location=u2b((0, y0 + size[1] / 2 - top, fwd)))
        c = bpy.context.object
        c.scale = (size[0], size[2], size[1])
        c.data.materials.append(rock_mat() if material == "Rock" else mat(material))
        parts.append(c)
    bpy.ops.object.select_all(action="DESELECT")
    for c in parts:
        c.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.join()
    leg = bpy.context.object
    leg.name = "Leg"
    return leg


def export(path, style):
    clear()
    sets = build(style)
    leg_mesh(LEGS).name = "Gladiator_Leg"
    for key, objs in sets.items():
        for o in objs:
            o.name = f"Gladiator_{key}_{o.name}"
    # 휘어진 방패의 n각형을 Unity가 자기교차로 판단해 버리므로 미리 삼각형으로 쪼갠다.
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            o.modifiers.new("Tri", "TRIANGULATE")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="FACE", use_mesh_modifiers=True,
                             axis_forward="-Z", axis_up="Y", bake_space_transform=True, object_types={"MESH"})


if __name__ == "__main__":
    a = args()
    if "preview" in a:
        preview(a["preview"])
    if "legs" in a:
        legs_preview(a["legs"])
    if "fit" in a:
        fit_preview(a["fit"])
    if "export" in a:
        export(a["export"], a["style"])
