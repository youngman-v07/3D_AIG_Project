import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.append(os.path.dirname(__file__))
from build_golem import Builder, add_cluster, chunk, crystal, look_matrix, rng_for, up_matrix  # noqa: E402

# 4단계: 잘라 둔 몸에 발광 조각을 붙인다. 결정 다발(어깨·팔뚝·등), 팔 마디 표식(Rune1~5), 눈, 이마 돌판, 가슴 코어.
# 발광 조각은 광폭화 때 색을 바꾸려고 모두 M_GolemGlow 재질의 별도 오브젝트로 둔다.

BIG_SIDE = "_L"          # 골렘 자신의 오른팔 쪽을 더 크게
BIG_SCALE = 1.4
SHOULDER_CRYSTALS = (8, 1.9)     # (개수, 크기)
FOREARM_CRYSTALS = (5, 1.0)
BACK_CRYSTALS = (5, 1.4)
RUNE_SCALE = 0.4
EYE_SIZE = Vector((0.22, 0.07, 0.08))
EYE_GAP = 0.24
CORE_RADIUS = 0.3

COLORS = {"M_GolemStone": (0.42, 0.40, 0.38), "M_GolemStoneLight": (0.55, 0.53, 0.5),
          "M_GolemStoneDark": (0.25, 0.24, 0.23), "M_GolemGlow": (0.1, 0.9, 0.95)}


def ensure_materials():
    for name, rgb in COLORS.items():
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.diffuse_color = (*rgb, 1)


def world_verts(obj):
    return [obj.matrix_world @ v.co for v in obj.data.vertices]


def attach(name, parent_name, builder):
    parent = bpy.data.objects[parent_name]
    mesh = builder.build(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.matrix_parent_inverse = Matrix.Identity(4)
    return obj


def in_parent(parent_name, world_point):
    return bpy.data.objects[parent_name].matrix_world.inverted() @ world_point


def dir_in_parent(parent_name, world_dir):
    return (bpy.data.objects[parent_name].matrix_world.inverted().to_3x3() @ world_dir).normalized()


def main():
    blend_in, blend_out, preview_dir = sys.argv[sys.argv.index("--") + 1:][:3]
    bpy.ops.wm.open_mainfile(filepath=blend_in)
    ensure_materials()

    for side, sx in (("_L", -1), ("_R", 1)):
        k = BIG_SCALE if side == BIG_SIDE else 1.0
        # 어깨 꼭대기
        sh = world_verts(bpy.data.objects["Shoulder" + side])
        top = max(sh, key=lambda p: p.z + 0.3 * p.x * sx)
        b = Builder()
        n, s = SHOULDER_CRYSTALS
        add_cluster(b, in_parent("ArmPivot" + side, top - Vector((0, 0, 0.1))),
                    dir_in_parent("ArmPivot" + side, Vector((0.35 * sx, 0.2, 1))), rng_for("ShoulderCrystals" + side), round(n * k), s * k)
        attach("ShoulderCrystals" + side, "ArmPivot" + side, b)

        # 팔뚝 바깥쪽
        fa = world_verts(bpy.data.objects["ArmSlab4" + side])
        out = max(fa, key=lambda p: p.x * sx + 0.3 * p.z)
        b = Builder()
        n, s = FOREARM_CRYSTALS
        add_cluster(b, in_parent("ElbowPivot" + side, out - Vector((0.1 * sx, 0, 0))),
                    dir_in_parent("ElbowPivot" + side, Vector((sx, 0.3, 0.5))), rng_for("ForearmCrystals" + side), round(n * k), s * k)
        attach("ForearmCrystals" + side, "ElbowPivot" + side, b)

        # 팔 마디 표식: 각 석판 바깥 끝에 작은 결정. 이름은 팔 마디 코드가 찾는 Rune1~5.
        for i in range(1, 6):
            slab = bpy.data.objects[f"ArmSlab{i}{side}"]
            parent = slab.parent.name
            pts = world_verts(slab)
            outer = max(pts, key=lambda p: p.x * sx)
            b = Builder()
            add_cluster(b, Vector((0, 0, 0)), dir_in_parent(parent, Vector((sx, 0.2, 0.3))), rng_for(f"Rune{i}{side}"), 3, RUNE_SCALE * k)
            obj = attach(f"Rune{i}{side}", parent, b)
            # 표식 원점을 석판 바깥 끝에 둔다. 팔 마디 코드가 석판과 같은 높이의 표식을 짝으로 움직인다.
            obj.location = in_parent(parent, outer)

    chest = bpy.data.objects["Chest"]
    cp = world_verts(chest)
    top_z = max(p.z for p in cp)

    # 등 결정: 등 위쪽(뒤 +Y)에서 세 군데
    b = Builder()
    back = sorted([p for p in cp if p.z > top_z - 1.6], key=lambda p: -p.y)[:400]
    rng = rng_for("BackCrystals")
    for i in range(3):
        p = back[rng.randrange(len(back))]
        n, s = BACK_CRYSTALS
        add_cluster(b, in_parent("BreathPivot", p - Vector((0, 0.1, 0))), dir_in_parent("BreathPivot", Vector((0, 0.8, 1))), rng, n, s)
    attach("BackCrystals", "BreathPivot", b)

    # 얼굴: 가운데 위쪽에서 가장 앞(-Y)으로 나온 점을 코끝으로 보고 눈·이마를 그 둘레에 둔다.
    face_pts = [p for p in cp if abs(p.x) < 0.5 and top_z - 2.0 < p.z < top_z - 0.3]
    nose = min(face_pts, key=lambda p: p.y)
    for side, sx in (("_L", -1), ("_R", 1)):
        b = Builder()
        eye = Vector((sx * EYE_GAP, nose.y + 0.12, nose.z + 0.18))
        m = look_matrix(in_parent("BreathPivot", eye), dir_in_parent("BreathPivot", Vector((0.25 * sx, -1, 0))), -0.25 * sx)
        b.add(chunk(EYE_SIZE, rng_for("Eye" + side), 3), m, "M_GolemGlow")
        attach("Eye" + side, "BreathPivot", b)
    b = Builder()
    brow = Vector((0, nose.y + 0.05, nose.z + 0.38))
    m = look_matrix(in_parent("BreathPivot", brow), dir_in_parent("BreathPivot", Vector((0, -1, 0.5))), 0)
    b.add(chunk(Vector((0.95, 0.32, 0.22)), rng_for("Brow"), 5), m, "M_GolemStoneDark")
    attach("Brow", "BreathPivot", b)

    # 가슴 코어: 얼굴 아래 가슴 가운데에서 가장 앞으로 나온 점.
    chest_front = [p for p in cp if abs(p.x) < 0.4 and nose.z - 1.6 < p.z < nose.z - 0.5]
    front = min(chest_front, key=lambda p: p.y)
    b = Builder()
    bm = crystal(rng_for("Core"), CORE_RADIUS, CORE_RADIUS * 1.4)
    b.add(bm, up_matrix(in_parent("BreathPivot", front + Vector((0, 0.08, 0))), dir_in_parent("BreathPivot", Vector((0, -1, 0)))), "M_GolemGlow")
    attach("Core", "BreathPivot", b)

    print(f"REPORT nose=({nose.x:.2f},{nose.y:.2f},{nose.z:.2f}) core=({front.x:.2f},{front.y:.2f},{front.z:.2f})")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)

    if preview_dir != "-":
        scene = bpy.context.scene
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "MATERIAL"
        scene.display.shading.show_cavity = True
        scene.render.resolution_x, scene.render.resolution_y = 800, 600
        cam_data = bpy.data.cameras.new("Cam")
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = 9.5
        cam = bpy.data.objects.new("Cam", cam_data)
        scene.collection.objects.link(cam)
        scene.camera = cam
        target = Vector((0, 0, 2.8))
        for name, off in (("front", Vector((0, -20, 0))), ("threequarter", Vector((12, -14, 6)))):
            cam.location = target + off
            cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = os.path.join(preview_dir, f"s4_{name}.png")
            bpy.ops.render.render(write_still=True)


main()
