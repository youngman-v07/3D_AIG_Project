import re

import bpy

# 설계서: docs/superpowers/specs/2026-12-01-golem-rock-crust-swap-design.md
# 열려 있는 세션의 시안(Golem_V4c_XD)은 건드리지 않고, 사본을 새 씬에서 원래 이름으로 정리해 내보낸다.

SRC_BLEND = r"D:/BossRaid_Arena/.superpowers/golem3d/crust/golem_V4c_crystal_D.blend"
SRC_ROOT = "Golem_V4c_XD"
SUFFIX = "_V4c_XD"
ROOT_NAME = "Golem"
EXPORT_SCENE = "Export_Golem"
HOLD = "__hold"
FBX_CHECK = r"D:/BossRaid_Arena/.superpowers/golem3d/crust/Golem_D_check.fbx"

TRI_BUDGET = 30000
FLOOR_RANGE = (-0.30, 0.05)   # 바위 조각이 상자 밑면 아래로 조금 내려온다. 올림 누락 시 -0.74라 이 범위로 잡힌다
FLOOR_PARTS = ("Foot_", "FingerBlock_")
REPORT_PARTS = FLOOR_PARTS + ("HandBack_",)   # 손등은 주먹을 쥔 위쪽이라 바닥에 닿지 않는다. 높이만 보고한다
CRYSTAL_RUNES = ("Rune2", "Rune4")          # BossArmSegments가 이름으로 찾으므로 수정 메쉬가 이 이름을 이어받는다
EMPTY_RUNES = ("Rune1", "Rune3", "Rune5", "Rune6")
EMPTY_SIZE = 0.1
MATERIALS = ("M_GolemStone", "M_GolemStoneLight", "M_GolemStoneDark", "M_GolemGlow", "M_GolemCrystal")
SIDES = ("_L", "_R")
REQUIRED = ["Model", "TorsoPivot", "BreathPivot"] + [
    f"{p}{s}" for s in SIDES for p in
    ("ArmPivot", "ElbowPivot", "WristPivot", "HipPivot", "KneePivot", "HockPivot", "Shoulder",
     "ArmSlab1", "ArmSlab2", "ArmSlab3", "ArmSlab4", "ArmSlab5", "Rune1", "Rune2", "Rune3", "Rune4", "Rune5")]
# BossMotion·BossArmSegments가 관절 사슬을 따라 움직이므로 직속 부모가 원래와 같아야 한다
PARENTS = {"Model": ROOT_NAME, "TorsoPivot": "Model", "BreathPivot": "TorsoPivot"}
for _s in SIDES:
    PARENTS.update({
        f"ArmPivot{_s}": "TorsoPivot", f"ElbowPivot{_s}": f"ArmPivot{_s}", f"WristPivot{_s}": f"ElbowPivot{_s}",
        f"HipPivot{_s}": "Model", f"KneePivot{_s}": f"HipPivot{_s}", f"HockPivot{_s}": f"KneePivot{_s}",
        f"Shoulder{_s}": f"ArmPivot{_s}"})
# BossArmSegments는 마디 1~3을 ArmPivot 아래에서, 4~5를 ElbowPivot 아래에서 FindDeep으로 찾는다
SEGMENT_PIVOTS = {f"{p}{n}{_s}": (f"ArmPivot{_s}" if n <= 3 else f"ElbowPivot{_s}")
                  for _s in SIDES for p in ("ArmSlab", "Rune") for n in range(1, 6)}


def base_name(name):
    return re.sub(r"\.\d{3}$", "", name)


def tree_of(root):
    return [root] + list(root.children_recursive)


def load_source():
    # 세션에 시안이 없을 때만 .blend에서 가져온다. 열린 파일을 다시 열면 사용자 작업이 날아간다
    if SRC_ROOT not in bpy.data.objects:
        with bpy.data.libraries.load(SRC_BLEND, link=False) as (src, dst):
            dst.objects = [n for n in src.objects if n == SRC_ROOT or n.endswith(SUFFIX) or n.startswith("Crys_")]
        coll = bpy.data.collections.new(SRC_ROOT)
        bpy.context.scene.collection.children.link(coll)
        for o in dst.objects:
            if o is not None:
                coll.objects.link(o)
    return bpy.data.objects[SRC_ROOT]


def tri_count(objs):
    deps = bpy.context.evaluated_depsgraph_get()
    total = 0
    for o in objs:
        if o.type == "MESH":
            ev = o.evaluated_get(deps)
            mesh = ev.to_mesh()
            mesh.calc_loop_triangles()
            total += len(mesh.loop_triangles)
            ev.to_mesh_clear()
    return total


def lowest_z(o):
    deps = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(deps)
    mesh = ev.to_mesh()
    z = min((ev.matrix_world @ v.co).z for v in mesh.vertices)
    ev.to_mesh_clear()
    return z


def validate(root, src_root=None):
    bpy.context.view_layer.update()
    objs = tree_of(root)
    by_name = {o.name: o for o in objs}
    fails = [f"missing: {n}" for n in REQUIRED if n not in by_name]
    for name, parent in PARENTS.items():
        o = by_name.get(name)
        if o and (o.parent.name if o.parent else None) != parent:
            fails.append(f"parent: {name} -> {o.parent.name if o.parent else None}")
    for name, pivot in SEGMENT_PIVOTS.items():
        o, p = by_name.get(name), by_name.get(pivot)
        if o and p and o not in p.children_recursive:
            fails.append(f"parent: {name} -> {o.parent.name if o.parent else None}")
    # 사라진 수정은 이름 검사로 안 잡히므로 원본 Crys_ 수와 결과 수정 수를 맞춰 본다
    src_count = sum(o.name.startswith("Crys_") for o in tree_of(src_root or root))
    out_count = sum(o.name.startswith("Crystal_") or (o.type == "MESH" and bool(
        re.match(r"(?:" + "|".join(CRYSTAL_RUNES) + r")_[LR](?:$|_)", o.name))) for o in objs)
    if src_count != out_count:
        fails.append(f"crystal count: {src_count} -> {out_count}")
    for o in objs:
        rune = re.match(r"(Rune\d)_[LR](?:$|_)", o.name)
        if rune and o.type != ("MESH" if rune.group(1) in CRYSTAL_RUNES else "EMPTY"):
            fails.append(f"rune type: {o.name}")
        if o.type == "MESH":
            for slot in o.material_slots:
                mat = slot.material.name if slot.material else "None"
                if mat not in MATERIALS:
                    fails.append(f"material: {o.name}:{mat}")
    tris = tri_count(objs)
    if tris > TRI_BUDGET:
        fails.append(f"tris: {tris}")
    floors = {o.name: lowest_z(o) for o in objs if o.type == "MESH" and o.name.startswith(REPORT_PARTS)}
    for name, z in sorted(floors.items()):
        if name.startswith(FLOOR_PARTS) and not FLOOR_RANGE[0] <= z <= FLOOR_RANGE[1]:
            fails.append(f"floor: {name} {z:.3f}")
    if root.location.length > 1e-6:
        fails.append("root offset")
    print(f"tris {tris}")
    for name, z in sorted(floors.items()):
        print(f"floor {name} {z:.3f}")
    return fails


def target_names(src_objs):
    names = {}
    for o in src_objs:
        crys = re.match(r"Crys_((?:" + "|".join(CRYSTAL_RUNES) + r")_[LR])", o.name)
        if crys:
            names[o] = crys.group(1)
        elif not o.name.startswith("Crys_"):
            names[o] = ROOT_NAME if o.name == SRC_ROOT else o.name.replace(SUFFIX, "")
    # 나머지 수정은 붙은 조각 이름과 형제 순번으로 이름을 정한다. 시드 번호는 의미가 없다
    for parent in [o for o in src_objs if o in names]:
        crystals = [c for c in parent.children if c.name.startswith("Crys_") and c not in names]
        for i, c in enumerate(sorted(crystals, key=lambda c: c.name), 1):
            names[c] = f"Crystal_{names[parent]}_{i}"
    return names


def hold_conflicts(names):
    # 같은 세션의 다른 골렘 트리가 맨 이름을 쓰고 있다. 오브젝트 이름은 전역이라 잠시 비켜 둔다
    wanted = set(names)
    for o in bpy.data.objects:
        if o.name in wanted:
            o.name = o.name + HOLD


def restore_held():
    for o in [o for o in bpy.data.objects if o.name.endswith(HOLD)]:
        o.name = o.name[:-len(HOLD)]


def export_scene():
    scene = bpy.data.scenes.get(EXPORT_SCENE)
    if scene:
        remove_tree(list(scene.objects))
    else:
        scene = bpy.data.scenes.new(EXPORT_SCENE)
    return scene


def remove_tree(objs):
    meshes = [o.data for o in objs if o.type == "MESH"]
    for o in objs:
        bpy.data.objects.remove(o)
    for m in meshes:
        if m.users == 0:
            bpy.data.meshes.remove(m)


def duplicate(src_objs, scene):
    copies = {}
    for o in src_objs:
        c = o.copy()
        if o.type == "MESH":
            c.data = o.data.copy()
        scene.collection.objects.link(c)
        c.hide_viewport = False
        c.hide_render = False
        copies[o] = c
    for o, c in copies.items():
        if o.parent in copies:
            c.parent = copies[o.parent]
            c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    return copies


def rune_to_empty(rune, scene):
    empty = bpy.data.objects.new(rune.name + "_tmp", None)
    empty.empty_display_size = EMPTY_SIZE
    scene.collection.objects.link(empty)
    empty.parent = rune.parent
    empty.matrix_parent_inverse = rune.matrix_parent_inverse.copy()
    empty.matrix_basis = rune.matrix_basis.copy()
    return empty


def keep_world(o, parent):
    world = o.matrix_world.copy()
    o.parent = parent
    o.matrix_world = world


def fix_materials(o):
    for slot in o.material_slots:
        if slot.material is None:
            continue
        exact = base_name(slot.material.name)
        if exact in MATERIALS and exact != slot.material.name:
            slot.material = bpy.data.materials.get(exact) or bpy.data.materials.new(exact)


def prepare(src_root, scene):
    src_objs = tree_of(src_root)
    names = target_names(src_objs)
    copies = duplicate(src_objs, scene)

    # 원래 룬 메쉬는 새 이름을 받을 사본만 남기고 버리거나 빈 오브젝트로 바꾼다
    drop, final = {}, {}
    for o, c in copies.items():
        if o not in names:
            continue
        name = names[o]
        rune = re.match(r"(Rune\d)_[LR]$", name)
        if rune and not o.name.startswith("Crys_"):
            drop[c] = name
            if rune.group(1) in EMPTY_RUNES:
                final[rune_to_empty(c, scene)] = name
            continue
        final[c] = name

    bpy.context.view_layer.update()
    replacement = {name: c for c, name in final.items() if name in drop.values()}
    for old, name in drop.items():
        new = replacement[name]
        if new.parent is not old.parent:
            keep_world(new, old.parent)
        # 지워질 룬에 붙은 자식이 트리에서 떨어져 내보내기에서 빠지지 않게 대체 오브젝트로 옮긴다
        for child in list(old.children):
            keep_world(child, new)
    remove_tree(list(drop))

    hold_conflicts(final.values())
    for c, name in final.items():
        c.name = name
        if c.type == "MESH":
            fix_materials(c)

    # Unity는 최상위 위치를 씬 값으로 덮으므로 발을 바닥에 맞춘 올림을 Model 관절로 옮긴다
    root = bpy.data.objects[ROOT_NAME]
    model = next(c for c in root.children if c.name == "Model")
    bpy.context.view_layer.update()
    model_world = model.matrix_world.copy()
    root.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    model.matrix_world = model_world
    return root


def export(root, fbx_path):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    for o in tree_of(root):
        o.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=fbx_path, use_selection=True, object_types={"EMPTY", "MESH"},
        apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="FACE", use_mesh_modifiers=True,
    )


def cleanup():
    # 정리된 사본이 맨 이름을 비워 줘야 비켜 둔 원래 트리 이름을 되돌릴 수 있다
    scene = bpy.data.scenes.get(EXPORT_SCENE)
    if scene:
        remove_tree(list(scene.objects))
        bpy.data.scenes.remove(scene)
    restore_held()


def run(mode="all", fbx_path=FBX_CHECK):
    src = load_source()
    if mode == "validate_src":
        print("fails", validate(src))
        return
    # 평가(삼각형·바닥 높이)와 내보내기는 현재 씬 기준이라 작업 씬으로 잠시 바꾼다
    window = bpy.context.window
    previous = window.scene
    window.scene = export_scene()
    try:
        root = prepare(src, window.scene)
        fails = validate(root, src)
        print("fails", fails)
        if not fails:
            export(root, fbx_path)
            print("exported", fbx_path)
    finally:
        window.scene = previous
        cleanup()


if __name__ in ("__main__", "__bridge__"):
    run(globals().get("MODE", "all"), globals().get("FBX_PATH", FBX_CHECK))
