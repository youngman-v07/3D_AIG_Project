# 도약 내려찍기 그립 시안: 지금 / A 양손 정수 / B 양손 역수 / C 한 손 크게. 각 안의 공중·착지 정지 자세를 렌더한다
# 실행: blender --background --factory-startup --python leap_grip.py
src = open(r"D:/BossRaid_Arena/.superpowers/knight_new/knight_anim.py", encoding="utf-8").read()
exec(src[:src.index("def capture(pose):")])
deform(True)

G_R = V((-.50, .58, -.45)).normalized(); G_L = V((-.4, -.1, 1)).normalized()
def orth(v, g): return (v - g * g.dot(v)).normalized()
def frame_(g, b): return Matrix((g, b, g.cross(b))).transposed()
# 주먹의 기준 축(휴식 자세): 쥔 축 g, 손등 b, 마디가 향하는 e
B_R = -orth(V((-.7, -.6, .2)), G_R)
E_L = orth(V((.74, -.78, 2.22)) - V((.90, -.20, 2.24)), G_L); B_L = G_L.cross(E_L).normalized()
REST = {"R": frame_(G_R, B_R), "L": frame_(G_L, B_L)}

def head_(n): update(); return pb[n].head.copy()
def fore_dir(S): return (head_(f"{S}_hand") - head_(f"{S}_forearm")).normalized()

# 사용자가 승인한 G4 손목에서 마디가 팔뚝에 대해 돌아간 각도를 읽어 모든 시안에 같이 쓴다
reset(); p_idle(); update()
g4 = blade()
e_now = (pb["R_hand"].matrix.to_3x3() @ arm.bones["R_hand"].matrix_local.to_3x3().inverted()) @ G_R.cross(B_R)
ref = orth(fore_dir("R"), g4); e_now = orth(e_now, g4)
PHI = math.atan2(ref.cross(e_now).dot(g4), ref.dot(e_now))
print("G4 roll", round(math.degrees(PHI)), "fore-blade", round(math.degrees(fore_dir("R").angle(g4))))

INFO = {}
def hand(S, g):
    f = fore_dir(S); e = orth(f, g)
    if S == "R":
        e = Matrix.Rotation(PHI, 3, g) @ e
        b = e.cross(g).normalized()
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
    INFO[S] = round(math.degrees(f.angle(g)))

def reach(S, target, pole):
    sh = head_(f"{S}_upper_arm")
    a = arm.bones[f"{S}_upper_arm"].length; b = arm.bones[f"{S}_forearm"].length
    d = target - sh; n = d.normalized(); dist = min(d.length, a + b - .005)
    x = (a * a - b * b + dist * dist) / (2 * dist); h = math.sqrt(max(a * a - x * x, 0))
    elbow = sh + n * x + orth(V(pole), n) * h
    aim(f"{S}_upper_arm", f"{S}_upper_arm", elbow - sh)
    aim(f"{S}_forearm", f"{S}_forearm", sh + n * dist - elbow)
    INFO[S + "short"] = round(max(d.length - dist, 0), 2)

def mid(): return (head_("R_upper_arm") + head_("L_upper_arm")) / 2

def two_hands(offset, d, pole_r, pole_l, reverse=False):
    d = V(d).normalized(); g = -d if reverse else d
    grip = mid() + V(offset)
    reach("R", grip, pole_r); hand("R", g)
    if reverse:     # 주먹은 그대로 두고 칼날만 새끼손가락 쪽으로 낸다
        axis = (pb["R_hand"].matrix.to_3x3() @ arm.bones["R_hand"].matrix_local.to_3x3().inverted()) @ B_R
        w = pb["weapon"]; update(); h = w.head.copy()
        w.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.pi, 4, orth(axis, g)) @ Matrix.Translation(-h) @ w.matrix.copy()
        update()
    # 왼손은 손잡이의 폼멜 쪽 0.27m
    reach("L", head_("R_hand") - d * .27, pole_l); hand("L", g)

def one_hand(offset, d, pole):
    reach("R", head_("R_upper_arm") + V(offset), pole); hand("R", V(d).normalized())

AIR = dict(pelvis=(0, -.05, -.18), torso=(0, 0, 0, 0, -16), feet=((-.02, .40, .85), (.02, -.35, 1.10)))
def air(): move("pelvis", AIR["pelvis"]); torso(*AIR["torso"]); feet(*AIR["feet"])
def ground(): move("pelvis", (0, -.40, -.70)); torso(0, 0, 0, 0, 30); feet((-.02, .12, 0), (0, -.75, 0))

def a_air():
    air(); turn("head", "X", -6); turn("R_clavicle", "Y", 16); turn("L_clavicle", "Y", -16)
    two_hands((-.06, .14, .95), (.0, .93, .36), (-1, -.5, 0), (1, -.5, 0))
def a_land():
    ground(); two_hands((-.08, -.78, -.52), (0, -.74, -.67), (-1, .3, -.5), (1, .3, -.5))
def b_air():
    air(); turn("R_clavicle", "Y", 14); turn("L_clavicle", "Y", -14)
    two_hands((-.04, -.62, .50), (0, -.22, -.98), (-1, .1, -.3), (1, .1, -.3), True)
def b_land():
    move("pelvis", (0, -.30, -.52)); torso(0, 0, 0, 0, 20); feet((-.02, .12, 0), (0, -.75, 0))
    two_hands((-.04, -.76, -.20), (0, -.16, -.99), (-1, .1, -.4), (1, .1, -.4), True)
def c_air():
    air(); torso(-12, -14, -16, 36, 0); turn("R_clavicle", "Y", 16)
    turn("L_upper_arm", "Z", -30); turn("L_upper_arm", "X", -20)
    one_hand((-.30, .42, .80), (-.20, .94, -.28), (-1, -.4, 0))
def c_land():
    ground(); torso(6, 9, 12, -24, 0); turn("L_upper_arm", "X", 35); turn("L_upper_arm", "Y", -30)
    one_hand((-.02, -.80, -.44), (.10, -.58, -.81), (-.6, .3, -1))

OPTS = (("now", p_apex, p_stab), ("A", a_air, a_land), ("B", b_air, b_land), ("C", c_air, c_land))
bm = bmesh.new(); bm.faces.new([bm.verts.new((x, y, -.02)) for x, y in ((-40, -40), (40, -40), (40, 40), (-40, 40))])
me = bpy.data.meshes.new("F"); bm.to_mesh(me); bm.free()
m = bpy.data.materials.new("F"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (.20, .17, .16, 1)
o_ = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o_.inputs[0]); me.materials.append(m)
floor = bpy.data.objects.new("F", me); sc.collection.objects.link(floor)
cam = sc.camera; cam.data.type = "ORTHO"
sc.eevee.taa_render_samples = 16; sc.eevee.use_raytracing = False; sc.render.film_transparent = False
def shot(name, d, target, scale, size):
    d = V(d).normalized(); sc.render.resolution_x, sc.render.resolution_y = size
    cam.data.ortho_scale = scale; cam.location = V(target) + d * 25; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    sc.render.filepath = D + "leap_opt/" + name + ".png"; bpy.ops.render.render(write_still=True)
os.makedirs(D + "leap_opt", exist_ok=True)
for key, fa, fl in OPTS:
    for phase, fn, lift in (("air", fa, 1.4), ("land", fl, 0.0)):
        reset(); INFO.clear(); fn(); rig.location = (0, 0, lift); update()
        pts = bpy.data.objects["Knight_Sword"].evaluated_get(bpy.context.evaluated_depsgraph_get())
        mm = pts.to_mesh(); low = min(v.co.z for v in mm.vertices) + lift; pts.to_mesh_clear()
        print("POSE", key, phase, "fore-blade/short", INFO, "sword_low", round(low, 2))
        tz = 3.1 if phase == "air" else 1.6
        floor.hide_render = False
        shot(f"{key}_{phase}_front", (-.45, -1, .18), (0, -.5, tz), 7.2, (600, 700))
        shot(f"{key}_{phase}_side", (-1, -.05, .08), (0, -.9, tz), 7.2, (600, 700))
        update(); h = pb["R_hand"].head + V((0, 0, lift))
        floor.hide_render = True
        for n in ("Knight_Fur",):
            bpy.data.objects[n].hide_render = True
        shot(f"{key}_{phase}_hand", (-.75, -.65, .30), h, 2.0, (600, 700))
        bpy.data.objects["Knight_Fur"].hide_render = False
        rig.location = (0, 0, 0)

print("ok")
