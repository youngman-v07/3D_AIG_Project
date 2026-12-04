import bpy, sys, os
from mathutils import Vector
D = r"D:/BossRaid_Arena/.superpowers/wolf3d/"; OUT = D + "more_frames/"; os.makedirs(OUT, exist_ok=True)
NAME = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=D + f"export/{NAME}_export.blend")
sc = bpy.context.scene; rig = bpy.data.objects["ARM_Wolf"]
m = bpy.data.materials["M_" + NAME]; m.use_nodes = True
t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(D + f"export/T_{NAME}_Base.png"); m.node_tree.nodes.active = t
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 10.5
d = Vector((-1, -.55, .28)).normalized(); cam.location = Vector((0, -.4, 1.7)) + d * 30; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "TEXTURE"; sh.show_cavity = True
sc.view_settings.view_transform = "Standard"; sc.render.film_transparent = True
sc.render.resolution_x, sc.render.resolution_y = 420, 300
for a in sorted(bpy.data.actions, key=lambda a: a.name):
    if a.name.endswith(("ChargeSkid", "ChargeTurn", "ChargeWindup", "Wolf_Gallop", "SlashCombo")) and NAME == "BlackWolf": continue
    rig.animation_data.action = a
    if a.slots: rig.animation_data.action_slot = a.slots[0]
    s, e = a.frame_range
    for i in range(5):
        u = i / 5 if a.name.endswith(("Idle", "Run", "Gallop")) else i / 4
        if a.name.endswith(("Stagger",)): u = (0, .2, .38, .55, 1)[i]
        if a.name.endswith(("Emerge",)): u = (0, .07, .17, .29, .62)[i]
        if a.name.endswith(("Pounce", "Leap")): u = (.0, .19, .35, .48, .62)[i]
        sc.frame_set(int(round(s + (e - s) * u)))
        sc.render.filepath = OUT + f"{a.name}_{i}.png"; bpy.ops.render.render(write_still=True)
print("ok")
