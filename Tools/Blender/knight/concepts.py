# 흑기사 처음부터 새 디자인 3안. 이전 knight3d 코드는 쓰지 않는다(늑대에게 넘기는 일식검만 가져온다).
# A 월식 서약기사 / B 설원 수문장 / C 송곳니 검객
# 실행: blender --background --factory-startup --python concepts.py -- A|B|C
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix

OUT = r"D:/BossRaid_Arena/.superpowers/knight_new/"
WOLF = r"D:/BossRaid_Arena/.superpowers/wolf3d/wolf_final.blend"
KEY = sys.argv[sys.argv.index("--") + 1]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
V = Vector

def mat(name, color, metal=0.0, rough=.6, glow=0.0, wear=True):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = rough
    if glow:
        b.inputs["Emission Color"].default_value = (*color, 1); b.inputs["Emission Strength"].default_value = glow
    elif wear:
        geo = N.new("ShaderNodeNewGeometry")
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 3.2; n.inputs["Detail"].default_value = 9; n.inputs["Roughness"].default_value = .68
        L.new(geo.outputs["Position"], n.inputs["Vector"])
        r = N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = .34; r.inputs["From Max"].default_value = .66
        L.new(n.outputs["Fac"], r.inputs["Value"])
        mx = N.new("ShaderNodeMixRGB"); mx.inputs["Color1"].default_value = (*[v * .62 for v in color], 1); mx.inputs["Color2"].default_value = (*[v * 1.38 for v in color], 1)
        L.new(r.outputs["Result"], mx.inputs["Fac"]); L.new(mx.outputs["Color"], b.inputs["Base Color"])
        rr = N.new("ShaderNodeMapRange"); rr.inputs["From Min"].default_value = .34; rr.inputs["From Max"].default_value = .66
        rr.inputs["To Min"].default_value = max(rough - .10, .05); rr.inputs["To Max"].default_value = min(rough + .14, 1)
        L.new(n.outputs["Fac"], rr.inputs["Value"]); L.new(rr.outputs["Result"], b.inputs["Roughness"])
    return m

# ---- 각진 도형 (판이 꺾인 선을 살리고 모서리만 깎는다) -----------------------------
def link(name, bm, m, bevel=.014, solid=0.0, smooth=32):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(smooth))
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    if solid:
        md = o.modifiers.new("s", 'SOLIDIFY'); md.thickness = solid; md.offset = 0
    if bevel:
        md = o.modifiers.new("b", 'BEVEL'); md.width = bevel; md.segments = 1; md.limit_method = 'ANGLE'; md.angle_limit = math.radians(28)
    return o

def skin(name, rings, m, caps=True, bevel=.014, solid=0.0, wrap=True):
    bm = bmesh.new()
    vr = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(vr[0])
    for a, b in zip(vr, vr[1:]):
        for i in range(n if wrap else n - 1):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if caps and wrap:
        bm.faces.new(vr[0][::-1]); bm.faces.new(vr[-1])
    return link(name, bm, m, bevel, solid)

# 앞 능선이 선 8각 단면 (x 반폭 배수, y 깊이 배수, 앞 = -y)
OCT = ((0, -1.16), (.68, -.86), (1.0, -.30), (.96, .40), (.55, .96), (-.55, .96), (-.96, .40), (-1.0, -.30), (-.68, -.86))

def torso(name, secs, m, x=0.0, shape=OCT, **kw):
    """secs: (z, 반폭, 반깊이, y)"""
    return skin(name, [[V((x + a * w, y + b * d, z)) for a, b in shape] for z, w, d, y in secs], m, **kw)

def frame(d, front=(0, -1, 0)):
    d = V(d).normalized(); f = V(front) - d * d.dot(V(front))
    if f.length < 1e-3:
        f = V((0, 0, 1)) - d * d.z
    f.normalize(); return d.cross(f).normalized(), f

def beam(name, p0, p1, secs, m, front=(0, -1, 0), shape=OCT, **kw):
    """p0->p1 을 따라가는 각진 팔다리 판. secs: (t, 반폭, 반깊이)"""
    p0, p1 = V(p0), V(p1); s, f = frame(p1 - p0, front)
    return skin(name, [[p0.lerp(p1, t) + s * (a * w) - f * (b * d) for a, b in shape] for t, w, d in secs], m, **kw)

def slab(name, pts, thick, m, bevel=.012):
    pts = [V(p) for p in pts]
    n = V((0, 0, 0))
    for i in range(len(pts)):
        n += pts[i].cross(pts[(i + 1) % len(pts)])
    n = n.normalized() * thick / 2
    return skin(name, [[p - n for p in pts], [p + n for p in pts]], m, bevel=bevel)

def bent(name, rows, m, thick=.045, bevel=.01):
    """rows: 같은 길이의 점 줄들. 꺾인 갑옷판"""
    return skin(name, [[V(p) for p in r] for r in rows], m, caps=False, bevel=bevel, solid=thick, wrap=False)

def path(name, pts, radii, m, sides=6, bevel=0.0):
    pts = [V(p) for p in pts]; rings = []; prev = None
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        s = d.orthogonal() if prev is None else prev - d * prev.dot(d); s.normalize(); prev = s; o = d.cross(s)
        r = max(radii[i], .002)
        rings.append([p + (s * math.cos(k * math.tau / sides) + o * math.sin(k * math.tau / sides)) * r for k in range(sides)])
    return skin(name, rings, m, bevel=bevel)

def curve(pts, n=24):
    P = [V(p) for p in pts]; out = []
    for k in range(n + 1):
        t = k / n * (len(P) - 1); i = min(int(t), len(P) - 2); u = t - i
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return out

def trim(name, pts, r, m):
    pts = [V(p) for p in pts]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        e = (b - a).normalized() * r * .6
        path(f"{name}_{i}", [a - e, b + e], [r, r], m, 6)

def spike(name, base, tip, r, m, sides=4, mid=.5):
    base, tip = V(base), V(tip)
    return path(name, [base, base.lerp(tip, mid), tip], [r, r * .55, .002], m, sides)

def stud(name, c, r, m):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r, matrix=Matrix.Translation(V(c)))
    return link(name, bm, m, 0)

def cloth(name, f, nu, nv, m, thick=.016):
    rows = [[f(i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)]
    return skin(name, rows, m, caps=False, bevel=0, solid=thick, wrap=False)

def fur(name, root, down, out, w, ln, m, seed, n=11):
    r = random.Random(seed); root, down, out = V(root), V(down).normalized(), V(out).normalized(); s = down.cross(out).normalized()
    for k in range(n):
        q = r.uniform(-1, 1); l = ln * r.uniform(.6, 1.1) * (1 - .25 * q * q); lift = r.uniform(0, .05)
        pts = [root + s * (q * w * a) + down * (t * l) + out * (lift * (1 - t) + .20 * l * (t * t - .4 * t)) for t, a in ((0, .9), (.4, 1.1), (.75, .85), (1.0, .55))]
        th = w * r.uniform(.28, .42)
        path(f"{name}_{k}", pts, [th * .8, th, th * .52, .002], m, 4)

# ---- 공용 신체: 관절 위치만 받아 각 디자인의 두께·장식으로 감싼다 -------------------------
def fist(name, c, grip, back, m, m2, k=1.0):
    c = V(c); g = V(grip).normalized(); b = V(back) - g * g.dot(V(back)); b.normalize(); s = g.cross(b).normalized()
    def P(a, h, e): return c + g * (a * k) + b * (h * k) + s * (e * k)
    skin(name, [[P(a, h, e) for h, e in ((.115, -.07), (.115, .07), (.04, .125), (-.07, .10), (-.07, -.10), (.04, -.125))] for a in (-.11, .11)], m)
    for i in range(4):
        a = -.082 + .055 * i
        path(f"{name}F{i}", [P(a, .105, .06), P(a, .04, .148), P(a, -.07, .12), P(a, -.095, 0)], [.029 * k] * 3 + [.022 * k], m2, 5, .006)
    path(f"{name}T", [P(.09, -.02, -.11), P(.15, -.085, -.05), P(.12, -.105, .04)], [.040 * k, .034 * k, .022 * k], m2, 5, .006)

def sword(grip, d, scale):
    with bpy.data.libraries.load(WOLF) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("KB_Sword")]
    parts = [o for o in dst.objects if o and o.type == 'MESH']
    cs = [o.location + V(c) for o in parts for c in o.bound_box]
    lo = V([min(c[i] for c in cs) for i in range(3)]); hi = V([max(c[i] for c in cs) for i in range(3)])
    g = V((lo.x + 1.12, (lo.y + hi.y) / 2, (lo.z + hi.z) / 2))
    d = V(d).normalized(); up = V((0, 0, 1)) if abs(d.z) < .9 else V((1, 0, 0))
    w = (up - d * up.dot(d)).normalized(); nr = d.cross(w)
    M = Matrix.Translation(V(grip)) @ Matrix((d, w, nr)).transposed().to_4x4() @ Matrix.Scale(scale, 4) @ Matrix.Translation(-g)
    colors = {"S_Dark": ((.050, .047, .062), .9, .35), "S_Rim": ((.24, .24, .30), 1, .3), "S_Silver": ((.52, .54, .60), 1, .25), "S_Black": ((.006, .005, .007), .5, .5),
              "S_Trim": ((.40, .22, .07), 1, .35), "S_Wrap": ((.075, .035, .030), 0, .8), "S_Glow": ((.40, .06, .02), 0, .5), "S_Blood": ((.46, .48, .54), 1, .3)}
    cache = {}
    for i, src in enumerate(parts):
        me = src.data.copy(); me.transform(Matrix.Translation(src.location)); me.transform(M)
        for k, mm in enumerate(me.materials):
            base = mm.name.split(".")[0].replace("C_KB_", "")
            if base not in cache:
                c, mt, ro = colors.get(base, (tuple(mm.diffuse_color[:3]), .5, .5))
                cache[base] = mat("Sw_" + base, c, mt, ro, 1.2 if "Glow" in base else 0, False)
            me.materials[k] = cache[base]
        sc.collection.objects.link(bpy.data.objects.new(f"Sword{i:03d}", me))

# =====================================================================
# A 월식 서약기사: 키 크고 가는 세로 실루엣. 얼굴 없는 첨탑 투구, 등 뒤의 깨진 월식 고리, 바닥까지 닿는 갈라진 법의
# =====================================================================
def design_a():
    IRON = mat("A_Iron", (.040, .040, .052), .92, .36); EDGE = mat("A_Edge", (.130, .132, .160), .95, .30)
    SILVER = mat("A_Silver", (.44, .45, .50), 1.0, .30); VOID = mat("A_Void", (.006, .005, .008), .2, .8, wear=False)
    ROBE = mat("A_Robe", (.090, .008, .016), 0, .90); ROBE2 = mat("A_Robe2", (.018, .015, .022), 0, .92)
    GLOW = mat("A_Glow", (1.0, .06, .015), 0, .5, 3.2)
    for s in (-1, 1):
        hip, knee, ank = V((s * .18, .02, 1.98)), V((s * (.23 if s > 0 else .27), -.10 if s < 0 else .02, 1.10)), V((s * (.27 if s > 0 else .35), -.16 if s < 0 else .10, .22))
        beam(f"Thigh{s}", hip, knee, ((0, .13, .13), (.35, .145, .15), (1, .085, .09)), IRON)
        beam(f"Greave{s}", knee, ank, ((-.10, .035, .06), (.04, .115, .14), (.24, .13, .15), (.70, .085, .095), (1.0, .078, .085)), EDGE)
        trim(f"Shin{s}", [knee + V((0, -.165, -.05)), knee.lerp(ank, .30) + V((0, -.185, 0)), ank + V((0, -.105, .02))], .012, SILVER)
        spike(f"KneeBlade{s}", knee + V((0, -.12, .02)), knee + V((s * .03, -.24, .33)), .075, IRON)
        ax, ay = ank.x, ank.y
        skin(f"Foot{s}", [[V((ax + dx * w, ay + y, z)) for dx, z in ((-1, 0), (1, 0), (.75, h * .62), (0, h), (-.75, h * .62))] for y, w, h in ((.15, .09, .22), (-.05, .12, .27), (-.30, .085, .13), (-.62, .004, .03))], IRON)
    torso("Pelvis", ((1.86, .17, .12, .02), (2.02, .24, .16, .02), (2.16, .17, .13, .02)), VOID)
    torso("Waist", ((2.12, .175, .135, .02), (2.30, .15, .12, .01), (2.44, .20, .15, 0)), IRON)
    for k in range(4):
        z = 2.14 + .08 * k
        torso(f"Rib{k}", ((z, .19 - .008 * k, .15 - .006 * k, .015), (z + .045, .185 - .008 * k, .145 - .006 * k, .015)), EDGE)
    torso("Chest", ((2.42, .215, .165, 0), (2.62, .37, .26, -.05), (2.88, .43, .25, -.03), (3.02, .27, .17, .01), (3.08, .13, .12, .02)), IRON)
    for s in (-1, 1):    # 가슴의 갈비 모양 은선
        for k in range(3):
            z = 2.80 - .12 * k
            trim(f"Bone{s}{k}", [(0, -.345 + .012 * k, z - .06), (s * .19, -.30 + .015 * k, z + .01), (s * (.35 - .05 * k), -.17, z + .12 - .02 * k)], .013, SILVER)
    trim("Sternum", [(0, -.24, 2.42), (0, -.355, 2.66), (0, -.33, 2.90), (0, -.19, 3.04)], .018, SILVER)
    slab("Gem", [(0, -.375, 2.86), (.07, -.365, 2.75), (0, -.385, 2.60), (-.07, -.365, 2.75)], .04, GLOW)
    # 높은 옷깃
    for s in (-1, 1):
        bent(f"Collar{s}", [[(s * .04, -.20, 3.00), (s * .24, -.10, 3.02), (s * .25, .12, 3.04), (s * .05, .21, 3.05)],
                            [(s * .10, -.23, 3.17), (s * .33, -.12, 3.30), (s * .34, .16, 3.44), (s * .07, .27, 3.40)]], EDGE, .035)
        trim(f"CollarRim{s}", [(s * .10, -.235, 3.17), (s * .33, -.125, 3.30), (s * .34, .165, 3.44), (s * .07, .275, 3.40)], .012, SILVER)
    # 투구: 눈·입 없는 첨탑 가면과 세로 빛 틈
    face = ((3.08, .085, .095, -.03), (3.20, .150, .165, -.045), (3.42, .165, .180, -.03), (3.62, .120, .140, .0), (3.86, .052, .070, .035), (4.10, .004, .006, .07))
    torso("Helm", face, EDGE)
    for s in (-1, 1):
        bent(f"Mask{s}", [[(s * .016, -.175, 3.06), (s * .020, -.262, 3.22), (s * .024, -.258, 3.43), (s * .016, -.205, 3.62), (s * .006, -.105, 3.86)],
                          [(s * .095, -.125, 3.11), (s * .150, -.170, 3.22), (s * .170, -.165, 3.42), (s * .120, -.125, 3.60), (s * .050, -.050, 3.80)]], IRON, .030)
        trim(f"MaskRim{s}", [(s * .095, -.140, 3.11), (s * .150, -.188, 3.22), (s * .170, -.183, 3.42), (s * .120, -.142, 3.60), (s * .045, -.068, 3.80)], .010, SILVER)
        spike(f"Temple{s}", (s * .15, .02, 3.38), (s * .34, .24, 3.92), .052, IRON)
    slab("Slit", [(-.014, -.215, 3.15), (.014, -.215, 3.15), (.009, -.232, 3.37), (.004, -.17, 3.64), (-.004, -.17, 3.64), (-.009, -.232, 3.37)], .030, GLOW)
    # 깨진 월식 고리
    c = V((0, .36, 3.40))
    def arc(r, a0, a1, th, m, name, y=0):
        pts = [c + V((r * math.cos(math.radians(a0 + (a1 - a0) * i / 26)), y, r * math.sin(math.radians(a0 + (a1 - a0) * i / 26)))) for i in range(27)]
        path(name, pts, [th * (.18 + .82 * math.sin(math.pi * (.06 + .88 * i / 26)) ** .5) for i in range(27)], m, 6, .008)
    arc(.76, -28, 232, .055, IRON, "Halo"); arc(.69, -12, 205, .014, GLOW, "HaloGlow", -.03); arc(.83, 20, 160, .016, SILVER, "HaloEdge")
    for i, a in enumerate((-8, 22, 55, 90, 125, 158, 188, 214)):
        u = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        spike(f"Ray{i}", c + u * .78, c + u * (1.28 if a == 90 else 1.12 if i % 2 else .98), .048 if i % 2 == 0 else .034, IRON)
    for s in (-1, 1):
        path(f"HaloArm{s}", [(s * .14, .20, 2.86), (s * .36, .34, 3.02), (s * .58, .36, 3.00)], [.035, .028, .02], IRON, 6, .006)
    # 어깨: 위로 솟는 세 겹 날개판
    for s in (-1, 1):
        for k, (r, z, lift) in enumerate(((.30, 2.99, .27), (.40, 2.89, .13), (.47, 2.77, .0))):
            bent(f"Wing{s}{k}", [[(s * .30, -.20, z - .02), (s * (.30 + r * .55), -.25 + .02 * k, z - .06), (s * (.34 + r), -.13, z + lift)],
                                 [(s * .27, 0, z + .10), (s * (.32 + r * .62), 0, z + .06), (s * (.40 + r * 1.12), .01, z + lift + .13)],
                                 [(s * .30, .21, z - .02), (s * (.30 + r * .55), .25 - .02 * k, z - .06), (s * (.34 + r), .15, z + lift)]], EDGE if k == 1 else IRON, .042)
            trim(f"WingRim{s}{k}", [(s * .31, -.215, z - .035), (s * (.30 + r * .55), -.268 + .02 * k, z - .075), (s * (.34 + r), -.145, z + lift - .01), (s * (.40 + r * 1.12), .01, z + lift + .13)], .011, SILVER)
    # 두 손으로 앞에 세워 짚은 검
    grip = V((0, -.80, 2.27))
    for s in (-1, 1):
        sh, el = V((s * .50, .02, 2.84)), V((s * .66, -.18, 2.30))
        hand = grip + V((s * .035, 0, .13 * s + .02))
        beam(f"Upper{s}", sh, el, ((0, .105, .11), (.4, .10, .10), (1, .07, .075)), IRON)
        beam(f"Vam{s}", el, hand, ((-.06, .05, .06), (.06, .105, .12), (.38, .125, .135), (.86, .070, .075)), EDGE, front=(s, -.4, .2))
        spike(f"Elbow{s}", el, el + V((s * .22, .22, -.10)), .085, IRON)
        trim(f"Cuff{s}", [el.lerp(hand, .38) + V((s * .135, 0, 0)), el.lerp(hand, .38) + V((0, -.14, .06)), el.lerp(hand, .38) + V((-s * .10, -.05, .04))], .012, SILVER)
        for i in range(2):    # 늘어진 소매 천
            cloth(f"Sleeve{s}{i}", lambda u, v, s=s, i=i, el=el, hand=hand: el.lerp(hand, .15 + .5 * u) + V((s * (.09 + .02 * i), .05 * i, -.06 - v * (.75 - .5 * u + .1 * i) - .04 * math.sin(u * 9))), 8, 8, ROBE if i else ROBE2)
        fist(f"Fist{s}", hand, (0, 0, 1), (s, -.35, 0), IRON, EDGE, .92)
    sword(grip, (0, -.035, -1), .43)
    # 법의: 앞이 트인 긴 천 갈래
    def robe(a0, a1, top, bot, rad, m, name, jag, seed):
        r = random.Random(seed); tips = [r.uniform(0, 1) for _ in range(7)]
        def f(u, v):
            a = math.radians(a0 + (a1 - a0) * u); i = min(int(u * 6), 5); w = u * 6 - i
            lo = bot + jag * (tips[i] * (1 - w) + tips[i + 1] * w) + jag * .7 * abs(math.sin(u * math.pi * 5)) ** .6
            z = top + (lo - top) * v
            rr = rad * (.55 + .85 * v ** .8) + .055 * math.sin(u * 24 + seed) * v
            return V((math.sin(a) * rr, .03 - math.cos(a) * rr * .72, z))
        cloth(name, f, 26, 18, m)
    for s in (-1, 1):
        robe(s * 26, s * 100, 2.14, .22, .36, ROBE2, f"RobeSide{s}", .20, 3 + s)
        robe(s * 94, s * 182, 2.18, .05, .40, ROBE, f"RobeBack{s}", .22, 9 + s)
        slab(f"HipPlate{s}", [(s * .12, -.215, 2.17), (s * .30, -.17, 2.19), (s * .37, -.22, 1.78), (s * .24, -.30, 1.45), (s * .16, -.27, 1.80)], .05, IRON)
        trim(f"HipRim{s}", [(s * .31, -.20, 2.18), (s * .38, -.25, 1.78), (s * .245, -.33, 1.46), (s * .155, -.30, 1.80)], .011, SILVER)
    cloth("Stole", lambda u, v: V(((u - .5) * (.20 + .05 * v), -.205 - .13 * v + .015 * math.sin(u * 7) * v, 2.10 - v * (1.55 - .22 * (1 - abs(u * 2 - 1))))), 10, 20, ROBE)
    for s in (-1, 1):
        trim(f"StoleRim{s}", [(s * (.10 + .025 * v), -.22 - .13 * v, 2.10 - v * 1.55) for v in (0, .25, .5, .75, 1)], .009, SILVER)
    torso("Belt", ((2.12, .215, .17, .015), (2.20, .205, .16, .015)), SILVER)
    def cape(u, v):
        q = u * 2 - 1
        lo = .12 + .30 * abs(math.sin(u * math.pi * 4.5)) ** .6 + .5 * u * u * .3
        z = 2.98 + (lo - 2.98) * v
        return V((q * (.36 + .62 * v), .27 + .55 * v ** .9 + .06 * math.sin(u * 21) * v - .16 * q * q * (1 - v), z))
    cloth("Cape", cape, 34, 26, ROBE2)

# =====================================================================
# B 설원 수문장: 넓고 무거운 역삼각 실루엣. 납작한 통투구의 십자 틈, 방패 같은 어깨, 흰 늑대 모피, 사슬
# =====================================================================
def design_b():
    IRON = mat("B_Iron", (.052, .054, .062), .90, .48); EDGE = mat("B_Edge", (.150, .152, .165), .92, .42)
    BRONZE = mat("B_Bronze", (.28, .165, .072), 1.0, .44); VOID = mat("B_Void", (.010, .010, .012), .3, .75, wear=False)
    CLOTHB = mat("B_Cloth", (.020, .045, .085), 0, .90); LEATHER = mat("B_Leather", (.075, .040, .022), 0, .70)
    PELT = mat("B_Pelt", (.60, .62, .66), 0, .95); PELT2 = mat("B_Pelt2", (.30, .33, .40), 0, .95)
    GLOW = mat("B_Glow", (1.0, .36, .02), 0, .5, 3.0)
    for s in (-1, 1):
        hip, knee, ank = V((s * .30, .03, 1.62)), V((s * .50, -.10, .93)), V((s * .60, .02, .30))
        beam(f"Thigh{s}", hip, knee, ((0, .22, .22), (.45, .26, .26), (1, .17, .18)), IRON)
        beam(f"Greave{s}", knee, ank, ((-.08, .13, .15), (.18, .21, .23), (.55, .235, .25), (1.0, .21, .22), (1.14, .22, .23)), EDGE)
        for t in (.40, .94):
            beam(f"Strap{s}{int(t * 100)}", knee, ank, ((t, .252, .266), (t + .09, .248, .262)), BRONZE)
        k = knee + V((0, -.17, .02))
        torso(f"Knee{s}", ((k.z - .17, .09, .06, k.y + .02), (k.z, .21, .14, k.y - .03), (k.z + .17, .12, .09, k.y)), IRON, k.x)
        stud(f"KneeStud{s}", k + V((0, -.215, 0)), .055, BRONZE)
        ax, ay = ank.x, ank.y
        for j, (y0, y1, w, h) in enumerate(((.22, -.06, .23, .32), (-.04, -.27, .245, .25), (-.25, -.50, .215, .18))):
            skin(f"Foot{s}{j}", [[V((ax + dx * wq, ay + y, z)) for dx, z in ((-1, 0), (1, 0), (.82, hq * .75), (0, hq), (-.82, hq * .75))] for y, wq, hq in ((y0, w, h), (y1, w * .92, h * .78))], IRON if j % 2 == 0 else EDGE)
    torso("Pelvis", ((1.48, .30, .22, .04), (1.70, .45, .30, .04), (1.92, .38, .27, .03)), VOID)
    torso("Belly", ((1.88, .40, .29, .02), (2.12, .47, .34, -.02), (2.30, .52, .36, -.05)), IRON)
    torso("Chest", ((2.22, .55, .39, -.07), (2.52, .78, .52, -.10), (2.84, .74, .47, -.03), (3.02, .50, .34, .10), (3.12, .24, .20, .12)), EDGE)
    for z, w, d, y in ((2.24, .575, .41, -.07), (2.53, .80, .535, -.10)):
        torso(f"Band{int(z * 100)}", ((z, w, d, y), (z + .075, w * 1.005, d * 1.005, y)), BRONZE)
    for s in (-1, 1):
        for i in range(3):
            stud(f"ChestStud{s}{i}", (s * (.16 + .17 * i), -.655 + .075 * i * i * .7, 2.66), .035, BRONZE)
    # 투구: 가슴에 파묻힌 납작 통투구
    drum = ((2.86, .22, .23, -.22), (3.04, .27, .29, -.26), (3.36, .25, .27, -.23), (3.44, .17, .19, -.20))
    torso("Helm", drum, IRON)
    torso("HelmCap", ((3.34, .272, .292, -.23), (3.40, .268, .288, -.23)), BRONZE)
    slab("CrossV", [(-.028, -.615, 2.91), (.028, -.615, 2.91), (.028, -.585, 3.34), (-.028, -.585, 3.34)], .03, BRONZE)
    for s in (-1, 1):
        slab(f"SlitBed{s}", [(s * .035, -.598, 3.130), (s * .20, -.505, 3.130), (s * .20, -.505, 3.215), (s * .035, -.598, 3.215)], .02, VOID)
        slab(f"Eye{s}", [(s * .050, -.618, 3.155), (s * .185, -.538, 3.160), (s * .185, -.538, 3.195), (s * .050, -.618, 3.188)], .018, GLOW)
        for i in range(3):
            for j in range(2):
                stud(f"Hole{s}{i}{j}", (s * (.075 + .048 * i), -.575 + .030 * i, 3.00 - .062 * j + .0), .015, VOID)
        path(f"Antler{s}", curve([(s * .24, -.20, 3.30), (s * .47, -.17, 3.36), (s * .58, -.22, 3.60), (s * .52, -.30, 3.82)], 10), [.085, .08, .074, .067, .059, .05, .042, .033, .024, .014, .003], BRONZE, 6, .006)
    # 어깨: 성문 방패 같은 판
    for s in (-1, 1):
        big = 1.0 if s > 0 else .86
        c = V((s * .95, .02, 2.92))
        def pt(x, y, z, c=c, big=big, s=s): return c + V((s * x * big, y * big, z * big))
        for k, (dx, dz, m) in enumerate(((0, 0, IRON), (.075, -.17, EDGE), (.13, -.32, IRON))):
            sc_ = 1 - .09 * k
            rows = [[pt(dx - .36 * sc_, y * sc_, dz + .02), pt(dx - .02, y * 1.08 * sc_, dz + .27 * sc_), pt(dx + .30 * sc_, y * 1.04 * sc_, dz + .10), pt(dx + .40 * sc_, y * .92 * sc_, dz - .20 * sc_)] for y in (-.46, -.16, .18, .46)]
            bent(f"Pld{s}{k}", rows, m, .075 * big, .018)
            for yy in (-.47, .47):
                trim(f"PldRim{s}{k}{yy}", [rows[0 if yy < 0 else 3][i] + V((0, -.02 if yy < 0 else .02, 0)) for i in range(4)], .024, BRONZE)
            trim(f"PldLip{s}{k}", [rows[j][3] + V((s * .015, 0, -.01)) for j in range(4)], .024, BRONZE)
            for j in (1, 2):
                stud(f"PldStud{s}{k}{j}", rows[j][2] + V((s * .04, 0, .045)), .034, BRONZE)
        torso(f"PldFill{s}", ((2.55, .24 * big, .31 * big, .02), (2.82, .34 * big, .39 * big, .02), (3.04, .22 * big, .29 * big, .02)), VOID, s * 1.0)
        if s > 0:
            for i, y in enumerate((-.24, .04, .30)):
                spike(f"PldSpk{i}", pt(.02, y, .27), pt(.15, y * 1.2, .66 - .06 * abs(i - 1)), .085, EDGE)
    # 팔: 오른손은 검을 어깨에 걸치고, 왼손은 쥔 주먹
    grip = V((-.80, -.62, 2.28))
    arms = {-1: (V((-.88, .02, 2.74)), V((-1.22, -.20, 2.14)), grip, (0.10, .62, .78)),
            1: (V((.90, .02, 2.74)), V((1.24, -.02, 2.08)), V((1.25, -.30, 1.52)), (0, -.2, 1))}
    for s, (sh, el, hand, gd) in arms.items():
        beam(f"Upper{s}", sh, el, ((0, .18, .19), (.5, .19, .20), (1, .13, .14)), IRON)
        stud(f"Couter{s}", el, .17, EDGE)
        beam(f"Vam{s}", el, hand, ((.05, .14, .15), (.22, .22, .23), (.55, .24, .25), (.84, .15, .16)), EDGE, front=(s, -.5, 0))
        beam(f"VamBand{s}", el, hand, ((.50, .252, .262), (.62, .232, .242)), BRONZE, front=(s, -.5, 0))
        spike(f"Elbow{s}", el, el + V((s * .22, .30, -.06)), .12, IRON)
        fist(f"Fist{s}", hand, gd, (s * .6, -.8, .1), IRON, EDGE, 1.35)
    sword(grip, (.10, .72, .69), .52)
    # 허리: 사슬, 겹판, 앞 깃발천
    torso("Belt", ((1.86, .43, .32, .02), (2.00, .435, .325, .01)), LEATHER)
    for i in range(34):
        t = i / 33; x = -.46 + .92 * t; z = 1.88 - .30 * math.sin(math.pi * t); y = -.385 + .30 * abs(x) ** 2 - .05 * math.sin(math.pi * t)
        bm = bmesh.new()
        ring = [V((x + .042 * math.cos(a), y + (.018 * math.sin(a) if i % 2 else 0), z + (.030 * math.sin(a) if i % 2 == 0 else .012 * math.sin(a)))) for a in (j * math.tau / 8 for j in range(9))]
        bm.free(); path(f"Chain{i}", ring, [.011] * 9, EDGE, 4)
    for s in (-1, 1):
        for k in range(3):
            z = 1.86 - .20 * k; o = .035 * k
            bent(f"Tas{s}{k}", [[(s * .17, -.37 - o, z), (s * .42, -.31 - o, z + .01), (s * (.58 + o), -.06, z + .01), (s * (.55 + o), .24, z)],
                                [(s * .19, -.42 - o, z - .27), (s * .47, -.36 - o, z - .25), (s * (.66 + o), -.07, z - .24), (s * (.62 + o), .28, z - .26)]], IRON if k % 2 == 0 else EDGE, .06, .016)
            trim(f"TasRim{s}{k}", [(s * .19, -.455 - o, z - .27), (s * .475, -.395 - o, z - .25), (s * (.695 + o), -.075, z - .24)], .017, BRONZE)
    cloth("Tabard", lambda u, v: V(((u - .5) * (.32 + .08 * v), -.43 - .10 * v + .022 * math.sin(u * 9) * v, 1.90 - v * (1.36 - .18 * (1 - abs(u * 2 - 1))))), 12, 16, CLOTHB, .026)
    for s in (-1, 1):
        trim(f"TabRim{s}", [(s * (.16 + .04 * v), -.445 - .10 * v, 1.90 - v * 1.36) for v in (0, .33, .66, 1)], .015, BRONZE)
    for r, y, m in ((.095, -.505, BRONZE), (.062, -.522, CLOTHB)):
        slab(f"Sigil{int(r * 1000)}", [(r * math.cos(i * math.tau / 10), y, 1.43 + r * math.sin(i * math.tau / 10)) for i in range(10)], .02, m)
    # 흰 늑대 모피 망토: 어깨와 등을 덮는다
    torso("PeltCore", ((2.62, .66, .38, .22), (2.96, .62, .34, .22), (3.14, .30, .24, .14)), PELT2, bevel=0)
    rnd = random.Random(4); n = 0
    for row, (z, w, d, ln, m, cnt) in enumerate(((2.40, .74, .48, .62, PELT2, 15), (2.66, .78, .46, .52, PELT, 15), (2.90, .66, .40, .42, PELT, 14), (3.08, .42, .30, .30, PELT, 10))):
        for i in range(cnt):
            a = math.radians(-8 + 196 * (i + .5) / cnt + rnd.uniform(-5, 5))
            p = V((math.cos(a) * w, .20 + math.sin(a) * d, z + rnd.uniform(-.04, .04))); o = V((math.cos(a), math.sin(a), 0))
            fur(f"Pelt{row}_{i}", p, V((0, 0, -1)) + o * .30, o, .12, ln * rnd.uniform(.85, 1.2), m, row * 50 + i)
    for s in (-1, 1):
        for i, (x, y, z, ln) in enumerate(((.27, -.42, 3.02, .36), (.43, -.43, 3.02, .50), (.59, -.37, 3.03, .54), (.72, -.24, 3.08, .46), (.36, -.30, 3.13, .30), (.55, -.20, 3.17, .34))):
            fur(f"Ruff{s}{i}", (s * x, y, z), (s * .38, -.30, -1), (s * .2, -1, .45), .11, ln, PELT if i != 2 else PELT2, 400 + s * 10 + i, 13)
    def cape(u, v):
        q = u * 2 - 1
        lo = .20 + .24 * abs(math.sin(u * math.pi * 3.5 + .4)) ** .7
        z = 2.72 + (lo - 2.72) * v
        return V((q * (.66 + .36 * v), .55 + .34 * v + .06 * math.sin(u * 19) * v - .22 * q * q * (1 - v * .5), z))
    cloth("Cape", cape, 30, 22, CLOTHB, .028)

# =====================================================================
# C 송곳니 검객: 날렵한 사선 실루엣. 늑대 주둥이형 면갑과 뒤로 뻗은 칼날 귀, 비대칭 모피, 갈라진 긴 코트, 붉은 목도리
# =====================================================================
def design_c():
    IRON = mat("C_Iron", (.030, .030, .036), .90, .38); EDGE = mat("C_Edge", (.20, .205, .23), .98, .28)
    COPPER = mat("C_Copper", (.36, .13, .060), 1.0, .38); LEATHER = mat("C_Leather", (.040, .028, .026), 0, .62)
    COAT = mat("C_Coat", (.020, .018, .024), 0, .82); SCARF = mat("C_Scarf", (.30, .012, .012), 0, .86)
    PELT = mat("C_Pelt", (.52, .53, .57), 0, .95); PELT2 = mat("C_Pelt2", (.17, .18, .22), 0, .95)
    GLOW = mat("C_Glow", (1.0, .028, .008), 0, .5, 3.4)
    # 낮게 벌린 자세
    legs = {-1: (V((-.19, .06, 1.80)), V((-.52, -.34, 1.10)), V((-.64, -.30, .24))),
            1: (V((.19, .08, 1.80)), V((.45, .14, 1.02)), V((.76, .52, .26)))}
    for s, (hip, knee, ank) in legs.items():
        beam(f"Thigh{s}", hip, knee, ((0, .14, .15), (.35, .165, .175), (1, .095, .10)), LEATHER)
        beam(f"Cuisse{s}", hip, knee, ((.30, .17, .185), (.62, .15, .165), (.94, .108, .115)), IRON)
        for t in (.12, .22):
            beam(f"Strap{s}{int(t * 100)}", hip, knee, ((t, .165, .175), (t + .045, .165, .175)), LEATHER)
        beam(f"Greave{s}", knee, ank, ((-.06, .06, .08), (.10, .125, .15), (.30, .145, .175), (.72, .080, .095), (1.0, .075, .088)), IRON)
        d = (ank - knee).normalized(); _, f = frame(d)
        trim(f"Shin{s}", [knee + f * .17 - d * .02, knee.lerp(ank, .30) + f * .21, ank + f * .095], .012, COPPER)
        spike(f"KneeFang{s}", knee + V((0, -.12, 0)), knee + V((s * .06, -.34, .24)), .085, EDGE)
        stud(f"Knee{s}", knee + V((0, -.10, 0)), .105, IRON)
        beam(f"CalfBlade{s}", knee, ank, ((.22, .018, .05), (.45, .012, .02)), EDGE)
        spike(f"Spur{s}", ank + V((0, .08, -.02)), ank + V((s * .05, .36, .12)), .05, EDGE)
        ax, ay = ank.x, ank.y
        toe = V((s * .35, -1, 0)).normalized(); side = V((-toe.y, toe.x, 0))
        skin(f"Foot{s}", [[ank + toe * a + side * (dx * w) + V((0, 0, z - ank.z)) for dx, z in ((-1, 0), (1, 0), (.7, h * .65), (0, h), (-.7, h * .65))] for a, w, h in ((-.14, .085, .22), (.06, .12, .27), (.30, .09, .13), (.60, .004, .04))], IRON)
        for c_ in (-.07, .07):
            spike(f"Claw{s}{c_}", ank + toe * .38 + side * c_ + V((0, 0, .075 - ank.z)), ank + toe * .62 + side * c_ * 1.6 + V((0, 0, .015 - ank.z)), .03, EDGE)
    torso("Pelvis", ((1.66, .16, .12, .07), (1.84, .25, .17, .07), (1.98, .18, .13, .05)), LEATHER)
    torso("Waist", ((1.94, .185, .14, .05), (2.14, .165, .125, .0), (2.30, .23, .17, -.05)), LEATHER)
    torso("Chest", ((2.26, .24, .18, -.05), (2.46, .39, .27, -.13), (2.70, .45, .27, -.13), (2.84, .30, .19, -.09), (2.92, .13, .12, -.08)), IRON)
    for k in range(3):
        z = 2.00 + .10 * k
        for s in (-1, 1):
            slab(f"Lame{s}{k}", [(0, -.185 - .02 * k, z - .045), (s * .18, -.145 - .03 * k, z + .03), (s * .175, -.14 - .03 * k, z + .115), (0, -.19 - .022 * k, z + .04)], .035, IRON if k % 2 == 0 else EDGE)
    for s in (-1, 1):    # 가슴을 가로지르는 가죽끈
        trim(f"Harness{s}", [(s * .36, -.28, 2.76), (s * .10, -.425, 2.55), (-s * .20, -.30, 2.24)], .026, LEATHER)
        bent(f"Pec{s}", [[(s * .02, -.455, 2.47), (s * .25, -.385, 2.50), (s * .41, -.22, 2.62)], [(s * .02, -.39, 2.80), (s * .22, -.35, 2.84), (s * .35, -.20, 2.82)]], IRON, .035)
        trim(f"PecRim{s}", [(s * .02, -.482, 2.47), (s * .25, -.41, 2.50), (s * .42, -.24, 2.62)], .012, COPPER)
    stud("Clasp", (0, -.455, 2.535), .068, COPPER); stud("ClaspEye", (0, -.515, 2.535), .030, GLOW)
    # 투구: 늑대 주둥이 면갑 (머리는 앞으로 낮게)
    hc = V((0, -.17, 3.10))
    def H(x, y, z): return hc + V((x, y, z))
    def hring(y, w, lo, hi): return [H(x, y, z) for x, z in ((0, hi), (w * .72, hi - (hi - lo) * .14), (w, lo + (hi - lo) * .52), (w * .74, lo), (-w * .74, lo), (-w, lo + (hi - lo) * .52), (-w * .72, hi - (hi - lo) * .14))]
    skin("Skull", [hring(*r) for r in ((.22, .070, -.05, .13), (.12, .160, -.13, .22), (-.04, .180, -.15, .235), (-.17, .155, -.13, .17))], IRON)
    skin("Snout", [hring(*r) for r in ((-.15, .135, -.115, .085), (-.30, .082, -.115, .005), (-.46, .045, -.120, -.050), (-.54, .006, -.115, -.095))], EDGE)
    skin("Jaw", [hring(*r) for r in ((-.02, .14, -.215, -.130), (-.22, .088, -.205, -.135), (-.43, .028, -.170, -.135))], IRON)
    for s in (-1, 1):
        slab(f"EyeBed{s}", [H(s * .045, -.225, .085), H(s * .150, -.150, .150), H(s * .150, -.160, .070), H(s * .060, -.230, .040)], .025, COAT)
        slab(f"Eye{s}", [H(s * .060, -.245, .072), H(s * .138, -.186, .122), H(s * .124, -.200, .082), H(s * .070, -.243, .056)], .016, GLOW)
        bent(f"Brow{s}", [[H(s * .010, -.255, .110), H(s * .175, -.15, .190), H(s * .195, .03, .215)], [H(s * .010, -.180, .185), H(s * .120, -.09, .265), H(s * .15, .05, .275)]], EDGE, .032)
        for i in range(3):
            trim(f"Gill{s}{i}", [H(s * (.095 - .018 * i), -.262 - .062 * i, -.030 - .008 * i), H(s * (.125 - .022 * i), -.240 - .060 * i, -.100)], .008, COAT)
        for i, (y, x) in enumerate(((-.43, .052), (-.34, .074), (-.24, .105))):
            spike(f"Fang{s}{i}", H(s * x, y, -.105), H(s * x * .96, y - .012, -.185 + .018 * i), .017, EDGE)
        # 뒤로 뻗는 칼날 귀 두 겹
        slab(f"Ear{s}", [H(s * .115, -.02, .19), H(s * .165, .10, .15), H(s * .33, .62, .46), H(s * .20, .22, .34)], .034, IRON)
        trim(f"EarRim{s}", [H(s * .115, -.02, .20), H(s * .20, .22, .355), H(s * .335, .625, .47)], .010, COPPER)
        slab(f"Ear2{s}", [H(s * .17, .02, .04), H(s * .17, .14, -.01), H(s * .36, .50, .13), H(s * .23, .18, .13)], .028, EDGE)
    trim("Ridge", [H(0, -.53, -.092), H(0, -.30, .012), H(0, -.17, .19), H(0, -.03, .255), H(0, .12, .24), H(0, .23, .13)], .013, COPPER)
    # 목도리: 목을 감고 뒤로 길게 날린다
    for k in range(3):
        torso(f"Wrap{k}", ((2.82 + .055 * k, .235 - .028 * k, .215 - .02 * k, -.11), (2.875 + .055 * k, .205 - .028 * k, .19 - .02 * k, -.11)), SCARF, bevel=.02)
    for i, (dx, dz, ln) in enumerate(((.06, 0, 1.75), (-.08, -.07, 1.25))):
        def tail(u, v, dx=dx, dz=dz, ln=ln, i=i):
            base = V((dx + .52 * v * v + .10 * i, .10 + ln * v, 2.93 + dz + .20 * math.sin(v * 4.4 + i * 1.6) * v - .35 * v))
            wid = .26 * (1 - .65 * v) + .02
            return base + V((.05 * math.sin(v * 9 + i), 0, (u - .5) * wid * (1 - .5 * (v > .93) * abs(u - .5) * 2)))
        cloth(f"Scarf{i}", tail, 5, 30, SCARF, .02)
    # 어깨: 왼쪽은 겹친 송곳니 판, 오른쪽은 작은 판 + 모피
    c = V((.55, -.07, 2.74))
    for k in range(4):
        o = V((.075 * k, 0, -.085 * k)); r = 1 - .10 * k
        rows = [[c + o + V((x * r, y * r, z * r)) for x, z in ((-.22, .10), (.04, .19), (.25, .03), (.34 + .03 * k, -.15))] for y in (-.27, 0, .27)]
        rows[1] = [p + V((0, 0, .055)) for p in rows[1]]
        bent(f"Pld{k}", rows, IRON if k % 2 == 0 else EDGE, .040)
        trim(f"PldRim{k}", [rows[0][3], rows[1][3], rows[2][3]], .012, COPPER)
        spike(f"PldFang{k}", rows[1][2], rows[1][2] + V((.30 - .03 * k, .12 + .03 * k, .34 - .07 * k)), .060 - .006 * k, EDGE)
    c = V((-.53, -.07, 2.73))
    rows = [[c + V((-x, y, z)) for x, z in ((-.19, .11), (.04, .17), (.24, -.01), (.28, -.17))] for y in (-.23, 0, .23)]
    bent("PldR", rows, IRON, .045); trim("PldRRim", [rows[0][3], rows[1][3], rows[2][3]], .012, COPPER)
    rnd = random.Random(12)
    for row, (rz, rr, ln, m, cnt) in enumerate(((2.86, .30, .55, PELT2, 9), (2.96, .22, .42, PELT, 9), (3.03, .13, .28, PELT, 6))):
        for i in range(cnt):
            a = math.radians(30 + 270 * (i + .5) / cnt + rnd.uniform(-8, 8))
            p = V((-.46 + math.cos(a) * rr, .02 - math.sin(a) * rr * .9, rz + .02 * math.sin(a)))
            o = V((math.cos(a), -math.sin(a), .35))
            fur(f"Fur{row}_{i}", p, V((o.x * .7, o.y * .7 + .25, -1)), o, .082, ln * rnd.uniform(.85, 1.2), m, 700 + row * 40 + i, 9)
    # 팔: 오른손에 검을 낮게 끌고, 왼손은 발톱 건틀릿을 앞으로
    grip = V((-.98, -.20, 1.86))
    arms = {-1: (V((-.50, -.06, 2.68)), V((-.86, .16, 2.22)), grip, (-.50, .58, -.45)),
            1: (V((.52, -.08, 2.68)), V((.90, -.20, 2.24)), V((.74, -.78, 2.22)), (-.4, -.1, 1))}
    for s, (sh, el, hand, gd) in arms.items():
        beam(f"Upper{s}", sh, el, ((0, .11, .115), (.4, .108, .112), (1, .078, .08)), LEATHER)
        beam(f"Rere{s}", sh, el, ((.30, .125, .13), (.72, .10, .105)), IRON)
        stud(f"Couter{s}", el, .098, EDGE)
        spike(f"Elbow{s}", el, el + (el - hand).normalized() * .20 + V((s * .12, .12, .05)), .070, EDGE)
        big = 1.18 if s > 0 else 1.0
        beam(f"Vam{s}", el, hand, ((.06, .080, .09), (.22, .12 * big, .135 * big), (.46, .135 * big, .15 * big), (.90, .072, .078)), IRON, front=(s, -.3, .5))
        for i, t in enumerate((.26, .44, .62)):
            p = el.lerp(hand, t) + V((s * .13, .02, .05))
            spike(f"VamFin{s}{i}", p, p + V((s * .14, .13, .12)), .042, EDGE)
        beam(f"Cuff{s}", el, hand, ((.74, .100, .108), (.81, .090, .098)), COPPER, front=(s, -.3, .5))
        fist(f"Fist{s}", hand, gd, (s * .7, -.6, .2), IRON, EDGE, 1.02)
    d = (V((.74, -.78, 2.22)) - V((.90, -.20, 2.24))).normalized()
    for i in range(3):
        b = V((.74, -.78, 2.22)) + V((-.06 + .065 * i, -.07, .09))
        path(f"Talon{i}", [b, b + d * .17 + V((0, 0, .02)), b + d * .30 + V((0, 0, -.07))], [.030, .019, .002], EDGE, 5, .004)
    sword(grip, (-.50, .58, -.45), .55)
    torso("Belt", ((1.90, .235, .175, .05), (2.00, .22, .165, .045)), LEATHER)
    stud("Buckle", (0, -.17, 1.95), .06, COPPER)
    # 갈라진 긴 코트 자락: 바람에 뒤로
    def coat(a0, a1, lo, flare, m, name, seed):
        def f(u, v):
            a = math.radians(a0 + (a1 - a0) * u)
            bot = lo + .34 * abs(u - .5) * 0 + .30 * (1 - math.sin(math.pi * u)) + .10 * abs(math.sin(u * 13 + seed))
            z = 1.96 + (bot - 1.96) * v
            r = .25 + .36 * v
            return V((math.sin(a) * r + flare[0] * v * v, .06 - math.cos(a) * r * .8 + flare[1] * v ** 1.6 + .045 * math.sin(u * 17 + seed) * v, z + flare[2] * v ** 3))
        cloth(name, f, 16, 18, m, .022)
        trim(name + "Hem", [f(i / 12, 1) for i in range(13)], .009, COPPER)
    coat(-100, -52, .70, (-.16, .22, .10), COAT, "CoatR", 1)
    coat(58, 106, .62, (.30, .20, .06), COAT, "CoatL", 2)
    coat(112, 176, .34, (.34, .70, .16), COAT, "TailL", 3)
    coat(184, 248, .46, (.04, .82, .30), COAT, "TailR", 4)
    for s in (-1, 1):
        slab(f"Hip{s}", [(s * .09, -.17, 1.94), (s * .27, -.12, 1.97), (s * .37, -.18, 1.60), (s * .24, -.25, 1.30), (s * .13, -.22, 1.62)], .045, IRON)
        trim(f"HipRim{s}", [(s * .28, -.15, 1.96), (s * .38, -.21, 1.60), (s * .245, -.28, 1.31), (s * .125, -.25, 1.62)], .011, COPPER)
    cloth("Sash", lambda u, v: V(((u - .5) * .15 - .05 - .10 * v, -.19 - .12 * v + .02 * math.sin(v * 8), 1.92 - .95 * v - .08 * (v > .9) * u)), 6, 16, SCARF)

{"A": design_a, "B": design_b, "C": design_c}[KEY]()

# ---- 조명·렌더 ---------------------------------------------------------------
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples = 48; sc.eevee.use_raytracing = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .2
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes["Background"]; bg.inputs["Color"].default_value = (.40, .37, .37, 1); bg.inputs["Strength"].default_value = .85
for name, d, e, col in (("key", (-.55, -.75, .65), 4.0, (1, .93, .84)), ("fill", (.9, -.45, .12), 1.4, (.70, .79, 1)),
                        ("rim", (.55, .85, .45), 5.2, (1, .80, .66)), ("rim2", (-.85, .55, .25), 3.0, (.70, .80, 1))):
    l = bpy.data.lights.new(name, 'SUN'); l.energy = e; l.color = col; l.angle = .15
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.rotation_euler = V(d).to_track_quat("Z", "Y").to_euler()
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'
sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); tris = 0; pts = []; body = []
for o in [o for o in sc.objects if o.type == "MESH"]:
    e = o.evaluated_get(dg); me = e.to_mesh(); me.calc_loop_triangles(); tris += len(me.loop_triangles)
    ws = [e.matrix_world @ v.co for v in me.vertices]; pts += ws
    if not o.name.startswith("Sword"):
        body += ws
    e.to_mesh_clear()
print("STAT", KEY, "tris", tris, "body z", round(min(p.z for p in body), 2), round(max(p.z for p in body), 2), "sword low", round(min(p.z for p in pts), 2))
bpy.ops.wm.save_as_mainfile(filepath=OUT + f"concept_{KEY}.blend")
for name, d in (("front", (0, -1, .05)), ("c34", (.62, -1, .20)), ("side", (1, -.001, .05)), ("back", (-.5, 1, .22))):
    d = V(d).normalized(); right = (-d).cross(V((0, 0, 1))).normalized(); up = right.cross(-d).normalized()
    us = [p.dot(right) for p in pts]; vs = [p.dot(up) for p in pts]
    cu, cv = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
    target = right * cu + up * cv
    sc.render.resolution_x, sc.render.resolution_y = 1000, 1200
    cam.data.ortho_scale = 5.9
    # 모든 안을 같은 축척으로, 화면 중심만 맞춘다
    target = right * cu + up * 2.2
    cam.location = target + d * 25; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    sc.render.filepath = OUT + f"{KEY}_{name}.png"; bpy.ops.render.render(write_still=True)
print("ok")
