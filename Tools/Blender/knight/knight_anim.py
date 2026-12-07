# 흑기사 동작: 대기(G4) / 걷기(3m/s) / 연속 베기(0.8 → 1.5 → 2.7초 타격) / 검기(1.0초 발사) / 도약 내려찍기(1.3초 착지). 시간은 각 패턴 코드 값
# 실행: blender --background --factory-startup --python knight_anim.py [-- check | walk wave leap ...]
import bpy, bmesh, math, os, sys
from mathutils import Vector as V, Matrix, Quaternion

D = r"D:/BossRaid_Arena/.superpowers/knight_new/"
bpy.ops.wm.open_mainfile(filepath=D + "knight_rig.blend")
sc = bpy.context.scene; rig = bpy.data.objects["ARM_BlackKnight"]; arm = rig.data; pb = rig.pose.bones
CHECK = "check" in sys.argv
MESHES = [bpy.data.objects["Knight_" + k] for k in ("Body", "Fur", "Cloth", "Sword")]
def deform(on):
    for o in MESHES:
        o.modifiers["arm"].show_viewport = on
deform(False)       # 자세를 계산할 때 메시까지 변형하면 느리다

def update(): bpy.context.view_layer.update()
def reset():
    for p in pb:
        p.rotation_mode = "QUATERNION"; p.rotation_quaternion = Quaternion(); p.location = (0, 0, 0)
    update()
def turn(bone, axis, deg):
    p = pb[bone]; m = arm.bones[bone].matrix_local.to_3x3()
    p.rotation_quaternion = (m.inverted() @ Matrix.Rotation(math.radians(deg), 3, axis) @ m).to_quaternion() @ p.rotation_quaternion
def move(bone, delta):
    pb[bone].location += arm.bones[bone].matrix_local.to_3x3().inverted() @ V(delta)
def aim(bone, ref, target):
    update()
    q = (pb[ref].tail - pb[ref].head).normalized().rotation_difference(V(target).normalized())
    p = pb[bone]; mw = p.matrix.copy(); head = mw.translation.copy()
    p.matrix = Matrix.Translation(head) @ q.to_matrix().to_4x4() @ Matrix.Translation(-head) @ mw
    update()
def blade(): return (pb["weapon"].tail - pb["weapon"].head).normalized()

# G2 의 손목(팔뚝 기준 손 회전)을 모든 자세의 출발점으로 쓴다
reset(); aim("R_upper_arm", "R_upper_arm", (-.55, -.20, -.81)); aim("R_forearm", "R_forearm", (.10, -.97, .20)); aim("R_hand", "weapon", (-.20, -.30, .93))
WRIST = pb["R_hand"].rotation_quaternion.copy()
BEND = {}

def sword_arm(tag, upper, fore, edge):
    aim("R_upper_arm", "R_upper_arm", upper); aim("R_forearm", "R_forearm", fore)
    pb["R_hand"].rotation_quaternion = WRIST; update()
    base = pb["R_forearm"].rotation_quaternion.copy(); want = V(edge).normalized(); best = None
    for deg in range(-180, 180, 4):
        pb["R_forearm"].rotation_quaternion = base @ Quaternion((0, 1, 0), math.radians(deg)); update()
        s = blade().dot(want)
        if best is None or s > best[0]:
            best = (s, deg)
    pb["R_forearm"].rotation_quaternion = base @ Quaternion((0, 1, 0), math.radians(best[1])); update()
    BEND[tag] = round(math.degrees(blade().angle(want)))      # 손목을 G2 에서 더 꺾어야 하는 각도
    aim("R_hand", "weapon", want)

def torso(pelvis=0, spine=0, chest=0, head=0, lean=0):
    turn("pelvis", "Z", pelvis); turn("spine", "Z", spine); turn("chest", "Z", chest); turn("head", "Z", head)
    turn("spine", "X", lean * .45); turn("chest", "X", lean * .55); turn("head", "X", -lean * .7)

def feet(r=(0, 0, 0), l=(0, 0, 0)):
    move("R_foot_ik", r); move("L_foot_ik", l)

# ---- 자세 (칼날 방향은 월드 기준, 앞 = -Y, 오른쪽 = -X) -------------------------
G4 = ((-.48, .72, -.50), (-.06, -.22, -.97), (0, -.95, -.30))
def p_idle():
    sword_arm("idle", *G4)
def p_breath():
    move("pelvis", (0, 0, -.035)); torso(lean=2.5); turn("L_clavicle", "Y", -3); turn("R_clavicle", "Y", 3)
    sword_arm("breath", G4[0], G4[1], (0, -.95, -.32))
def p_wind1():      # 오른쪽 뒤로 감는다
    move("pelvis", (-.12, .12, -.22)); torso(-10, -18, -22, 40, 6)
    turn("L_upper_arm", "Z", -20)
    sword_arm("wind1", (-.80, .55, -.20), (-.92, .20, .30), (-.45, .85, .28))
def p_hit1():       # 가슴 높이로 앞을 가로지른다
    move("pelvis", (.02, -.30, -.30)); torso(8, 10, 12, -24, 12); feet((-.05, -.35, 0))
    turn("L_upper_arm", "Z", 18)
    sword_arm("hit1", (-.42, -.74, -.52), (-.04, -.72, -.69), (.10, -.98, -.15))
def p_thru1():      # 왼쪽으로 빠져나간다
    move("pelvis", (.08, -.28, -.30)); torso(16, 22, 24, -48, 12); feet((-.05, -.35, 0))
    turn("L_upper_arm", "Z", 38)
    sword_arm("thru1", (.05, -.90, -.40), (.65, -.72, -.22), (.92, .36, -.14))
def p_wind2():      # 왼쪽에서 칼날을 뒤로 돌려 되베기를 예고한다
    move("pelvis", (.10, -.18, -.34)); torso(18, 24, 28, -56, 8); feet((-.05, -.35, 0))
    turn("L_upper_arm", "Z", 42)
    sword_arm("wind2", (.18, -.86, -.20), (.78, -.45, .42), (.60, .72, .36))
def p_hit2():
    move("pelvis", (-.02, -.46, -.30)); torso(-6, -9, -11, 22, 12); feet((-.05, -.35, 0), (-.10, -.50, 0))
    turn("L_upper_arm", "Z", 4)
    sword_arm("hit2", (-.46, -.72, -.52), (-.18, -.70, -.69), (-.10, -.98, -.15))
def p_thru2():      # 오른쪽으로 뿌린다
    move("pelvis", (-.10, -.46, -.28)); torso(-14, -22, -24, 46, 8); feet((-.05, -.35, 0), (-.10, -.50, 0))
    turn("L_upper_arm", "Z", -22)
    sword_arm("thru2", (-.90, -.38, -.20), (-.92, -.38, -.05), (-.82, .56, -.06))
def p_coil():       # 크게 베기 예고: 두 팔을 들어 검을 머리 뒤로
    move("pelvis", (-.04, -.16, -.14)); torso(-6, -10, -10, 22, -14); feet((-.05, -.35, 0), (-.10, -.50, 0))
    turn("L_clavicle", "Y", -14); turn("L_upper_arm", "Y", -55); turn("L_upper_arm", "X", -35)
    sword_arm("coil", (-.55, -.05, .83), (.05, .45, .89), (.05, .93, .36))
def p_coil2():      # 타격 직전 한 번 더 당긴다
    p_coil(); turn("chest", "X", -5); move("pelvis", (0, .05, .05))
def p_smash():      # 앞으로 내딛으며 바닥까지 내려친다
    move("pelvis", (0, -.88, -.52)); torso(4, 6, 8, -16, 30); feet((-.02, -1.25, 0), (-.10, -.55, 0))
    turn("L_upper_arm", "Z", -15); turn("L_upper_arm", "Y", -25)
    sword_arm("smash", (-.30, -.78, -.55), (.02, -.55, -.835), (.04, -.95, -.31))
def p_spent():      # 빈틈: 검을 바닥에 댄 채 숨을 몰아쉰다
    move("pelvis", (0, -.80, -.55)); torso(3, 5, 6, -12, 34); feet((-.02, -1.25, 0), (-.10, -.55, 0))
    turn("head", "X", 12); turn("L_upper_arm", "Y", -12)
    sword_arm("spent", (-.34, -.70, -.63), (-.02, -.50, -.866), (.04, -.955, -.295))
def p_pant():
    p_spent(); move("pelvis", (0, .02, .07)); turn("chest", "X", -4); turn("L_clavicle", "Y", -4)

# ---- 검기: 검을 몸 뒤로 낮게 끌어 모았다가 허리 높이로 크게 쓸어 날린다 -------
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

# ---- 두 손 그립 해석기: 손 위치와 칼날 방향을 주면 두 팔과 주먹을 맞춘다 ---------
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

# ---- 쓰러짐(변신 컷신 첫 장면 3초): 비틀거림 → 버팀 → 검을 앞에 박고 → 무릎 꿇고 무너짐 ---
def at(bone, point):                # IK 뼈의 머리를 월드 지점에 둔다
    move(bone, V(point) - arm.bones[bone].head_local)
def kneel(side, ankle_y):           # 무릎은 앞 바닥, 정강이는 뒤로 눕히고 발등이 바닥에 닿게 한다
    s = -1 if side == "R" else 1
    at(f"{side}_foot_ik", (s * .42, ankle_y, .31)); at(f"{side}_knee_pole", (s * .46, -1.9, -.45))
    aim(f"{side}_foot_ik", f"{side}_foot_ik", (s * .12, .97, -.20))
def plant_foot(side, x, y):         # 아직 꿇지 않은 발은 바닥을 딛는다
    at(f"{side}_foot_ik", (x, y, arm.bones[f"{side}_foot_ik"].head_local.z))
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
def p_heave():      # 한 번 버텨 보며 숨을 끌어올린다
    p_stag3(); move("pelvis", (0, .02, .10)); turn("chest", "X", -8); turn("head", "X", -16)
def p_lift():       # 고쳐 쥐는 동안 칼끝이 바닥을 긁지 않게 손을 먼저 올린다
    p_heave(); sword_arm("lift", (-.55, -.58, -.60), (-.12, -.82, .56), (0, -.94, -.34))
def p_raise():
    move("pelvis", (0, -.16, -.24)); torso(0, 0, 0, 0, 4); feet((0, .05, 0), (0, -.40, 0))
    plunge((-.04, -.70, .62), (0, -.52, -.85))
PLANT, PLANT_DIR = V((-.03, -1.45, 2.18)), V((0, -.05, -1)).normalized()    # 칼끝이 약 1.5m 앞(KnightPhase._swordAheadDistance)
def planted():
    right_reverse(PLANT, PLANT_DIR); left_on_hilt()
def p_plant():
    move("pelvis", (0, -.34, -.80)); torso(0, 0, 0, 0, 20); kneel("R", -.02); plant_foot("L", .52, -.80)
    planted()
def p_knees():
    move("pelvis", (-.02, -.40, -.90)); torso(-3, -2, -3, 4, 28); turn("head", "X", 22)
    kneel("R", -.10); kneel("L", -.08)
    planted()
def p_endure():     # 검에 매달려 다시 일어서려 한다
    p_knees(); move("pelvis", (.02, .02, .08)); turn("chest", "X", -9); turn("head", "X", -26)
def p_slump():      # 왼손이 검에서 미끄러져 늘어지고 머리가 떨어진다
    move("pelvis", (-.07, -.40, -.965)); torso(-6, -4, -8, 4, 34); turn("chest", "Y", 9); turn("head", "Y", 12); turn("head", "X", 34)
    kneel("R", -.08); kneel("L", -.04)
    right_reverse(PLANT, PLANT_DIR)
    aim("L_upper_arm", "L_upper_arm", (.34, -.28, -.90)); aim("L_forearm", "L_forearm", (.06, -.52, -.85))

def capture(pose):
    reset(); pose(); update()
    return {p.name: (p.rotation_quaternion.copy(), p.location.copy()) for p in pb}

linear = lambda u: u
smooth = lambda u: u * u * (3 - 2 * u)
snap = lambda u: u ** 2.2
out = lambda u: 1 - (1 - u) * (1 - u)
settle = lambda u: 1 - (1 - u) ** 3

HIT1, HIT2, HIT3 = .80, 1.50, 2.70
END = HIT3 + 1.80
COMBO = [(0, p_idle, linear), (.50, p_wind1, settle), (.68, p_wind1, linear), (HIT1, p_hit1, snap), (.93, p_thru1, out),
         (1.18, p_wind2, smooth), (1.38, p_wind2, linear), (HIT2, p_hit2, snap), (1.64, p_thru2, out),
         (2.15, p_coil, smooth), (2.52, p_coil2, smooth), (HIT3, p_smash, snap), (2.86, p_spent, out),
         (3.25, p_pant, smooth), (3.60, p_spent, smooth), (3.90, p_pant, smooth), (END, p_idle, smooth)]
IDLE = [(0, p_idle, linear), (1.30, p_breath, smooth), (2.60, p_idle, smooth)]
WHIT, WEND = 1.00, 2.20      # KnightWavePattern: 예고 1.0초 뒤 발사, 후딜 1.2초
WAVE = [(0, p_idle, linear), (.48, p_draw, settle), (.86, p_draw2, smooth), (WHIT, p_release, snap), (1.14, p_follow, out),
        (1.55, p_follow2, smooth), (1.75, p_follow, smooth), (WEND, p_idle, smooth)]
TAKEOFF, LAND, LEND = .39, 1.30, 3.30      # KnightLeapPattern: 예고 1.3초의 30% 에 이륙, 후딜 2.0초
LEAP = [(0, p_idle, linear), (.30, p_crouch, settle), (TAKEOFF, p_crouch, linear), (.55, p_takeoff, out), (.88, p_apex, smooth),
        (1.16, p_dive, smooth), (LAND, p_stab, snap), (1.44, p_stuck, out), (1.95, p_stab, smooth), (2.30, p_stuck, smooth),
        (2.60, p_tug, smooth), (2.96, p_yank, smooth), (LEND, p_idle, smooth)]
STAKE, FEND = 2.10, 3.00     # KnightPhase: _fallTime 3초, 앞 40% 는 이동, 70% 에 검이 꽂힘
LIFT, HELD, SWING = 1.40, 1.80, 1.94     # 검을 들기 시작 / 다 든 때 / 내리꽂기 시작
FALL = [(0, p_idle, linear), (.38, p_stag1, smooth), (.82, p_stag2, smooth), (1.18, p_stag3, smooth), (LIFT, p_heave, smooth),
        (1.57, p_lift, smooth), (HELD, p_raise, smooth), (SWING, p_raise, linear), (STAKE, p_plant, snap), (2.45, p_knees, smooth), (2.70, p_endure, smooth),
        (FEND, p_slump, smooth)]
LEAD = {"pelvis": .035, "spine": .025, "chest": .012}
SOFT = (("tail", 4, .55), ("scarf_a", 4, .45), ("scarf_b", 4, .55), ("coat_back", 2, .40), ("coat_side", 2, .30), ("sash", 2, .30))

# 낮은 자세에서 꼬리·자락이 바닥을 뚫지 않게 눕힌다. 값은 뼈 끝마다 남길 높이(털과 천의 두께)
FLOOR = {"tail": (.30, .32, .33, .33), "coat_back": (.12, .12), "coat_side": (.12, .12), "sash": (.08, .08)}
def lay_on_floor():
    for prefix, clearances in FLOOR.items():
        for i, c in enumerate(clearances, 1):
            n = f"{prefix}_{i}"; update(); h, t = pb[n].head.copy(), pb[n].tail.copy()
            if t.z >= c:
                continue
            length = (t - h).length; dz = max(-length, min(length, c - h.z))
            flat = V((t.x - h.x, t.y - h.y, 0))
            if flat.length < 1e-3:
                flat = V((0, 1, 0))
            aim(n, n, flat.normalized() * math.sqrt(max(length * length - dz * dz, 0)) + V((0, 0, dz)))

class Clip:
    def __init__(self, keys):
        self.keys = keys; self.states = [capture(p) for _, p, _ in keys]; self.end = keys[-1][0]
    def sample(self, name, t):
        k = self.keys; t = min(max(t, 0), self.end)
        for i in range(1, len(k)):
            if t <= k[i][0]:
                break
        u = k[i][2]((t - k[i - 1][0]) / (k[i][0] - k[i - 1][0]))
        (q0, l0), (q1, l1) = self.states[i - 1][name], self.states[i][name]
        return q0.slerp(q1, u), l0.lerp(l1, u), u, l1 - l0
    def heading(self, t):       # 몸통이 돌아간 각도: 흔들림이 뒤늦게 따라오게 하는 데 쓴다
        total = 0
        for n in ("pelvis", "spine", "chest"):
            m = arm.bones[n].matrix_local.to_3x3()
            q = self.sample(n, t)[0]
            f = m @ q.to_matrix() @ m.inverted() @ V((0, -1, 0))
            total += math.degrees(math.atan2(f.x, -f.y))
        return total
    def apply(self, t, breathe=False):
        for p in pb:
            q, l, u, d = self.sample(p.name, t + LEAD.get(p.name, 0))
            p.rotation_quaternion = q; p.location = l
            if p.name.endswith("_ik"):
                m = arm.bones[p.name].matrix_local.to_3x3(); w = m @ d
                lift = .26 * min(1.0, V((w.x, w.y)).length / .4) * math.sin(math.pi * u)
                p.location = l + m.inverted() @ V((0, 0, lift))
        for prefix, count, k in SOFT:
            for i in range(1, count + 1):
                if breathe:
                    turn(f"{prefix}_{i}", "X", 2.2 * math.sin(math.tau * t / self.end - i * .8))
                    turn(f"{prefix}_{i}", "Z", 1.6 * math.sin(math.tau * t / self.end - i * 1.1 + len(prefix)))
                else:
                    lag = self.heading(t - .07 * i) - self.heading(t)
                    turn(f"{prefix}_{i}", "Z", max(-22, min(22, lag * k)))
        lay_on_floor()

ARM_BONES = [f"{S}_{n}" for S in "RL" for n in ("upper_arm", "forearm", "hand")]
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

class Collapse(Clip):
    def __init__(self, keys):
        super().__init__(keys)
        self.grip = {}
        for _, pose, _ in keys:
            reset(); pose(); update()
            self.grip[pose.__name__] = (head_("R_hand"), blade())
    def apply(self, t, breathe=False):
        super().apply(t, breathe)
        low, up = self.grip["p_heave"], self.grip["p_raise"]
        if t >= HELD:                   # 꽂힌 검은 몸이 무너져도 그 자리
            u = snap(min(max((t - SWING) / (STAKE - SWING), 0), 1))
            right_reverse(up[0].lerp(PLANT, u), up[1].slerp(PLANT_DIR, u))
        elif t > 1.57:                  # 뼈 보간만 쓰면 손이 처지면서 칼끝이 바닥에 묻힌다
            u = ramp(1.57, HELD, t); lifted = self.grip["p_lift"]
            reach("R", lifted[0].lerp(up[0], u))
            aim("weapon", "weapon", lifted[1].slerp(up[1], u))
        elif t > LIFT:
            aim("weapon", "weapon", low[1].slerp(self.grip["p_lift"][1], ramp(LIFT, 1.57, t)))
        w = ramp(LIFT + .03, HELD, t) * (1 - ramp(2.74, 2.98, t))
        if w > 0:
            base = {n: pb[n].rotation_quaternion.copy() for n in ARM_BONES if n.startswith("L")}
            left_on_hilt()
            for n, q in base.items():
                pb[n].rotation_quaternion = q.slerp(pb[n].rotation_quaternion.copy(), w)

# ---- 걷기: 제자리 클립, 디딘 발은 정확히 3m/s 로 뒤로 간다 -----------------------
SPEED, CYCLE, DUTY = 3.0, 1.00, .56
FOOT = {"R": V((-.46, .06, .24)), "L": V((.46, .06, .24))}
reset(); sword_arm("carry", G4[0], G4[1], (0, -1, .10)); update()
ARM_BASE = {p.name: p.rotation_quaternion.copy() for p in pb if p.name in ("R_upper_arm", "R_forearm", "R_hand")}

def walk(t):
    reset()
    ph = t / CYCLE
    def beat(lag, n=1): return math.cos(math.tau * n * (ph - lag))    # ph 0 에서 오른발이 앞에 닿는다
    # 디딘 발 쪽으로 무게가 실리고, 닿은 직후 가장 낮게 가라앉는다
    move("pelvis", (-.13 * math.sin(math.tau * (ph - .03)), -.05, -.215 - .085 * beat(.08, 2)))
    # 골반과 가슴은 반대로 비틀리고, 가슴은 조금 늦게 따라온다
    hip, shoulder = 10 * beat(0), -15 * beat(.07)
    torso(hip, (shoulder - hip) * .45, (shoulder - hip) * .55, -shoulder * .85, 7 + 6 * beat(.15, 2))
    roll = math.sin(math.tau * (ph - .05))
    turn("pelvis", "Y", 5 * roll); turn("spine", "Y", -6 * roll); turn("chest", "Y", -6 * roll); turn("head", "Y", 5 * roll)
    turn("head", "X", 4 * beat(.24, 2))
    turn("R_clavicle", "Y", 7 * beat(.20, 2)); turn("L_clavicle", "Y", -7 * beat(.20, 2))
    for S, off in (("R", 0.0), ("L", .5)):
        u = (ph + off) % 1
        travel = SPEED * CYCLE * DUTY
        if u < DUTY:        # 디딤
            y = -travel / 2 + travel * u / DUTY; z = 0; pitch = 0
        else:               # 옮김
            s = (u - DUTY) / (1 - DUTY)
            y = travel / 2 - travel * (s * s * (3 - 2 * s)); z = .42 * math.sin(math.pi * s); pitch = 28 * math.sin(math.pi * s) * (1 - 1.4 * s)
        rest = arm.bones[f"{S}_foot_ik"].head_local
        target = FOOT[S] + V((0, y, z))
        move(f"{S}_foot_ik", target - rest); turn(f"{S}_foot_ik", "X", pitch)
    for n, q in ARM_BASE.items():
        pb[n].rotation_quaternion = q.copy()
    # 빈 팔은 다리와 엇갈려 크게 젓고, 검을 든 팔은 무게 때문에 늦게 출렁인다
    turn("L_upper_arm", "X", -26 * beat(.08)); turn("L_forearm", "X", -18 * max(0.0, beat(.14)))
    turn("L_upper_arm", "Y", -6 * beat(.20, 2))
    turn("R_upper_arm", "X", 6 * beat(.12) - 6 * beat(.15, 2)); turn("R_forearm", "X", 4 * beat(.24, 2))
    for prefix, count, k in SOFT:
        for i in range(1, count + 1):
            turn(f"{prefix}_{i}", "Z", 13 * k * math.sin(math.tau * ph - i * .9))
            turn(f"{prefix}_{i}", "X", 6 * math.sin(math.tau * 2 * ph - i * .8))
    turn("sash_1", "X", -16)
    lay_on_floor()

combo, idle, wave, leap = Clip(COMBO), Clip(IDLE), Clip(WAVE), Plunge(LEAP)
fall = Collapse(FALL)
print("WRIST extra bend", BEND)

FPS = 60
sc.render.fps = FPS
rig.animation_data_create()
def bake(name, length, apply):
    action = bpy.data.actions.new(name); rig.animation_data.action = action
    previous = {}
    for f in range(int(round(length * FPS)) + 1):
        apply(f / FPS)
        for p in pb:
            q = p.rotation_quaternion.copy()
            if p.name in previous and q.dot(previous[p.name]) < 0:
                q.negate()
            previous[p.name] = q; p.rotation_quaternion = q
            p.keyframe_insert("rotation_quaternion", frame=f); p.keyframe_insert("location", frame=f)
    action.use_fake_user = True
    rig.animation_data.action = None
    return action

ACTIONS = {
    "Knight_Idle": (bake("Knight_Idle", idle.end, lambda t: idle.apply(t, True)), idle.end),
    "Knight_Walk": (bake("Knight_Walk", CYCLE, walk), CYCLE),
    "Knight_Combo": (bake("Knight_Combo", combo.end, combo.apply), combo.end),
    "Knight_Wave": (bake("Knight_Wave", wave.end, wave.apply), wave.end),
    "Knight_Leap": (bake("Knight_Leap", leap.end, leap.apply), leap.end),
    "Knight_Fall": (bake("Knight_Fall", fall.end, fall.apply), fall.end),
}

# ---- 수치 점검 --------------------------------------------------------------
deform(True)
def use(name):
    reset(); rig.animation_data.action = ACTIONS[name][0]
    if hasattr(rig.animation_data, "action_slot") and rig.animation_data.action_slot is None:
        rig.animation_data.action_slot = ACTIONS[name][0].slots[0]
def sword_points():
    e = bpy.data.objects["Knight_Sword"].evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh()
    pts = [v.co.copy() for v in me.vertices]; e.to_mesh_clear()
    return pts
for name, (_, length) in ACTIONS.items():
    use(name)
    low, gap, where = 9, 0, None
    for f in range(0, int(round(length * FPS)) + 1, 2):
        sc.frame_set(f)
        z = min(p.z for p in sword_points())
        if z < low:
            low, where = z, round(f / FPS, 2)
        for S in "RL":
            gap = max(gap, (pb[f"{S}_shin"].tail - pb[f"{S}_foot_ik"].head).length)
    print("CHECK", name, "sword_low", round(low, 2), "at", where, "ik_gap", round(gap, 3))
use("Knight_Combo")
for tag, t in (("HIT1", HIT1), ("HIT2", HIT2), ("HIT3", HIT3)):
    sc.frame_set(int(round(t * FPS)))
    tip = max(sword_points(), key=lambda p: math.hypot(p.x, p.y))
    print("AT", tag, "reach", round(math.hypot(tip.x, tip.y), 2), "heading", round(math.degrees(math.atan2(tip.x, -tip.y))), "tipz", round(tip.z, 2))
for name, t in (("Knight_Wave", WHIT), ("Knight_Leap", LAND), ("Knight_Leap", 2.62)):
    use(name); sc.frame_set(int(round(t * FPS)))
    tip = min(sword_points(), key=lambda p: p.y)
    print("AT", name, t, "tip y", round(tip.y, 2), "z", round(tip.z, 2))
use("Knight_Leap"); off, short_ = 0, 0
for f in range(int(.30 * FPS), int(2.96 * FPS) + 1):
    sc.frame_set(f)
    want = pb["R_hand"].head - blade() * LEFT_ON_HILT
    off = max(off, (pb["L_hand"].head - want).length)
print("LEFTHAND max off hilt", round(off, 3))
for t in (0, .08, .15, .22, .30, .55, .88, 1.16, 1.30, 2.0, 2.45, 2.62, 2.75, 2.85, 2.96, 3.05, 3.12, 3.20, 3.30):
    sc.frame_set(int(round(t * FPS)))
    tip = pb["R_hand"].head + blade() * ((max(sword_points(), key=lambda p: (p - pb["R_hand"].head).length) - pb["R_hand"].head).length)
    print("TIP", t, "z", round(min(p.z for p in sword_points()), 2), "dir", [round(x, 2) for x in blade()], "hand", [round(x, 2) for x in pb["R_hand"].head])
use("Knight_Fall")
print("FALLMIN before stake", min((round(min(p.z for p in (sc.frame_set(f), sword_points())[1]), 2), round(f / FPS, 2)) for f in range(0, int(SWING * FPS))))
for t in (0, .38, .82, 1.18, 1.40, 1.57, 1.68, HELD, STAKE, 2.28, 2.45, 2.70, 2.85, FEND):
    sc.frame_set(int(round(t * FPS)))
    body = bpy.data.objects["Knight_Body"].evaluated_get(bpy.context.evaluated_depsgraph_get()); me = body.to_mesh()
    floor_ = min(v.co.z for v in me.vertices); body.to_mesh_clear()
    tip = min(sword_points(), key=lambda p: p.z)
    print("FALL", t, "body_low", round(floor_, 2), "kneeR", round(pb["R_shin"].head.z, 2), "kneeL", round(pb["L_shin"].head.z, 2),
          "tip", [round(x, 2) for x in tip], "Rgrip_err", round((pb["R_hand"].head - PLANT).length, 2) if t >= STAKE else "-",
          "head", round(pb["head"].tail.z, 2))
use("Knight_Idle"); sc.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=D + "knight_anim.blend")
if CHECK:
    print("ok"); sys.exit(0)

# ---- 미리보기 ----------------------------------------------------------------
def flat(name, pts, color, z):
    bm = bmesh.new(); bm.faces.new([bm.verts.new((x, y, z)) for x, y in pts])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*color, 1)
    o_ = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o_.inputs[0]); me.materials.append(m)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
floor = flat("Floor", [(-40, -40), (40, -40), (40, 40), (-40, 40)], (.20, .17, .16), -.02)
stripes = [flat(f"Stripe{i}", [(-3, i - .06), (3, i - .06), (3, i + .06), (-3, i + .06)], (.30, .26, .24), -.012) for i in range(-8, 9)]
def sector(radius, angle=120):
    arc = [(radius * math.sin(a), -radius * math.cos(a)) for a in (math.radians(-angle / 2 + angle * i / 30) for i in range(31))]
    return [(0, 0)] + arc
AREAS = []
for tag, radius, start, hit in (("A", 4.5, 0, HIT1), ("B", 4.5, HIT1, HIT2), ("C", 5.5, HIT2, HIT3)):
    AREAS.append((flat("TB" + tag, sector(radius), (.36, .16, .13), .0), flat("TF" + tag, sector(radius), (.55, .05, .03), .008), start, hit))
strip = [flat("TBW", [(-1.5, 0), (1.5, 0), (1.5, -30), (-1.5, -30)], (.36, .16, .13), .0),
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
VIEW = {"Combo": ((0, -1.5, 1.5), 10.5, (520, 440)), "Wave": ((0, -2.4, 1.5), 11.5, (520, 440)), "Leap": ((0, .6, 3.0), 15.0, (560, 480)),
        "Fall": ((0, -.7, 1.7), 7.0, (520, 480))}
mark = flat("MARK", [(.3 * math.sin(math.tau * i / 24), -1.55 + .3 * math.cos(math.tau * i / 24)) for i in range(24)], (.55, .05, .03), .004)
cam = sc.camera; cam.data.type = "ORTHO"
sc.eevee.taa_render_samples = 8; sc.eevee.use_raytracing = False; sc.render.film_transparent = False
def shot(path, d, target, scale, size):
    d = V(d).normalized(); sc.render.resolution_x, sc.render.resolution_y = size
    cam.data.ortho_scale = scale; cam.location = V(target) + d * 25; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
F = D + "anim_frames/"; os.makedirs(F, exist_ok=True)
for name, (_, length) in ACTIONS.items():
    use(name); short = name.split("_")[1]
    if ONLY and short.lower() not in ONLY:
        continue
    total = int(round(length * FPS))
    once = short in ("Combo", "Wave", "Leap", "Fall")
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
        elif short == "Fall":
            rig.location = (0, 1.2 * (1 - min(t / (.4 * FEND), 1)), 0)
        else:
            rig.location = (0, 0, 0)
        mark.hide_render = short != "Fall"
        for i, st in enumerate(stripes):
            st.hide_render = short != "Walk"; st.location.y = (SPEED * t) % 1.0
        shot(F + f"{short}_a{n:03d}.png", (-.50, -1, .42), target, scale, size)
        shot(F + f"{short}_b{n:03d}.png", (-1, 0, .10), (target[0], target[1] - (.1 if once else 0), target[2] + (0 if short == "Leap" else .1 if once else 0)), scale, size)
    print("FRAMES", short, n + 1)
print("ok")
