# 확정한 머리(F1-1·턱 K1·갈기 R1·귀 E2L+G2)에 털 색과 눈빛을 입혀 비교한다.
# W=1페이즈 하얀 늑대(잿불 황혼 조명), B=2페이즈 검은 늑대(붉은 달 조명)
OUT0 = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
code = open(OUT0 + "wolf_face.py", encoding="utf-8").read()
code = code.split('cam_data = bpy.data.cameras.new("FaceCam")')[0]
levels = """HEAD = dict(F1, face_w=1.09, snout=1.22, deep=1.12, jaw_back=1.5, jaw_front=0.8, fur_style="clump",
            ear_base=1.1, ear_cut=.22, ear_dome=.6, ear_rim=.34, ear_fur="fan")
VARIANTS = {t: HEAD for t in ("W1", "W2", "W3", "B1", "B2", "B3")}"""
for a, b in (('VARIANTS = {"F1": F1, "F2": F2, "F3": F3}', levels), ('SCENE = "WolfFace"', 'SCENE = "WolfColor"')):
    assert code.count(a) == 1, a
    code = code.replace(a, b)
exec(code)

#            털                  어두운 털              밝은 털              눈
COLORS = {
    "W1": ((.78, .79, .82), (.55, .57, .63), (.93, .94, .96), (1.0, .33, .0)),
    "W2": ((.42, .43, .46), (.14, .15, .18), (.80, .80, .80), (1.0, .33, .0)),
    "W3": ((.72, .77, .88), (.30, .39, .58), (.93, .96, 1.0), (.04, .45, 1.0)),
    "B1": ((.030, .028, .034), (.009, .009, .012), (.085, .080, .095), (1.0, .015, .005)),
    "B2": ((.050, .026, .085), (.016, .008, .032), (.160, .075, .270), (.42, .05, 1.0)),
    "B3": ((.050, .050, .054), (.016, .016, .018), (.200, .180, .165), (1.0, .36, .0)),
}

def lit(m, glow=0.0):
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if glow:
        s = nt.nodes.new("ShaderNodeEmission")
        s.inputs["Color"].default_value = m.diffuse_color; s.inputs["Strength"].default_value = glow
    else:
        s = nt.nodes.new("ShaderNodeBsdfPrincipled")
        s.inputs["Base Color"].default_value = m.diffuse_color; s.inputs["Roughness"].default_value = 0.8
    nt.links.new(s.outputs[0], out.inputs["Surface"])

for tag, (fur, dark, light, eye) in COLORS.items():
    swap_to = {"W_Fur": fur, "W_FurDark": dark, "W_FurLight": light, "W_Iris": eye}
    made = {}
    for o in sc.objects:
        if o.type != 'MESH' or not o.name.startswith(tag + "_"): continue
        for i, m in enumerate(o.data.materials):
            base = m.name.split(".")[0]
            if base not in made:
                c = bpy.data.materials.new(f"C_{tag}_{base}")
                c.diffuse_color = (*swap_to[base], 1) if base in swap_to else m.diffuse_color
                lit(c, 1.0 if base == "W_Iris" else 0.0)
                made[base] = c
            o.data.materials[i] = made[base]
lit(floor.data.materials[0])

cam_data = bpy.data.cameras.new("ColorCam"); cam_data.type = 'ORTHO'
cam = bpy.data.objects.new("ColorCam", cam_data); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.view_settings.view_transform = 'Standard'
sc.world = bpy.data.worlds.get("C_World") or bpy.data.worlds.new("C_World")
sc.world.use_nodes = True
bg = sc.world.node_tree.nodes["Background"]

def sun(name, direction):
    data = bpy.data.lights.new(name, 'SUN'); o = bpy.data.objects.new(name, data); sc.collection.objects.link(o)
    o.rotation_euler = (-Vector(direction).normalized()).to_track_quat('-Z', 'Y').to_euler()
    return data

key, fill, rim = sun("C_Key", (-0.5, -0.7, 0.75)), sun("C_Fill", (0.9, -0.5, 0.2)), sun("C_Rim", (0.4, 0.8, 0.5))
MOOD = {  # 세계색, (주광색, 세기), (보조광색, 세기), (역광색, 세기)
    "W": ((.115, .070, .062), ((1.0, .78, .58), 2.7), ((.50, .62, 1.0), 0.9), ((1.0, .42, .16), 3.0)),
    "B": ((.060, .010, .016), ((1.0, .55, .52), 2.2), ((.42, .45, .90), 1.0), ((1.0, .07, .05), 5.0)),
}

def shot(tag, name, direction, target, scale, size):
    for o in sc.objects:
        if o.type == 'MESH':
            keep = o.name.startswith(tag + "_") and ("_Human" not in o.name or name == "body")
            if o == floor: keep = name == "body"
            o.hide_render = not keep
    sc.render.resolution_x, sc.render.resolution_y = size
    d = Vector(direction).normalized()
    cam.location = target + d * 25
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam_data.ortho_scale = scale
    sc.render.filepath = OUT + f"color_{tag}_{name}.png"
    bpy.ops.render.render(write_still=True)

for i, tag in enumerate(VARIANTS):
    world, *lights = MOOD[tag[0]]
    bg.inputs["Color"].default_value = (*world, 1)
    for data, (color, power) in zip((key, fill, rim), lights):
        data.color, data.energy = color, power
    c = marks[tag]["center"]
    shot(tag, "front34", (-0.62, -1, 0.14), c + Vector((0.12, 0, 0)), 2.3, (800, 800))
    shot(tag, "body", (-0.55, -1, 0.28), Vector((i * 30.0 + 0.9, -0.6, 1.8)), 9.2, (900, 620))
for o in sc.objects: o.hide_render = False
bpy.ops.wm.save_as_mainfile(filepath=OUT + "wolf_color_candidates.blend", copy=True)
open(OUT + "color_done.txt", "w").write("ok")
print("ok")
