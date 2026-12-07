import bpy
bpy.ops.wm.open_mainfile(filepath=r"D:/BossRaid_Arena/.superpowers/knight_new/knight_anim.blend")
sc = bpy.context.scene; rig = bpy.data.objects["ARM_BlackKnight"]; act = bpy.data.actions["Knight_Fall"]
rig.animation_data.action = act
if hasattr(rig.animation_data, "action_slot"): rig.animation_data.action_slot = act.slots[0]
o = bpy.data.objects["Knight_Body"]
dom = [o.vertex_groups[max(v.groups, key=lambda g: g.weight).group].name for v in o.data.vertices]
for f in (63, 74, 90):
    sc.frame_set(f); ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
    low = {}
    for v, n in zip(me.vertices, dom):
        low[n] = min(low.get(n, 9), v.co.z)
    ev.to_mesh_clear()
    pb = rig.pose.bones
    print("F", f, {n: round(z, 2) for n, z in low.items() if z < .02}, "ankR", [round(x, 2) for x in pb["R_foot"].head], "toeR", [round(x, 2) for x in pb["R_foot"].tail], "ankL", [round(x, 2) for x in pb["L_foot"].head], "kneeL", [round(x, 2) for x in pb["L_shin"].head])
print("ok")
