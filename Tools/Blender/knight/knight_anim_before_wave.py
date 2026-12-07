# 흑기사 동작: 대기(G4) / 걷기(3m/s) / 연속 베기(0.8 → 1.5 → 2.7초 타격, 빈틈 1.8초, KnightComboPattern 시간)
# 실행: blender --background --factory-startup --python knight_anim.py [-- check | walk]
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
LEAD = {"pelvis": .035, "spine": .025, "chest": .012}
SOFT = (("tail", 4, .55), ("scarf_a", 4, .45), ("scarf_b", 4, .55), ("coat_back", 2, .40), ("coat_side", 2, .30), ("sash", 2, .30))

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

combo, idle = Clip(COMBO), Clip(IDLE)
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
cam = sc.camera; cam.data.type = "ORTHO"
sc.eevee.taa_render_samples = 8; sc.eevee.use_raytracing = False; sc.render.film_transparent = False
def shot(path, d, target, scale, size):
    d = V(d).normalized(); sc.render.resolution_x, sc.render.resolution_y = size
    cam.data.ortho_scale = scale; cam.location = V(target) + d * 25; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)
F = D + "anim_frames/"; os.makedirs(F, exist_ok=True)
for name, (_, length) in ACTIONS.items():
    use(name); short = name.split("_")[1]
    if "walk" in sys.argv and short != "Walk":
        continue
    total = int(round(length * FPS))
    for n, f in enumerate(range(0, total + (1 if short == "Combo" else 0), 3)):
        sc.frame_set(f); t = f / FPS
        for back, fill, start, hit in AREAS:
            on = short == "Combo" and start <= t < hit + .08
            back.hide_render = fill.hide_render = not on
            k = min(1.0, max(.02, (t - start) / (hit - start))); fill.scale = (k, k, 1)
        for i, s in enumerate(stripes):
            s.hide_render = short != "Walk"; s.location.y = (SPEED * t) % 1.0
        wide = short == "Combo"
        shot(F + f"{short}_a{n:03d}.png", (-.50, -1, .42), (0, -1.5 if wide else 0, 1.5 if wide else 1.9), 10.5 if wide else 6.4, (520, 440) if wide else (420, 480))
        shot(F + f"{short}_b{n:03d}.png", (-1, 0, .10), (0, -1.6 if wide else 0, 1.8 if wide else 1.9), 10.5 if wide else 6.4, (520, 440) if wide else (420, 480))
    print("FRAMES", short, n + 1)
print("ok")
