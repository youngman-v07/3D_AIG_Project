import colorsys
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import intersect_point_line

# 3단계: 새 몸에 맞게 관절 15개를 옮기고(이름·계층 그대로), 몸을 관절별 조각으로 잘라 각 관절에 붙인다.
# 좌표: 월드 Z 위, 골렘 앞 -Y, 골렘 왼쪽 관절 이름(_L)은 -X 쪽(기존 뼈대 규칙 그대로).

ARM_MIN_X = 1.55          # 이보다 바깥(|x|)은 팔로 본다 (정면 겹쳐보기에서 몸통 반폭 약 1.4)
LEG_MAX_X = 1.45          # 다리는 이 안쪽
LEG_MAX_Z = 2.2
# 옛 뼈대에서 팔 높이 비율(주먹 바닥 0 ~ 어깨 꼭대기 1): 손목 0.19, 팔꿈치 0.42, 어깨 0.87
WRIST_F, ELBOW_F, SHOULDER_F = 0.19, 0.42, 0.85
# 다리: 발목(뒤꿈치) 0.36, 무릎 0.58 (가랑이 기준 높이에 대한 비율)
HOCK_F, KNEE_F = 0.30, 0.62
HIP_ABOVE_CROTCH = 0.25
SLICE = 0.12              # 단면 두께(m)
CROTCH_MIN_Z = 0.8        # 이보다 낮은 가운데 점(발가락·바닥 조각)은 가랑이로 보지 않는다


def slice_center(pts, z):
    sel = [p for p in pts if abs(p.z - z) < SLICE]
    if not sel:
        sel = sorted(pts, key=lambda p: abs(p.z - z))[:50]
    return sum(sel, Vector()) / len(sel)


def estimate(body_pts):
    joints = {}
    for side, sx in (("_L", -1), ("_R", 1)):
        arm = [p for p in body_pts if p.x * sx > ARM_MIN_X]
        top = max(p.z for p in arm)
        joints["WristPivot" + side] = slice_center(arm, top * WRIST_F)
        joints["ElbowPivot" + side] = slice_center(arm, top * ELBOW_F)
        sh = slice_center(arm, top * SHOULDER_F)
        joints["ArmPivot" + side] = sh
    # 가랑이: 가운데 세로 띠를 아래에서 위로 훑어, 발끝 같은 낮은 조각 위로 처음 몸이 이어지기 시작하는 높이.
    center_band = sorted(p.z for p in body_pts if abs(p.x) < 0.25)
    crotch = next(z for z in center_band if z > CROTCH_MIN_Z)
    hip_z = crotch + HIP_ABOVE_CROTCH
    for side, sx in (("_L", -1), ("_R", 1)):
        leg = [p for p in body_pts if 0.15 < p.x * sx < LEG_MAX_X and p.z < crotch]
        joints["HockPivot" + side] = slice_center(leg, crotch * HOCK_F)
        joints["KneePivot" + side] = slice_center(leg, crotch * KNEE_F)
        hip = slice_center(leg, crotch * 0.95)
        joints["HipPivot" + side] = Vector((hip.x, hip.y, hip_z))
    torso = [p for p in body_pts if abs(p.x) < 1.2 and hip_z < p.z < hip_z + 1.5]
    tc = sum(torso, Vector()) / len(torso)
    joints["TorsoPivot"] = Vector((0, tc.y, hip_z + 0.2))
    # 숨쉬기 피벗은 몸통 피벗과 같은 자리(옛 뼈대 규칙)
    joints["BreathPivot"] = joints["TorsoPivot"].copy()
    return joints, crotch


# 조각 이름, 부모 관절, 세그먼트 양 끝을 만드는 함수, 반지름
def segments(j, body_top):
    segs = []
    t = j["TorsoPivot"]
    segs.append(("Pelvis", "Model", (j["HipPivot_L"], j["HipPivot_R"]), 0.75))
    segs.append(("Chest", "BreathPivot", (t + Vector((0, 0, 0.3)), Vector((0, t.y - 0.3, body_top - 0.6))), 1.35))
    for side in ("_L", "_R"):
        s, e, w = j["ArmPivot" + side], j["ElbowPivot" + side], j["WristPivot" + side]
        inward = Vector((-s.x, 0, 0)).normalized() * 0.5
        segs.append(("Shoulder" + side, "ArmPivot" + side, (s + Vector((0, 0, 0.35)), s + inward + Vector((0, 0, 0.2))), 0.95))
        for i in range(3):
            a, b = s.lerp(e, i / 3), s.lerp(e, (i + 1) / 3)
            segs.append((f"ArmSlab{i + 1}{side}", "ArmPivot" + side, (a, b), 0.75))
        for i in range(2):
            a, b = e.lerp(w, i / 2), e.lerp(w, (i + 1) / 2)
            segs.append((f"ArmSlab{i + 4}{side}", "ElbowPivot" + side, (a, b), 0.85))
        segs.append(("FingerBlock" + side, "WristPivot" + side, (w, Vector((w.x, w.y, 0.15))), 0.9))
        h, k, hk = j["HipPivot" + side], j["KneePivot" + side], j["HockPivot" + side]
        segs.append(("Thigh" + side, "HipPivot" + side, (h, k), 0.6))
        segs.append(("Shin" + side, "KneePivot" + side, (k, hk), 0.5))
        segs.append(("Foot" + side, "HockPivot" + side, (hk, Vector((hk.x, hk.y - 0.3, 0.1))), 0.55))
    return segs


def seg_distance(p, a, b, r):
    q, f = intersect_point_line(p, a, b)
    if f < 0:
        q = a
    elif f > 1:
        q = b
    return (p - q).length - r


def main():
    skeleton_blend, low_blend, blend_out, preview_dir = sys.argv[sys.argv.index("--") + 1:][:4]
    bpy.ops.wm.open_mainfile(filepath=skeleton_blend)
    golem = bpy.data.objects["Golem"]
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        bpy.data.objects.remove(o)
    with bpy.data.libraries.load(low_blend, link=False) as (src, dst):
        dst.objects = ["GolemLow", "GolemHigh"]
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
    low = bpy.data.objects["GolemLow"]
    high = bpy.data.objects["GolemHigh"]
    high.hide_render = True
    high.hide_set(True)

    pts = [low.matrix_world @ v.co for v in low.data.vertices]
    joints, crotch = estimate(pts)
    for n, p in joints.items():
        print(f"REPORT joint {n} ({p.x:.2f},{p.y:.2f},{p.z:.2f})")
    print(f"REPORT crotch_z={crotch:.2f}")

    # 부모부터 차례로 월드 위치를 옮긴다(회전은 그대로). 자식은 그 뒤에 자기 자리로.
    order = ["TorsoPivot", "BreathPivot", "ArmPivot_L", "ArmPivot_R", "ElbowPivot_L", "ElbowPivot_R",
             "WristPivot_L", "WristPivot_R", "HipPivot_L", "HipPivot_R", "KneePivot_L", "KneePivot_R",
             "HockPivot_L", "HockPivot_R"]
    for n in order:
        obj = bpy.data.objects[n]
        bpy.context.view_layer.update()
        m = obj.matrix_world.copy()
        m.translation = joints[n]
        obj.matrix_world = m
    bpy.context.view_layer.update()

    body_top = max(p.z for p in pts)
    segs = segments(joints, body_top)
    bm = bmesh.new()
    bm.from_mesh(low.data)
    groups = {s[0]: [] for s in segs}
    for f in bm.faces:
        c = low.matrix_world @ f.calc_center_median()
        best = min(segs, key=lambda s: seg_distance(c, s[2][0], s[2][1], s[3]))
        groups[best[0]].append(f)

    stone = bpy.data.materials.get("M_GolemStone")
    made = []
    for name, parent, _, _ in segs:
        faces = groups[name]
        pb = bmesh.new()
        vmap = {}
        pivot = bpy.data.objects[parent]
        to_local = pivot.matrix_world.inverted() @ low.matrix_world
        for f in faces:
            vs = []
            for v in f.verts:
                if v not in vmap:
                    vmap[v] = pb.verts.new(to_local @ v.co)
                vs.append(vmap[v])
            try:
                pb.faces.new(vs)
            except ValueError:
                pass
        # 조각의 원점을 덩어리 가운데로 둔다. 팔 마디 코드가 조각 위치로 마디 사이 관절점을 잡는다.
        center = sum((v.co for v in pb.verts), Vector()) / max(1, len(pb.verts))
        for v in pb.verts:
            v.co -= center
        mesh = bpy.data.meshes.new(name)
        pb.to_mesh(mesh)
        pb.free()
        mesh.materials.append(stone)
        for p in mesh.polygons:
            p.use_smooth = False
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = pivot
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj.location = center
        made.append((name, len(faces)))
    bm.free()
    bpy.data.objects.remove(low)
    print("REPORT parts " + " ".join(f"{n}:{c}" for n, c in made))
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)

    if preview_dir != "-":
        preview(golem, segs, preview_dir)


def preview(golem, segs, out_dir):
    for i, (name, _, _, _) in enumerate(segs):
        obj = bpy.data.objects[name]
        mat = bpy.data.materials.new("P_" + name)
        r, g, b = colorsys.hsv_to_rgb((i * 0.618) % 1.0, 0.55, 0.95)
        mat.diffuse_color = (r, g, b, 1)
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "MATERIAL"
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
        scene.render.filepath = os.path.join(out_dir, f"s3_parts_{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
