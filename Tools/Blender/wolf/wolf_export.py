# 늑대 Unity 이식: 변형별로 색·발광을 한 장의 아틀라스에 굽고 뼈대 + 클립을 FBX 로 내보낸다
# 실행: blender --background --factory-startup --python wolf_export.py -- black|white   (wolf_anim_more.py 다음)
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, Matrix, Quaternion

D = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
OUT = D + "export/"
SIZE, MARGIN, GLOW_MAX = 2048, 4, 3.0      # 발광은 GLOW_MAX 로 나눠 저장하고 Unity 발광 세기로 되돌린다
VARIANT = sys.argv[-1]
NAME, PREFIX, CLIPS = {"black": ("BlackWolf", "KB", "Wolf_"), "white": ("WhiteWolf", "KW", "WhiteWolf_")}[VARIANT]
os.makedirs(OUT, exist_ok=True)

if VARIANT == "black":
    bpy.ops.wm.open_mainfile(filepath=D + "wolf_anim_all.blend")
    rig = bpy.data.objects["ARM_Wolf"]
    parts = ("Body", "Head", "Sword")
else:                                       # 하얀 늑대는 같은 뼈대 스크립트를 흰 메시에 다시 적용하고 클립만 가져온다
    src = open(D + "wolf_rig.py", encoding="utf-8").read()
    src = src[:src.index("# ---- 렌더")]
    for a, b in (("KB_", "KW_"), ("OFFSET = Vector((30, 0, 0))", "OFFSET = Vector((0, 0, 0))")):
        assert a in src, a
        src = src.replace(a, b)
    exec(src)
    bpy.data.objects.remove(bpy.data.objects["KW_Sword"])
    with bpy.data.libraries.load(D + "wolf_anim_all.blend") as (found, load):
        load.actions = [n for n in found.actions if n.startswith("WhiteWolf_")]
    rig = bpy.data.objects["ARM_Wolf"]
    parts = ("Body", "Head")

sc = bpy.context.scene
rig.animation_data_create(); rig.animation_data.action = None
for p in rig.pose.bones:
    p.rotation_mode = "QUATERNION"; p.rotation_quaternion = (1, 0, 0, 0); p.location = (0, 0, 0)
for a in list(bpy.data.actions):
    if not a.name.startswith(CLIPS): bpy.data.actions.remove(a)
    else: a.use_fake_user = True
MESHES = [bpy.data.objects[f"{PREFIX}_{k}"] for k in parts]
for o in list(bpy.data.objects):
    if o != rig and o not in MESHES: bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.update()

def select(objs, active):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = active

# 검 뼈가 X 축을 향하면 Unity 의 바인드 포즈가 클립과 180도 어긋나 검이 뒤집힌다(바닥에 박힘).
# 이 뼈는 어느 클립도 돌리지 않으므로, 내보낼 때만 위로 세워도 Blender 에서의 모양은 같다.
select([rig], rig)
bpy.ops.object.mode_set(mode="EDIT")
eb = rig.data.edit_bones["weapon"]
eb.tail = eb.head + Vector((0, 0, .8)); eb.roll = 0
bpy.ops.object.mode_set(mode="OBJECT")

for o in MESHES:
    o.hide_render = False
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name="UVMap")
select(MESHES, MESHES[0])
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0, area_weight=0)
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=1.0 / SIZE, shape_method="AABB")
bpy.ops.object.mode_set(mode="OBJECT")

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

def colors(m):
    """재질의 (바탕색, 발광색). 늑대 재질은 상수 색의 Principled 또는 Emission 하나뿐이다"""
    nodes = {n.type: n for n in m.node_tree.nodes}
    if "BSDF_PRINCIPLED" in nodes:
        b = nodes["BSDF_PRINCIPLED"]
        assert not b.inputs["Base Color"].is_linked, m.name
        return tuple(b.inputs["Base Color"].default_value)[:3], (0, 0, 0)
    e = nodes["EMISSION"]
    k = e.inputs["Strength"].default_value
    c = tuple(e.inputs["Color"].default_value)[:3]
    print("GLOW", m.name, round(k, 2))
    return (0, 0, 0), tuple(v * k / GLOW_MAX for v in c)

table = {m: colors(m) for m in mats}

def bake(index):
    img = bpy.data.images.new(f"bake{index}", SIZE, SIZE, alpha=True, float_buffer=True)
    img.colorspace_settings.name = "Linear Rec.709"
    for m in mats:
        nt = m.node_tree
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output)
        e = nt.nodes.new("ShaderNodeEmission"); t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
        e.inputs["Color"].default_value = (*table[m][index], 1)
        nt.links.new(e.outputs[0], out.inputs[0]); nt.nodes.active = t
    select([temp], temp)
    bpy.ops.object.bake(type="EMIT")
    a = np.empty(SIZE * SIZE * 4, dtype=np.float32); img.pixels.foreach_get(a)
    return a.reshape(SIZE, SIZE, 4)

def save(name, rgba):
    c = np.clip(rgba[..., :3], 0, 1)
    rgba = rgba.copy(); rgba[..., :3] = np.where(c <= .0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - .055); rgba[..., 3] = 1
    img = bpy.data.images.new(name, SIZE, SIZE, alpha=True)
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(np.clip(rgba, 0, 1).astype(np.float32).ravel())
    img.filepath_raw = OUT + name + ".png"; img.file_format = "PNG"; img.save()

save(f"T_{NAME}_Base", bake(0))
save(f"T_{NAME}_Emission", bake(1))
bpy.data.objects.remove(temp)

final = bpy.data.materials.new("M_" + NAME)
for o in MESHES:
    o.hide_render = False
    o.data.materials.clear(); o.data.materials.append(final)
    for p in o.data.polygons:
        p.material_index = 0
    o.name = NAME + "_" + o.name.split("_")[1]
sc.render.fps = 60
select([rig] + MESHES, rig)
bpy.ops.export_scene.fbx(
    filepath=OUT + NAME + ".fbx", use_selection=True, object_types={"ARMATURE", "MESH"},
    apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", use_mesh_modifiers=True,
    add_leaf_bones=False, use_triangles=True, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
    bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0)
tris = 0
for o in MESHES:
    o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
print("EXPORT", NAME, "tris", tris, "bones", len(rig.data.bones), "clips", sorted(a.name for a in bpy.data.actions))
bpy.ops.wm.save_as_mainfile(filepath=OUT + NAME + "_export.blend")
print("ok")
