# 도약 클립의 고쳐 쥐는 구간·착지를 가까이서 확인한다
import bpy, bmesh
from mathutils import Vector as V
D = r"D:/BossRaid_Arena/.superpowers/knight_new/"
bpy.ops.wm.open_mainfile(filepath=D + "knight_anim.blend")
sc = bpy.context.scene; rig = bpy.data.objects["ARM_BlackKnight"]; act = bpy.data.actions["Knight_Leap"]
rig.animation_data.action = act
if hasattr(rig.animation_data, "action_slot"): rig.animation_data.action_slot = act.slots[0]
bm = bmesh.new(); bm.faces.new([bm.verts.new((x, y, -.02)) for x, y in ((-40, -40), (40, -40), (40, 40), (-40, 40))])
me = bpy.data.meshes.new("F"); bm.to_mesh(me); bm.free()
m = bpy.data.materials.new("F"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (.20, .17, .16, 1)
o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0]); me.materials.append(m)
sc.collection.objects.link(bpy.data.objects.new("F", me))
cam = sc.camera; cam.data.type = "ORTHO"; sc.eevee.taa_render_samples = 12; sc.eevee.use_raytracing = False; sc.render.film_transparent = False
sc.render.resolution_x, sc.render.resolution_y = 440, 500
for i, t in enumerate((0, .08, .15, .22, .30, 1.30, 2.96, 3.03, 3.10, 3.17, 3.23, 3.30)):
    sc.frame_set(int(round(t * 60)))
    d = V((-.45, -1, .2)).normalized(); cam.data.ortho_scale = 4.6
    cam.location = V((-.35, -.6, 2.0)) + d * 25; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    sc.render.filepath = D + f"leap_opt/close{i:02d}.png"; bpy.ops.render.render(write_still=True)
print("ok")
