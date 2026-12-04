import bpy
for f in ("knight_anim_before_clump.blend", "knight_anim.blend"):
    bpy.ops.wm.open_mainfile(filepath=r"D:/BossRaid_Arena/.superpowers/knight_new/" + f)
    sc = bpy.context.scene; rig = bpy.data.objects["ARM_BlackKnight"]
    for name, times in (("Knight_Fall", (2.1, 2.45, 3.0)), ("Knight_Combo", (0.8, 2.7, 3.25)), ("Knight_Leap", (0.3, 1.3, 2.0))):
        a = bpy.data.actions[name]; rig.animation_data.action = a
        if a.slots: rig.animation_data.action_slot = a.slots[0]
        for t in times:
            sc.frame_set(round(t * 60)); bpy.context.view_layer.update()
            o = bpy.data.objects["Knight_Fur"].evaluated_get(bpy.context.evaluated_depsgraph_get()); me = o.to_mesh()
            z = [v.co.z for v in me.vertices]; o.to_mesh_clear()
            print("FLOOR", f[:18], name, t, "low", round(min(z), 2), "below%", round(100 * sum(v < -.03 for v in z) / len(z), 1))
