p='knight_anim.py'; s=open(p,encoding='utf-8').read()
def rep(a,b):
    global s
    assert s.count(a)==1, a
    s=s.replace(a,b)

rep('''def capture(pose):''', '''# ---- 검기: 검을 몸 뒤로 낮게 끌어 모았다가 허리 높이로 크게 쓸어 날린다 -------
def p_draw():       # 연속 베기의 감기(가슴 높이)와 구분되게 칼날을 뒤로 눕힌다
    move("pelvis", (-.08, .20, -.36)); torso(-12, -20, -24, 48, 12); feet((-.05, .45, 0), (0, -.25, 0))
    turn("L_upper_arm", "Z", -34); turn("L_upper_arm", "X", -12)
    sword_arm("draw", (-.55, .62, -.56), (-.35, -.05, -.94), (-.30, .92, -.25))
def p_draw2():
    p_draw(); turn("chest", "Z", -7); turn("head", "Z", 6); move("pelvis", (-.02, .06, -.06))
def p_release():
    move("pelvis", (.02, -.36, -.36)); torso(8, 12, 14, -30, 15); feet((-.05, .20, 0), (0, -.65, 0))
    turn("L_upper_arm", "Z", 20)
    sword_arm("release", (-.42, -.74, -.52), (-.04, -.72, -.69), (.10, -.98, -.15))
def p_follow():
    move("pelvis", (.12, -.34, -.32)); torso(18, 25, 29, -62, 10); feet((-.05, .20, 0), (0, -.65, 0))
    turn("L_upper_arm", "Z", 44)
    sword_arm("follow", (.10, -.88, -.46), (.62, -.66, -.42), (.92, .38, .08))
def p_follow2():
    p_follow(); move("pelvis", (0, .03, -.05)); turn("chest", "X", 4)

# ---- 도약 내려찍기: 웅크림(0.39초) → 공중 → 1.3초 착지와 함께 검이 박힌다 -------
def p_crouch():
    move("pelvis", (0, .08, -.62)); torso(-4, -6, -6, 12, 26)
    turn("L_upper_arm", "Y", -20)
    sword_arm("crouch", (-.70, .35, -.62), (-.35, -.60, .72), (-.15, .55, .82))
def p_takeoff():
    move("pelvis", (0, -.12, .06)); torso(-4, -6, -8, 14, -4); feet((0, .30, .20), (0, 0, .10))
    turn("L_clavicle", "Y", -12); turn("L_upper_arm", "Y", -45); turn("L_upper_arm", "X", -30)
    sword_arm("takeoff", (-.60, -.05, .80), (-.05, .35, .94), (0, .90, .44))
def p_apex():
    move("pelvis", (0, -.05, -.18)); torso(-6, -9, -9, 20, -18); feet((-.02, .40, .85), (.02, -.35, 1.10))
    turn("L_clavicle", "Y", -16); turn("L_upper_arm", "Y", -60); turn("L_upper_arm", "X", -35)
    sword_arm("apex", (-.55, -.05, .83), (.05, .45, .89), (.05, .93, .36))
def p_dive():
    move("pelvis", (0, -.18, -.12)); torso(-3, -4, -5, 10, -8); feet((0, .30, .40), (0, -.65, .42))
    turn("L_clavicle", "Y", -14); turn("L_upper_arm", "Y", -55); turn("L_upper_arm", "X", -35)
    sword_arm("dive", (-.55, -.15, .82), (.0, .25, .97), (.05, .80, .60))
def p_stab():       # 착지: 두 무릎을 깊이 접고 칼끝을 바닥에 박는다
    move("pelvis", (0, -.46, -.72)); torso(2, 3, 4, -8, 34); feet((-.02, .12, 0), (0, -.75, 0))
    turn("L_upper_arm", "Y", -18); turn("L_upper_arm", "X", 20)
    sword_arm("stab", (-.35, -.65, -.67), (0, -.92, .40), (0, -.75, -.66))
def p_stuck():
    p_stab(); move("pelvis", (0, .06, .06)); turn("chest", "X", -5); turn("head", "X", 14)
def p_tug():        # 박힌 검을 당겨 보지만 아직 빠지지 않는다
    p_stab(); move("pelvis", (0, .16, .08)); turn("chest", "X", -9); turn("head", "X", 4)
def p_pull():
    move("pelvis", (0, -.22, -.34)); torso(-3, -5, -6, 12, 10); feet((-.02, .06, 0), (0, -.40, 0))
    sword_arm("pull", (-.50, .30, -.81), (-.10, -.25, -.96), (0, -.93, -.36))

def capture(pose):''')

rep('''LEAD = {"pelvis"''', '''WHIT, WEND = 1.00, 2.20      # KnightWavePattern: 예고 1.0초 뒤 발사, 후딜 1.2초
WAVE = [(0, p_idle, linear), (.48, p_draw, settle), (.86, p_draw2, smooth), (WHIT, p_release, snap), (1.14, p_follow, out),
        (1.55, p_follow2, smooth), (1.75, p_follow, smooth), (WEND, p_idle, smooth)]
TAKEOFF, LAND, LEND = .39, 1.30, 3.30      # KnightLeapPattern: 예고 1.3초의 30% 에 이륙, 후딜 2.0초
LEAP = [(0, p_idle, linear), (.30, p_crouch, settle), (TAKEOFF, p_crouch, linear), (.52, p_takeoff, out), (.85, p_apex, smooth),
        (1.14, p_dive, smooth), (LAND, p_stab, snap), (1.44, p_stuck, out), (1.95, p_stab, smooth), (2.35, p_stuck, smooth),
        (2.62, p_tug, smooth), (2.95, p_pull, snap), (LEND, p_idle, smooth)]
LEAD = {"pelvis"''')

rep('''combo, idle = Clip(COMBO), Clip(IDLE)''', '''combo, idle, wave, leap = Clip(COMBO), Clip(IDLE), Clip(WAVE), Clip(LEAP)''')
rep('''    "Knight_Combo": (bake("Knight_Combo", combo.end, combo.apply), combo.end),
''', '''    "Knight_Combo": (bake("Knight_Combo", combo.end, combo.apply), combo.end),
    "Knight_Wave": (bake("Knight_Wave", wave.end, wave.apply), wave.end),
    "Knight_Leap": (bake("Knight_Leap", leap.end, leap.apply), leap.end),
''')
rep('''use("Knight_Idle"); sc.frame_set(0)
bpy''', '''for name, t in (("Knight_Wave", WHIT), ("Knight_Leap", LAND), ("Knight_Leap", 2.62)):
    use(name); sc.frame_set(int(round(t * FPS)))
    tip = min(sword_points(), key=lambda p: p.y)
    print("AT", name, t, "tip y", round(tip.y, 2), "z", round(tip.z, 2))
use("Knight_Idle"); sc.frame_set(0)
bpy''')

# 미리보기: 검기는 띠와 날아가는 초승달, 도약은 루트가 6m 를 4m 높이로 뛰는 것까지 흉내 낸다
rep('''cam = sc.camera; cam.data.type = "ORTHO"''', '''strip = [flat("TBW", [(-1.5, 0), (1.5, 0), (1.5, -30), (-1.5, -30)], (.36, .16, .13), .0),
         flat("TFW", [(-1.5, 0), (1.5, 0), (1.5, -30), (-1.5, -30)], (.55, .05, .03), .008)]
def ring(a, r, back): return (r * math.sin(a), -r * math.cos(a) + back)
arcs = [math.radians(-50 + 100 * i / 20) for i in range(21)]
crescent = flat("Crescent", [ring(a, 1.95, 1.95) for a in arcs] + [ring(a, 1.95 - .55 * math.cos(a * 1.8), 1.95) for a in reversed(arcs)], (1.0, .12, .03), 1.0)
LEAP_SPAN, LANDSHORT = 6.0, 1.8
def disc(r): return [(r * math.sin(math.tau * i / 40), r * math.cos(math.tau * i / 40)) for i in range(40)]
circle = [flat("TBL", disc(4.0), (.36, .16, .13), .0), flat("TFL", disc(4.0), (.55, .05, .03), .008)]
for o in circle:
    o.location.y = -LANDSHORT
ONLY = [a.lower() for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else []
VIEW = {"Combo": ((0, -1.5, 1.5), 10.5, (520, 440)), "Wave": ((0, -2.4, 1.5), 11.5, (520, 440)), "Leap": ((0, .6, 3.0), 15.0, (560, 480))}
cam = sc.camera; cam.data.type = "ORTHO"''')

start=s.index('for name, (_, length) in ACTIONS.items():\n    use(name); short')
end=s.index('print("ok")', start)
s=s[:start]+'''for name, (_, length) in ACTIONS.items():
    use(name); short = name.split("_")[1]
    if ONLY and short.lower() not in ONLY:
        continue
    total = int(round(length * FPS))
    once = short in ("Combo", "Wave", "Leap")
    target, scale, size = VIEW.get(short, ((0, 0, 1.9), 6.4, (420, 480)))
    for n, f in enumerate(range(0, total + (1 if once else 0), 3)):
        sc.frame_set(f); t = f / FPS
        for back, fill, start, hit in AREAS:
            on = short == "Combo" and start <= t < hit + .08
            back.hide_render = fill.hide_render = not on
            k = min(1.0, max(.02, (t - start) / (hit - start))); fill.scale = (k, k, 1)
        for o in strip:
            o.hide_render = not (short == "Wave" and t < WHIT + .08)
        strip[1].scale = (1, min(1.0, max(.02, t / WHIT)), 1)
        crescent.hide_render = not (short == "Wave" and WHIT <= t < WHIT + .55)
        crescent.location.y = -2.0 - 18 * (t - WHIT)
        for o in circle:
            o.hide_render = not (short == "Leap" and t < LAND + .12)
        k = min(1.0, max(.02, t / LAND)); circle[1].scale = (k, k, 1)
        if short == "Leap":
            air = min(1.0, max(0.0, (t - TAKEOFF) / (LAND - TAKEOFF)))
            rig.location = (0, LEAP_SPAN * (1 - air), 16 * air * (1 - air))
        else:
            rig.location = (0, 0, 0)
        for i, st in enumerate(stripes):
            st.hide_render = short != "Walk"; st.location.y = (SPEED * t) % 1.0
        shot(F + f"{short}_a{n:03d}.png", (-.50, -1, .42), target, scale, size)
        shot(F + f"{short}_b{n:03d}.png", (-1, 0, .10), (target[0], target[1] - (.1 if once else 0), target[2] + (0 if short == "Leap" else .1 if once else 0)), scale, size)
    print("FRAMES", short, n + 1)
'''+s[end:]
s=s.replace("[-- check | walk]","[-- check | walk wave leap ...]")
s=s.replace("# 흑기사 동작: 대기(G4) / 걷기(3m/s) / 연속 베기(0.8 → 1.5 → 2.7초 타격, 빈틈 1.8초, KnightComboPattern 시간)",
 "# 흑기사 동작: 대기(G4) / 걷기(3m/s) / 연속 베기(0.8 → 1.5 → 2.7초 타격) / 검기(1.0초 발사) / 도약 내려찍기(1.3초 착지). 시간은 각 패턴 코드 값")
open(p,'w',encoding='utf-8').write(s)
