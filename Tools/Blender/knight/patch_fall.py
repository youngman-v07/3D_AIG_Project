p='knight_anim.py'; s=open(p,encoding='utf-8').read()
def rep(x,y):
    global s
    assert s.count(x)==1, x; s=s.replace(x,y)
rep('def capture(pose):','''# ---- 쓰러짐(변신 컷신 첫 장면 1.5초): 비틀거림 → 검을 앞에 박고 → 무릎 꿇고 무너짐 ---
def kneel(side, back, pitch):       # 무릎이 바닥으로 향하게 극점을 내리고 발은 뒤로 뺀다
    move(f"{side}_foot_ik", (0, back, .04)); move(f"{side}_knee_pole", (0, -.30, -1.05)); turn(f"{side}_foot_ik", "X", pitch)
def p_stag1():
    move("pelvis", (-.14, .06, -.14)); torso(-9, -8, -10, 12, 6); turn("chest", "Y", -9); turn("head", "X", 18)
    turn("L_upper_arm", "X", 36); turn("L_upper_arm", "Y", -16); feet((-.10, -.30, .26), (0, 0, 0))
    sword_arm("stag1", G4[0], G4[1], (.05, -.90, -.43))
def p_stag2():      # 고개를 쳐들며 반대로 휘청
    move("pelvis", (.16, -.06, -.24)); torso(11, 9, 12, -14, 2); turn("chest", "Y", 11); turn("head", "X", -16)
    turn("L_upper_arm", "X", -28); turn("L_upper_arm", "Y", -32); turn("L_forearm", "X", -20); feet((0, -.28, 0), (.12, -.22, .30))
    sword_arm("stag2", (-.62, .50, -.60), (-.16, -.30, -.94), (.20, -.90, -.38))
def p_stag3():      # 오른 무릎이 먼저 꺾인다
    move("pelvis", (-.06, -.14, -.46)); torso(-4, -3, -3, 5, 22); turn("head", "X", 14)
    turn("L_upper_arm", "X", 14); feet((0, -.10, 0), (.04, -.30, 0))
    sword_arm("stag3", G4[0], G4[1], (0, -.93, -.36))
def p_raise():
    move("pelvis", (0, -.22, -.42)); torso(0, 0, 0, 0, 6); feet((0, .05, 0), (0, -.40, 0))
    plunge((-.04, -.74, .50), (0, -.22, -.975))
PLANT, PLANT_DIR = V((-.03, -1.45, 2.18)), V((0, -.05, -1)).normalized()    # 칼끝이 약 1.5m 앞(KnightPhase._swordAheadDistance)
def planted():
    right_reverse(PLANT, PLANT_DIR); left_on_hilt()
def p_plant():
    move("pelvis", (0, -.34, -.74)); torso(0, 0, 0, 0, 20); feet((0, .12, 0), (0, -.45, 0)); kneel("R", .20, 35)
    planted()
def p_knees():
    move("pelvis", (-.02, -.40, -.96)); torso(-3, -2, -3, 4, 28); turn("head", "X", 22)
    kneel("R", .42, 45); kneel("L", -.22, 35)
    planted()
def p_slump():      # 왼손이 검에서 미끄러져 늘어지고 머리가 떨어진다
    move("pelvis", (-.07, -.40, -1.04)); torso(-6, -4, -8, 4, 34); turn("chest", "Y", 9); turn("head", "Y", 12); turn("head", "X", 34)
    kneel("R", .46, 48); kneel("L", -.18, 40)
    right_reverse(PLANT, PLANT_DIR)
    aim("L_upper_arm", "L_upper_arm", (.34, -.28, -.90)); aim("L_forearm", "L_forearm", (.06, -.52, -.85))

def capture(pose):''')
rep('''LEAD = {"pelvis"''','''STAKE, FEND = 1.05, 1.50     # KnightPhase: _fallTime 1.5초, 앞 40% 는 이동, 70% 에 검이 꽂힘
FALL = [(0, p_idle, linear), (.18, p_stag1, smooth), (.40, p_stag2, smooth), (.62, p_stag3, smooth), (.86, p_raise, smooth),
        (STAKE, p_plant, snap), (1.24, p_knees, snap), (FEND, p_slump, out)]
LEAD = {"pelvis"''')
rep('''# ---- 걷기: 제자리''','''class Collapse(Clip):
    def __init__(self, keys):
        super().__init__(keys)
        self.grip = {}
        for _, pose, _ in keys:
            reset(); pose(); update()
            self.grip[pose.__name__] = (head_("R_hand"), blade())
    def apply(self, t, breathe=False):
        super().apply(t, breathe)
        low, up = self.grip["p_stag3"], self.grip["p_raise"]
        if t >= .86:                    # 꽂힌 검은 몸이 무너져도 그 자리
            u = snap(min((t - .86) / (STAKE - .86), 1))
            right_reverse(up[0].lerp(PLANT, u), up[1].slerp(PLANT_DIR, u))
        elif t > .62:
            aim("weapon", "weapon", low[1].slerp(up[1], ramp(.62, .86, t)))
        w = ramp(.64, .86, t) * (1 - ramp(1.20, 1.42, t))
        if w > 0:
            base = {n: pb[n].rotation_quaternion.copy() for n in ARM_BONES if n.startswith("L")}
            left_on_hilt()
            for n, q in base.items():
                pb[n].rotation_quaternion = q.slerp(pb[n].rotation_quaternion.copy(), w)

# ---- 걷기: 제자리''')
rep('Clip(WAVE), Plunge(LEAP)','Clip(WAVE), Plunge(LEAP)\nfall = Collapse(FALL)')
rep('''    "Knight_Leap": (bake("Knight_Leap", leap.end, leap.apply), leap.end),
''','''    "Knight_Leap": (bake("Knight_Leap", leap.end, leap.apply), leap.end),
    "Knight_Fall": (bake("Knight_Fall", fall.end, fall.apply), fall.end),
''')
rep('''use("Knight_Idle"); sc.frame_set(0)
bpy''','''use("Knight_Fall")
for t in (0, .18, .40, .62, .86, 1.05, 1.15, 1.24, 1.35, 1.50):
    sc.frame_set(int(round(t * FPS)))
    body = bpy.data.objects["Knight_Body"].evaluated_get(bpy.context.evaluated_depsgraph_get()); me = body.to_mesh()
    floor_ = min(v.co.z for v in me.vertices); body.to_mesh_clear()
    tip = min(sword_points(), key=lambda p: p.z)
    print("FALL", t, "body_low", round(floor_, 2), "kneeR", round(pb["R_shin"].head.z, 2), "kneeL", round(pb["L_shin"].head.z, 2),
          "tip", [round(x, 2) for x in tip], "Rgrip_err", round((pb["R_hand"].head - PLANT).length, 2) if t >= STAKE else "-",
          "head", round(pb["head"].tail.z, 2))
use("Knight_Idle"); sc.frame_set(0)
bpy''')
# 미리보기: 코드가 앞 40% 동안 옮기는 것을 흉내 내고, 검이 꽂힐 자리를 표시한다
rep('"Leap": ((0, .6, 3.0), 15.0, (560, 480))}','"Leap": ((0, .6, 3.0), 15.0, (560, 480)),\n        "Fall": ((0, -.7, 1.7), 7.0, (520, 480))}\nmark = flat("MARK", [(.3 * math.sin(math.tau * i / 24), -1.55 + .3 * math.cos(math.tau * i / 24)) for i in range(24)], (.55, .05, .03), .004)')
rep('once = short in ("Combo", "Wave", "Leap")','once = short in ("Combo", "Wave", "Leap", "Fall")')
rep('''        else:
            rig.location = (0, 0, 0)''','''        elif short == "Fall":
            rig.location = (0, 1.2 * (1 - min(t / .60, 1)), 0)
        else:
            rig.location = (0, 0, 0)
        mark.hide_render = short != "Fall"''')
open(p,'w',encoding='utf-8').write(s)
