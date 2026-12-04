import bpy
D = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
bpy.ops.wm.open_mainfile(filepath=D + "wolf_final.blend")
for o in sorted(bpy.data.objects, key=lambda o: o.name):
    if o.type == "MESH" and o.name[:3] in ("KW_", "KB_"):
        o.data.calc_loop_triangles(); print("OBJ", o.name, len(o.data.loop_triangles), [m.name for m in o.data.materials if m], tuple(round(v,1) for v in o.matrix_world.translation))
seen=set()
for o in bpy.data.objects:
    if o.type=="MESH" and o.name[:3] in ("KW_","KB_"):
        for m in o.data.materials:
            if m and m.name not in seen:
                seen.add(m.name)
                n = [x.type for x in m.node_tree.nodes] if m.use_nodes else None
                b = next((x for x in m.node_tree.nodes if x.type=="BSDF_PRINCIPLED"), None) if m.use_nodes else None
                print("MAT", m.name, n, [round(c,2) for c in m.diffuse_color], None if not b else (b.inputs["Base Color"].is_linked, round(b.inputs["Metallic"].default_value,2), round(b.inputs["Roughness"].default_value,2), round(b.inputs["Emission Strength"].default_value,2)))
