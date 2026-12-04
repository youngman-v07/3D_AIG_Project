# 늑대 뼈대 1차: 검은 늑대(KB)에 뼈를 넣고 베기 자세를 확인한다
# 실행: blender --background --factory-startup --python wolf_rig.py
import bpy, bmesh, math
from mathutils import Vector, Matrix, Quaternion

D = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
bpy.ops.wm.open_mainfile(filepath=D + "wolf_final.blend")
OFFSET = Vector((30, 0, 0))

# ---- 검은 늑대만 남기고 원점으로 ---------------------------------------
src = [o for o in bpy.data.objects if o.name.startswith("KB_") and o.type == "MESH" and "Human" not in o.name]
sc = bpy.data.scenes.new("WolfRig"); bpy.context.window.scene = sc
for o in src:
    sc.collection.objects.link(o)
for o in list(bpy.data.objects):
    if o not in src:
        bpy.data.objects.remove(o, do_unlink=True)
for s in [s for s in bpy.data.scenes if s != sc]:
    bpy.data.scenes.remove(s)
bpy.context.view_layer.update()
for o in src:
    o.data = o.data.copy()
    o.data.transform(Matrix.Translation(-OFFSET) @ o.matrix_world)
    o.matrix_world = Matrix()
body = bpy.data.objects["KB_Body"]; head = bpy.data.objects["KB_Head"]
sword_parts = [o for o in src if "Sword" in o.name]

def activate(o, others=()):
    for x in sc.objects: x.select_set(False)
    for x in others: x.select_set(True)
    o.select_set(True); bpy.context.view_layer.objects.active = o

activate(sword_parts[0], sword_parts); bpy.ops.object.join()
sword = bpy.context.view_layer.objects.active; sword.name = "KB_Sword"

def islands(bm):
    seen, out = set(), []
    for v in bm.verts:
        if v in seen: continue
        stack, g = [v], []
        seen.add(v)
        while stack:
            a = stack.pop(); g.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in seen: seen.add(b); stack.append(b)
        out.append(g)
    return out

bm = bmesh.new(); bm.from_mesh(body.data)
isl = islands(bm); main = max(isl, key=len)
debris = [v for g in isl if g is not main for v in g]
bmesh.ops.delete(bm, geom=debris, context="VERTS")        # 리메시가 남긴 부스러기는 가중치를 못 받는다
bm.to_mesh(body.data); bm.free()
print("DEBRIS", len(debris))

# ---- 뼈대 ---------------------------------------------------------------
HEAD_K, PITCH = 1.08, math.radians(12)
HINGE, GRIP_F, GAPE, MZ = -.22, .24, .29, .88
def headw(x, f, u):       # wolf_face의 머리 좌표 → 월드 (확정 머리 F1 값)
    df, du = f + .5, u + .1
    f2 = -.5 + df * math.cos(PITCH) + du * math.sin(PITCH)
    u2 = -.1 - df * math.sin(PITCH) + du * math.cos(PITCH)
    return Vector((x * HEAD_K, -2.52 - f2 * HEAD_K, 2.509 + u2 * HEAD_K))
def headl(p):
    f2, u2 = (-2.52 - p.y) / HEAD_K, (p.z - 2.509) / HEAD_K
    df, du = f2 + .5, u2 + .1
    return p.x / HEAD_K, -.5 + df * math.cos(PITCH) - du * math.sin(PITCH), -.1 + df * math.sin(PITCH) + du * math.cos(PITCH)

BONES = [  # 이름, 머리, 꼬리, 부모, 변형 여부
    ("root", (0, 0, 0), (0, .5, 0), None, False),
    ("pelvis", (0, .75, 2.08), (0, 1.40, 2.22), "root", True),
    ("spine", (0, .75, 2.08), (0, .05, 1.86), "pelvis", True),
    ("chest", (0, .05, 1.86), (0, -.75, 1.85), "spine", True),
    ("neck_01", (0, -.75, 1.95), (0, -1.38, 2.14), "chest", True),
    ("neck_02", (0, -1.38, 2.14), (0, -1.96, 2.34), "neck_01", True),
    ("head", (0, -1.96, 2.34), tuple(headw(0, .60, -.20)), "neck_02", True),
    ("jaw", tuple(headw(0, HINGE, -.40)), tuple(headw(0, .55, -.62)), "head", True),
    ("weapon", tuple(headw(0, GRIP_F * MZ, -.52)), tuple(headw(0, GRIP_F * MZ, -.52) + Vector((.8, 0, 0))), "head", True),
    ("tail_01", (0, 1.40, 2.22), (0, 2.26, 2.44), "pelvis", True),
    ("tail_02", (0, 2.26, 2.44), (0, 3.00, 2.20), "tail_01", True),
    ("tail_03", (0, 3.00, 2.20), (0, 3.58, 1.84), "tail_02", True),
]
for s, S in ((1, "L"), (-1, "R")):       # 늑대는 -Y를 보므로 +X가 왼쪽
    BONES += [
        (f"{S}_scapula", (s * .22, -.62, 2.15), (s * .42, -.74, 1.60), "chest", True),
        (f"{S}_front_upper", (s * .42, -.74, 1.60), (s * .616, -.30, .967), f"{S}_scapula", True),
        (f"{S}_front_lower", (s * .616, -.30, .967), (s * .616, -1.02, .40), f"{S}_front_upper", True),
        (f"{S}_front_pastern", (s * .616, -1.02, .40), (s * .642, -1.38, .18), f"{S}_front_lower", True),
        (f"{S}_front_toe", (s * .642, -1.38, .18), (s * .642, -1.74, .10), f"{S}_front_pastern", True),
        (f"{S}_hind_upper", (s * .352, 1.00, 2.00), (s * .546, .52, 1.30), "pelvis", True),
        (f"{S}_hind_lower", (s * .546, .52, 1.30), (s * .537, 1.56, .74), f"{S}_hind_upper", True),
        (f"{S}_hind_foot", (s * .537, 1.56, .74), (s * .554, 1.36, .17), f"{S}_hind_lower", True),
        (f"{S}_hind_toe", (s * .554, 1.36, .17), (s * .554, 1.02, .10), f"{S}_hind_foot", True),
        (f"{S}_front_ik", (s * .616, -1.02, .40), (s * .642, -1.38, .18), "root", False),     # 발목 뼈와 같은 방향이라야 발바닥이 유지된다
        (f"{S}_hind_ik", (s * .537, 1.56, .74), (s * .554, 1.36, .17), "root", False),
    ]
arm = bpy.data.armatures.new("ARM_Wolf"); rig = bpy.data.objects.new("ARM_Wolf", arm)
sc.collection.objects.link(rig); activate(rig)
bpy.ops.object.mode_set(mode="EDIT")
for name, h, t, parent, deform in BONES:
    b = arm.edit_bones.new(name); b.head, b.tail = h, t; b.use_deform = deform
    if parent: b.parent = arm.edit_bones[parent]
bpy.ops.object.mode_set(mode="OBJECT")

# ---- 가중치 ---------------------------------------------------------------
for n in ("head", "jaw", "weapon"):       # 머리·검은 따로 딱딱하게 묶으므로 몸 자동 가중치에서 뺀다
    arm.bones[n].use_deform = False
activate(rig, [body]); bpy.ops.object.parent_set(type="ARMATURE_AUTO")
for n in ("head", "jaw", "weapon"):
    arm.bones[n].use_deform = True
activate(body)
bpy.ops.object.mode_set(mode="WEIGHT_PAINT")
bpy.ops.object.vertex_group_smooth(group_select_mode="ALL", factor=.5, repeat=2)
bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
bpy.ops.object.mode_set(mode="OBJECT")
names = {g.index: g.name for g in body.vertex_groups}
loose = [v.index for v in body.data.vertices if sum(g.weight for g in v.groups) < .01]
bleed = sum(1 for v in body.data.vertices for g in v.groups
            if g.weight > .2 and names[g.group][:2] in ("L_", "R_") and (v.co.x > .15) != (names[g.group][0] == "L") and abs(v.co.x) > .15)
print("BODY verts", len(body.data.vertices), "unweighted", len(loose), "cross-side", bleed)
assert not loose

def bind(o, pick):
    o.parent = rig
    o.modifiers.new("arm", "ARMATURE").object = rig
    o.vertex_groups.clear()
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    table = {}
    for g in islands(bm):
        c = sum((v.co for v in g), Vector()) / len(g)
        table.setdefault(pick(c), []).extend(v.index for v in g)
    bm.free()
    for bone, ids in table.items():
        o.vertex_groups.new(name=bone).add(ids, 1.0, "REPLACE")
    return {k: len(v) for k, v in table.items()}

def head_pick(c):
    x, f, u = headl(c)
    jaw_u = -.39 - GAPE * max(0.0, f - HINGE)
    return "jaw" if f > HINGE - .03 and abs(x) < .30 and u < jaw_u + .04 else "head"

print("HEAD", bind(head, head_pick))
print("SWORD", bind(sword, lambda c: "weapon"))

# ---- 다리 IK: 몸을 낮추거나 틀어도 발이 바닥에 남게 -----------------------
activate(rig); bpy.ops.object.mode_set(mode="POSE")
for S in "LR":
    for kind, chain_end, tip in (("front", "front_lower", "front_pastern"), ("hind", "hind_lower", "hind_foot")):
        c = rig.pose.bones[f"{S}_{chain_end}"].constraints.new("IK")
        c.target, c.subtarget, c.chain_count = rig, f"{S}_{kind}_ik", 2
        c = rig.pose.bones[f"{S}_{tip}"].constraints.new("COPY_ROTATION")
        c.target, c.subtarget = rig, f"{S}_{kind}_ik"
bpy.ops.object.mode_set(mode="OBJECT")

# ---- 자세 ------------------------------------------------------------------
def turn(bone, axis, deg):          # 월드 축 기준 회전 (휴식 자세 좌표)
    pb = rig.pose.bones[bone]; pb.rotation_mode = "QUATERNION"
    m = arm.bones[bone].matrix_local.to_3x3()
    r = Matrix.Rotation(math.radians(deg), 3, axis)
    pb.rotation_quaternion = (m.inverted() @ r @ m).to_quaternion() @ pb.rotation_quaternion

def move(bone, delta):
    pb = rig.pose.bones[bone]
    pb.location += arm.bones[bone].matrix_local.to_3x3().inverted() @ Vector(delta)

def reset():
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = Quaternion(); pb.location = (0, 0, 0)

def yaw(values):
    for bone, deg in values: turn(bone, "Z", deg)

def p_idle():
    pass

def p_windup():     # 몸을 낮추고 머리를 왼쪽 뒤로 감아 칼끝을 뒤로 보낸다
    move("pelvis", (-.10, .22, -.24)); turn("pelvis", "Z", 6)
    yaw((("spine", 10), ("chest", 14), ("neck_01", 16), ("neck_02", 14), ("head", 10)))
    turn("chest", "X", 6); turn("neck_01", "X", 8); turn("head", "X", -6)
    turn("head", "Y", -14)
    turn("tail_01", "Z", -16); turn("tail_02", "Z", -14); turn("tail_01", "X", 10)
    move("L_front_ik", (.18, .10, 0)); move("R_front_ik", (.05, -.30, 0))

def p_strike():     # 몸통부터 풀리며 칼날이 앞을 가로지른다
    move("pelvis", (.02, -.38, -.30)); turn("pelvis", "Z", -9)
    yaw((("spine", -10), ("chest", -14), ("neck_01", -17), ("neck_02", -17), ("head", -14)))
    turn("chest", "X", 5); turn("neck_01", "X", 6)
    turn("head", "Y", 1)
    turn("tail_01", "Z", 14); turn("tail_02", "Z", 18); turn("tail_01", "X", -12)
    move("R_front_ik", (-.16, -.50, 0)); move("L_front_ik", (.10, .10, 0))

def p_follow():     # 칼날이 반대편으로 넘어가고 몸이 따라 돌아간다
    move("pelvis", (-.12, -.28, -.20)); turn("pelvis", "Z", -28)
    yaw((("spine", -14), ("chest", -20), ("neck_01", -22), ("neck_02", -21), ("head", -17)))
    turn("neck_01", "X", -3); turn("head", "Y", 12)
    turn("tail_01", "Z", 22); turn("tail_02", "Z", 22); turn("tail_03", "Z", 18)
    move("R_front_ik", (-.15, .30, 0)); move("L_front_ik", (-.80, -.30, 0))
    turn("L_front_ik", "Z", -30); turn("R_front_ik", "Z", -30)

def p_stress():     # 변형 점검: 턱 크게 벌리고 고개를 든 극단 자세
    turn("jaw", "X", 22)
    turn("neck_01", "X", -22); turn("neck_02", "X", -16); turn("head", "X", -12)
    turn("tail_01", "X", 25)
    move("L_front_ik", (0, -.45, .55)); turn("L_front_ik", "X", -30)
    move("pelvis", (0, .05, -.15))

POSES = {"P0": p_idle, "P1": p_windup, "P2": p_strike, "P3": p_follow, "P4": p_stress}

# ---- 렌더 --------------------------------------------------------------------
def mat(name, color):
    m = bpy.data.materials.new(name); m.diffuse_color = (*color, 1); return m
def box(name, c, size, material):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*size, 1)))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(material)
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
floor = box("Floor", (0, 0, -.06), (80, 80, .1), mat("RigFloor", (.80, .70, .62)))
cam_data = bpy.data.cameras.new("RigCam"); cam_data.type = "ORTHO"
cam = bpy.data.objects.new("RigCam", cam_data); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_cavity = True; sh.cavity_type = "BOTH"
sh.show_shadows = True; sh.shadow_intensity = .35; sh.show_object_outline = True
sc.display.light_direction = (.35, .45, .8)
sc.view_settings.view_transform = "Standard"
sc.render.film_transparent = True
sc.render.image_settings.color_mode = "RGBA"

def shot(name, direction, target, scale, size, ground=True):
    floor.hide_render = not ground
    sc.render.resolution_x, sc.render.resolution_y = size
    d = Vector(direction).normalized()
    cam.location = Vector(target) + d * 30
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cam_data.ortho_scale = scale
    sc.render.filepath = D + f"rig_{name}.png"
    bpy.ops.render.render(write_still=True)

for tag, pose in POSES.items():
    reset(); pose(); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for o in (sword, body, head):
        e = o.evaluated_get(dg); me = e.to_mesh()
        low = min(v.co.z for v in me.vertices); e.to_mesh_clear()
        print("LOW", tag, o.name, round(low, 2))
    tip = rig.pose.bones["weapon"]; d = tip.tail - tip.head
    print("BLADE", tag, "heading", round(math.degrees(math.atan2(d.x, -d.y))), "elev", round(math.degrees(math.asin(d.z / d.length))))
    for kind in ("front", "hind"):
        for S in "LR":
            gap = (rig.pose.bones[f"{S}_{kind}_lower"].tail - rig.pose.bones[f"{S}_{kind}_ik"].head).length
            if gap > .03: print("IKGAP", tag, S, kind, round(gap, 2))
    shot(f"{tag}_c34", (-.55, -1, .40), (.4, -.6, 1.5), 9.6, (900, 640))
    shot(f"{tag}_top", (0, -.001, 1), (0, -1.0, 1.5), 13.0, (800, 800), False)
    shot(f"{tag}_side", (-1, 0, .04), (0, .2, 1.7), 8.2, (900, 560), False)
    shot(f"{tag}_front", (0, -1, .10), (0, 0, 1.7), 8.6, (800, 600), False)
    shot(f"{tag}_near", (-.30, -1, .55), tuple(rig.pose.bones["neck_01"].head), 3.6, (900, 700), False)
reset()
bpy.ops.wm.save_as_mainfile(filepath=D + "wolf_rig.blend")
print("ok")
