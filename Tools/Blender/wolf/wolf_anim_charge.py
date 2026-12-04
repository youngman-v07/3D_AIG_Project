# 검은 늑대 "3연속 돌진" 클립: 예고 0.9 / 방향 전환 예고 0.6 / 질주 반복 / 미끄러짐 0.3 + 빈틈 2.5
# 실행: blender --background --factory-startup --python wolf_anim_charge.py [-- check]   (wolf_anim_slash.py 다음)
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Quaternion

D = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
bpy.ops.wm.open_mainfile(filepath=D + "wolf_anim.blend")
sc = bpy.context.scene
rig = bpy.data.objects["ARM_Wolf"]; arm = rig.data
sword = bpy.data.objects["KB_Sword"]
CHECK = "check" in sys.argv

base = open(D + "wolf_rig.py", encoding="utf-8").read()
exec(base[base.index("# ---- 자세"):base.index("POSES = {")])
slash = open(D + "wolf_anim_slash.py", encoding="utf-8").read()
exec(slash[slash.index("# ---- 추가 자세"):slash.index("linear = lambda")])

FPS = 60
CYCLE = 0.40
WINDUP, TURN, SLIDE, RECOVER = 0.9, 0.6, 0.3, 2.5
smooth = lambda u: u * u * (3 - 2 * u)
out = lambda u: 1 - (1 - u) * (1 - u)
clamp = lambda u: max(0.0, min(1.0, u))

# ---- 자세 ------------------------------------------------------------------
def carry(k=1.0):       # 달릴 때는 칼날을 왼쪽 뒤 위로 젖힌다: 옆으로 뻗으면 돌진 띠(폭 4m)보다 훨씬 넓어 보인다
    yaw((("chest", 4 * k), ("neck_01", 13 * k), ("neck_02", 15 * k), ("head", 16 * k)))
    turn("head", "Y", -62 * k)

def paw(name, phase, stance, front_y, back_y, lift, curl):
    p = phase % 1.0
    if p < stance:                  # 딛는 동안은 바닥에서 뒤로 밀린다
        u = p / stance
        move(name, (0, front_y + (back_y - front_y) * u, 0))
    else:                           # 들어서 앞으로 가져온다
        u = (p - stance) / (1 - stance)
        move(name, (0, back_y + (front_y - back_y) * smooth(u), lift * math.sin(math.pi * u) ** .8))
        turn(name, "X", curl * math.sin(math.pi * u) * (1 - u) * 1.8 - 14 * u * math.sin(math.pi * u))

def p_gallop(f):        # f: 한 걸음 주기 0~1. 뒷발 둘 → 뻗어서 뜸 → 앞발 둘 → 모아서 뜸
    g = math.cos(math.tau * (f - .94))          # 1 = 몸을 모음, -1 = 쭉 뻗음
    move("pelvis", (0, -.05, -.20 + .15 * g))
    turn("pelvis", "X", -9 * g); turn("chest", "X", 15 * g + 3); turn("neck_01", "X", -4 * g + 8); turn("head", "X", -5 * g - 4)
    carry()
    paw("L_hind_ik", f, .30, -.78, .62, .62, 45)
    paw("R_hind_ik", f - .10, .30, -.78, .62, .62, 45)
    paw("R_front_ik", f - .45, .28, -.72, .58, .70, 62)
    paw("L_front_ik", f - .55, .28, -.72, .58, .70, 62)
    w = math.sin(math.tau * (f - .2))
    turn("tail_01", "X", -6 + 12 * g); turn("tail_02", "X", 9 * w); turn("tail_03", "X", 12 * math.sin(math.tau * (f - .38)))
    turn("tail_01", "Z", -6)

def p_crouch():         # 돌진 예고: 몸을 뒤로 당겨 웅크리고 칼을 젖힌다
    move("pelvis", (0, .34, -.46))      # 더 낮추면 아래로 간 손잡이 끝이 바닥에 박힌다
    turn("pelvis", "X", 5); turn("chest", "X", 6); turn("neck_01", "X", 3); turn("head", "X", -10)
    carry()
    move("L_front_ik", (.20, -.34, 0)); move("R_front_ik", (-.20, -.20, 0))
    move("L_hind_ik", (.18, -.14, 0)); move("R_hind_ik", (-.18, .10, 0))
    turn("tail_01", "X", 22); turn("tail_02", "X", 12)

def p_plant():          # 돌진 끝에서 새 방향으로 발을 박아 멈춘다
    move("pelvis", (-.08, .22, -.40)); turn("pelvis", "Z", -14); turn("pelvis", "X", -6)
    yaw((("spine", 5), ("chest", 6)))
    turn("neck_01", "X", 5)
    carry(.7)
    move("L_front_ik", (.10, -.62, 0)); move("R_front_ik", (-.26, -.40, 0))
    move("L_hind_ik", (.40, -.42, 0)); move("R_hind_ik", (.12, -.20, 0))
    turn("tail_01", "Z", 28); turn("tail_02", "Z", 22); turn("tail_01", "X", 12)

def p_skid():           # 마지막: 앞발로 버티며 몸이 돌아가고 칼이 앞으로 쏠린다
    move("pelvis", (.06, .30, -.55)); turn("pelvis", "Z", 20); turn("pelvis", "X", -11)
    yaw((("spine", -4), ("chest", -8), ("neck_01", -9), ("neck_02", -8), ("head", -6)))
    turn("chest", "X", 8); turn("neck_01", "X", 7); turn("head", "Y", -4)
    move("L_front_ik", (-.12, -.66, 0)); move("R_front_ik", (-.36, -.52, 0))
    move("L_hind_ik", (-.34, -.50, 0)); move("R_hind_ik", (-.50, -.16, 0))
    turn("tail_01", "Z", -26); turn("tail_02", "Z", -24); turn("tail_01", "X", 18)

def state(pose, *a):
    reset(); pose(*a)
    return {pb.name: (pb.rotation_quaternion.copy(), pb.location.copy()) for pb in rig.pose.bones}

def blend(a, b, u, hop=0.0):
    out_ = {}
    for n, (q0, l0) in a.items():
        q1, l1 = b[n]
        l = l0.lerp(l1, u)
        if hop and n.endswith("_ik"):
            m = arm.bones[n].matrix_local.to_3x3()
            d = m @ (l1 - l0)
            l = l + m.inverted() @ Vector((0, 0, hop * min(1.0, Vector((d.x, d.y)).length / .5) * math.sin(math.pi * u)))
        out_[n] = (q0.slerp(q1, u), l)
    return out_

def put(s):
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion, pb.location = s[pb.name]

def seq(keys, t):       # keys: (시각, 상태, 완급, 발 들기)
    for i in range(1, len(keys)):
        if t <= keys[i][0]:
            break
    t0, s0 = keys[i - 1][:2]
    t1, s1, ease, hop = keys[i]
    return blend(s0, s1, ease(clamp((t - t0) / (t1 - t0))), hop)

IDLE, CROUCH_, PLANT, SKID = state(p_idle), state(p_crouch), state(p_plant), state(p_skid)
SPENT, PANT, GO = state(p_spent), state(p_pant), state(p_gallop, 0.0)
GALLOP_END = state(p_gallop, 0.55)      # 질주가 끝나는 순간의 대표 자세
tremble = blend(CROUCH_, IDLE, .04)

K_WIND = [(0, IDLE, None, 0), (.46, CROUCH_, out, .22), (.60, tremble, smooth, 0), (.74, CROUCH_, smooth, 0), (WINDUP, GO, lambda u: u * u, .20)]
K_TURN = [(0, GALLOP_END, None, 0), (.16, PLANT, out, .12), (.40, CROUCH_, smooth, .26), (.48, CROUCH_, smooth, 0), (TURN, GO, lambda u: u * u, .20)]
K_SKID = [(0, GALLOP_END, None, 0), (.12, SKID, out, .10), (SLIDE + .12, SKID, smooth, 0), (.95, SPENT, smooth, .20),
          (1.35, PANT, smooth, 0), (1.70, SPENT, smooth, 0), (2.05, PANT, smooth, 0), (2.35, SPENT, smooth, 0), (SLIDE + RECOVER, IDLE, smooth, .20)]

CLIPS = {
    "Wolf_ChargeWindup": (WINDUP, lambda t: put(seq(K_WIND, t))),
    "Wolf_ChargeTurn": (TURN, lambda t: put(seq(K_TURN, t))),
    "Wolf_Gallop": (CYCLE, lambda t: (reset(), p_gallop(t / CYCLE))),
    "Wolf_ChargeSkid": (SLIDE + RECOVER, lambda t: put(seq(K_SKID, t))),
}

def measure():
    dg = bpy.context.evaluated_depsgraph_get()
    e = sword.evaluated_get(dg); me = e.to_mesh()
    inv = rig.matrix_world.inverted()
    pts = [inv @ (e.matrix_world @ v.co) for v in me.vertices]
    e.to_mesh_clear()
    gap = max((rig.pose.bones[f"{S}_{k}_lower"].tail - rig.pose.bones[f"{S}_{k}_ik"].head).length for S in "LR" for k in ("front", "hind"))
    return min(p.z for p in pts), max(abs(p.x) for p in pts), gap

slash_action = bpy.data.actions["Wolf_SlashCombo"]
rig.animation_data_create()
for name, (length, fn) in CLIPS.items():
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
    stats = []
    for f in range(frames + 1):
        sc.frame_set(f); stats.append(measure())
    print("LOWAT", name, min(range(len(stats)), key=lambda f: stats[f][0]))
    print("CLIP", name, "frames", frames, "swordlow", round(min(s[0] for s in stats), 2), "swordside", round(max(s[1] for s in stats), 2),
          "ikgap", round(max(s[2] for s in stats), 3))
rig.animation_data.action = slash_action
sc.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=D + "wolf_anim.blend")
if CHECK:
    print("ok"); sys.exit(0)

# ---- 미리보기: 세 번 돌진을 이어 붙여 월드에서 움직인다 ----------------------
rig.animation_data_clear()
SPEED, DIST, SLIDE_DIST = 28.0, 15.0, 4.0
HEADINGS = (math.radians(70), math.radians(-105), math.radians(35))
segments, pos, t = [], Vector((-12, 4, 0)), 0.0
for i, a in enumerate(HEADINGS):
    d = Vector((math.sin(a), -math.cos(a), 0))
    lead = WINDUP if i == 0 else TURN
    segments.append(dict(kind="wind" if i == 0 else "turn", t0=t, t1=t + lead, a=a, p0=pos.copy(), d=d, n=i)); t += lead
    dash = DIST / SPEED
    segments.append(dict(kind="run", t0=t, t1=t + dash, a=a, p0=pos.copy(), d=d, n=i)); t += dash
    pos = pos + d * DIST
segments.append(dict(kind="skid", t0=t, t1=t + SLIDE + RECOVER, a=a, p0=pos.copy(), d=d, n=2))
TOTAL = segments[-1]["t1"]

def flat(name, pts, color, z):
    bm = bmesh.new(); bm.faces.new([bm.verts.new((x, y, z)) for x, y in pts])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new(name); m.diffuse_color = (*color, 1); me.materials.append(m)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    return o

def strip(name, p0, d, length, width, color, z):
    side = Vector((-d.y, d.x, 0)) * width / 2
    o = flat(name, [(v.x, v.y) for v in (-side, side, side + d * length, -side + d * length)], color, z)
    o.location = p0; o.hide_render = True
    return o

for i in range(-12, 13):        # 달리는 속도가 보이도록 바닥 눈금
    for horizontal in (True, False):
        c = i * 4.0
        pts = [(-50, c - .04), (50, c - .04), (50, c + .04), (-50, c + .04)] if horizontal else [(c - .04, -50), (c + .04, -50), (c + .04, 50), (c - .04, 50)]
        flat(f"Grid{i}{horizontal}", pts, (.58, .50, .44), .002 + .0005 * horizontal)
tele = []
for s in segments:
    if s["kind"] in ("wind", "turn"):
        back = strip(f"Back{s['n']}", s["p0"], s["d"], DIST, 4.0, (.62, .36, .30), .006)
        fill = strip(f"Fill{s['n']}", s["p0"], s["d"], DIST, 4.0, (.80, .10, .06), .009)
        tele.append((back, fill, s["t0"], s["t1"], s["t1"] + DIST / SPEED))

def pose_at(t):
    for s in segments:
        if t <= s["t1"]:
            break
    u = t - s["t0"]
    p = s["p0"].copy()
    if s["kind"] == "wind": put(seq(K_WIND, u)); label = "돌진 1 예고 0.9초"
    elif s["kind"] == "turn": put(seq(K_TURN, u)); label = f"돌진 {s['n'] + 1} 예고 0.6초"
    elif s["kind"] == "run":
        reset(); p_gallop((u / CYCLE) % 1.0)
        if u > s["t1"] - s["t0"] - .06:
            now = {pb.name: (pb.rotation_quaternion.copy(), pb.location.copy()) for pb in rig.pose.bones}
            put(blend(now, GALLOP_END, clamp((u - (s["t1"] - s["t0"] - .06)) / .06)))
        p += s["d"] * SPEED * u; label = f"돌진 {s['n'] + 1}"
    else:
        put(seq(K_SKID, u))
        k = clamp(u / SLIDE)
        p += s["d"] * SLIDE_DIST * (1 - (1 - k) ** 2); label = "미끄러짐" if u < SLIDE else "빈틈 2.5초"
    rig.location = p; rig.rotation_euler = (0, 0, s["a"])
    return p, label

cam = sc.camera; cam_data = cam.data
def shot(path, direction, target, scale, size):
    sc.render.resolution_x, sc.render.resolution_y = size
    d = Vector(direction).normalized()
    cam.location = Vector(target) + d * 40
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam_data.ortho_scale = scale
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)

FRAMES = D + "charge_frames/"
os.makedirs(FRAMES, exist_ok=True)
for f in os.listdir(FRAMES): os.remove(FRAMES + f)
floor = bpy.data.objects["Floor"]; floor.hide_render = False
sc.display.shading.show_shadows = False
cam_data.clip_end = 200
route = [s["p0"] for s in segments]
mid = Vector(((min(p.x for p in route) + max(p.x for p in route)) / 2, (min(p.y for p in route) + max(p.y for p in route)) / 2, 0))
span = max(max(p.x for p in route) - min(p.x for p in route), max(p.y for p in route) - min(p.y for p in route))
labels = []
for n in range(int(TOTAL * 30)):
    t = n / 30
    p, label = pose_at(t)
    for back, fill, t0, t1, end in tele:
        back.hide_render = fill.hide_render = not (t0 <= t < end)
        fill.scale = (1, 1, 1)
        k = clamp((t - t0) / (t1 - t0))
        co = fill.data.vertices
        side = [co[0].co.copy(), co[1].co.copy()]
        d = (co[2].co - co[1].co).normalized()
        co[2].co = side[1] + d * DIST * max(.01, k); co[3].co = side[0] + d * DIST * max(.01, k)
    bpy.context.view_layer.update()
    shot(FRAMES + f"a{n:03d}.png", (-.45, -1, .55), p + Vector((0, 0, 1.4)), 13.5, (640, 480))
    shot(FRAMES + f"b{n:03d}.png", (0, -.001, 1), mid, span + 16, (480, 480))
    labels.append(label)
open(FRAMES + "labels.txt", "w", encoding="utf-8").write("\n".join(labels))
print("ok", len(labels), round(TOTAL, 2))
