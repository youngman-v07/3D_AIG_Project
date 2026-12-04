# 남은 늑대 클립(초안): 검은 늑대 대기·달리기·그림자·도약·하울링·검 물기, 하얀 늑대 대기·달리기·돌진·덮치기·기절
# 실행: blender --background --factory-startup --python wolf_anim_more.py   (wolf_anim_charge.py 다음)
import bpy, bmesh, math, sys
from mathutils import Vector, Matrix, Quaternion

D = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
bpy.ops.wm.open_mainfile(filepath=D + "wolf_anim.blend")
sc = bpy.context.scene
rig = bpy.data.objects["ARM_Wolf"]; arm = rig.data
sword = bpy.data.objects["KB_Sword"]
body = bpy.data.objects["KB_Body"]; head = bpy.data.objects["KB_Head"]

base = open(D + "wolf_rig.py", encoding="utf-8").read()
exec(base[base.index("# ---- 자세"):base.index("POSES = {")])
slash = open(D + "wolf_anim_slash.py", encoding="utf-8").read()
exec(slash[slash.index("# ---- 추가 자세"):slash.index("linear = lambda")])
charge = open(D + "wolf_anim_charge.py", encoding="utf-8").read()
exec(charge[charge.index("FPS = 60"):charge.index("IDLE, CROUCH_, PLANT, SKID =")])

carry_sword = carry
linear = lambda u: u
settle = lambda u: 1 - (1 - u) ** 3
RUN_STRIDE, RUN_STANCE = 1.40, .30      # p_gallop 뒷발이 딛는 동안 밀리는 거리와 비율


def p_breath(f):
    s = math.sin(math.tau * f)
    move("pelvis", (0, 0, -.04 + .035 * s))
    turn("chest", "X", -1.6 * s); turn("neck_01", "X", -2.0 * s); turn("head", "X", 1.5 * s)
    turn("jaw", "X", 2.0 + 2.0 * s)
    turn("tail_01", "Z", 7 * math.sin(math.tau * (f - .15))); turn("tail_02", "Z", 9 * math.sin(math.tau * (f - .30)))


def p_pounce_ready():
    move("pelvis", (0, .24, -.32)); turn("pelvis", "X", -5); turn("chest", "X", 7); turn("neck_01", "X", 4); turn("head", "X", -12)
    carry(.6)
    move("L_front_ik", (.16, -.30, 0)); move("R_front_ik", (-.16, -.30, 0))
    move("L_hind_ik", (.14, -.18, 0)); move("R_hind_ik", (-.14, -.18, 0))
    turn("tail_01", "X", 20)


def p_launch():
    move("pelvis", (0, -.30, .10)); turn("pelvis", "X", -16); turn("chest", "X", -10); turn("neck_01", "X", 4)
    carry(.6)
    move("L_front_ik", (.05, -.55, .75)); move("R_front_ik", (-.05, -.45, .65)); turn("L_front_ik", "X", 25); turn("R_front_ik", "X", 25)
    move("L_hind_ik", (.05, .42, .10)); move("R_hind_ik", (-.05, .36, .10))
    turn("tail_01", "X", -8); turn("tail_02", "X", -10)


def p_air():
    move("pelvis", (0, -.18, .05)); turn("pelvis", "X", 4); turn("chest", "X", 8); turn("neck_01", "X", 10); turn("head", "X", -6)
    turn("jaw", "X", 14)
    carry(.6)
    move("L_front_ik", (.10, -.75, .55)); move("R_front_ik", (-.10, -.65, .50)); turn("L_front_ik", "X", -10); turn("R_front_ik", "X", -10)
    move("L_hind_ik", (.12, -.35, .70)); move("R_hind_ik", (-.12, -.28, .62))
    turn("tail_01", "X", 18); turn("tail_02", "X", 14)


def p_land():
    move("pelvis", (0, -.28, -.30)); turn("pelvis", "X", 5); turn("chest", "X", 6); turn("neck_01", "X", 6); turn("head", "X", -12)
    turn("jaw", "X", 8)
    carry(.6)
    move("L_front_ik", (.22, -.62, 0)); move("R_front_ik", (-.22, -.50, 0))
    move("L_hind_ik", (.18, -.20, 0)); move("R_hind_ik", (-.18, -.08, 0))
    turn("tail_01", "X", -14)


def p_howl():
    move("pelvis", (0, .20, -.38)); turn("pelvis", "X", -12)
    turn("chest", "X", -12); turn("neck_01", "X", -28); turn("neck_02", "X", -24); turn("head", "X", -22)
    turn("jaw", "X", 24)
    move("L_front_ik", (.08, -.24, 0)); move("R_front_ik", (-.08, -.24, 0))
    move("L_hind_ik", (.12, -.30, 0)); move("R_hind_ik", (-.12, -.30, 0))
    turn("tail_01", "X", -10); turn("tail_02", "X", -14)


def p_howl_breath():
    p_howl()
    turn("neck_01", "X", 3); turn("head", "X", 4); turn("jaw", "X", -7)


def p_gather():         # 하울링 전에 고개를 숙여 숨을 모은다
    move("pelvis", (0, .10, -.30)); turn("chest", "X", 8); turn("neck_01", "X", 16); turn("neck_02", "X", 8); turn("head", "X", -4)
    move("L_front_ik", (.16, -.22, 0)); move("R_front_ik", (-.16, -.22, 0))


def p_reach():          # 바닥에 꽂힌 검의 손잡이를 향해 고개를 내리고 입을 벌린다
    move("pelvis", (0, -.20, -.30)); turn("pelvis", "X", 4); turn("chest", "X", 10); turn("neck_01", "X", 12); turn("neck_02", "X", 4); turn("head", "X", -10)
    turn("jaw", "X", 26)
    move("L_front_ik", (.34, -.50, 0)); move("R_front_ik", (-.34, -.38, 0))


def p_bite():
    p_reach(); turn("jaw", "X", -26)


def p_wrench():         # 검을 뽑아 올리며 고개를 털어 든다
    move("pelvis", (0, .16, -.20)); turn("pelvis", "X", -6)
    turn("chest", "X", -8); turn("neck_01", "X", -16); turn("neck_02", "X", -10); turn("head", "X", -6); turn("head", "Y", -16)
    move("L_front_ik", (.14, -.26, 0)); move("R_front_ik", (-.14, -.20, 0))
    turn("tail_01", "X", 18)


def p_dizzy():
    move("pelvis", (.18, .06, -.42)); turn("pelvis", "Y", 12)
    turn("neck_01", "X", 18); turn("head", "X", 6); turn("head", "Y", 18); turn("jaw", "X", 12)
    move("L_front_ik", (.40, -.10, 0)); move("R_front_ik", (.05, -.30, 0))


def p_down():           # 옆으로 쓰러져 누운 자세
    turn("root", "Y", 78); move("root", (-.35, 0, .52))
    turn("neck_01", "Z", -8); turn("neck_01", "X", 10); turn("head", "X", 10); turn("jaw", "X", 14)
    turn("tail_01", "X", -22); turn("tail_02", "X", -12)
    move("L_front_ik", (-.10, -.45, .12)); move("R_front_ik", (.05, -.15, .05))
    move("L_hind_ik", (-.10, .25, .15)); move("R_hind_ik", (.05, -.10, .05))


def p_down_breath():
    p_down(); turn("chest", "X", -3); turn("jaw", "X", -6)


def p_sunk():           # 그림자 속으로 가라앉은 자세
    p_pounce_ready(); move("root", (0, 0, -3.6))


def p_rise():           # 바닥에서 솟구치며 칼을 올려 벤다
    move("root", (0, 0, .55))
    turn("pelvis", "X", -20); turn("chest", "X", -16); turn("neck_01", "X", -20); turn("head", "X", -10); turn("head", "Y", -30)
    turn("jaw", "X", 10)
    move("L_front_ik", (.10, -.40, .90)); move("R_front_ik", (-.10, -.30, .80)); move("L_hind_ik", (.05, .20, .10)); move("R_hind_ik", (-.05, .16, .10))
    turn("tail_01", "X", -14)


def timeline(keys, loop_from=None):     # keys: (시각, 자세함수, 완급, 발 들기)
    states = [(t, state(p), e, h) for t, p, e, h in keys]
    return lambda t: put(seq(states, t))


def run_clip(speed):
    cycle = RUN_STRIDE / (RUN_STANCE * speed)
    return cycle, lambda t: (reset(), p_gallop((t / cycle) % 1.0))


def pounce_clip():
    return 1.3, timeline([(0, p_idle, linear, 0), (.24, p_pounce_ready, out, .12), (.30, p_pounce_ready, linear, 0),
                          (.42, p_launch, settle, 0), (.62, p_air, smooth, 0), (.80, p_land, snap_, 0),
                          (.98, p_land, linear, 0), (1.30, p_idle, smooth, .18)])


snap_ = lambda u: u * u
RUN_BLADE_DROP = 24     # 추격할 때는 돌진보다 칼날을 이만큼(도) 눕힌다


def lowered(clip):
    length, fn = clip

    def pose(t):
        global carry
        before = carry
        carry = lambda k=1.0: (before(k), turn("head", "Y", RUN_BLADE_DROP * k))
        fn(t)
        carry = before

    return length, pose


def black_clips():
    return {
        "Wolf_Idle": (2.4, lambda t: (reset(), p_breath(t / 2.4))),
        "Wolf_Run": lowered(run_clip(6.0)),
        "Wolf_Leap": pounce_clip(),
        "Wolf_Sink": (.35, timeline([(0, p_idle, linear, 0), (.12, p_pounce_ready, out, .1), (.35, p_sunk, snap_, 0)])),
        "Wolf_Emerge": (1.8, timeline([(0, p_sunk, linear, 0), (.12, p_rise, out, 0), (.30, p_air, smooth, 0), (.52, p_land, snap_, 0),
                                       (.80, p_spent, out, 0), (1.10, p_pant, smooth, 0), (1.40, p_spent, smooth, 0), (1.80, p_idle, smooth, .18)])),
        "Wolf_Howl": (2.0, timeline([(0, p_idle, linear, 0), (.35, p_gather, smooth, .15), (.60, p_howl, out, .1), (.85, p_howl_breath, smooth, 0),
                                     (1.10, p_howl, smooth, 0), (1.45, p_howl_breath, smooth, 0), (2.00, p_idle, smooth, .15)])),
        "Wolf_TakeSword": (1.5, timeline([(0, p_idle, linear, 0), (.55, p_reach, smooth, .2), (.78, p_bite, snap_, 0), (.92, p_bite, linear, 0),
                                          (1.18, p_wrench, out, .12), (1.50, p_idle, smooth, .12)])),
    }


def white_clips():
    wind = timeline([(0, p_idle, linear, 0), (.46, p_crouch, out, .22), (.74, p_crouch, linear, 0), (.90, lambda: p_gallop(0.0), snap_, .2)])
    skid = timeline([(0, lambda: p_gallop(.55), linear, 0), (.14, p_skid, out, .1), (.34, p_skid, linear, 0), (.70, p_idle, smooth, .18)])
    return {
        "WhiteWolf_Idle": (2.4, lambda t: (reset(), p_breath(t / 2.4))),
        "WhiteWolf_Run": run_clip(7.0),
        "WhiteWolf_Windup": (.9, wind),
        "WhiteWolf_Gallop": (.4, lambda t: (reset(), p_gallop((t / .4) % 1.0))),
        "WhiteWolf_Skid": (.7, skid),
        "WhiteWolf_Pounce": pounce_clip(),
        "WhiteWolf_Stagger": (1.2, timeline([(0, p_idle, linear, 0), (.25, p_dizzy, out, .15), (.62, p_down, snap_, 0),
                                             (.90, p_down_breath, smooth, 0), (1.20, p_down, smooth, 0)])),
    }


def low_point():
    dg = bpy.context.evaluated_depsgraph_get()
    out_ = {}
    for o in (body, head, sword):
        e = o.evaluated_get(dg); me = e.to_mesh()
        out_[o.name] = min((e.matrix_world @ v.co).z for v in me.vertices); e.to_mesh_clear()
    return out_


def bake_clip(name, length, fn):
    old = bpy.data.actions.get(name)
    if old: bpy.data.actions.remove(old)
    action = bpy.data.actions.new(name); action.use_fake_user = True
    rig.animation_data.action = None
    frames = int(round(length * FPS))
    states = []
    for f in range(frames + 1):
        fn(f / FPS)
        states.append({pb.name: (pb.rotation_quaternion.copy(), pb.location.copy()) for pb in rig.pose.bones})
    rig.animation_data.action = action
    previous = {}
    for f, s in enumerate(states):
        for pb in rig.pose.bones:
            q = s[pb.name][0].copy()
            if pb.name in previous and q.dot(previous[pb.name]) < 0: q.negate()
            previous[pb.name] = q
            pb.rotation_quaternion, pb.location = q, s[pb.name][1]
            pb.keyframe_insert("rotation_quaternion", frame=f); pb.keyframe_insert("location", frame=f)
    lows = []
    for f in range(0, frames + 1, 3):
        sc.frame_set(f); lows.append(low_point())
    print("CLIP", name, round(length, 2), {k: round(min(l[k] for l in lows), 2) for k in lows[0]})
    rig.animation_data.action = None


rig.animation_data_create()
rig.animation_data.action = None
carry = carry_sword
for name, (length, fn) in black_clips().items():
    bake_clip(name, length, fn)
carry = lambda k=1.0: None          # 하얀 늑대는 검이 없으므로 칼날을 젖히는 목 비틀기를 뺀다
for name, (length, fn) in white_clips().items():
    bake_clip(name, length, fn)
carry = carry_sword
rig.animation_data.action = bpy.data.actions["Wolf_Idle"]
sc.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=D + "wolf_anim_all.blend")
print("ACTIONS", sorted(a.name for a in bpy.data.actions))
print("ok")
