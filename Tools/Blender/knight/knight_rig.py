# 확정 흑기사(S4 어깨 + H1 투구 + L2 허리 + P1 색)에 뼈대와 가중치를 넣고 극단 자세로 점검한다
# 실행: blender --background --factory-startup --python knight_rig.py
import bpy, bmesh, math, re
from mathutils import Vector, Matrix, Quaternion

D = r"D:/BossRaid_Arena/.superpowers/knight_new/"
bpy.ops.wm.open_mainfile(filepath=D + "concept_P1.blend")
sc = bpy.context.scene
V = Vector
meshes = [o for o in sc.objects if o.type == "MESH"]
for o in [o for o in sc.objects if o.type == "CAMERA"]:
    bpy.data.objects.remove(o)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
baked = {o: bpy.data.meshes.new_from_object(o.evaluated_get(dg)) for o in meshes}
for o, me in baked.items():
    me.transform(o.matrix_world); o.modifiers.clear(); o.data = me; o.parent = None; o.matrix_world = Matrix()
exec(open(D + "knight_fur.py", encoding="utf-8").read())
meshes = clump_fur(sc, meshes)      # 모피는 가닥 대신 덩어리 (K2)

# ---- 뼈대 (휴식 자세 = 낮게 벌린 전투 자세) ------------------------------------
LEG = {"R": (V((-.19, .06, 1.80)), V((-.52, -.34, 1.10)), V((-.64, -.30, .24))), "L": (V((.19, .08, 1.80)), V((.45, .14, 1.02)), V((.76, .52, .26)))}
ARM = {"R": (V((-.50, -.06, 2.68)), V((-.86, .16, 2.22)), V((-.98, -.20, 1.86))), "L": (V((.52, -.08, 2.68)), V((.90, -.20, 2.24)), V((.74, -.78, 2.22)))}
GRIPDIR = {"R": V((-.50, .58, -.45)).normalized(), "L": V((-.4, -.1, 1)).normalized()}
# 오른주먹 손가락이 바깥을 향해 있어 주먹과 검을 손잡이 축으로 반 바퀴 돌린다
flip = Matrix.Translation(ARM["R"][2]) @ Matrix.Rotation(math.pi, 4, GRIPDIR["R"]) @ Matrix.Translation(-ARM["R"][2])
for o in meshes:
    if o.name.startswith(("Fist-1", "Sword", "KB_")):
        o.data.transform(flip)
# 왼주먹은 오른손 모양이고 손가락이 손목 쪽을 향했다: 좌우를 뒤집고 마디를 팔뚝이 뻗는 앞쪽에 맞춘다
lh, g = ARM["L"][2], GRIPDIR["L"]
back = V((.7, -.6, .2)); back = (back - g * g.dot(back)).normalized(); side_ = g.cross(back).normalized()
fwd = ARM["L"][2] - ARM["L"][1]; fwd = (fwd - g * g.dot(fwd)).normalized(); out_ = g.cross(fwd).normalized()
# Matrix((a, b, c)) 는 행이 쌓이므로 월드→주먹 좌표. 주먹의 (쥔 축, 손등, 손가락 면)을 (쥔 축, 바깥, 앞)으로 옮긴다
fix = Matrix.Translation(lh) @ (Matrix((g, out_, fwd)).transposed() @ Matrix((g, back, side_))).to_4x4() @ Matrix.Translation(-lh)
print("LFIST det", round(fix.determinant(), 2), "out", [round(x, 2) for x in out_], "fwd", [round(x, 2) for x in fwd])
for o in meshes:
    if o.name.startswith("Fist1"):
        o.data.transform(fix)
        if fix.determinant() < 0:
            o.data.flip_normals()
    if o.name.startswith("Talon"):      # 발톱도 위에서 마디 줄로 옮긴다
        k = int(o.name[5])
        old = lh + V((-.06 + .065 * k, -.07, .09))
        o.data.transform(Matrix.Translation(lh + g * (-.062 + .058 * k) + fwd * .095 + out_ * .055 - old))
BONES = [("root", (0, 0, 0), (0, .4, 0), None, False),
         ("pelvis", (0, .06, 1.80), (0, .04, 2.02), "root", True), ("spine", (0, .04, 2.02), (0, -.02, 2.30), "pelvis", True),
         ("chest", (0, -.02, 2.30), (0, -.11, 2.82), "spine", True), ("neck", (0, -.12, 2.84), (0, -.16, 2.98), "chest", True),
         ("head", (0, -.16, 2.98), (0, -.18, 3.40), "neck", True)]
for S, s in (("R", -1), ("L", 1)):
    sh, el, hd = ARM[S]; hip, knee, ank = LEG[S]
    toe = V((s * .35, -1, 0)).normalized()
    pole = knee + (knee - (hip + ank) / 2).normalized() * .9
    BONES += [(f"{S}_clavicle", (s * .12, -.06, 2.70), sh, "chest", True),
              (f"{S}_upper_arm", sh, el, f"{S}_clavicle", True), (f"{S}_forearm", el, hd, f"{S}_upper_arm", True),
              (f"{S}_hand", hd, hd + (hd - el).normalized() * .22, f"{S}_forearm", True),
              (f"{S}_thigh", hip, knee, "pelvis", True), (f"{S}_shin", knee, ank, f"{S}_thigh", True),
              (f"{S}_foot", ank, ank + toe * .40 + V((0, 0, -.16)), f"{S}_shin", True),
              (f"{S}_foot_ik", ank, ank + toe * .40 + V((0, 0, -.16)), "root", False),
              (f"{S}_knee_pole", pole, pole + V((0, 0, .15)), "root", False)]
BONES += [("weapon", ARM["R"][2], ARM["R"][2] + GRIPDIR["R"] * .6, "R_hand", True),
          ("L_pauldron", (.44, -.07, 2.80), (.80, -.07, 2.70), "L_clavicle", True),
          ("L_tasset", (.20, -.22, 1.88), (.34, -.32, 1.30), "pelvis", True)]

def chain(prefix, pts, parent):
    out = []
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        name = f"{prefix}_{i + 1}"
        BONES.append((name, a, b, parent, True)); out.append((name, V(a), V(b))); parent = name
    return out

def scarf_pts(i):
    dx, dz, ln = ((.06, 0, 1.75), (-.08, -.07, 1.25))[i]
    return [V((dx + .52 * v * v + .10 * i, .10 + ln * v, 2.93 + dz + .20 * math.sin(v * 4.4 + i * 1.6) * v - .35 * v)) for v in (0, .25, .5, .75, 1)]

CHAINS = {
    "Scarf0": ("chest", chain("scarf_a", scarf_pts(0), "chest")),
    "Scarf1": ("chest", chain("scarf_b", scarf_pts(1), "chest")),
    "tail": ("pelvis", chain("tail", [(-.16, .36, 1.90), (-.34, .66, 1.62), (-.50, .86, 1.20), (-.60, 1.02, .82), (-.80, 1.26, .66)], "pelvis")),
    "CoatL": ("pelvis", chain("coat_side", [(.40, .10, 1.82), (.62, .16, 1.30), (.80, .30, .82)], "pelvis")),
    "TailL": ("pelvis", chain("coat_back", [(.18, .32, 1.82), (.40, .62, 1.18), (.62, .98, .55)], "pelvis")),
    "Sash": ("pelvis", chain("sash", [(-.05, -.20, 1.90), (-.10, -.27, 1.45), (-.15, -.32, .98)], "pelvis")),
}
arm = bpy.data.armatures.new("ARM_BlackKnight"); rig = bpy.data.objects.new("ARM_BlackKnight", arm); sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for name, h, t, parent, deform in BONES:
    b = arm.edit_bones.new(name); b.head, b.tail = h, t; b.use_deform = deform
    if parent:
        b.parent = arm.edit_bones[parent]
bpy.ops.object.mode_set(mode="OBJECT")

# ---- 가중치 ------------------------------------------------------------------
def side(n):      # 좌우 부품 이름의 부호: -1 = 오른쪽, 1 = 왼쪽
    m = re.match(r"[A-Za-z]+?\d*?(-?1)", n)   # Couter2-1 처럼 부품 번호가 부호 앞에 오는 이름이 있다
    return "R" if m and m.group(1) == "-1" else "L"

RIGID = [
    (r"(Skull|Bevor|Muzzle|Nose|Ridge|Eye|Brow|Cheek|Pivot|Fang|Gill|Ear|Mane)", "head"),
    (r"(Neck|Wrap)", "neck"),
    (r"(Cuirass|Chest|CClasp|CEye|CFlute|CKeel|CRivet|CCollar|Gorget|Cowl|Clasp|Fur\d)", "chest"),
    (r"(Plack|Waist)", "spine"),
    (r"(Pelvis|Belt|Buckle|Fauld|TailRing)", "pelvis"),
    (r"CWing", "L_clavicle"), (r"(Spaul|Pld)", "L_pauldron"), (r"Tasset", "L_tasset"),
    (r"(Upper|Rere)", "{S}_upper_arm"), (r"(Couter|Elbow|Vam|Cuff)", "{S}_forearm"), (r"Fist", "{S}_hand"), (r"Talon", "L_hand"),
    (r"(Sword|KB_)", "weapon"),
    (r"(Thigh|Cuisse)", "{S}_thigh"), (r"(KneeWing|Knee|Greave|CalfTop|Shin|Ankle)", "{S}_shin"), (r"(Foot|Sab|Claw|Spur)", "{S}_foot"),
]

def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0), 1)
    return t * t * (3 - 2 * t)

def along(p, bones):
    """사슬 위 위치 (0 ~ 뼈 수)"""
    best = None
    for i, (_, a, b) in enumerate(bones):
        e = b - a; t = min(max((p - a).dot(e) / e.length_squared, 0), 1)
        d = (p - a - e * t).length
        if best is None or d < best[0]:
            best = (d, i + t)
    return best[1]

def chain_weights(s, parent, bones):
    w = {}
    x = s - .5      # 뼈 가운데에서 그 뼈 100%, 관절에서 반반
    if x <= 0:
        k = smooth(-.45, 0, x)
        w[parent] = 1 - k; w[bones[0][0]] = k
    else:
        i = min(int(x), len(bones) - 1); f = x - i if i < len(bones) - 1 else 0
        w[bones[i][0]] = 1 - f
        if f > 0:
            w[bones[i + 1][0]] = f
    return w

def fur_weights(name, c):
    if name.startswith(("Mantle", "Crest", "Drape")):
        if name == "MantleCore":
            return {"R_clavicle": .7, "chest": .3}
        back = smooth(.12, .42, c.y)
        arm_ = smooth(.62, .92, -c.x) * smooth(2.90, 2.50, c.z) * .65 * (1 - back)
        chest = .25 + .55 * back + .35 * smooth(.55, .30, -c.x)
        chest = min(chest, 1 - arm_)
        return {"chest": chest, "R_upper_arm": arm_, "R_clavicle": 1 - chest - arm_}
    if name.startswith("HipFur"):
        leg = smooth(1.85, 1.25, c.z) * .65 * smooth(.40, -.05, c.y)
        return {"pelvis": 1 - leg, "R_thigh": leg}

def islands(me):
    link = [[] for _ in me.vertices]
    for e in me.edges:
        a, b = e.vertices; link[a].append(b); link[b].append(a)
    seen = [False] * len(me.vertices)
    for i in range(len(me.vertices)):
        if seen[i]:
            continue
        seen[i] = True; stack = [i]; g = []
        while stack:
            a = stack.pop(); g.append(a)
            for b in link[a]:
                if not seen[b]:
                    seen[b] = True; stack.append(b)
        yield g

def assign(o, ids, w):
    for bone, v in w.items():
        if v > .001:
            (o.vertex_groups.get(bone) or o.vertex_groups.new(name=bone)).add(ids, v, "REPLACE")

kinds = {"Body": [], "Fur": [], "Cloth": [], "Sword": []}
unmapped = []
for o in meshes:
    n = o.name; me = o.data
    key = next((k for k in CHAINS if n == k or n == k + "Hem" or re.match(k + r"Hem_", n)), None)
    if n.startswith("TailFur") or n == "TailCore":
        key = "tail"
    if key:
        parent, bones = CHAINS[key]
        if n.startswith("TailFur"):      # 털 한 가닥은 휘지 않게 통째로 같은 가중치
            c = sum((v.co for v in me.vertices), V()) / len(me.vertices)
            assign(o, list(range(len(me.vertices))), chain_weights(along(c, bones), parent, bones))
        else:
            for v in me.vertices:
                assign(o, [v.index], chain_weights(along(v.co, bones), parent, bones))
        kinds["Fur" if n.startswith("Tail") and key == "tail" else "Cloth"].append(o)
        continue
    if n.startswith(("Mantle", "Crest", "Drape", "HipFur")):
        c = sum((v.co for v in me.vertices), V()) / len(me.vertices)
        assign(o, list(range(len(me.vertices))), fur_weights(n, c)); kinds["Fur"].append(o)
        continue
    bone = next((b for pat, b in RIGID if re.match(pat, n)), None)
    if bone is None:
        unmapped.append(n); continue
    assign(o, list(range(len(me.vertices))), {bone.format(S=side(n)): 1.0})
    kinds["Sword" if bone == "weapon" else "Cloth" if n.startswith("Cowl") else "Body"].append(o)
print("UNMAPPED", unmapped)
assert not unmapped

joined = {}
for kind, objs in kinds.items():
    for x in sc.objects:
        x.select_set(False)
    for x in objs:
        x.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; o.name = "Knight_" + kind
    o.parent = rig; o.modifiers.new("arm", "ARMATURE").object = rig
    loose = sum(1 for v in o.data.vertices if abs(sum(g.weight for g in v.groups) - 1) > .01)
    most = max(len(v.groups) for v in o.data.vertices)
    o.data.calc_loop_triangles()
    print("MESH", kind, "tris", len(o.data.loop_triangles), "mats", len(o.data.materials), "bad_weight", loose, "max_infl", most)
    joined[kind] = o

# ---- IK와 보조 뼈 --------------------------------------------------------------
pb = rig.pose.bones
for S in "RL":
    c = pb[f"{S}_shin"].constraints.new("IK"); c.target, c.subtarget, c.chain_count = rig, f"{S}_foot_ik", 2
    c.pole_target, c.pole_subtarget = rig, f"{S}_knee_pole"
    knee = LEG[S][1]; best = None
    for deg in range(-180, 180, 2):      # 휴식 자세에서 무릎이 움직이지 않는 폴 각도를 찾는다
        c.pole_angle = math.radians(deg); bpy.context.view_layer.update()
        e = (pb[f"{S}_shin"].head - knee).length
        if best is None or e < best[0]:
            best = (e, deg)
    c.pole_angle = math.radians(best[1])
    print("POLE", S, best[1], "knee_err", round(best[0], 4))
    c = pb[f"{S}_foot"].constraints.new("COPY_ROTATION"); c.target, c.subtarget = rig, f"{S}_foot_ik"
for helper, src, k in (("L_pauldron", "L_upper_arm", .45), ("L_tasset", "L_thigh", .60)):
    c = pb[helper].constraints.new("COPY_ROTATION"); c.target, c.subtarget = rig, src
    c.target_space = c.owner_space = "LOCAL_WITH_PARENT"; c.mix_mode = "ADD"; c.influence = k

# ---- 자세 --------------------------------------------------------------------
def turn(bone, axis, deg):      # 휴식 자세 좌표의 월드 축 회전
    p = pb[bone]; p.rotation_mode = "QUATERNION"
    m = arm.bones[bone].matrix_local.to_3x3(); r = Matrix.Rotation(math.radians(deg), 3, axis)
    p.rotation_quaternion = (m.inverted() @ r @ m).to_quaternion() @ p.rotation_quaternion

def move(bone, delta):
    pb[bone].location += arm.bones[bone].matrix_local.to_3x3().inverted() @ V(delta)

def reset():
    for p in pb:
        p.rotation_mode = "QUATERNION"; p.rotation_quaternion = Quaternion(); p.location = (0, 0, 0)

def s_rest():
    pass

def s_overhead():      # 두 어깨: 검을 머리 위로, 왼팔은 옆으로 번쩍
    turn("R_clavicle", "Y", 14); turn("R_upper_arm", "X", -105); turn("R_upper_arm", "Y", 20); turn("R_forearm", "X", -35)
    turn("L_clavicle", "Y", -14); turn("L_upper_arm", "Y", -65); turn("chest", "X", -8); turn("head", "X", -8)

def s_lunge():         # 깊은 런지: 골반을 낮추고 오른발을 크게 앞으로
    move("pelvis", (-.08, -.28, -.42)); turn("spine", "X", 14); turn("chest", "X", 10); turn("head", "X", -18)
    move("R_foot_ik", (-.05, -.55, 0)); move("L_foot_ik", (.05, .20, 0))
    turn("R_upper_arm", "X", -60); turn("R_forearm", "X", -30); turn("R_hand", "X", -65)
    for b, a in (("scarf_a_1", 8), ("scarf_b_1", 6), ("tail_1", 22), ("tail_2", 10), ("coat_back_1", 18), ("sash_1", -30), ("sash_2", 14)):
        turn(b, "X", a)

def s_twist():         # 허리 비틀기와 고개 돌리기
    turn("pelvis", "Z", -10); turn("spine", "Z", 22); turn("chest", "Z", 26); turn("head", "Z", -35)
    turn("R_upper_arm", "Z", 35); turn("L_upper_arm", "Z", 25)
    for b, a in (("tail_1", -18), ("tail_2", -16), ("tail_3", -14), ("coat_side_1", -10)):
        turn(b, "Z", a)

def s_knee():          # 왼 무릎 올려차기: 허리판·코트와 다리 겹침 확인
    move("pelvis", (-.22, 0, .02)); move("L_foot_ik", (-.20, -1.00, .85)); turn("L_foot_ik", "X", -25); turn("R_hand", "X", 12)
    turn("L_upper_arm", "Y", -30); turn("chest", "X", -6)

POSES = {"S0": s_rest, "S1": s_overhead, "S2": s_lunge, "S3": s_twist, "S4": s_knee}
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"
sc.eevee.taa_render_samples = 32
for tag, pose in POSES.items():
    reset(); pose(); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for kind, o in joined.items():
        e = o.evaluated_get(dg); me = e.to_mesh(); low = min(v.co.z for v in me.vertices); e.to_mesh_clear()
        if low < -.03:
            print("BELOW_FLOOR", tag, kind, round(low, 2))
    for S in "RL":
        gap = (pb[f"{S}_shin"].tail - pb[f"{S}_foot_ik"].head).length
        if gap > .02:
            print("IKGAP", tag, S, round(gap, 3))
    for view, d in (("c34", (.62, -1, .20)), ("side", (-1, -.12, .08)), ("back", (-.5, 1, .22))):
        d = V(d).normalized(); sc.render.resolution_x, sc.render.resolution_y = 800, 900
        cam.data.ortho_scale = 5.4; cam.location = V((0, .1, 1.95)) + d * 25; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        sc.render.filepath = D + f"rig_{tag}_{view}.png"; bpy.ops.render.render(write_still=True)
reset()
bpy.ops.wm.save_as_mainfile(filepath=D + "knight_rig.blend")
print("BONES", len(arm.bones), "deform", sum(b.use_deform for b in arm.bones))
print("ok")
