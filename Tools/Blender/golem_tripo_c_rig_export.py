import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector, kdtree

sys.path.append(os.path.dirname(__file__))
from golem_tripo_03_split import estimate, seg_distance, segments  # noqa: E402

# C단계: 원본 텍스처를 유지한 채 관절을 새 몸에 맞추고, 몸을 관절별로 자르고, 결정을 가까운 관절에 꽂아 FBX로 내보낸다.
# 입력: 기존 뼈대 .blend, B단계 .blend(몸 + Crystal_*), 출력 .blend, 출력 FBX

JOINT_OVERLAP = 0.18      # 이웃 뼈 쪽으로 겹쳐 가져가는 거리(m). 관절을 구부릴 때 벌어지는 틈을 덮는다
LEG_MAX_REACH = 1.4       # 다리·골반 조각이 가질 수 있는 몸 가운데로부터의 최대 거리(m)
LEG_PARTS = ("Thigh", "Shin", "Foot", "Pelvis")
ISLAND_MIN_FACES = 250     # 이보다 작은 떨어진 면 무리는 둘레 조각에 합친다
ISLAND_PASSES = 4
LOOSE_SHELL_MAX = 3000     # 이보다 작은 떨어진 껍데기는 가장 가까운 본체 조각을 따른다
OVERLAP_SINK = 0.04       # 겹친 면을 겉면 안쪽으로 밀어 넣는 깊이(m). 쉬는 자세에서 두 면이 겹쳐 깜빡이지 않게 한다

PIVOT_ORDER = ["TorsoPivot", "BreathPivot", "ArmPivot_L", "ArmPivot_R", "ElbowPivot_L", "ElbowPivot_R",
               "WristPivot_L", "WristPivot_R", "HipPivot_L", "HipPivot_R", "KneePivot_L", "KneePivot_R",
               "HockPivot_L", "HockPivot_R"]


def descendants(obj):
    out = []
    for c in obj.children:
        out.append(c)
        out += descendants(c)
    return out


CHAINS = [["Chest", "Pelvis"],
          ["Chest", "Shoulder{s}", "ArmSlab1{s}", "ArmSlab2{s}", "ArmSlab3{s}", "ArmSlab4{s}", "ArmSlab5{s}", "FingerBlock{s}"],
          ["Pelvis", "Thigh{s}", "Shin{s}", "Foot{s}"]]


def adjacent(name, all_names):
    # 사슬에서 바로 앞뒤에 붙은 조각 이름들
    out = set()
    for side in ("_L", "_R"):
        for chain in CHAINS:
            names = [n.format(s=side) for n in chain]
            for i, n in enumerate(names):
                if n == name:
                    if i > 0:
                        out.add(names[i - 1])
                    if i < len(names) - 1:
                        out.add(names[i + 1])
    return out & set(all_names)


def absorb_islands(body, owner):
    # 한 조각 안에서 떨어져 있는 작은 면 무리(주변은 다른 조각)는 관절이 돌면 허공에 떠 보인다.
    # 그런 무리는 둘레를 가장 많이 감싼 조각에 넘긴다.
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.faces.ensure_lookup_table()
    owner = list(owner)
    for _ in range(ISLAND_PASSES):
        seen = set()
        changed = 0
        for f in bm.faces:
            if f.index in seen:
                continue
            k = owner[f.index]
            stack, island, border = [f], [], {}
            seen.add(f.index)
            while stack:
                cur = stack.pop()
                island.append(cur.index)
                for e in cur.edges:
                    for nf in e.link_faces:
                        if owner[nf.index] == k:
                            if nf.index not in seen:
                                seen.add(nf.index)
                                stack.append(nf)
                        else:
                            border[owner[nf.index]] = border.get(owner[nf.index], 0) + 1
            if len(island) < ISLAND_MIN_FACES and border:
                new = max(border, key=border.get)
                for i in island:
                    owner[i] = new
                changed += 1
        if not changed:
            break
    # 본체와 이어지지 않은 작은 껍데기(손톱 조각 등)는 통째로, 가장 가까운 본체 면의 조각을 따른다.
    shells, seen = [], set()
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, shell = [f], []
        seen.add(f.index)
        while stack:
            cur = stack.pop()
            shell.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf.index not in seen:
                        seen.add(nf.index)
                        stack.append(nf)
        shells.append(shell)
    main = max(shells, key=len)
    tree = kdtree.KDTree(len(main))
    for f in main:
        tree.insert(f.calc_center_median(), f.index)
    tree.balance()
    for shell in shells:
        if shell is main or len(shell) > LOOSE_SHELL_MAX:
            continue
        center = sum((f.calc_center_median() for f in shell), Vector()) / len(shell)
        _, nearest, _ = tree.find(center)
        for f in shell:
            owner[f.index] = owner[nearest]
    bm.free()
    return owner


def place_under(obj, pivot):
    # 메쉬를 관절 좌표로 옮기고, 오브젝트 원점을 덩어리 가운데로 둔다(팔 마디 코드가 조각 위치로 마디 사이 관절점을 잡는다).
    to_local = pivot.matrix_world.inverted() @ obj.matrix_world
    obj.data.transform(to_local)
    verts = obj.data.vertices
    center = sum((v.co for v in verts), Vector()) / max(1, len(verts))
    obj.data.transform(Matrix.Translation(-center))
    obj.parent = pivot
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj.matrix_basis = Matrix.Translation(center)


def main():
    skeleton_blend, crystals_blend, blend_out, fbx_out = sys.argv[sys.argv.index("--") + 1:][:4]
    bpy.ops.wm.open_mainfile(filepath=skeleton_blend)
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        bpy.data.objects.remove(o)
    with bpy.data.libraries.load(crystals_blend, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n == "GolemTripo" or n.startswith("Crystal_")]
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
    body = bpy.data.objects["GolemTripo"]
    crystals = [o for o in dst.objects if o.name.startswith("Crystal_")]

    pts = [body.matrix_world @ v.co for v in body.data.vertices]
    joints, crotch = estimate(pts)
    for n in PIVOT_ORDER:
        obj = bpy.data.objects[n]
        bpy.context.view_layer.update()
        m = obj.matrix_world.copy()
        m.translation = joints[n]
        obj.matrix_world = m
    bpy.context.view_layer.update()

    segs = segments(joints, max(p.z for p in pts))
    # 면마다 가장 가까운 뼈 캡슐을 고른다.
    dists = []
    for poly in body.data.polygons:
        c = body.matrix_world @ poly.center
        row = [seg_distance(c, s[2][0], s[2][1], s[3]) for s in segs]
        # 쉬는 자세에서 손 갈고리가 다리 바로 옆에 있어 다리가 가져가지 않도록, 다리 쪽 조각은 몸 가운데 폭 안의 면만 갖는다.
        if abs(c.x) > LEG_MAX_REACH:
            row = [d + 99.0 if segs[i][0].startswith(LEG_PARTS) else d for i, d in enumerate(row)]
        dists.append(row)
    owner = [min(range(len(d)), key=d.__getitem__) for d in dists]
    owner = absorb_islands(body, owner)

    # 몸 면에는 발광 재질을 쓰지 않는다. 텍스처의 청록 무늬는 그대로 보이고, 빛나는 건 떼어 낸 결정뿐이다.
    for poly in body.data.polygons:
        poly.material_index = 0

    counts = {}
    for k, (name, parent, _, _) in enumerate(segs):
        part = body.copy()
        part.data = body.data.copy()
        part.name = name
        part.data.name = name
        bpy.context.scene.collection.objects.link(part)
        bm = bmesh.new()
        bm.from_mesh(part.data)
        bm.faces.ensure_lookup_table()
        bm.normal_update()
        # 관절이 돌면 이음새가 벌어지므로, 이웃 조각 쪽으로 조금 겹치게 가져가되 겉면 바로 안쪽으로 밀어 넣어
        # 쉬는 자세에서는 겹친 면이 보이지 않고(깜빡임 없음) 구부릴 때만 틈을 메운다.
        # 겹침은 관절을 같이 쓰는 이웃 조각끼리만 허용한다. 아니면 몸통이 팔 표면을 가져가 팔을 들면 몸통에 껍데기가 남는다.
        neighbours = adjacent(name, [s[0] for s in segs])
        keep = {f for f in bm.faces if owner[f.index] == k or (
            segs[owner[f.index]][0] in neighbours and dists[f.index][k] <= dists[f.index][owner[f.index]] + JOINT_OVERLAP)}
        overlap = {f for f in keep if owner[f.index] != k}
        sunk = {v for f in overlap for v in f.verts if not any(lf in keep and owner[lf.index] == k for lf in v.link_faces)}
        for v in sunk:
            v.co -= v.normal * OVERLAP_SINK
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f not in keep], context="FACES")
        # 잘린 가장자리를 막아, 구부려서 안쪽이 보여도 투명하게 뚫려 보이지 않게 한다.
        holes = [e for e in bm.edges if e.is_boundary]
        if holes:
            caps = bmesh.ops.holes_fill(bm, edges=holes, sides=0)["faces"]
            bmesh.ops.triangulate(bm, faces=caps)
        bm.to_mesh(part.data)
        bm.free()
        counts[name] = len(part.data.polygons)
        place_under(part, bpy.data.objects[parent])
    bpy.data.objects.remove(body)

    # 결정은 밑동(관절 쪽 끝)에서 가장 가까운 뼈의 관절에 꽂는다. 석판에 붙은 첫 결정은 팔 마디 코드가 찾는 Rune 이름을 쓴다.
    rune_taken = set()
    for cr in crystals:
        wpts = [cr.matrix_world @ v.co for v in cr.data.vertices]
        center = sum(wpts, Vector()) / len(wpts)
        seg = min(segs, key=lambda s: seg_distance(center, s[2][0], s[2][1], s[3]))
        name, parent = seg[0], seg[1]
        if name.startswith("ArmSlab") and name not in rune_taken:
            rune_taken.add(name)
            cr.name = "Rune" + name[len("ArmSlab"):]
        place_under(cr, bpy.data.objects[parent])
    # 결정이 없는 석판에도 Rune 자리를 만들어 둔다(팔 마디 코드가 이름으로 찾는다). 석판 바깥 끝의 빈 오브젝트.
    for side, sx in (("_L", -1), ("_R", 1)):
        for i in range(1, 6):
            slab = f"ArmSlab{i}{side}"
            if slab in rune_taken:
                continue
            slab_obj = bpy.data.objects[slab]
            wpts = [slab_obj.matrix_world @ v.co for v in slab_obj.data.vertices]
            outer = max(wpts, key=lambda p: p.x * sx)
            empty = bpy.data.objects.new(f"Rune{i}{side}", None)
            bpy.context.scene.collection.objects.link(empty)
            empty.parent = slab_obj.parent
            empty.matrix_parent_inverse = Matrix.Identity(4)
            empty.matrix_world = Matrix.Translation(outer) @ slab_obj.parent.matrix_world.to_quaternion().to_matrix().to_4x4()

    # 불러오며 이름이 겹친 재질(M_GolemGlow.001 등)을 원래 이름 하나로 합친다. Unity는 이름으로 프로젝트 재질에 연결한다.
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        for slot in o.material_slots:
            if slot.material and "." in slot.material.name:
                base = bpy.data.materials.get(slot.material.name.split(".")[0])
                if base:
                    slot.material = base

    golem = bpy.data.objects["Golem"]
    parts = [golem] + descendants(golem)
    meshes = [o for o in parts if o.type == "MESH"]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    missing = [f"Rune{i}{s}" for s in ("_L", "_R") for i in range(1, 6) if f"Rune{i}{s}" not in bpy.data.objects]
    print("REPORT joints " + " ".join(f"{n}=({joints[n].x:.2f},{joints[n].y:.2f},{joints[n].z:.2f})" for n in PIVOT_ORDER))
    print(f"REPORT parts={len(meshes)} tris={tris} crystals={len(crystals)} runes_from_crystals={len(rune_taken)} missing={missing}")
    print("REPORT part_faces " + " ".join(f"{n}:{c}" for n, c in counts.items()))
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)

    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.hide_set(False)
        o.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=fbx_out, use_selection=True, object_types={"EMPTY", "MESH"},
        apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="FACE", use_mesh_modifiers=True,
    )


if __name__ == "__main__":
    main()
