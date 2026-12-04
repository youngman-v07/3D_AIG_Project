# 확정 모델 확인용: 하얀 늑대(W2) · 검은 늑대(B1) · 기사에게서 이어받는 일식 기사검(K3)
SW_DIR = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
LOOP = '''
def wolf_shots(tag, i, label):
    keep = lambda o: o.name.startswith(tag + "_") and (tag == "KB" or "_Sword" not in o.name)
    c = marks[tag]["center"]
    shot(label + "_front34", lambda o: keep(o) and "_Human" not in o.name, (-0.62, -1, 0.14), c + Vector((0.12, 0, 0)), 2.3, (800, 800))
    shot(label + "_body", lambda o: keep(o) or o == floor, (-0.45, -1, 0.55), Vector((i * 30.0 + 2.1, -0.6, 1.5)), 11.8, (920, 640))

for i, tag in enumerate(VARIANTS):
    set_mood("W" if tag == "KW" else "B"); set_phase(0 if tag == "KW" else 1)
    wolf_shots(tag, i, "final_" + tag)
for phase, mood in ((0, "W"), (1, "B")):
    set_mood(mood); set_phase(phase)
    shot(f"final_blade_p{phase + 1}", lambda o: o.name.startswith("KB_Sword"), (0, -0.16, 1), GRIPS["KB"] + Vector((2.65, 0, 0)), 8.3, (1600, 490))
for o in sc.objects: o.hide_render = False
bpy.ops.wm.save_as_mainfile(filepath=SW_DIR + "wolf_final.blend", copy=True)
open(SW_DIR + "final_done.txt", "w").write("ok")
print("ok")
'''

# 동공: 1페이즈는 눈 높이에 맞춘 크기를 콧등 쪽으로 모음(+a가 눈꼬리 쪽), 2페이즈는 동공 없음
PUPIL = [(a - .10, b) for a, b in [(-.13, .03), (-.07, .33), (.03, .50), (.13, .33), (.19, .03), (.13, -.28), (.03, -.45), (-.07, -.28)]]
EYES = r"""for a, b in (("VARIANTS = {t: HEAD for t in", "VARIANTS = {t: dict(HEAD, pupil=PUPIL if t == 'KW' else None) for t in"),
             ("exec(code)\n", '''old = "eye_poly([(-.07, .02), (.03, .44), (.13, .02), (.03, -.40)], 1.0, 0.013, KI)"
assert code.count(old) == 1
code = code.replace(old, 'if v["pupil"]: eye_poly(v["pupil"], 1.0, 0.013, KI)')
exec(code)
''')):
    assert src.count(a) == 1, a
    src = src.replace(a, b)
exec(src)
"""

def finalize(rest):
    for a, b in (('("K1", "K2", "K3")', '("KW", "KB")'),
                 ('COLORS = {t: COLORS["B1"] for t in VARIANTS}', 'COLORS = {"KW": COLORS["W2"], "KB": COLORS["B1"]}')):
        assert rest.count(a) == 1, a
        rest = rest.replace(a, b)
    mark = chr(10) + "exec(src)" + chr(10)
    assert rest.count(mark) == 1
    rest = rest.replace(mark, chr(10) + EYES)
    cut = rest.index("for i, tag in enumerate(VARIANTS):\n    sword_only")
    return rest[:cut] + LOOP

src = open(SW_DIR + "wolf_sword_knight.py", encoding="utf-8").read()
a = "exec(head + BRANCHES + tail)"
assert src.count(a) == 1
exec(src.replace(a, 'exec(head + BRANCHES + tail.replace("exec(rest)", "exec(finalize(rest))"))'))
