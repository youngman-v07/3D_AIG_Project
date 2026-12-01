import os
import random
import sys

import bpy
from mathutils import Matrix, Vector, kdtree

sys.path.append(os.path.dirname(__file__))
from build_golem import crystal, up_matrix  # noqa: E402
from golem_tripo_03_split import estimate, seg_distance, segments  # noqa: E402
from golem_tripo_c_rig_export import CHAINS, LEG_MAX_REACH, LEG_PARTS, LOOSE_SHELL_MAX, adjacent  # noqa: E402

# D단계: Tripo 몸을 자르지 않고 뼈대(Armature)에 입힌다. 뼈 이름·계층은 지금 관절과 같아 BossMotion이 그대로 돌린다.
# 입력: 기존 뼈대 .blend(Golem 빈 오브젝트의 방향을 그대로 쓴다), B단계 .blend(가시를 뗀 몸 + Crystal_* 껍데기), 출력 .blend, 출력 FBX

BONE_LENGTH = 0.3          # 뼈 길이(m). 방향만 중요하고 길이는 보이지 않는다
BLEND_WIDTH = 0.25         # 가장 가까운 뼈보다 이만큼 먼 뼈까지 가중치를 나눈다(관절 부근만 부드럽게 휜다)
MAX_INFLUENCES = 4
BLEND_STEPS = 2            # 몸 사슬에서 이 칸 수 안의 조각끼리만 섞고, 더 먼 조각끼리 맞닿은 면은 끊는다
LOW_Z = 1.5                # 이 높이 아래에서만 손·발을 표면 거리로 나눈다
HAND_SURE_X = 1.9          # 몸 가운데에서 이보다 멀면 확실히 손
FOOT_SURE_X = 1.2          # 이보다 가까우면 확실히 발
MAX_EDGE = 0.45            # 이보다 긴 변을 가진 면은 메움 막으로 보고 지운다(몸 원래 면은 0.15m 안팎)
CRYSTAL_RADIUS_SCALE = 0.9 # 원래 가시 밑동 반지름 대비 새 결정 굵기
CRYSTAL_LENGTH_SCALE = 1.05
CRYSTAL_MAT = "M_GolemCrystal"
BODY_MAT = "M_GolemTripo"

# 뼈 이름 → 부모 뼈. 지금 관절 계층과 같다.
BONES = [("Model", None), ("TorsoPivot", "Model"), ("BreathPivot", "TorsoPivot")]
for _s in ("_L", "_R"):
    BONES += [("ArmPivot" + _s, "TorsoPivot"), ("Shoulder" + _s, "ArmPivot" + _s), ("ElbowPivot" + _s, "ArmPivot" + _s),
              ("WristPivot" + _s, "ElbowPivot" + _s), ("HipPivot" + _s, "Model"), ("KneePivot" + _s, "HipPivot" + _s),
              ("HockPivot" + _s, "KneePivot" + _s)]


def bone_for(seg_name, seg_parent):
    # 어깨 덩어리는 숨쉬기로 오르내리는 Shoulder 뼈를 따른다. 나머지는 잘랐을 때의 부모 관절 그대로.
    return seg_name if seg_name.startswith("Shoulder") else seg_parent


def main():
    skeleton_blend, body_blend, crystals_blend, blend_out, fbx_out = sys.argv[sys.argv.index("--") + 1:][:5]
    bpy.ops.wm.open_mainfile(filepath=skeleton_blend)
    old_golem = bpy.data.objects["Golem"]
    golem_matrix = old_golem.matrix_world.copy()
    shoulder_offset = {s: bpy.data.objects["Shoulder" + s].location.copy() for s in ("_L", "_R")}
    for o in list(bpy.data.objects):
        if o.type in ("MESH", "EMPTY"):
            bpy.data.objects.remove(o)

    # 몸은 가시를 떼기 전(A단계) 것을 쓴다. 가시를 떼어 낸 자리를 메우면 팔뚝 뒤가 뚫려 보여서, 원래 가시를 몸에 남긴 채
    # 새 결정을 그 위에 덮어 씌운다. B단계 결과(Crystal_*)는 결정 위치·방향·크기를 재는 데만 쓴다.
    with bpy.data.libraries.load(body_blend, link=False) as (src, dst):
        dst.objects = ["GolemTripo"]
    for o in dst.objects:
        bpy.context.scene.collection.objects.link(o)
    body = bpy.data.objects["GolemTripo"]
    with bpy.data.libraries.load(crystals_blend, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("Crystal_") or n == "GolemTripo"]
    for o in dst.objects:
        if o.name.startswith("Crystal_"):
            bpy.context.scene.collection.objects.link(o)
    shells = [o for o in dst.objects if o.name.startswith("Crystal_")]
    # 관절 위치는 가시를 뗀 몸으로 잰다. 가시가 붙은 몸으로 재면 단면 가운데가 가시 쪽으로 쏠려 관절이 어긋난다.
    cut_body = next(o for o in dst.objects if not o.name.startswith("Crystal_"))
    joint_pts = [cut_body.matrix_world @ v.co for v in cut_body.data.vertices]
    bpy.data.objects.remove(cut_body)

    pts = [body.matrix_world @ v.co for v in body.data.vertices]
    joints, _ = estimate(joint_pts)
    joints["Model"] = Vector((0, 0, 0))
    for s in ("_L", "_R"):
        joints["Shoulder" + s] = joints["ArmPivot" + s] + golem_matrix.to_3x3() @ shoulder_offset[s]

    # 뼈대: 옛 Golem 빈 오브젝트와 같은 방향으로 두고, 모든 뼈를 골렘 로컬 +Y(위)로 세워 롤 0.
    # 그러면 뼈마다 쉬는 자세 좌표축이 옛 관절(빈 오브젝트)과 같아 BossMotion의 회전 축이 그대로다.
    arm_data = bpy.data.armatures.new("Golem")
    arm = bpy.data.objects.new("Golem", arm_data)
    bpy.context.scene.collection.objects.link(arm)
    arm.matrix_world = golem_matrix
    to_local = golem_matrix.inverted()
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for name, parent in BONES:
        b = arm_data.edit_bones.new(name)
        head = to_local @ joints[name]
        b.head = head
        b.tail = head + Vector((0, BONE_LENGTH, 0))
        b.roll = 0.0
        if parent:
            b.parent = arm_data.edit_bones[parent]
            b.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")

    # B단계에서 가시 밑동을 메운 면 중 아주 길게 뻗은 것은 서로 먼 정점을 잇고 있어 뼈가 돌면 막처럼 늘어난다.
    # 결정이 그 자리를 덮으므로 지운다.
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(body.data)
    long_faces = [f for f in bm.faces if max(e.calc_length() for e in f.edges) > MAX_EDGE]
    bmesh.ops.delete(bm, geom=long_faces, context="FACES")
    bm.to_mesh(body.data)
    bm.free()
    print(f"REPORT removed_long_faces={len(long_faces)}")

    # 몸: 발광 재질은 쓰지 않고 Tripo 재질 하나만.
    for p in body.data.polygons:
        p.material_index = 0
    while len(body.data.materials) > 1:
        body.data.materials.pop(index=len(body.data.materials) - 1)
    body.data.materials[0] = bpy.data.materials[BODY_MAT]
    body.name = "GolemBody"

    segs = segments(joints, max(p.z for p in pts))
    seg_names = [s[0] for s in segs]
    groups = {name: body.vertex_groups.new(name=name) for name, _ in BONES}

    # 정점별로 가까운 뼈 캡슐을 고르고, 같은 사슬의 이웃 뼈끼리만 거리에 따라 나눠 준다.
    hand_side = hand_or_foot(body)
    owner_of = []
    rows = []
    for v in body.data.vertices:
        p = body.matrix_world @ v.co
        row = [seg_distance(p, s[2][0], s[2][1], s[3]) for s in segs]
        if abs(p.x) > LEG_MAX_REACH:
            row = [d + 99.0 if segs[i][0].startswith(LEG_PARTS) else d for i, d in enumerate(row)]
        # 발과 손 갈고리가 맞닿은 낮은 곳은 표면을 따라 어느 쪽에서 더 가까운지로 정한다(아래 hand_or_foot).
        side_of = hand_side[v.index]
        if side_of == "foot":
            row = [d + 99.0 if limb_of(segs[i][0]).startswith("arm") else d for i, d in enumerate(row)]
        elif side_of == "hand":
            row = [d + 99.0 if segs[i][0].startswith(LEG_PARTS) else d for i, d in enumerate(row)]
        rows.append(row)
        owner_of.append(min(range(len(row)), key=row.__getitem__))
    owner_of = follow_main_body(body, owner_of)

    for v, row, own in zip(body.data.vertices, rows, owner_of):
        own_limb = limb_of(seg_names[own])
        dmin = row[own]
        weights = {}
        for i, d in enumerate(row):
            # 같은 사지 안이거나 몸통(core)과는 섞되, 다른 사지(팔↔다리, 왼팔↔오른팔)와는 섞지 않는다.
            if d > dmin + BLEND_WIDTH or chain_steps(seg_names[own], seg_names[i]) > BLEND_STEPS:
                continue
            w = (1.0 - (d - dmin) / BLEND_WIDTH) ** 2
            bone = bone_for(segs[i][0], segs[i][1])
            weights[bone] = weights.get(bone, 0.0) + w
        top = sorted(weights.items(), key=lambda kv: -kv[1])[:MAX_INFLUENCES]
        total = sum(w for _, w in top) or 1.0
        for bone, w in top:
            groups[bone].add([v.index], w / total, "REPLACE")

    # 팔과 다리처럼 서로 다른 사지가 쉬는 자세에서 맞닿은 면(주먹이 발에 붙음)은 한쪽이 움직이면 막처럼 늘어나므로 끊는다.
    # 가중치를 다 준 뒤에 면만 지우고 정점은 남겨 번호가 밀리지 않게 하고, 끊긴 가장자리는 막아 속이 비쳐 보이지 않게 한다.
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(body.data)
    open_before = sum(1 for e in bm.edges if e.is_boundary)
    cut = [f for f in bm.faces if max(chain_steps(seg_names[owner_of[a.index]], seg_names[owner_of[b.index]])
                                       for a in f.verts for b in f.verts) > BLEND_STEPS]
    bmesh.ops.delete(bm, geom=cut, context="FACES_ONLY")
    loose_edges = [e for e in bm.edges if not e.link_faces]
    bmesh.ops.delete(bm, geom=loose_edges, context="EDGES")
    holes = [e for e in bm.edges if e.is_boundary]
    capped = bmesh.ops.holes_fill(bm, edges=holes, sides=0)["faces"]
    bmesh.ops.triangulate(bm, faces=capped)
    open_edges = sum(1 for e in bm.edges if e.is_boundary)
    bm.to_mesh(body.data)
    bm.free()
    print(f"REPORT open_before={open_before} cut_contact_faces={len(cut)} caps={len(capped)} open_edges_left={open_edges} verts={len(body.data.vertices)} owners={len(owner_of)}")

    body.parent = arm
    body.matrix_parent_inverse = arm.matrix_world.inverted()
    mod = body.modifiers.new("Armature", "ARMATURE")
    mod.object = arm

    crystal_mat = bpy.data.materials.get(CRYSTAL_MAT) or bpy.data.materials.new(CRYSTAL_MAT)
    crystal_mat.diffuse_color = (0.15, 0.85, 0.9, 1)
    made = build_crystals(arm, shells, segs, crystal_mat)
    for s in shells:
        bpy.data.objects.remove(s)

    tris = sum(len(p.vertices) - 2 for p in body.data.polygons)
    print(f"REPORT bones={len(arm_data.bones)} body_tris={tris} crystal_objects={made}")
    for n in ("Model", "ArmPivot_L", "WristPivot_R", "HipPivot_L"):
        print(f"REPORT bone {n} head_world={tuple(round(x, 2) for x in arm.matrix_world @ arm_data.bones[n].head_local)}")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)

    bpy.ops.object.select_all(action="DESELECT")
    for o in [arm] + list(arm.children_recursive):
        o.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=fbx_out, use_selection=True, object_types={"ARMATURE", "MESH"},
        apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="FACE", use_mesh_modifiers=False,
        add_leaf_bones=False, bake_anim=False, use_armature_deform_only=False,
    )


def chain_steps(a, b):
    # 두 조각이 몸 사슬(몸통-어깨-윗팔-팔뚝-손, 골반-허벅지-정강이-발)에서 몇 칸 떨어져 있는지. 다른 팔다리끼리는 아주 멀다.
    if a == b:
        return 0
    def path(n):
        side = n[-2:] if n.endswith(("_L", "_R")) else ""
        for chain in CHAINS:
            names = [c.format(s=side) for c in chain]
            if n in names:
                return names
        return [n]
    pa, pb = path(a), path(b)
    if a in pb:
        return abs(pb.index(a) - pb.index(b))
    if b in pa:
        return abs(pa.index(a) - pa.index(b))
    # 서로 다른 사슬: 몸통(Chest/Pelvis)까지 가는 칸 수의 합. Chest와 Pelvis 사이도 한 칸.
    def to_core(n, p):
        for core in ("Chest", "Pelvis"):
            if core in p:
                return p.index(n) - p.index(core), core
        return 99, None
    da, ca = to_core(a, pa)
    db, cb = to_core(b, pb)
    if a in ("Chest", "Pelvis"):
        da, ca = 0, a
    if b in ("Chest", "Pelvis"):
        db, cb = 0, b
    return abs(da) + abs(db) + (0 if ca == cb else 1)


def hand_or_foot(body):
    # 낮은 곳(엉덩이 아래)의 정점을 손 쪽인지 발 쪽인지 나눈다. 확실한 손(바깥)과 확실한 발(안쪽)에서 동시에
    # 표면을 따라 퍼져 나가 먼저 닿는 쪽을 따른다. 거리만 보면 안쪽으로 휜 갈고리가 발로, 바깥으로 뻗은 발가락이 손으로 잡힌다.
    import heapq
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.verts.ensure_lookup_table()
    result = [None] * len(bm.verts)
    dist = [float("inf")] * len(bm.verts)
    heap = []
    for v in bm.verts:
        if v.co.z >= LOW_Z:
            continue
        ax = abs(v.co.x)
        if ax > HAND_SURE_X:
            seed = "hand"
        elif ax < FOOT_SURE_X:
            seed = "foot"
        else:
            continue
        result[v.index] = seed
        dist[v.index] = 0.0
        heapq.heappush(heap, (0.0, v.index, seed))
    while heap:
        d, i, tag = heapq.heappop(heap)
        if d > dist[i]:
            continue
        for e in bm.verts[i].link_edges:
            o = e.other_vert(bm.verts[i])
            if o.co.z >= LOW_Z:
                continue
            nd = d + e.calc_length()
            if nd < dist[o.index]:
                dist[o.index] = nd
                result[o.index] = tag
                heapq.heappush(heap, (nd, o.index, tag))
    bm.free()
    return result


def limb_of(seg_name):
    # 조각 이름이 어느 사지에 속하는지. 몸통·골반은 core.
    if seg_name in ("Chest", "Pelvis"):
        return "core"
    side = seg_name[-2:]
    leg = seg_name.startswith(("Thigh", "Shin", "Foot"))
    return ("leg" if leg else "arm") + side


def follow_main_body(body, owner):
    # 본체와 이어지지 않은 작은 껍데기(손톱 조각 등)는 통째로 가장 가까운 본체 정점의 뼈를 따른다.
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.verts.ensure_lookup_table()
    comps, seen = [], set()
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            cur = stack.pop()
            comp.append(cur.index)
            for e in cur.link_edges:
                o = e.other_vert(cur)
                if o.index not in seen:
                    seen.add(o.index)
                    stack.append(o)
        comps.append(comp)
    main = max(comps, key=len)
    tree = kdtree.KDTree(len(main))
    for i in main:
        tree.insert(bm.verts[i].co, i)
    tree.balance()
    owner = list(owner)
    for comp in comps:
        if comp is main or len(comp) > LOOSE_SHELL_MAX:
            continue
        # 떨어진 조각은 자기 정점들이 가장 많이 고른 뼈 하나를 통째로 따른다(조각이 둘로 찢어지지 않게).
        votes = {}
        for i in comp:
            votes[owner[i]] = votes.get(owner[i], 0) + 1
        pick = max(votes, key=votes.get)
        for i in comp:
            owner[i] = pick
    bm.free()
    return owner


def build_crystals(arm, shells, segs, mat):
    # 가시 껍데기마다 밑동(열린 가장자리 가운데)·끝·굵기를 재서 속이 찬 육각 결정을 만든다. 가장 가까운 뼈에 붙인다.
    from build_golem import Builder
    per_bone = {}
    for shell in shells:
        ws = [shell.matrix_world @ v.co for v in shell.data.vertices]
        me = shell.data
        edge_faces = {}
        for p in me.polygons:
            for k in p.edge_keys:
                edge_faces[k] = edge_faces.get(k, 0) + 1
        rim = {i for k, c in edge_faces.items() if c == 1 for i in k}
        if not rim:
            continue
        base = sum((ws[i] for i in rim), Vector()) / len(rim)
        apex = max(ws, key=lambda p: (p - base).length)
        axis = (apex - base).normalized()
        length = (apex - base).length * CRYSTAL_LENGTH_SCALE
        radius = sum(((ws[i] - base) - axis * (ws[i] - base).dot(axis)).length for i in rim) / len(rim) * CRYSTAL_RADIUS_SCALE
        seg = min(segs, key=lambda s: seg_distance(base, s[2][0], s[2][1], s[3]))
        bone = bone_for(seg[0], seg[1])
        per_bone.setdefault(bone, []).append((base, axis, length, max(radius, 0.05)))
    made = 0
    for bone, items in per_bone.items():
        b = Builder()
        rng = random.Random(hash(bone) & 0xFFFF)
        for base, axis, length, radius in items:
            b.add(crystal(rng, radius, length), up_matrix(base - axis * 0.05, axis), "M_GolemGlow")
        mesh = b.build("Crystals_" + bone)
        # Builder는 돌 재질 슬롯까지 만들므로 결정 재질 하나로 바꾼다.
        mesh.materials.clear()
        mesh.materials.append(mat)
        for p in mesh.polygons:
            p.material_index = 0
        obj = bpy.data.objects.new("Crystals_" + bone, mesh)
        bpy.context.scene.collection.objects.link(obj)
        world = Matrix.Identity(4)
        obj.parent = arm
        obj.parent_type = "BONE"
        obj.parent_bone = bone
        bpy.context.view_layer.update()
        obj.matrix_world = world
        made += 1
    return made


main()
