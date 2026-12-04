# 3단계: 섞은 안(M)의 몸은 그대로 두고 머리만 각진 메시로 새로 만든 얼굴 3안.
# 머리 좌표 (x, f, u): 원점은 두 눈 사이, f는 앞, u는 위.
# 치수는 refs/의 조각 시트(정면)와 늑대 옆모습 사진에서 쟀다.
import bpy, bmesh, math, random, json
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

OUT = r"D:/BossRaid_Arena/.superpowers/wolf3d/"

src = open(OUT + "wolf_stance.py", encoding="utf-8").read().split("CANDIDATES = {")[0]
def swap(text, start, end, new):
    i, j = text.index(start), text.index(end)
    return text[:i] + new + text[j:]
src = src.replace('SCENE = "WolfStance"', 'SCENE = "WolfFace"')
src = swap(src, "    # 머리: 두개골", "    # 앞다리", "")
src = swap(src, "    # 코, 눈", "def box(", "    grip = head(tag, offset, H, p['face'])\n    sword(tag, grip, p['blade'], offset)\n    return tris\n\n")
exec(src)

FURD = material("W_FurDark", (0.17, 0.17, 0.20))
FURL = material("W_FurLight", (0.76, 0.76, 0.78))
BLACK = material("W_Black", (0.012, 0.010, 0.012))
NOSE = material("W_Nose", (0.045, 0.045, 0.052))
TOOTH = material("W_Tooth", (0.85, 0.80, 0.66))
GUM = material("W_Gum", (0.20, 0.035, 0.04))
IRIS = material("W_Iris", (1.0, 0.62, 0.04))
SCAR = material("W_Scar", (0.55, 0.30, 0.28))
MATS = [FUR, FURD, FURL, BLACK, NOSE, TOOTH, GUM, IRIS, SCAR]
FI, DI, LI, KI, NI, TI, GI, EI, SI = range(9)

# (f, [정수리, 콧등 모서리, 눈두덩 바깥, 광대, 입술, 바닥]) 각 점은 (x, u)
UPPER = [
    (-0.55, [(0, .27), (.24, .25), (.44, .07), (.46, -.22), (.28, -.40), (0, -.42)]),
    (-0.30, [(0, .31), (.24, .29), (.45, .08), (.50, -.22), (.30, -.40), (0, -.40)]),
    (-0.06, [(0, .18), (.13, .17), (.31, .07), (.43, -.18), (.25, -.36), (0, -.34)]),
    (0.12,  [(0, .025), (.085, .015), (.165, -.085), (.27, -.27), (.20, -.37), (0, -.35)]),
    (0.34,  [(0, -.075), (.085, -.09), (.15, -.18), (.20, -.30), (.155, -.385), (0, -.36)]),
    (0.54,  [(0, -.175), (.085, -.19), (.125, -.255), (.145, -.34), (.11, -.395), (0, -.37)]),
    (0.62,  [(0, -.215), (.065, -.23), (.090, -.285), (.095, -.345), (.07, -.385), (0, -.37)]),
]
UPPER_COLOR = [  # 구간(뒤→앞)마다 위에서 아래로 5면
    [FI, FI, FI, FI, KI],
    [DI, LI, FI, LI, KI],
    [DI, LI, FI, LI, KI],
    [DI, FI, LI, LI, KI],
    [DI, FI, LI, LI, KI],
    [DI, FI, LI, LI, KI],
]
HINGE, GRIP_F = -0.22, 0.24        # 입꼬리(턱 경첩)와 손잡이를 무는 위치
JAW = [  # 다문 상태. [혀, 아랫입술, 입술 아래, 턱 아래, 턱 끝선]
    (-0.36, [(0, -.40), (.25, -.39), (.31, -.45), (.21, -.59), (0, -.62)]),
    (HINGE, [(0, -.40), (.265, -.39), (.285, -.435), (.19, -.60), (0, -.63)]),
    (0.00,  [(0, -.42), (.205, -.39), (.218, -.428), (.13, -.57), (0, -.59)]),
    (0.30,  [(0, -.42), (.138, -.39), (.146, -.422), (.092, -.538), (0, -.558)]),
    (0.52,  [(0, -.42), (.085, -.39), (.090, -.418), (.047, -.502), (0, -.518)]),
]
JAW_COLOR = [[GI, KI, LI, LI]] * 4
NOSE_RINGS = [
    (0.585, [(0, -.200), (.085, -.222), (.100, -.305), (.065, -.375), (0, -.385)]),
    (0.665, [(0, -.202), (.082, -.222), (.092, -.298), (.048, -.352), (0, -.360)]),
    (0.715, [(0, -.238), (.048, -.248), (.054, -.292), (.026, -.328), (0, -.335)]),
]

def face_(bm, pts, mi):
    f = bm.faces.new([bm.verts.new(p) for p in pts]); f.material_index = mi
    return f

def loft(bm, rings, colors):
    full = []
    for f, half in rings:
        right = [Vector((x, f, u)) for x, u in half]
        left = [Vector((-v.x, v.y, v.z)) for v in right[-2:0:-1]]
        full.append(right + left)
    verts = [[bm.verts.new(p) for p in ring] for ring in full]
    n, half = len(verts[0]), len(rings[0][1]) - 1
    for s in range(len(verts) - 1):
        for j in range(n):
            k = (j + 1) % n
            seg = j if j < half else n - 1 - j
            quad = (verts[s][j], verts[s][k], verts[s + 1][k], verts[s + 1][j])
            for tri in ((0, 1, 2), (0, 2, 3)):
                f = bm.faces.new([quad[t] for t in tri]); f.material_index = colors[s][seg]
    for end, mi in ((verts[0], colors[0][0]), (verts[-1], colors[-1][2])):
        f = bm.faces.new(end); f.material_index = mi

def tuft(bm, base, tip, width, thick, mi):
    base, tip = Vector(base), Vector(tip)
    d = (tip - base).normalized()
    side = d.cross(Vector((1, 0, 0)))
    if side.length < 0.1: side = d.cross(Vector((0, 0, 1)))
    side.normalize(); out = d.cross(side).normalized()
    ring = [base + side * width * 0.5, base + out * thick, base - side * width * 0.5, base - out * thick]
    for i in range(4):
        face_(bm, (ring[i], ring[(i + 1) % 4], tip), mi)

def clump(bm, base, tip, width, thick, mi):
    # 끝이 세 갈래로 갈라지고 아래로 처지는 털 뭉치
    base, tip = Vector(base), Vector(tip)
    d = tip - base
    side = d.cross(Vector((1, 0, 0)))
    if side.length < 0.1: side = d.cross(Vector((0, 0, 1)))
    side.normalize(); out = d.cross(side).normalized()
    if out.x * base.x < 0: out = -out
    droop = Vector((0, 0, -.07))
    def ring(c, w, t): return [c + side * w * .5, c + out * t, c - side * w * .5, c - out * t * .5]
    a, b = ring(base, width * .8, thick), ring(base + d * .45 + out * thick * .5, width, thick * .8)
    for i in range(4):
        face_(bm, (a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]), mi)
    for end, i, j in ((tip + droop, 1, 3), (base + d * .80 + side * width * .55 + droop * .6, 0, 1), (base + d * .76 - side * width * .55 + droop * .6, 1, 2)):
        for k in range(4):
            face_(bm, (b[k], b[(k + 1) % 4], end), mi) if (i, j) == (1, 3) else None
        if (i, j) != (1, 3):
            root = base + d * .38
            corner = b[0] if i == 0 else b[2]
            face_(bm, (root + out * thick, corner, end), mi); face_(bm, (corner, root - out * thick * .4, end), mi)
            face_(bm, (root - out * thick * .4, root + out * thick, end), mi)

def lockfur(bm, base, tip, width, thick, mi):
    # 두 마디로 꺾여 끝이 늘어지는 털 (몸의 털 뭉치와 같은 결)
    base, tip = Vector(base), Vector(tip)
    d = tip - base
    tuft(bm, base, base + d * .66, width, thick, mi)
    tuft(bm, base + d * .36, base + d * .98 + Vector((0, 0, -.16)), width * .7, thick * .7, mi)

def leaf(bm, base, tip, width, n, mi):
    # 귀 안쪽 면에 납작하게 붙는 털 한 가닥
    d = tip - base
    side = n.cross(d).normalized() * width * 0.5
    c = base + d * 0.4 + n * width * 0.32
    rim = [base - side * 0.7, base + d * 0.42 - side, tip, base + d * 0.42 + side, base + side * 0.7]
    for i in range(len(rim)):
        face_(bm, (rim[i], rim[(i + 1) % len(rim)], c), mi)

def cone(bm, base, tip, radius, mi, sides=4):
    base, tip = Vector(base), Vector(tip)
    d = (tip - base).normalized()
    a = d.cross(Vector((0, 1, 0)))
    if a.length < 0.1: a = d.cross(Vector((1, 0, 0)))
    a.normalize(); b = d.cross(a)
    ring = [base + (a * math.cos(t) + b * math.sin(t)) * radius for t in (i * math.tau / sides for i in range(sides))]
    for i in range(sides):
        face_(bm, (ring[i], ring[(i + 1) % sides], tip), mi)
    face_(bm, ring[::-1], mi)

def blob(bm, p, r, scale, mi, sub=1):
    res = bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r, matrix=Matrix.Translation(p) @ Matrix.Diagonal((*scale, 1)))
    for v in res["verts"]:
        for f in v.link_faces: f.material_index = mi

def head(tag, offset, H, v):
    rng = random.Random(11)
    bm = bmesh.new()
    wide, mz, lift = v["wide"], v["muzzle"], v["lip"]
    def shape(rings, snarl):
        out = []
        for f, half in rings:
            ff = f * mz if f > 0 else f
            w = wide if f < 0.2 else 1.0 + (wide - 1.0) * 0.5
            pts = []
            for j, (x, u) in enumerate(half):
                if snarl and j >= 4 and f > 0.2: u += lift      # 윗입술을 말아 올린다
                if f > 0.08:
                    u = -0.39 + (u + 0.39) * (1 + (v.get('deep', 1.0) - 1) * min(1.0, (f - 0.08) / 0.3))
                pts.append((x * w, u))
            out.append((ff, pts))
        return out
    upper = shape(UPPER, True)
    loft(bm, upper, UPPER_COLOR)
    bm.normal_update()
    tree = BVHTree.FromBMesh(bm)
    jaw_u = lambda f: -.39 - v["gape"] * max(0.0, f - HINGE)       # 아랫입술 높이
    back, front, jw = v.get("jaw_back", 1.0), v.get("jaw_front", 1.0), v.get("jaw_w", 1.0)
    def thick(f, half):       # 아랫입술 선은 두고 아래 두께를 뒤→턱끝으로 바꾼다
        t = back + (front - back) * max(0.0, min(1.0, (f - HINGE) / (0.52 - HINGE)))
        if f < HINGE - .01: t = 1 + (back - 1) * 0.5
        return [(x * jw, half[1][1] + (u - half[1][1]) * t if j > 1 else u) for j, (x, u) in enumerate(half)]
    jaw = [(f, [(x, u - v["gape"] * max(0.0, f - HINGE)) for x, u in thick(f, half)]) for f, half in shape(JAW, False)]
    loft(bm, jaw, JAW_COLOR)
    loft(bm, shape(NOSE_RINGS, True), [[NI] * 4] * 2)
    # 입 안쪽 어둠: 입꼬리가 꼭짓점인 쐐기
    for s in (-1, 1):
        face_(bm, [(s * .272 * wide, HINGE, -.388), (s * .222 * wide, -.04, -.362), (s * .196 * wide, -.04, jaw_u(-.04) - .012)], KI)
    face_(bm, [(-.23, -.14, -.372), (.23, -.14, -.372), (.21, -.14, jaw_u(-.14) - .012), (-.21, -.14, jaw_u(-.14) - .012)], KI)

    for s in (-1, 1):
        M = lambda x, f, u: Vector((s * x, f, u))

        if v.get("jowl"):     # 볼살: 윗입술과 아래턱을 이어 입꼬리를 감싼다
            c0 = M(.288 * wide, HINGE - .02, -.386)
            up1 = M(.262 * wide, .06, -.352)
            dn1 = M(.212 * wide * v.get("jaw_w", 1.0), .06, jaw_u(.06) - .018)
            side = M(.292 * wide, -.09, (-.37 + jaw_u(-.09)) / 2)
            low1 = M(.285 * wide, HINGE - .02, -.52)
            face_(bm, (c0, up1, side), LI); face_(bm, (up1, dn1, side), FI)
            face_(bm, (dn1, low1, side), FI); face_(bm, (low1, c0, side), LI)
        blob(bm, M(.052, .712 * mz, -.285 + lift * .6), .022, (1.0, .7, .85), KI)

        # 눈: 머리 표면에 광선을 쏘아 자리를 잡는다
        n = Vector((0.50, 0.86, 0.08)).normalized()
        target = Vector((v["eye_x"], 0.02, 0.0))
        hit = tree.ray_cast(target + n * 1.0, -n)[0] or target
        c = hit + n * 0.014
        r = Vector((0.86, -0.50, 0.0)).normalized()
        up = Vector((0, 0, 1)) - n * n.z; up.normalize()
        sl = math.radians(v["slant"])
        ax, ay = r * math.cos(sl) + up * math.sin(sl), up * math.cos(sl) - r * math.sin(sl)
        w, h = v["eye_w"], v["eye_h"]
        almond = [(-.52, -.05), (-.20, .50), (.22, .52), (.56, .12), (.18, -.46), (-.22, -.42)]
        def eye_poly(pts, grow, lift_n, mi):
            face_(bm, [M(*(c + n * lift_n + ax * (a * w * grow) + ay * (b * h * grow))) for a, b in pts], mi)
        eye_poly(almond, 1.42, 0.000, KI)
        closed = v["scar"] and s == 1
        eye_poly(almond, 1.0, 0.008, DI if closed else EI)
        if not closed:
            eye_poly([(-.07, .02), (.03, .44), (.13, .02), (.03, -.40)], 1.0, 0.013, KI)
        if closed:
            path = [(.13, .150, .075), (.165, .115, .085), (.190, .028, .020), (.215, 0.0, -.060), (.240, 0.0, -.150)]
            pts = []
            for i, (x, u, lift_n) in enumerate(((.12, .150, .085), (.155, .085, .075), (.195, .005, .030), (.220, -.075, .016), (.235, -.155, .014))):
                q = tree.ray_cast(Vector((x, 0.0, u)) + n * 1.0, -n)[0] or Vector((x, 0.0, u))
                pts.append(q + n * lift_n)
            half = [.004, .016, .019, .014, .003]
            for i in range(len(pts) - 1):
                face_(bm, (M(*(pts[i] + r * half[i])), M(*(pts[i + 1] + r * half[i + 1])), M(*(pts[i + 1] - r * half[i + 1])), M(*(pts[i] - r * half[i]))), SI)

        # 눈썹 능선: 안쪽이 낮을수록 사나워진다
        drop, th = v["brow_drop"], v["brow"]
        low = [M(.045, .175 * mz, .030 - drop), M(.175 * wide, .115, .078 - drop * .35 + v["eye_h"] * .2), M(.37 * wide, -.055, .105)]
        top = [M(.055, .085, .060 - drop * .6 + th * .5), M(.19 * wide, .030, .112 + th), M(.37 * wide, -.110, .128 + th * .5)]
        back = [M(.04, -.03, .10), M(.19 * wide, -.13, .15), M(.34 * wide, -.22, .12)]
        for i in range(2):
            face_(bm, (low[i], low[i + 1], top[i + 1], top[i]), DI if v["brow_dark"] else FI)
            face_(bm, (top[i], top[i + 1], back[i + 1], back[i]), LI if v["brow_light"] else FI)
            face_(bm, (low[i + 1], low[i], back[i], back[i + 1]), KI)
        face_(bm, (low[0], top[0], back[0]), DI); face_(bm, (low[2], back[2], top[2]), FI)

        # 귀: 앞면은 테두리를 두고 안쪽을 파낸다
        et, ef = v["ear_h"], v["ear_back"]
        bi, bo, bb = M(.12 * wide, -.22, .27), M(.53 * wide, -.30, .05), M(.34 * wide, -.58, .21)
        tip = M(.50 * wide + v["ear_out"], -.38 - ef, .27 + et)
        mid = (bi + bo + bb) / 3
        bi, bo, bb = (mid + (q - mid) * v.get("ear_base", 1.0) for q in (bi, bo, bb))
        if v["scar"] and s == -1:
            tip = tip.lerp((bo + bb) / 2, .16)
        cen = (bi + bo + tip) / 3
        inner = [q.lerp(cen, v.get('ear_rim', .27)) + Vector((0, -.05, 0)) for q in (bi, bo, tip)]
        outer = [bi, bo, tip]
        cut = v.get('ear_cut', .085)
        t1, t2 = tip.lerp(bi, cut), tip.lerp(bo, cut)          # 뭉툭한 끝
        apex = ((t1 + t2) / 2).lerp(tip, v.get('ear_dome', 0.0))
        i1, i2 = inner[2].lerp(inner[0], .18), inner[2].lerp(inner[1], .18)
        for quad in ((bi, bo, inner[1], inner[0]), (bo, t2, i2, inner[1]), (t2, apex, t1, i1, i2), (t1, bi, inner[0], i1)):
            face_(bm, quad, FI)
        face_(bm, (inner[0], inner[1], i2, i1), DI if v.get('ear_fur') == 'base' else KI)
        face_(bm, (bo, bb, t2), DI); face_(bm, (bb, bi, t1), DI); face_(bm, (bb, t1, apex), DI); face_(bm, (bb, apex, t2), DI); face_(bm, (bi, bb, bo), DI)
        fur = v.get('ear_fur')
        if not isinstance(fur, str):
            for k in range(2):
                q = bi.lerp(bo, .30 + .22 * k)
                tuft(bm, q + Vector((0, -.015, .015)), q.lerp(tip, .36 - .08 * k) + Vector((0, .02, 0)), .075, .018, FI)
            if v.get('ear_fur'):     # 귓속을 메우는 밝은 털
                for k, (t, top) in enumerate(((.12, .50), (.34, .66), (.56, .46), (.76, .32))):
                    q = inner[0].lerp(inner[1], t) + Vector((0, .03, 0))
                    clump(bm, q, q.lerp(inner[2] + Vector((0, .05, 0)), top), .095, .02, LI if k < 2 else FI)
        else:
            n = (inner[1] - inner[0]).cross(inner[2] - inner[0]).normalized()
            if n.y < 0: n = -n
            lift_n = n * .014
            at = lambda t, h: inner[0].lerp(inner[1], t).lerp(inner[2], h) + lift_n
            if fur == 'two':
                leaf(bm, at(.30, .02), at(.40, .70), .13, n, LI)
                leaf(bm, at(.68, .0), at(.74, .48), .12, n, FI)
            elif fur == 'fan':
                root = at(.20, .0)
                for tip_, w_, mi_ in ((at(.18, .76), .095, LI), (at(.62, .56), .085, LI), (at(.92, .26), .075, FI)):
                    leaf(bm, root, tip_, w_, n, mi_)
            else:
                for t, h, w_, mi_ in ((.10, .36, .12, LI), (.36, .44, .13, LI), (.62, .32, .12, FI), (.86, .24, .10, FI)):
                    leaf(bm, at(t, -.04), at(t + .03, h), w_, n, mi_)

        # 송곳니와 어금니
        t = v["teeth"]
        cone(bm, M(.092, .50 * mz, -.375 + lift), M(.100, .515 * mz, -.375 + lift - .135 * t), .032 * t, TI)
        cone(bm, M(.066, .46 * mz, jaw_u(.46) - .015), M(.074, .45 * mz, jaw_u(.46) + .090 * t), .026 * t, TI)
        for k in range(3):
            cone(bm, M(.030 + .022 * k, (.60 - .018 * k) * mz, -.378 + lift), M(.030 + .022 * k, (.60 - .018 * k) * mz, -.420 + lift), .012, TI)
        for k, f in enumerate((.42, .33, .06, -.03)):
            x = .135 + (.52 - f) * .12
            cone(bm, M(x, f * mz, -.380 + lift * (f > .2)), M(x, f * mz - .01, -.435 + lift * (f > .2)), .022, TI)
            if f - .045 > HINGE + .12:
                cone(bm, M(x - .028, (f - .045) * mz, jaw_u(f - .045) - .012), M(x - .028, (f - .045) * mz, jaw_u(f - .045) + .036), .017, TI)
        # 입술 선
        lipline = [(.075, .60, -.384), (.145, .50, -.390), (.185, .34, -.372), (.228, .14, -.356), (.250, -.04, -.360), (.274, HINGE, -.388)]
        for i in range(len(lipline) - 1):
            (x0, f0, u0), (x1, f1, u1) = lipline[i], lipline[i + 1]
            l0, l1 = lift if f0 > .2 else 0, lift if f1 > .2 else 0
            face_(bm, (M(x0 + .006, f0 * mz, u0 + l0 + .024), M(x1 + .006, f1 * mz, u1 + l1 + .024),
                       M(x1 + .004, f1 * mz, u1 + l1 - .016), M(x0 + .004, f0 * mz, u0 + l0 - .016)), KI)

        # 콧등 주름(으르렁)
        for k in range(v["wrinkle"]):
            f = .44 - .10 * k
            top = Vector((.004, f, .025 - (f - .12) * .455 + .020))
            g = f - .07
            end = Vector((.160 + .015 * k, g, -.085 - (g - .12) * .43 + .022))
            tuft(bm, M(*top), M(*end), .036, .016, FI); tuft(bm, M(*end), M(*top), .036, .016, FI)
        if lift > 0:
            gum = [(.088, .575, -.392), (.140, .50, -.396), (.180, .34, -.380), (.205, .22, -.368)]
            for i in range(len(gum) - 1):
                (x0, f0, u0), (x1, f1, u1) = gum[i], gum[i + 1]
                face_(bm, (M(x0 + .012, f0 * mz, u0 + lift), M(x1 + .012, f1 * mz, u1 + lift), M(x1 + .004, f1 * mz, u1 + lift - .036), M(x0 + .004, f0 * mz, u0 + lift - .036)), GI)

        # 눈 아래에서 주둥이로 흐르는 어두운 선
        tuft(bm, M(v["eye_x"] - .07, .13, -.065), M(.115, .36 * mz, -.155), .035, .012, DI)

        # 볼 갈기: 턱 모서리에서 뒤·아래로 겹쳐 흐른다
        L = v["ruff"]
        rows = [((.40, -.10, -.10), (.59, -.40, -.26), LI), ((.39, -.11, -.24), (.54, -.37, -.52), LI),
                ((.31, -.09, -.37), (.40, -.30, -.69), LI), ((.42, -.28, .03), (.62, -.60, -.09), FI),
                ((.46, -.31, -.16), (.66, -.62, -.43), FI), ((.37, -.31, -.34), (.50, -.60, -.74), FI),
                ((.38, -.46, .13), (.55, -.84, .02), DI), ((.50, -.50, -.08), (.68, -.86, -.28), DI),
                ((.46, -.52, -.32), (.60, -.84, -.66), DI), ((.20, -.14, -.62), (.25, -.36, -.90), LI),
                ((.07, -.26, -.66), (.08, -.46, -1.00), FI), ((.44, -.20, -.14), (.72, -.36, -.34), LI), ((.38, -.19, -.32), (.60, -.33, -.62), FI), ((.22, -.40, -.56), (.30, -.66, -.92), FI)]
        for a, b, mi in rows:
            shift = -.19 if -.45 < a[2] < -.2 and a[1] > -.2 else 0.0
            if -.66 < a[2] < -.05 and a[1] > -.35: shift -= v.get('clear', 0.0)      # 턱 연결부를 드러낸다
            a, b = (a[0], a[1] + shift, a[2]), (b[0], b[1] + shift, b[2])
            for k in range(2):
                a2 = Vector((a[0] * wide - .02 * k, a[1] - .09 * k, a[2] + rng.uniform(-.05, .05)))
                b2 = a2 + (Vector((b[0] * wide, b[1], b[2])) - Vector((a[0] * wide, a[1], a[2]))) * L * rng.uniform(.8, 1.15)
                b2 += Vector((rng.uniform(-.03, .05), 0, rng.uniform(-.06, .03)))
                style = v.get('fur_style', 'blade')
                if style == 'clump': clump(bm, M(*a2), M(*a2).lerp(M(*b2), .86), .25, .075, mi)
                elif style == 'lock':
                    lockfur(bm, M(*a2), M(*b2), .19, .065, mi)
                    if k: lockfur(bm, M(*(a2 + Vector((-.02, -.05, -.07)))), M(*(b2 + Vector((0, -.06, -.08)))), .17, .055, mi)
                else: tuft(bm, M(*a2), M(*b2), .23, .075, mi)
        # 이마와 뒤통수 털: 머리에 붙여 눕힌다
        for a, b in (((.06, -.30, .27), (.07, -.62, .31)), ((.17, -.44, .24), (.22, -.76, .26)), ((.05, -.52, .23), (.06, -.86, .22))):
            tuft(bm, M(*a), M(*b), .19, .045, DI)
        # 눈 위 밝은 점
        tuft(bm, M(.080, .05, .105), M(.16, -.20, .30), .060, .012, LI)

    for vert in bm.verts:
        ramp = max(0.0, min(1.0, (vert.co.y + 0.35) / 0.47))
        vert.co.x *= v.get('face_w', 1.0) * (1 + (v.get('snout', 1.0) - 1) * ramp)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    a = math.radians(v["pitch"])
    pf, pu = -0.5, -0.1
    k = v["size"]
    def world(p):
        df, du = p[1] - pf, p[2] - pu
        f = pf + df * math.cos(a) + du * math.sin(a)
        u = pu - df * math.sin(a) + du * math.cos(a)
        return H(p[0] * k, -2.52 - f * k, 3.23 + u * k)
    for vert in bm.verts:
        vert.co = world(vert.co)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(tag + "_Head"); bm.to_mesh(me); bm.free()
    for m in MATS: me.materials.append(m)
    o = bpy.data.objects.new(tag + "_Head", me); o.location = offset
    sc.collection.objects.link(o)
    ex = v.get('face_w', 1.0) * (1 + (v.get('snout', 1.0) - 1) * 0.8)
    marks[tag] = {"nose": offset + world((0, .71 * mz, -.27)), "eye": offset + world((v["eye_x"] * ex, .04, 0)),
                  "eyeL": offset + world((-v["eye_x"] * ex, .04, 0)), "center": offset + world((0, -.02, -.12))}
    return world((0, GRIP_F * mz, jaw_u(GRIP_F) + .066))

F1 = dict(pitch=12, size=1.08, wide=1.0, muzzle=1.0, lip=0.0, gape=0.29, eye_x=.185, eye_w=.172, eye_h=.068, slant=19,
          brow=.018, brow_drop=.012, brow_dark=True, brow_light=False, ear_h=.41, ear_back=0.0, ear_out=0.0,
          teeth=0.9, wrinkle=0, ruff=1.0, scar=False)
F2 = dict(F1, pitch=15, lip=.070, gape=.38, eye_w=.170, eye_h=.055, slant=29, brow=.034, brow_drop=.078, brow_dark=True,
          ear_h=.37, ear_back=.20, ear_out=.05, teeth=1.4, wrinkle=4, ruff=1.12)
F3 = dict(F1, pitch=9, size=1.12, wide=1.13, muzzle=.93, eye_x=.195, eye_w=.155, eye_h=.058, slant=14, brow=.050,
          brow_drop=.012, brow_dark=False, brow_light=True, ear_h=.47, ear_out=-.03, ruff=1.45, scar=True)
VARIANTS = {"F1": F1, "F2": F2, "F3": F3}
marks, report = {}, {}
M_BODY = dict(BASE, head_drop=-0.28)
for i, (tag, v) in enumerate(VARIANTS.items()):
    offset = Vector((i * 30.0, 0, 0))
    report[tag] = wolf(tag, offset, dict(M_BODY, face=v))
    human(tag, offset + Vector((-2.4, -2.2, 0)))

bm = bmesh.new()
box(bm, Vector((30, 0, -0.06)), (110, 40, 0.1))
floor = link("FaceFloor", bm, material("W_Floor", (0.16, 0.13, 0.11)), (0, 0, 0))

cam_data = bpy.data.cameras.new("FaceCam"); cam_data.type = 'ORTHO'
cam = bpy.data.objects.new("FaceCam", cam_data); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = 'BLENDER_WORKBENCH'
sh = sc.display.shading
sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = True; sh.shadow_intensity = 0.35
sc.display.light_direction = (0.35, 0.45, 0.8)
sc.view_settings.view_transform = 'Standard'
sc.world = bpy.data.worlds.get("W_World") or bpy.data.worlds.new("W_World")
sc.world.color = (0.30, 0.31, 0.34)
sh.background_type = 'WORLD'

def shot(tag, name, direction, target, scale, size, sword=True, clear=False):
    for o in sc.objects:
        if o.type == 'MESH':
            keep = o.name.startswith(tag + "_")
            if not sword and o.name.rsplit("_", 1)[-1].split(".")[0] in ("Hilt", "Blade", "Fuller"): keep = False
            if name != "body" and "_Human" in o.name: keep = False
            if name == "ovfront" and not o.name.startswith(tag + "_Head"): keep = False
            if o == floor: keep = not clear and name == "body"
            o.hide_render = not keep
    sc.render.film_transparent = clear
    sc.render.image_settings.color_mode = 'RGBA' if clear else 'RGB'
    sc.render.resolution_x, sc.render.resolution_y = size
    d = Vector(direction).normalized()
    cam.location = target + d * 25
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam_data.ortho_scale = scale
    bpy.context.view_layer.update()
    sc.render.filepath = OUT + f"face_{tag}_{name}.png"
    bpy.ops.render.render(write_still=True)

pixels = {}
for i, tag in enumerate(VARIANTS):
    c = marks[tag]["center"]
    shot(tag, "front", (0, -1, 0.05), c, 2.15, (800, 800))
    shot(tag, "front34", (-0.62, -1, 0.14), c + Vector((0.12, 0, 0)), 2.3, (800, 800))
    shot(tag, "side", (-1, 0, 0.0), c + Vector((0, 0.02, 0)), 2.3, (800, 800), sword=False)
    shot(tag, "body", (-0.55, -1, 0.28), Vector((i * 30.0 + 0.9, -0.6, 1.8)), 9.2, (900, 620))
    for view, direction in (("ovside", (-1, 0, 0.0)), ("ovfront", (0, -1, 0.05))):
        shot(tag, view, direction, c, 2.6, (800, 800), sword=False, clear=True)
        pixels[f"{tag}_{view}"] = {k: [round(q.x * 800, 1), round((1 - q.y) * 800, 1)]
                                   for k, q in ((k, world_to_camera_view(sc, cam, marks[tag][k])) for k in ("nose", "eye", "eyeL"))}
for o in sc.objects: o.hide_render = False
sc.render.film_transparent = False
open(OUT + "face_marks.json", "w").write(json.dumps(pixels))
bpy.ops.wm.save_as_mainfile(filepath=OUT + "wolf_face_candidates.blend", copy=True)
print(report)
