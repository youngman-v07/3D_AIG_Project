import sys

import bpy

# 5단계: 관절 계층(Golem 아래 전부)만 골라 Unity용 FBX로 내보낸다. 고해상도 원본(GolemHigh)은 빼고 보낸다.

blend_in, fbx_out = sys.argv[sys.argv.index("--") + 1:][:2]
bpy.ops.wm.open_mainfile(filepath=blend_in)
golem = bpy.data.objects["Golem"]


def descendants(obj):
    out = []
    for c in obj.children:
        out.append(c)
        out += descendants(c)
    return out


bpy.ops.object.select_all(action="DESELECT")
parts = [golem] + descendants(golem)
for o in parts:
    o.hide_set(False)
    o.select_set(True)
meshes = [o for o in parts if o.type == "MESH"]
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
glow = [o.name for o in meshes if any(s.material and s.material.name == "M_GolemGlow" and any(p.material_index == i for p in o.data.polygons) for i, s in enumerate(o.material_slots))]
print(f"REPORT export meshes={len(meshes)} tris={tris} glow={len(glow)}")
bpy.ops.export_scene.fbx(
    filepath=fbx_out, use_selection=True, object_types={"EMPTY", "MESH"},
    apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="FACE", use_mesh_modifiers=True,
)
