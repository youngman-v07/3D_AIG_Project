"""황제 1페이즈 화로 낙뢰 뒤에 남는 불타는 바닥(그을음 판 + 틈 사이 발광).

사용:
  blender --background --factory-startup --python Tools/Blender/burning_floor.py -- --preview <png>
  blender --background --factory-startup --python Tools/Blender/burning_floor.py -- --export <fbx> --variant <key>
"""
import math
import random
import sys

import bpy
from mathutils import Vector

RADIUS = 2.5          # BrazierFloor._radius와 같아야 보이는 범위와 피해 범위가 맞는다
COLORS = {
    "Char": (0.07, 0.06, 0.055, 1),
    "Ash": (0.16, 0.14, 0.13, 1),
    "Glow": (1.0, 0.42, 0.06, 1),
    "Rim": (1.0, 0.62, 0.15, 1),
}

# 각 후보: 고리 반지름, 고리별 조각 수, 틈 폭, 분화구 기울기(도), 높이 흔들림, 빠진 조각 비율
VARIANTS = {
    "F1 cracked": dict(rings=(0.0, 0.7, 1.45, 2.05, 2.5), cells=(1, 6, 10, 14), gap=0.05, crater=0, jitter=0.02, missing=0.0),
    "F2 crater": dict(rings=(0.0, 0.6, 1.3, 1.95, 2.5), cells=(1, 6, 11, 15), gap=0.08, crater=7, jitter=0.04, missing=0.05),
    "F3 broken": dict(rings=(0.0, 0.75, 1.5, 2.0, 2.5), cells=(1, 5, 9, 12), gap=0.14, crater=3, jitter=0.07, missing=0.18),
    # 아레나 바닥은 파낼 수 없어서 기울이면 바닥 위에 뜬 접시처럼 보인다. F2 배치를 바닥에 붙인 판.
    # 2026-12-07 선택: F3 배치(빠진 조각이 많아 발광이 넓음)를 바닥에 붙인 판.
    "F5 broken flush": dict(rings=(0.0, 0.75, 1.5, 2.0, 2.5), cells=(1, 5, 9, 12), gap=0.14, crater=0, jitter=0.01, missing=0.18, thick=0.03),
    "F4 flush": dict(rings=(0.0, 0.6, 1.3, 1.95, 2.5), cells=(1, 6, 11, 15), gap=0.08, crater=0, jitter=0.01, missing=0.05, thick=0.03),
}
PLATE_THICK = 0.08


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = {}
    i = 0
    while i < len(argv):
        if argv[i] in ("--preview", "--export", "--variant"):
            out[argv[i][2:]] = argv[i + 1]
            i += 2
        else:
            i += 1
    return out


def mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.diffuse_color = COLORS[name]
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = COLORS[name]
    return m


def prism(name, outline, z0, z1, material, slope=0.0):
    # slope: 중심에서 멀수록 높이를 더해 얕은 구덩이를 만든다(판마다 회전시키면 원점 기준으로 돌아 바깥 판이 가라앉는다).
    n = len(outline)
    lift = [slope * math.hypot(x, y) for x, y in outline]
    verts = [(x, y, z0 + h) for (x, y), h in zip(outline, lift)] + [(x, y, z1 + h) for (x, y), h in zip(outline, lift)]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(mat(material))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def arc(r, a0, a1, steps):
    return [(r * math.cos(a0 + (a1 - a0) * t / steps), r * math.sin(a0 + (a1 - a0) * t / steps)) for t in range(steps + 1)]


def floor(key, origin):
    """그을음 판 조각, 그 아래 발광 원판, 바깥 경계 고리를 만들고 하나로 합친다."""
    v = VARIANTS[key]
    rng = random.Random(7)
    parts = []
    rings, cells, gap = v["rings"], v["cells"], v["gap"]
    for ring in range(len(cells)):
        r0, r1 = rings[ring], rings[ring + 1]
        count = cells[ring]
        offset = rng.uniform(0, math.tau)
        for c in range(count):
            if ring > 0 and rng.random() < v["missing"]:
                continue
            if r0 == 0:
                outline = arc(r1 - gap, 0, math.tau, 10)[:-1]
            else:
                rm = (r0 + r1) / 2
                da = math.tau / count
                a0 = offset + c * da + rng.uniform(-0.22, 0.22) * da + gap / rm
                a1 = offset + (c + 1) * da + rng.uniform(-0.22, 0.22) * da - gap / rm
                # 흔들림과 넓은 틈이 겹치면 실처럼 얇은 조각이 생겨 깨진 돌로 읽히지 않는다.
                if (a1 - a0) * rm < 0.25:
                    continue
                steps = max(2, int((a1 - a0) * r1 / 0.35))
                # 고리 경계를 조각마다 조금씩 어긋나게 해 과녁처럼 반듯해 보이지 않게 한다.
                ro = min(r1 - gap + rng.uniform(-0.08, 0.04), RADIUS - 0.08)
                ri = r0 + gap + rng.uniform(-0.04, 0.08)
                if ro - ri < 0.2:
                    continue
                outline = arc(ro, a0, a1, steps) + list(reversed(arc(ri, a0, a1, steps)))
            top = v.get("thick", PLATE_THICK) + rng.uniform(-v["jitter"], v["jitter"])
            parts.append(prism("Plate", outline, 0.0, top, "Char" if rng.random() < 0.75 else "Ash", math.tan(math.radians(v["crater"]))))
    parts.append(prism("Glow", arc(RADIUS - 0.02, 0, math.tau, 48)[:-1], -0.03, 0.01, "Glow"))
    outer = arc(RADIUS + 0.06, 0, math.tau, 48)[:-1]
    inner = arc(RADIUS - 0.04, 0, math.tau, 48)[:-1]
    parts.append(ring_mesh(outer, inner, 0.03, "Rim"))

    bpy.ops.object.select_all(action="DESELECT")
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.join()
    ob = bpy.context.object
    ob.name = "BurningFloor"
    ob.location = origin
    return ob


def ring_mesh(outer, inner, height, material):
    n = len(outer)
    verts = [(x, y, 0) for x, y in outer] + [(x, y, 0) for x, y in inner] + [(x, y, height) for x, y in outer] + [(x, y, height) for x, y in inner]
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces += [(2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i),   # 윗면
                  (i, n + i, n + j, j),                           # 아랫면
                  (i, j, 2 * n + j, 2 * n + i),                   # 바깥 옆
                  (n + i, 3 * n + i, 3 * n + j, n + j)]           # 안쪽 옆
    me = bpy.data.meshes.new("Rim")
    me.from_pydata(verts, [], faces)
    me.materials.append(mat(material))
    ob = bpy.data.objects.new("Rim", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def label(text, location, size):
    bpy.ops.object.text_add(location=location)
    t = bpy.context.object
    t.data.body = text
    t.data.size = size
    t.data.align_x = "CENTER"
    t.data.materials.append(mat("Rim"))


def preview(path, keys, elevation, suffix):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for i, key in enumerate(keys):
        x = i * 6.2
        floor(key, Vector((x, 0, 0)))
        label(key, (x, -3.4, 0), 0.4)
    center = (len(keys) - 1) * 6.2 / 2
    # 아레나 바닥 대비를 보기 위한 회색판
    bpy.ops.mesh.primitive_plane_add(size=1, location=(center, 0, 0))
    bpy.context.object.scale = (len(keys) * 7, 9, 1)
    m = bpy.data.materials.new("Ground")
    m.diffuse_color = (0.42, 0.38, 0.33, 1)
    bpy.context.object.data.materials.append(m)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.world = bpy.data.worlds.new("W")
    scene.render.resolution_x, scene.render.resolution_y = 1800, 600
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = len(keys) * 6.3
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    target = Vector((center, -0.4, 0))
    cam.location = target + Vector((0, -math.cos(math.radians(elevation)), math.sin(math.radians(elevation)))) * 30
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.filepath = path.replace(".png", suffix + ".png")
    bpy.ops.render.render(write_still=True)


def export(path, key):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ob = floor(key, Vector((0, 0, 0)))
    ob.modifiers.new("Tri", "TRIANGULATE")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=False, apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="FACE", use_mesh_modifiers=True,
                             axis_forward="-Z", axis_up="Y", bake_space_transform=True, object_types={"MESH"})


if __name__ == "__main__":
    a = args()
    if "preview" in a:
        keys = a["variant"].split(",") if "variant" in a else list(VARIANTS)
        preview(a["preview"], keys, 50, "_top")
        preview(a["preview"], keys, 12, "_low")   # 플레이어 카메라 높이에 가까운 시점: 뜬 판이 드러난다
    if "export" in a:
        export(a["export"], a["variant"])
