# 흑기사 Unity 이식: 4개 메시를 한 장의 아틀라스에 펴고 색·금속/매끄러움·발광을 구운 뒤 클립 6종과 FBX 로 내보낸다
# 실행: blender --background --factory-startup --python knight_export.py
import bpy, math, os
import numpy as np

D = r"D:/BossRaid_Arena/.superpowers/knight_new/"
OUT = D + "export/"
SIZE, MARGIN, GLOW_MAX = 2048, 4, 1.2       # 발광은 GLOW_MAX 로 나눠 저장하고 Unity 발광 세기로 되돌린다
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=D + "knight_anim.blend")
sc = bpy.context.scene; rig = bpy.data.objects["ARM_BlackKnight"]
rig.animation_data.action = None
for p in rig.pose.bones:
    p.rotation_mode = "QUATERNION"; p.rotation_quaternion = (1, 0, 0, 0); p.location = (0, 0, 0)
MESHES = [bpy.data.objects["Knight_" + k] for k in ("Body", "Fur", "Cloth", "Sword")]

def select(objs, active):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = active

# ---- 1. UV: 네 메시가 한 아틀라스를 나눠 쓴다 -----------------------------------
for o in MESHES:
    o.data.uv_layers.new(name="UVMap")
select(MESHES, MESHES[0])
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0, area_weight=0)
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=1.0 / SIZE, shape_method="AABB")
bpy.ops.object.mode_set(mode="OBJECT")

# ---- 2. 굽기: 합친 사본 하나에 구워야 여백이 이웃 조각을 덮지 않는다 -----------------
copies = []
for o in MESHES:
    c = o.copy(); c.data = o.data.copy(); c.modifiers.clear(); c.parent = None; c.matrix_world = o.matrix_world.copy()
    sc.collection.objects.link(c); copies.append(c)
select(copies, copies[0]); bpy.ops.object.join()
temp = bpy.context.view_layer.objects.active
for o in MESHES:
    o.hide_render = True
sc.render.engine = "CYCLES"; sc.cycles.samples = 4
sc.render.bake.margin = MARGIN; sc.render.bake.use_clear = True

mats = [m for m in temp.data.materials]
def source(mat, kind):
    """굽는 값이 연결돼 있으면 그 소켓을, 아니면 상수 색을 돌려준다"""
    b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    def val(name):
        s = b.inputs[name]
        return (s.links[0].from_socket, None) if s.is_linked else (None, s.default_value)
    if kind == "base":
        return val("Base Color")
    if kind == "metal":
        sock, v = val("Metallic"); return sock, None if sock else (v, v, v, 1)
    if kind == "rough":
        sock, v = val("Roughness"); return sock, None if sock else (v, v, v, 1)
    k = b.inputs["Emission Strength"].default_value / GLOW_MAX
    c = b.inputs["Emission Color"].default_value
    return None, (c[0] * k, c[1] * k, c[2] * k, 1)

def bake(kind, color):
    img = bpy.data.images.new("bake_" + kind, SIZE, SIZE, alpha=True, float_buffer=True)
    img.colorspace_settings.name = "Linear Rec.709"
    undo = []
    for m in mats:
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
        old = out.inputs[0].links[0].from_socket
        e = nt.nodes.new("ShaderNodeEmission"); t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
        sock, v = source(m, kind)
        if sock:
            nt.links.new(sock, e.inputs["Color"])
        else:
            e.inputs["Color"].default_value = tuple(v)
        nt.links.new(e.outputs[0], out.inputs[0]); nt.nodes.active = t
        undo.append((nt, out, old, e, t))
    select([temp], temp)
    bpy.ops.object.bake(type="EMIT")
    for nt, out, old, e, t in undo:
        nt.links.new(old, out.inputs[0]); nt.nodes.remove(e); nt.nodes.remove(t)
    a = np.empty(SIZE * SIZE * 4, dtype=np.float32); img.pixels.foreach_get(a)
    return a.reshape(SIZE, SIZE, 4)

def save(name, rgba, srgb):
    if srgb:
        c = np.clip(rgba[..., :3], 0, 1)
        rgba = rgba.copy(); rgba[..., :3] = np.where(c <= .0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - .055)
    img = bpy.data.images.new(name, SIZE, SIZE, alpha=True)
    img.colorspace_settings.name = "Non-Color"      # 값을 이미 원하는 곡선으로 만들었으므로 그대로 쓴다
    img.pixels.foreach_set(np.clip(rgba, 0, 1).astype(np.float32).ravel())
    img.filepath_raw = OUT + name + ".png"; img.file_format = "PNG"; img.save()

base = bake("base", True); base[..., 3] = 1; save("T_BlackKnight_Base", base, True)
metal, rough = bake("metal", False), bake("rough", False)
ms = np.zeros_like(metal); ms[..., :3] = metal[..., :1]; ms[..., 3] = 1 - rough[..., 0]
save("T_BlackKnight_MetallicSmoothness", ms, False)
glow = bake("emis", True); glow[..., 3] = 1; save("T_BlackKnight_Emission", glow, True)
bpy.data.objects.remove(temp)

# ---- 3. 재질 하나로 합치고 FBX ------------------------------------------------
final = bpy.data.materials.new("M_BlackKnight")
for o in MESHES:
    o.hide_render = False
    o.data.materials.clear(); o.data.materials.append(final)
    for p in o.data.polygons:
        p.material_index = 0
sc.render.fps = 60
select([rig] + MESHES, rig)
bpy.ops.export_scene.fbx(
    filepath=OUT + "BlackKnight.fbx", use_selection=True, object_types={"ARMATURE", "MESH"},
    apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", use_mesh_modifiers=True,
    add_leaf_bones=False, use_triangles=True, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
    bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0)

# ---- 4. 다시 불러와 뼈 위치를 원본과 비교 ---------------------------------------
PROBE = (("Knight_Idle", 0), ("Knight_Walk", 15), ("Knight_Combo", 162), ("Knight_Wave", 60), ("Knight_Leap", 78), ("Knight_Fall", 180))
BONES = ("head", "R_hand", "L_hand", "R_shin", "L_foot", "tail_4", "weapon", "L_pauldron")
def sample(rig, find):
    out = {}
    for name, f in PROBE:
        a = find(name); rig.animation_data.action = a
        if a.slots:
            rig.animation_data.action_slot = a.slots[0]
        bpy.context.scene.frame_set(int(a.frame_range[0]) + f)
        out[name] = {b: (rig.matrix_world @ rig.pose.bones[b].head.to_4d()).to_3d() for b in BONES}
    return out

bpy.ops.wm.open_mainfile(filepath=D + "knight_anim.blend")
src = sample(bpy.data.objects["ARM_BlackKnight"], lambda n: bpy.data.actions[n])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = 60
bpy.ops.import_scene.fbx(filepath=OUT + "BlackKnight.fbx", anim_offset=0)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
print("ACTIONS", sorted(a.name for a in bpy.data.actions))
back = sample(arm, lambda n: next(a for a in bpy.data.actions if n in a.name))
for name, _ in PROBE:
    worst = max((src[name][b] - back[name][b]).length for b in BONES)
    print("DIFF", name, round(worst, 4))
tris = 0
for o in bpy.data.objects:
    if o.type == "MESH":
        o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
        print("MESH", o.name, len(o.data.loop_triangles), "mats", len(o.data.materials))
print("TRIS", tris, "bones", len(arm.data.bones), "fbx_kb", os.path.getsize(OUT + "BlackKnight.fbx") // 1024)
print("ok")
