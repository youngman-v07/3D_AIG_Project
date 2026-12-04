# 검은 늑대 "검 물고 연속 베기" 클립: 베기(0.60초) → 되베기(1.25초) → 회전 베기(2.25초) → 빈틈 1.8초
# 실행: blender --background --factory-startup --python wolf_anim_slash.py [-- check]
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix, Quaternion

D = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
bpy.ops.wm.open_mainfile(filepath=D + "wolf_rig.blend")
sc = bpy.context.scene
rig = bpy.data.objects["ARM_Wolf"]; arm = rig.data
sword = bpy.data.objects["KB_Sword"]
CHECK = "check" in sys.argv

base = open(D + "wolf_rig.py", encoding="utf-8").read()
exec(base[base.index("# ---- 자세"):base.index("POSES = {")])

# ---- 추가 자세 -------------------------------------------------------------
def p_backwind():   # 휘두른 쪽에서 더 감아 되베기를 예고한다
    move("pelvis", (-.14, -.16, -.32)); turn("pelvis", "Z", -32)
    yaw((("spine", -16), ("chest", -22), ("neck_01", -26), ("neck_02", -24), ("head", -20)))
    turn("neck_01", "X", 6); turn("head", "Y", 5)
    turn("tail_01", "Z", 6); turn("tail_02", "Z", -8); turn("tail_01", "X", 8)
    move("R_front_ik", (-.15, .30, 0)); move("L_front_ik", (-.80, -.30, 0))
    turn("L_front_ik", "Z", -30); turn("R_front_ik", "Z", -30)

def p_backstrike():  # 아래에서 앞을 가르며 되돌아온다
    move("pelvis", (-.03, -.40, -.28)); turn("pelvis", "Z", -9)
    yaw((("spine", -7), ("chest", -10), ("neck_01", -13), ("neck_02", -13), ("head", -11)))
    turn("chest", "X", 5); turn("neck_01", "X", 6)
    turn("head", "Y", 1)
    turn("tail_01", "Z", -16); turn("tail_02", "Z", -20); turn("tail_01", "X", -10)
    move("L_front_ik", (-.25, -.45, 0)); move("R_front_ik", (-.10, .05, 0))
    turn("L_front_ik", "Z", -10); turn("R_front_ik", "Z", -10)

def p_coil():       # 회전 베기 예고: 가장 깊게 웅크려 감는다
    move("pelvis", (-.12, .30, -.46)); turn("pelvis", "Z", 12)
    yaw((("spine", 11), ("chest", 16), ("neck_01", 18), ("neck_02", 15), ("head", 11)))
    turn("chest", "X", 8); turn("neck_01", "X", 12); turn("head", "X", -9)
    turn("head", "Y", -10)
    turn("tail_01", "Z", -26); turn("tail_02", "Z", -24); turn("tail_01", "X", 24); turn("tail_02", "X", 12)
    move("L_front_ik", (.34, .06, 0)); move("R_front_ik", (-.08, -.36, 0))
    move("L_hind_ik", (.16, .10, 0)); move("R_hind_ik", (-.12, -.08, 0))

def p_spin():       # 도는 동안 칼날을 옆으로 낮게 뻗는다
    move("pelvis", (0, -.16, -.34))
    yaw((("spine", -3), ("chest", -5), ("neck_01", -7), ("neck_02", -7), ("head", -5)))
    turn("neck_01", "X", 4); turn("head", "Y", 2)
    turn("tail_01", "Z", 30); turn("tail_02", "Z", 30); turn("tail_03", "Z", 22)
    move("L_front_ik", (.20, -.18, 0)); move("R_front_ik", (-.20, -.18, 0))
    move("L_hind_ik", (.10, .06, 0)); move("R_hind_ik", (-.10, .06, 0))

def p_spent():      # 빈틈: 칼끝을 바닥에 늘어뜨리고 숨을 몰아쉰다
    move("pelvis", (0, -.12, -.30))
    yaw((("neck_01", -4), ("neck_02", -4), ("head", -4)))
    turn("chest", "X", 4); turn("neck_01", "X", 15); turn("neck_02", "X", 8); turn("head", "X", -6)
    turn("head", "Y", 1)
    turn("tail_01", "X", -20); turn("tail_02", "X", -12)
    move("L_front_ik", (.22, -.20, 0)); move("R_front_ik", (-.18, .04, 0))

def p_pant():       # 숨을 들이쉰 높이
    p_spent()
    move("pelvis", (0, 0, .05)); turn("chest", "X", -3); turn("neck_01", "X", -4); turn("jaw", "X", 3)

def capture(pose):
    reset(); pose()
    return {pb.name: (pb.rotation_quaternion.copy(), pb.location.copy()) for pb in rig.pose.bones}

linear = lambda u: u
smooth = lambda u: u * u * (3 - 2 * u)
snap = lambda u: u * u                      # 타격: 점점 빨라지며 닿는다
out = lambda u: 1 - (1 - u) * (1 - u)       # 휘두른 뒤: 빠르게 나갔다가 멈춘다
settle = lambda u: 1 - (1 - u) ** 3

HIT1, HIT2, HIT3, SPIN, END = .60, 1.25, 2.25, .25, 4.30
KEYS = [  # (시각, 자세, 그 시각에 도착할 때의 완급)
    (0.00, p_idle, linear),
    (0.38, p_windup, settle), (0.53, p_windup, linear),
    (HIT1 + .01, p_strike, snap), (0.74, p_follow, out),
    (1.02, p_backwind, smooth), (1.18, p_backwind, linear),
    (HIT2 + .01, p_backstrike, snap), (1.40, p_windup, out),
    (1.95, p_coil, smooth), (2.20, p_coil, linear),
    (HIT3 + .05, p_spin, snap), (HIT3 + SPIN, p_spin, linear),
    (2.85, p_spent, out), (3.20, p_pant, smooth), (3.50, p_spent, smooth), (3.80, p_pant, smooth),
    (END, p_idle, smooth),
]
STATES = [capture(p) for _, p, _ in KEYS]
# 몸통이 먼저 풀리고 꼬리가 늦게 따라온다 (양수 = 앞서 감)
LEAD = {"pelvis": .035, "spine": .025, "chest": .015, "neck_01": .008, "tail_01": -.06, "tail_02": -.11, "tail_03": -.16}

def sample(name, t):
    t = min(max(t, 0), END)
    for i in range(1, len(KEYS)):
        if t <= KEYS[i][0]:
            break
    t0, t1 = KEYS[i - 1][0], KEYS[i][0]
    u = KEYS[i][2]((t - t0) / (t1 - t0))
    (q0, l0), (q1, l1) = STATES[i - 1][name], STATES[i][name]
    q = q0.slerp(q1, u); l = l0.lerp(l1, u)
    return q, l, u, (l1 - l0)

def apply(t):
    for pb in rig.pose.bones:
        q, l, u, d = sample(pb.name, t + LEAD.get(pb.name, 0))
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = q; pb.location = l
        if pb.name.endswith("_ik"):         # 크게 옮기는 발은 들어서 옮겨야 미끄러져 보이지 않는다
            world = arm.bones[pb.name].matrix_local.to_3x3() @ d
            lift = .24 * min(1.0, Vector((world.x, world.y)).length / .45) * math.sin(math.pi * u)
            pb.location = l + arm.bones[pb.name].matrix_local.to_3x3().inverted() @ Vector((0, 0, lift))
    if HIT3 - .02 <= t:
        u = min(1.0, (t - (HIT3 - .02)) / SPIN)
        turn("root", "Z", -360 * smooth(u))
        move("root", (0, 0, .22 * math.sin(math.pi * u)))

FPS = 60
frames = int(round(END * FPS))
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 0, frames
rig.animation_data_clear()
action = bpy.data.actions.new("Wolf_SlashCombo")
rig.animation_data_create(); rig.animation_data.action = action
previous = {}
for f in range(frames + 1):
    apply(f / FPS)
    for pb in rig.pose.bones:
        q = pb.rotation_quaternion.copy()
        if pb.name in previous and q.dot(previous[pb.name]) < 0:
            q.negate()
        previous[pb.name] = q; pb.rotation_quaternion = q
        pb.keyframe_insert("rotation_quaternion", frame=f)
        pb.keyframe_insert("location", frame=f)
action.use_fake_user = True

# ---- 수치 점검 --------------------------------------------------------------
def measure(f):
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    e = sword.evaluated_get(dg); me = e.to_mesh()
    pts = [e.matrix_world @ v.co for v in me.vertices]
    e.to_mesh_clear()
    tip = max(pts, key=lambda p: math.hypot(p.x, p.y))
    low = min(p.z for p in pts)
    return low, math.hypot(tip.x, tip.y), math.degrees(math.atan2(tip.x, -tip.y)), tip.z

worst = min(range(frames + 1), key=lambda f: measure(f)[0])
print("LOWEST frame", worst, "t", round(worst / FPS, 2), "z", round(measure(worst)[0], 2))
for name, t in (("HIT1", HIT1), ("HIT2", HIT2), ("HIT3", HIT3), ("SPENT", 2.9)):
    low, reach, head, z = measure(int(round(t * FPS)))
    print("AT", name, "low", round(low, 2), "reach", round(reach, 2), "heading", round(head), "tipz", round(z, 2))
gap = 0
for f in range(frames + 1):
    sc.frame_set(f)
    for kind in ("front", "hind"):
        for S in "LR":
            g = (rig.pose.bones[f"{S}_{kind}_lower"].tail - rig.pose.bones[f"{S}_{kind}_ik"].head).length
            gap = max(gap, g)
print("IKGAP max", round(gap, 3))
sc.frame_set(0)
bpy.ops.wm.save_as_mainfile(filepath=D + "wolf_anim.blend")
if CHECK:
    print("ok"); sys.exit(0)

# ---- 미리보기: 바닥 예고와 함께 ----------------------------------------------
def flat(name, pts, color, z):
    bm = bmesh.new(); bm.faces.new([bm.verts.new((x, y, z)) for x, y in pts])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new(name); m.diffuse_color = (*color, 1); me.materials.append(m)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.hide_render = True
    return o

def sector(radius, angle):
    n = 40
    arc = [(radius * math.sin(a), -radius * math.cos(a)) for a in (math.radians(-angle / 2 + angle * i / n) for i in range(n + 1))]
    return ([(0, 0)] if angle < 360 else []) + (arc if angle < 360 else arc[:-1])

AREAS = []
for tag, radius, angle, start, hit in (("A", 7.5, 140, 0.0, HIT1), ("B", 7.5, 140, HIT1 + .15, HIT2), ("C", 6.5, 360, HIT2, HIT3)):
    back = flat("TeleBack" + tag, sector(radius, angle), (.62, .36, .30), .004 if tag != "C" else .003)
    fill = flat("TeleFill" + tag, sector(radius, angle), (.80, .10, .06), .008)
    AREAS.append((back, fill, start, hit))

cam = sc.camera; cam_data = cam.data
def shot(path, direction, target, scale, size):
    sc.render.resolution_x, sc.render.resolution_y = size
    d = Vector(direction).normalized()
    cam.location = Vector(target) + d * 30
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam_data.ortho_scale = scale
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)

FRAMES = D + "anim_frames/"
os.makedirs(FRAMES, exist_ok=True)
floor = bpy.data.objects["Floor"]; floor.hide_render = False
sc.display.shading.show_shadows = False
for n, f in enumerate(range(0, frames + 1, 2)):
    sc.frame_set(f); t = f / FPS
    for back, fill, start, hit in AREAS:
        on = start <= t < hit + .10
        back.hide_render = fill.hide_render = not on
        k = min(1.0, max(0.02, (t - start) / (hit - start)))
        fill.scale = (k, k, 1)
    shot(FRAMES + f"a{n:03d}.png", (-.45, -1, .62), (.0, -1.4, 1.2), 13.5, (640, 480))
    shot(FRAMES + f"b{n:03d}.png", (0, -.001, 1), (0, -.4, 0), 15.0, (480, 480))
print("ok")
