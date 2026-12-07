import bpy
bpy.ops.wm.open_mainfile(filepath=r"D:/BossRaid_Arena/.superpowers/knight_new/knight_anim.blend")
seen = set()
for o in bpy.data.objects:
    if o.name.startswith("Knight_"):
        print("OBJ", o.name, "uv", len(o.data.uv_layers), "vcol", len(o.data.color_attributes), "mods", [m.type for m in o.modifiers], "scale", tuple(o.scale))
        for m in o.data.materials:
            if m.name in seen: continue
            seen.add(m.name); nt = m.node_tree
            b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            kinds = sorted({n.type for n in nt.nodes})
            if b:
                f = lambda k: ("link" if b.inputs[k].is_linked else (tuple(round(x, 3) for x in b.inputs[k].default_value) if hasattr(b.inputs[k].default_value, "__len__") else round(b.inputs[k].default_value, 2)))
                print("MAT", m.name, "base", f("Base Color"), "met", f("Metallic"), "rough", f("Roughness"), "emis", f("Emission Color"), f("Emission Strength"), "alpha", f("Alpha"), "normal", b.inputs["Normal"].is_linked, kinds)
            else:
                print("MAT", m.name, "NO BSDF", kinds)
print("ARM", [(o.name, tuple(round(x,2) for x in o.scale)) for o in bpy.data.objects if o.type == "ARMATURE"], [a.name for a in bpy.data.actions])
