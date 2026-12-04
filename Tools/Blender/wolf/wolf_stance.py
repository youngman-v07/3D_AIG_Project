# 2단계: A·B·섞은 안에 시프의 앞을 낮춘 자세와 긴 뭉치 털을 입힌 비교용.
# 늑대 비율 후보(1단계) 블록 모델. 앞은 -Y, 위는 +Z, 단위 m.
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

OUT = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
SCENE = "WolfStance"

old = bpy.data.scenes.get(SCENE)
if old:
    for o in list(old.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc = old
else:
    sc = bpy.data.scenes.new(SCENE)
bpy.context.window.scene = sc

def material(name, color):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    return m

FUR = material("W_Fur", (0.52, 0.53, 0.57))
DARK = material("W_Dark", (0.05, 0.05, 0.06))
EYE = material("W_Eye", (0.95, 0.65, 0.15))
STEEL = material("W_Steel", (0.12, 0.13, 0.17))
EDGE = material("W_Edge", (0.30, 0.32, 0.38))
HUMAN = material("W_Human", (0.45, 0.22, 0.15))

def link(name, bm, mat, offset):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    o.location = offset
    sc.collection.objects.link(o)
    return o

def ball(bm, p, r, scale=(1, 1, 1), sub=2):
    m = Matrix.Translation(p) @ Matrix.Diagonal((*scale, 1))
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r, matrix=m)

def capsule(bm, a, ra, b, rb, scale=(1, 1, 1)):
    a, b = Vector(a), Vector(b)
    n = max(2, int((b - a).length / (0.3 * max(min(ra, rb), 0.06))) + 1)
    for i in range(n + 1):
        t = i / n
        ball(bm, a.lerp(b, t), ra + (rb - ra) * t, scale)

def spike(bm, base, direction, length, radius, sides=5):
    d = Vector(direction).normalized()
    m = Matrix.Translation(Vector(base) + d * length * 0.5) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=radius, radius2=0.012, depth=length, matrix=m)

LONG = 1.5          # 털 길이 배율
CROUCH = 0.42       # 앞몸을 낮추는 깊이(m)

def lock(bm, base, direction, length, radius, rng):
    # 두 마디로 꺾어 끝이 아래로 늘어지는 털 뭉치.
    d = Vector(direction).normalized()
    spike(bm, base, d, length * 0.68, radius)
    droop = (d + Vector((rng.uniform(-0.25, 0.25), 0.35, -0.85))).normalized()
    spike(bm, Vector(base) + d * length * 0.36, droop, length * 0.62, radius * 0.68)

def sink(y):
    # 엉덩이(y=1.0)는 그대로 두고 앞으로 갈수록 낮춘다.
    return CROUCH * max(0.0, min(1.0, (1.0 - y) / 1.8))

def fur_tufts(bm, rng, a, ra, b, rb, count, length, radius, angles, scale_z=1.0):
    # 축 a→b 둘레의 angles(도, 0=위) 범위에 뒤·아래로 눕는 털 뭉치를 심는다.
    a, b = Vector(a), Vector(b)
    for i in range(count):
        t = rng.random()
        c = a.lerp(b, t); r = ra + (rb - ra) * t
        ang = math.radians(rng.uniform(*angles)) * rng.choice((-1, 1))
        n = Vector((math.sin(ang), 0, math.cos(ang) * scale_z))
        base = c + n * r * 0.82
        d = n * 0.45 + Vector((0, 1.0, -0.35))
        lock(bm, base, d, length * LONG * rng.uniform(0.7, 1.3), radius * rng.uniform(0.85, 1.25), rng)

def fuse(o, voxel, tris):
    bpy.context.view_layer.objects.active = o
    for x in sc.objects: x.select_set(x == o)
    mod = o.modifiers.new("r", 'REMESH'); mod.mode = 'VOXEL'; mod.voxel_size = voxel
    bpy.ops.object.modifier_apply(modifier=mod.name)
    o.data.calc_loop_triangles()
    cur = len(o.data.loop_triangles)
    mod = o.modifiers.new("d", 'DECIMATE'); mod.ratio = min(1.0, tris / cur)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    for p in o.data.polygons: p.use_smooth = False
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)

def wolf(tag, offset, p):
    rng = random.Random(7)
    bm = bmesh.new()
    girth, length, leg, mane = p["girth"], p["length"], p["leg"], p["mane"]
    lift = 2.15 * (leg - 1.0)          # 다리 길이만큼 몸 전체를 올리거나 내린다
    hz = p["head_drop"]                # 머리 높이 조정
    def B(x, y, z): return Vector((x, y * length, z + lift - sink(y)))
    def H(x, y, z): return Vector((x, y - 2.2 + (-1.9 * length + 1.9) * 0.8 + 2.2, z + lift + hz - CROUCH * 1.05))
    def L(x, y, z): return Vector((x * p["stance"], y * length, z * leg))

    hips, belly, chest = B(0, 1.02, 2.14), B(0, 0.25, 2.08), B(0, -0.7, 2.12)
    ball(bm, B(0, -0.72, 2.56), 0.56 * girth)                              # 어깨 융기(기갑)
    capsule(bm, hips, 0.60 * girth, belly, 0.52 * girth * p["belly"])
    capsule(bm, belly, 0.52 * girth * p["belly"], chest, 0.80 * girth * p["chest"], (0.92, 1, 1.14))
    neck0, neck1 = B(0, -1.15, 2.45), H(0, -1.98, 3.02)
    capsule(bm, neck0, 0.66 * mane, neck1, 0.40 * (0.6 + 0.4 * mane))
    capsule(bm, chest, 0.62 * girth, neck0, 0.66 * mane)

    # 머리: 두개골, 긴 주둥이, 벌어진 아래턱(검 손잡이 자리)
    ball(bm, H(0, -2.18, 3.13), 0.43 * p["head"], (1.0, 1.05, 0.92))
    mz = p["muzzle"]
    capsule(bm, H(0, -2.40, 3.12), 0.27 * p["head"], H(0, -2.40 - 0.78 * mz, 2.99), 0.135 * p["head"], (0.95, 1, 0.82))
    capsule(bm, H(0, -2.26, 2.76), 0.19 * p["head"], H(0, -2.34 - 0.62 * mz, 2.55), 0.085 * p["head"], (1.0, 1, 0.65))
    for s in (-1, 1):
        ball(bm, H(s * 0.25, -2.12, 2.95), 0.22 * p["head"])                 # 볼털
        spike(bm, H(s * 0.22, -2.06, 3.40), (s * 0.28, 0.30, 1.0), p["ear"], 0.17, 4)
        for k in range(3):
            spike(bm, H(s * 0.32, -2.10 + 0.08 * k, 2.92 - 0.12 * k), (s * 0.7, 0.9, -0.35), 0.42 * mane, 0.13)

    # 앞다리
    for s in (-1, 1):
        sh, el, wr, paw = L(s * 0.48, -0.74, 2.02 - CROUCH), L(s * 0.70, -0.30, 1.24 - CROUCH * 0.65), L(s * 0.70, -1.02, 0.40), L(s * 0.73, -1.38, 0.18)
        k = p["limb"]
        capsule(bm, sh, 0.40 * girth, el, 0.235 * k)
        capsule(bm, el, 0.235 * k, wr, 0.155 * k)
        capsule(bm, wr, 0.155 * k, paw, 0.19 * k)
        ball(bm, paw + Vector((0, -0.06, 0.0)), 0.27 * k, (1.0, 1.25, 0.62))
        for t in (-0.14, 0.0, 0.14):
            ball(bm, paw + Vector((t * k, -0.34 * k, -0.06)), 0.095 * k, (1, 1.3, 0.8), 1)
        spike(bm, el + Vector((0, 0.12, 0.1)), (s * 0.15, 0.8, -0.6), 0.45 * mane, 0.11)

    # 뒷다리(역관절)
    for s in (-1, 1):
        hp, kn, hk, paw = L(s * 0.40, 1.00, 2.00), L(s * 0.62, 0.52, 1.30), L(s * 0.61, 1.56, 0.74), L(s * 0.63, 1.36, 0.17)
        k = p["limb"]
        capsule(bm, hp, 0.47 * girth, kn, 0.27 * k, (0.8, 1, 1))
        capsule(bm, kn, 0.27 * k, hk, 0.14 * k)
        capsule(bm, hk, 0.14 * k, paw, 0.15 * k)
        ball(bm, paw + Vector((0, -0.07, 0.0)), 0.25 * k, (1.0, 1.25, 0.62))
        for t in (-0.13, 0.0, 0.13):
            ball(bm, paw + Vector((t * k, -0.33 * k, -0.06)), 0.09 * k, (1, 1.3, 0.8), 1)

    # 꼬리
    tl = p["tail"]
    t0 = B(0, 1.46, 2.30)
    t1 = t0 + Vector((0, 0.80 * tl, 0.14)); t2 = t1 + Vector((0, 0.74 * tl, -0.24)); t3 = t2 + Vector((0, 0.58 * tl, -0.36))
    capsule(bm, t0, 0.24, t1, 0.37 * p["tailw"]); capsule(bm, t1, 0.37 * p["tailw"], t2, 0.28 * p["tailw"]); capsule(bm, t2, 0.28 * p["tailw"], t3, 0.06)

    # 털 뭉치: 목덜미 갈기, 가슴, 등, 허벅지, 꼬리
    fl = p["fur"]
    fur_tufts(bm, rng, neck1, 0.42 * mane, neck0, 0.68 * mane, int(70 * mane), 0.55 * fl * mane, 0.15, (0, 150))
    fur_tufts(bm, rng, neck0, 0.68 * mane, chest, 0.80 * girth, int(55 * mane), 0.55 * fl * mane, 0.16, (0, 175), 1.1)
    fur_tufts(bm, rng, chest, 0.74 * girth, hips, 0.58 * girth, 36, 0.36 * fl, 0.12, (0, 55))
    fur_tufts(bm, rng, B(0, 0.8, 2.07), 0.60 * girth, B(0, 1.38, 2.02), 0.52 * girth, 22, 0.40 * fl, 0.13, (40, 150))
    fur_tufts(bm, rng, t0, 0.25, t1, 0.37 * p["tailw"], 24, 0.45 * fl, 0.12, (0, 180))
    fur_tufts(bm, rng, t1, 0.37 * p["tailw"], t2, 0.27 * p["tailw"], 28, 0.55 * fl, 0.12, (0, 180))

    fur_tufts(bm, rng, neck0, 0.60 * mane, B(0, -0.55, 1.95), 0.74 * girth, int(30 * mane), 0.50 * fl * mane, 0.15, (105, 180))
    for s in (-1, 1):
        fur_tufts(bm, rng, B(s * 0.45, -0.95, 2.35), 0.36 * girth, B(s * 0.50, -0.35, 2.30), 0.32 * girth, 9, 0.46 * fl * mane, 0.15, (50, 130))
    body = link(tag + "_Body", bm, FUR, offset)
    tris = fuse(body, 0.05, 15000)

    # 코, 눈
    bm = bmesh.new()
    ball(bm, H(0, -2.42 - 0.80 * mz, 3.04), 0.11 * p["head"], (1.1, 0.9, 0.85), 1)
    link(tag + "_Nose", bm, DARK, offset)
    bm = bmesh.new()
    for s in (-1, 1):
        ball(bm, H(s * 0.255 * p["head"], -2.52, 3.23), 0.075, (0.55, 1.2, 0.55), 1)
    link(tag + "_Eyes", bm, EYE, offset)

    # 검: 손잡이를 위아래 턱 사이에 물고 칼날은 늑대의 왼쪽(+X)으로 뻗는다
    grip = H(0, -2.34 - 0.40 * mz, 2.78)
    sword(tag, grip, p["blade"], offset)
    return tris

def box(bm, center, size, mat=None):
    bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(center) @ Matrix.Diagonal((*size, 1)))

def prism(bm, pts, z, thick):
    top = [bm.verts.new((x, y, z + thick / 2)) for x, y in pts]
    bot = [bm.verts.new((x, y, z - thick / 2)) for x, y in pts]
    bm.faces.new(top); bm.faces.new(bot[::-1])
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((top[j], top[i], bot[i], bot[j]))

def sword(tag, g, blade, offset):
    bm = bmesh.new()
    rot = Matrix.Rotation(math.radians(90), 4, 'Y')
    bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.085, radius2=0.085, depth=1.25, matrix=Matrix.Translation(g) @ rot)
    ball(bm, g + Vector((-0.72, 0, 0)), 0.15, (0.8, 1, 1), 1)
    gx = g.x + 0.70
    prism(bm, [(gx - .09, g.y - .50), (gx + .24, g.y - .62), (gx + .12, g.y - .20), (gx + .16, g.y),
               (gx + .12, g.y + .20), (gx + .24, g.y + .62), (gx - .09, g.y + .50), (gx - .11, g.y)], g.z, 0.17)
    link(tag + "_Hilt", bm, STEEL, offset)
    bm = bmesh.new()
    x0, x1 = gx + 0.12, gx + 0.12 + blade
    prism(bm, [(x0, g.y - .20), (x0 + .55, g.y - .30), (x1 - .55, g.y - .25), (x1, g.y), (x1 - .55, g.y + .25), (x0 + .55, g.y + .30), (x0, g.y + .20)], g.z, 0.075)
    link(tag + "_Blade", bm, EDGE, offset)
    bm = bmesh.new()
    prism(bm, [(x0, g.y - .075), (x1 - .8, g.y - .035), (x1 - .8, g.y + .035), (x0, g.y + .075)], g.z, 0.095)
    link(tag + "_Fuller", bm, STEEL, offset)

def human(tag, offset):
    bm = bmesh.new()
    box(bm, Vector((0, 0, 1.05)), (0.46, 0.26, 0.62))
    ball(bm, Vector((0, 0, 1.58)), 0.17, (1, 1, 1.1))
    for s in (-1, 1):
        box(bm, Vector((s * 0.13, 0, 0.37)), (0.17, 0.2, 0.74))
        box(bm, Vector((s * 0.32, 0, 1.0)), (0.12, 0.14, 0.66))
    link(tag + "_Human", bm, HUMAN, offset)

BASE = dict(girth=1.0, length=1.0, leg=1.0, mane=1.0, head=1.0, muzzle=0.88, ear=0.55, limb=1.0, stance=0.88,
            tail=1.0, tailw=1.0, fur=1.0, chest=1.0, belly=1.0, head_drop=0.0, blade=3.9)
B_SHAPE = dict(BASE, girth=1.14, length=0.96, mane=1.34, head=1.08, muzzle=0.82, limb=1.28, stance=1.06,
               fur=1.18, chest=1.08, belly=1.04, head_drop=-0.28, ear=0.48, tailw=1.18, blade=4.1)
CANDIDATES = {
    "A": dict(BASE),
    "B": B_SHAPE,
    "M": dict(BASE, head_drop=-0.28),     # 섞은 안: A 몸 + B의 낮춘 머리
}
report = {}
for i, (tag, p) in enumerate(CANDIDATES.items()):
    offset = Vector((i * 30.0, 0, 0))
    report[tag] = wolf(tag, offset, p)
    human(tag, offset + Vector((-2.4, -2.2, 0)))

bm = bmesh.new()
box(bm, Vector((30, 0, -0.06)), (110, 40, 0.1))
link("Floor", bm, material("W_Floor", (0.16, 0.13, 0.11)), (0, 0, 0))

cam_data = bpy.data.cameras.new("WolfCam"); cam_data.type = 'ORTHO'
cam = bpy.data.objects.new("WolfCam", cam_data); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'WORLD'; sh.show_shadows = True; sh.shadow_intensity = 0.4
sc.display.light_direction = (0.35, 0.45, 0.8)
sc.view_settings.view_transform = 'Standard'
sc.world = bpy.data.worlds.get("W_World") or bpy.data.worlds.new("W_World")
sc.world.color = (0.55, 0.55, 0.58)
sh.background_type = 'WORLD'
sc.render.resolution_x, sc.render.resolution_y = 900, 620

VIEWS = {"side": (Vector((-1, 0, 0.06)), 11.2), "front34": (Vector((-0.55, -1, 0.28)), 9.2), "front": (Vector((0, -1, 0.1)), 11.5)}
for i, tag in enumerate(CANDIDATES):
    for other in sc.objects:
        if other.type == 'MESH' and other.name != "Floor":
            other.hide_render = not other.name.startswith(tag + "_")
    for view, (d, scale) in VIEWS.items():
        x_shift = {"side": 0.0, "front34": 0.9, "front": 1.2}[view]
        target = Vector((i * 30.0 + (x_shift if view != "side" else 0), 0.25 if view == "side" else -0.6, 1.8))
        d = d.normalized()
        cam.location = target + d * 25
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        cam_data.ortho_scale = scale
        sc.render.filepath = OUT + f"stance_{tag}_{view}.png"
        bpy.ops.render.render(write_still=True)
for o in sc.objects: o.hide_render = False
bpy.ops.wm.save_as_mainfile(filepath=OUT + "wolf_stance_candidates.blend", copy=True)
print(report)
