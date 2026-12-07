# 동공 크기 비교. 1페이즈: 지금 / 큰 세로 동공 / 큰 둥근 동공, 2페이즈: 큰 세로 / 큰 둥근 / 동공 없음
import math
SW_DIR = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
NOW = [(-.07, .02), (.03, .44), (.13, .02), (.03, -.40)]
SLIT = [(-.13, .03), (-.07, .33), (.03, .50), (.13, .33), (.19, .03), (.13, -.28), (.03, -.45), (-.07, -.28)]
ROUND = [(.03 + .23 * math.cos(i * math.tau / 10), .025 + .48 * math.sin(i * math.tau / 10)) for i in range(10)]
INWARD = [(a - .10, b) for a, b in SLIT]    # +a가 눈꼬리 쪽이라 빼면 콧등 쪽으로 간다
PUPILS = {"EW0": SLIT, "EW1": INWARD, "EW2": SLIT, "EB1": None, "EB2": None}
EYEX = {"EW0": .185, "EW1": .185, "EW2": .166, "EB1": .185, "EB2": .166}
src = open(SW_DIR + "wolf_color.py", encoding="utf-8").read().split("def shot(")[0]
for a, b in (('("W1", "W2", "W3", "B1", "B2", "B3")', '("EW0", "EW1", "EW2", "EB1", "EB2")'),
             ("""('SCENE = "WolfFace"', 'SCENE = "WolfColor"')""", """('SCENE = "WolfFace"', 'SCENE = "WolfEye"')"""),
             ("VARIANTS = {t: HEAD for t in", "VARIANTS = {t: dict(HEAD, pupil=PUPILS[t], eye_x=EYEX[t]) for t in"),
             ("exec(code)\n", """old = "eye_poly([(-.07, .02), (.03, .44), (.13, .02), (.03, -.40)], 1.0, 0.013, KI)"
assert code.count(old) == 1
code = code.replace(old, 'if v["pupil"]: eye_poly(v["pupil"], 1.0, 0.013, KI)')
exec(code)
"""),
             ("for tag, (fur, dark, light, eye) in COLORS.items():", 'COLORS = {t: COLORS["W2" if t[1] == "W" else "B1"] for t in VARIANTS}\nfor tag, (fur, dark, light, eye) in COLORS.items():')):
    assert src.count(a) == 1, a
    src = src.replace(a, b)
exec(src)

def shot(tag, name, direction, target, scale, size):
    for o in sc.objects:
        if o.type == 'MESH': o.hide_render = not (o.name.startswith(tag + "_") and "_Human" not in o.name and o.name.rsplit("_", 1)[-1].split(".")[0] not in ("Hilt", "Blade", "Fuller"))
    sc.render.resolution_x, sc.render.resolution_y = size
    d = Vector(direction).normalized()
    cam.location = target + d * 25
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam_data.ortho_scale = scale
    sc.render.filepath = SW_DIR + f"eye_{tag}_{name}.png"
    bpy.ops.render.render(write_still=True)

for tag in VARIANTS:
    world, *lights = MOOD[tag[1]]
    bg.inputs["Color"].default_value = (*world, 1)
    for data, (color, power) in zip((key, fill, rim), lights):
        data.color, data.energy = color, power
    m = marks[tag]
    shot(tag, "close", (0, -1, 0.12), (m["eye"] + m["eyeL"]) / 2, 0.85, (800, 380))
    shot(tag, "front34", (-0.62, -1, 0.14), m["center"] + Vector((0.12, 0, 0)), 2.1, (800, 800))
for o in sc.objects: o.hide_render = False
bpy.ops.wm.save_as_mainfile(filepath=SW_DIR + "wolf_eye_candidates.blend", copy=True)
open(SW_DIR + "eye_done.txt", "w").write("ok")
print("ok")
