import bpy, collections
bpy.ops.wm.open_mainfile(filepath=r"D:/BossRaid_Arena/.superpowers/knight_new/knight_anim.blend")
sc = bpy.context.scene; rig = bpy.data.objects["ARM_BlackKnight"]
names = ("Knight_Body", "Knight_Fur", "Knight_Cloth")
dom = {n: [max(v.groups, key=lambda g: g.weight).group for v in bpy.data.objects[n].data.vertices] for n in names}
for a in [a for a in bpy.data.actions if a.name.startswith("Knight_")]:
    rig.animation_data.action = a
    if a.slots: rig.animation_data.action_slot = a.slots[0]
    worst = collections.defaultdict(lambda: (0, 0))
    for f in range(int(a.frame_range[0]), int(a.frame_range[1]) + 1, 3):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        for n in names:
            o = bpy.data.objects[n]; e = o.evaluated_get(dg); me = e.to_mesh()
            for v, g in zip(me.vertices, dom[n]):
                k = n[7:] + ":" + o.vertex_groups[g].name
                if v.co.z < worst[k][0]: worst[k] = (v.co.z, f / 60)
            e.to_mesh_clear()
    print("LOW", a.name, {k: (round(z, 2), round(t, 2)) for k, (z, t) in sorted(worst.items()) if z < -.04})
