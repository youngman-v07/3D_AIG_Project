# 황제 Blender 완성본을 Unity용 FBX 하나로 내보낸다. 파츠를 재질별로 합쳐 드로콜을 줄인다.
# 실행: blender --background <emperor_dressed.blend> --python export_emperor.py -- <out.fbx>
import sys
import bpy

out = sys.argv[sys.argv.index("--") + 1]

for o in list(bpy.data.objects):
    if o.type != "MESH":
        bpy.data.objects.remove(o)

bpy.ops.object.select_all(action="DESELECT")
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
bpy.ops.object.convert(target="MESH")
bpy.ops.object.join()
body = bpy.context.view_layer.objects.active
body.name = "Emperor"
body.data.name = "Emperor"

# 합친 뒤 같은 이름(.001)으로 갈라진 재질을 하나로 모은다.
for slot in body.material_slots:
    m = slot.material
    if m and m.name.endswith(".001") and m.name[:-4] in bpy.data.materials:
        slot.material = bpy.data.materials[m.name[:-4]]

# FBX 내보내기는 노드 재질의 색을 읽으므로 diffuse_color를 기본 색으로 옮긴다.
for m in bpy.data.materials:
    if m.users == 0:
        continue
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        continue
    bsdf.inputs["Base Color"].default_value = m.diffuse_color
    bsdf.inputs["Roughness"].default_value = 0.7
    if m.name == "Glow":
        bsdf.inputs["Emission Color"].default_value = m.diffuse_color
        bsdf.inputs["Emission Strength"].default_value = 2.0

bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
bpy.ops.export_scene.fbx(
    filepath=out, use_selection=True, object_types={"MESH"},
    apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
    bake_space_transform=True, mesh_smooth_type="FACE", use_mesh_modifiers=True,
)
print("EXPORTED", out, len(body.data.polygons))
