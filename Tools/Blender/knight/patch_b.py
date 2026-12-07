p='knight_anim.py'; s=open(p,encoding='utf-8').read()
a=s.index('# ---- 도약 내려찍기'); b=s.index('def capture(pose):')
NEW='''# ---- 두 손 그립 해석기: 손 위치와 칼날 방향을 주면 두 팔과 주먹을 맞춘다 ---------
G_R = V((-.50, .58, -.45)).normalized(); G_L = V((-.4, -.1, 1)).normalized()
def orth(v, g): return (v - g * g.dot(v)).normalized()
def frame_(g, b): return Matrix((g, b, g.cross(b))).transposed()
# 주먹의 기준 축(휴식 자세): 쥔 축 g, 손등 b, 마디가 향하는 e
B_R = -orth(V((-.7, -.6, .2)), G_R)
E_L = orth(V((.74, -.78, 2.22)) - V((.90, -.20, 2.24)), G_L); B_L = G_L.cross(E_L).normalized()
REST = {"R": frame_(G_R, B_R), "L": frame_(G_L, B_L)}
LEFT_ON_HILT = .27                      # 오른손에서 폼멜 쪽으로 왼손까지 거리
POLE = {"R": (-1, .1, -.4), "L": (1, .1, -.4)}
def head_(n): update(); return pb[n].head.copy()
def fore_dir(S): return (head_(f"{S}_hand") - head_(f"{S}_forearm")).normalized()
def posed(n): update(); return pb[n].matrix.to_3x3() @ arm.bones[n].matrix_local.to_3x3().inverted()
# 승인된 G4 손목에서 마디가 팔뚝에 대해 돌아간 각도를 두 손 자세에도 그대로 쓴다
reset(); sword_arm("g4", *G4); update()
_g = blade(); _e = orth(posed("R_hand") @ G_R.cross(B_R), _g); _f = orth(fore_dir("R"), _g)
PHI = math.atan2(_f.cross(_e).dot(_g), _f.dot(_e))
def hand(S, g):
    e = orth(fore_dir(S), g)
    if S == "R":
        b = (Matrix.Rotation(PHI, 3, g) @ e).cross(g).normalized()
    else:
        b = g.cross(e).normalized()
    rot = frame_(g, b) @ REST[S].transposed()
    p = pb[f"{S}_hand"]
    def put():
        update(); h = p.head.copy()
        p.matrix = Matrix.Translation(h) @ (rot @ arm.bones[p.name].matrix_local.to_3x3()).to_4x4(); update()
    put()
    # 비틀림은 팔뚝에 넘겨 손목 메시가 꼬이지 않게 한다
    q = p.rotation_quaternion.copy(); twist = Quaternion((q.w, 0, q.y, 0)).normalized()
    pb[f"{S}_forearm"].rotation_quaternion = pb[f"{S}_forearm"].rotation_quaternion @ twist
    put()
SHORT = {}
def reach(S, target):
    sh = head_(f"{S}_upper_arm")
    a = arm.bones[f"{S}_upper_arm"].length; b = arm.bones[f"{S}_forearm"].length
    d = target - sh; n = d.normalized(); dist = min(d.length, a + b - .005)
    x = (a * a - b * b + dist * dist) / (2 * dist); h = math.sqrt(max(a * a - x * x, 0))
    elbow = sh + n * x + orth(V(POLE[S]), n) * h
    aim(f"{S}_upper_arm", f"{S}_upper_arm", elbow - sh)
    aim(f"{S}_forearm", f"{S}_forearm", sh + n * dist - elbow)
    SHORT[S] = max(SHORT.get(S, 0), d.length - dist)
def left_on_hilt():
    d = blade(); reach("L", head_("R_hand") - d * LEFT_ON_HILT); hand("L", -d)
def right_reverse(grip, d):             # 역수: 칼날이 새끼손가락 쪽으로 나간다
    reach("R", grip); hand("R", -d)
    axis = orth(posed("R_hand") @ B_R, d)
    w = pb["weapon"]; w.rotation_quaternion = Quaternion(); update(); h = w.head.copy()
    w.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.pi, 4, axis) @ Matrix.Translation(-h) @ w.matrix.copy()
    aim("weapon", "weapon", d)
def plunge(offset, d):
    for n in ("R_clavicle", "L_clavicle"):
        update()
    right_reverse((head_("R_upper_arm") + head_("L_upper_arm")) / 2 + V(offset), V(d).normalized())
    left_on_hilt()

# ---- 도약 내려찍기(역수 내리꽂기): 웅크리며 고쳐 쥠 → 공중에서 치켜듦 → 1.3초 착지와 함께 박음
def p_crouch():
    move("pelvis", (0, .08, -.62)); torso(-3, -4, -5, 9, 26)
    plunge((-.04, -.84, -.22), (0, -.93, -.36))
def p_takeoff():
    move("pelvis", (0, -.12, .04)); torso(0, 0, 0, 0, -2); feet((0, .30, .20), (0, 0, .10))
    turn("R_clavicle", "Y", 8); turn("L_clavicle", "Y", -8)
    plunge((-.04, -.78, .22), (0, -.66, -.75))
def p_apex():
    move("pelvis", (0, -.05, -.18)); torso(0, 0, 0, 0, -16); feet((-.02, .40, .85), (.02, -.35, 1.10))
    turn("R_clavicle", "Y", 14); turn("L_clavicle", "Y", -14)
    plunge((-.04, -.62, .54), (0, -.24, -.97))
def p_dive():
    move("pelvis", (0, -.16, -.14)); torso(0, 0, 0, 0, -20); feet((0, .30, .40), (0, -.65, .42))
    turn("R_clavicle", "Y", 16); turn("L_clavicle", "Y", -16)
    plunge((-.04, -.50, .68), (0, -.30, -.95))
def p_stab():
    move("pelvis", (0, -.30, -.52)); torso(0, 0, 0, 0, 20); feet((-.02, .12, 0), (0, -.75, 0))
    plunge((-.04, -.76, -.20), (0, -.16, -.99))
def p_stuck():
    p_stab(); move("pelvis", (0, .05, .07)); turn("chest", "X", -5); turn("head", "X", 14)
def p_tug():
    p_stab(); move("pelvis", (0, .14, .10)); turn("chest", "X", -10); turn("head", "X", 2)
def p_yank():       # 칼날 축을 따라 위로 뽑아낸다
    move("pelvis", (0, -.24, -.18)); torso(0, 0, 0, 0, 2); feet((-.02, .08, 0), (0, -.55, 0))
    turn("R_clavicle", "Y", 14); turn("L_clavicle", "Y", -14)
    plunge((-.04, -.68, .70), (0, -.40, -.92))

'''
s=s[:a]+NEW+s[b:]

def rep(x,y):
    global s
    assert s.count(x)==1, x; s=s.replace(x,y)
a=s.index('LEAP = [(0, p_idle, linear)'); b=s.index('LEAD = {"pelvis"')
s=s[:a]+'''LEAP = [(0, p_idle, linear), (.30, p_crouch, settle), (TAKEOFF, p_crouch, linear), (.55, p_takeoff, out), (.88, p_apex, smooth),
        (1.16, p_dive, smooth), (LAND, p_stab, snap), (1.44, p_stuck, out), (1.95, p_stab, smooth), (2.30, p_stuck, smooth),
        (2.60, p_tug, smooth), (2.96, p_yank, smooth), (LEND, p_idle, smooth)]
'''+s[b:]

rep('''# ---- 걷기: 제자리''', '''ARM_BONES = [f"{S}_{n}" for S in "RL" for n in ("upper_arm", "forearm", "hand")]
def ramp(a, b, t): return smooth(min(max((t - a) / (b - a), 0), 1))

class Plunge(Clip):
    """뼈 보간만으로는 왼손이 손잡이에서 벗어나고 박힌 검이 흔들려서, 프레임마다 팔을 다시 맞춘다."""
    def __init__(self, keys):
        super().__init__(keys)
        self.grip = {}
        for _, pose, _ in keys:
            reset(); pose(); update()
            self.grip[pose.__name__] = (head_("R_hand"), blade())
    def apply(self, t, breathe=False):
        super().apply(t, breathe)
        stab, tug, yank, idle_ = (self.grip[n] for n in ("p_stab", "p_tug", "p_yank", "p_idle"))
        if LAND <= t <= 2.96:           # 박힌 검은 몸이 들썩여도 제자리, 당길 때만 조금 딸려 오고 마지막에 빠진다
            loose = stab[0] + V((0, .04, .12))
            if t < 2.30:
                grip, d = stab
            elif t < 2.60:
                grip, d = stab[0].lerp(loose, ramp(2.30, 2.60, t)), stab[1]
            else:
                u = ramp(2.62, 2.96, t); grip, d = loose.lerp(yank[0], u), stab[1].slerp(yank[1], u)
            right_reverse(grip, d)
        elif t < .30:                   # 고쳐 쥐는 동안 칼날이 크게 휘둘리지 않게 방향만 곧게 옮긴다
            crouch = self.grip["p_crouch"]
            aim("weapon", "weapon", idle_[1].slerp(crouch[1], ramp(0, .30, t)))
        elif t > 2.96:
            u = min((t - 2.96) / (LEND - 2.96), 1)
            aim("weapon", "weapon", yank[1].slerp(idle_[1], u ** .6))
        w = ramp(.08, .30, t) * (1 - ramp(2.98, 3.18, t))
        if w > 0:
            base = {n: pb[n].rotation_quaternion.copy() for n in ARM_BONES if n.startswith("L")}
            left_on_hilt()
            for n, q in base.items():
                pb[n].rotation_quaternion = q.slerp(pb[n].rotation_quaternion.copy(), w)

# ---- 걷기: 제자리''')
rep('Clip(WAVE), Clip(LEAP)', 'Clip(WAVE), Plunge(LEAP)')

# 점검: 왼손이 손잡이에서 벗어난 거리, 칼끝 궤적
rep('''use("Knight_Idle"); sc.frame_set(0)
bpy''', '''use("Knight_Leap"); off, short_ = 0, 0
for f in range(int(.30 * FPS), int(2.96 * FPS) + 1):
    sc.frame_set(f)
    want = pb["R_hand"].head - blade() * LEFT_ON_HILT
    off = max(off, (pb["L_hand"].head - want).length)
print("LEFTHAND max off hilt", round(off, 3))
for t in (0, .08, .15, .22, .30, .55, .88, 1.16, 1.30, 2.0, 2.45, 2.62, 2.75, 2.85, 2.96, 3.05, 3.12, 3.20, 3.30):
    sc.frame_set(int(round(t * FPS)))
    tip = pb["R_hand"].head + blade() * ((max(sword_points(), key=lambda p: (p - pb["R_hand"].head).length) - pb["R_hand"].head).length)
    print("TIP", t, "z", round(min(p.z for p in sword_points()), 2), "dir", [round(x, 2) for x in blade()], "hand", [round(x, 2) for x in pb["R_hand"].head])
use("Knight_Idle"); sc.frame_set(0)
bpy''')
open(p,'w',encoding='utf-8').write(s)
