# 투구 H1 확정 후 3단계: 코트·하체 시안. L0 지금 / L1 찢긴 긴 코트 / L2 오른허리 모피·꼬리 / L3 판금 치마·긴 휘장
# 실행: blender --background --factory-startup --python l_stage.py -- L0|L1|L2|L3
hsrc = open(r"D:/BossRaid_Arena/.superpowers/knight_new/h_stage.py", encoding="utf-8").read()
base_ = hsrc[:hsrc.rindex("tail = vsrc[")].replace("KEY = HKEY\n", 'LKEY = HKEY; KEY = "H1"\n', 1)
exec(base_)
KEY = LKEY
COAT = M["C_Coat"]

# 높은 옷깃이 투구 아랫부분을 가려서 낮췄다
for o in sc.objects:
    if o.name.startswith("CCollar"):
        for v in o.data.vertices:
            if v.co.z > 2.90:
                v.co.z = 2.90 + (v.co.z - 2.90) * .55

def around(a, r, z, back=0.0):
    a = math.radians(a)
    return V((math.sin(a) * r, .06 - math.cos(a) * r * .8 + back, z))

def sheet_(name, a0, a1, lo, m, flare=(0, .5, .1), seed=1, rag=.0, r0=.27, grow=.36, hem=None, nu=14):
    def f(u, v):
        a = a0 + (a1 - a0) * u
        bot = lo + rag * abs(math.sin(u * 19 + seed * 2.3)) + rag * .6 * abs(math.sin(u * 7 + seed))
        z = 1.96 + (bot - 1.96) * v + flare[2] * v ** 3
        p = around(a, r0 + grow * v, z, .045 * math.sin(u * 17 + seed) * v)
        return p + V((flare[0] * v * v, flare[1] * v ** 1.6, 0))
    cloth(name, f, nu, 18, m, .022)
    if hem:
        trim(name + "Hem", [f(i / 12, 1) for i in range(13)], .009, hem)

def torn_coat():
    drop("Coat", "Tail")
    sheet_("CoatIn", 100, 260, .98, SC, (0, .24, .04), 9, .16, .250, .24, nu=40)
    sheet_("CoatTop", 56, 304, 1.48, COAT, (0, .12, .0), 3, .09, .285, .20, None, 40)
    rnd = random.Random(41)
    n = 11
    for i in range(n):
        a = 58 + (302 - 58) * (i + .5) / n
        back = max(-math.cos(math.radians(a)), 0)
        lo = .62 - .46 * back + rnd.uniform(-.12, .16)
        half = rnd.uniform(11, 13.5); bend = rnd.uniform(-.09, .09)
        def f(u, v, a=a, lo=lo, half=half, bend=bend, back=back, i=i):
            w = half * (1.05 - .20 * v) * (1 - max(v - .72, 0) / .28 * .96)
            aa = a + (u - .5) * 2 * w
            z = 1.62 + (lo - 1.62) * v - .05 * abs(u - .5) * (v > .5)
            t = .30 + .70 * v
            p = around(aa, .31 + .33 * t + .012 * (i % 2), z, .03 * math.sin(v * 7 + i))
            return p + V((bend * v * v, (.24 + .52 * back) * v ** 1.3, .10 * back * v ** 3))
        cloth(f"CoatStrip{i}", f, 4, 14, COAT, .020)

def pelt_hip():
    drop("CoatR", "TailR", "Tasset-1", "TassetRim-1")
    rnd = random.Random(63)
    for row, (z, r, ln, m, cnt) in enumerate(((1.80, .385, .66, PELT2, 15), (1.90, .345, .52, PELT, 15), (1.99, .290, .36, PELT2, 13))):
        for i in range(cnt):
            a = -168 + 140 * (i + .5 * (row % 2)) / cnt + rnd.uniform(-3, 3)
            p = around(a, r, z + rnd.uniform(-.02, .02))
            o = around(a, 1, 0) - around(0, 0, 0)
            side = max(-math.sin(math.radians(a)), 0)
            hair(f"HipFur{row}_{i}", p, V((o.x * .42, o.y * .42, -1)), o + V((0, 0, .35)), .085, ln * (.75 + .45 * side) * rnd.uniform(.85, 1.18), m, 2000 + row * 40 + i, 15)
    spine = curve([(-.16, .36, 1.90), (-.34, .66, 1.62), (-.50, .86, 1.20), (-.60, 1.02, .82), (-.80, 1.26, .66)], 10)
    path("TailCore", spine, [.07, .10, .125, .14, .145, .14, .125, .105, .075, .045, .008][:len(spine)] + [.008] * max(len(spine) - 11, 0), PELT2, 8)
    for i in range(len(spine) - 1):
        d = (spine[i + 1] - spine[i]).normalized(); s, f = frame(d)
        girth = .06 + .10 * math.sin(math.pi * min((i + 1) / len(spine), .92))
        for k in range(7):
            a = math.tau * (k + .5 * (i % 2)) / 7
            o = s * math.cos(a) + f * math.sin(a)
            hair(f"TailFur{i}_{k}", spine[i] + o * girth, d + o * .22, o, .052, .30 + .10 * (i > len(spine) - 4), PELT if (k + i) % 3 else PELT2, 2300 + i * 10 + k, 7)
    stud("TailRing", spine[0], .095, COP)

def plate_skirt():
    drop("Coat", "Tail", "Tasset", "Sash")
    for s in (-1, 1):
        for k in range(5):
            top = 1.93 - .150 * k; r = .335 + .078 * k
            a0, a1 = 28 + 2 * k, 138 - 4 * k
            def row(z, rr, drop_=0.0):
                return [around(s * (a0 + (a1 - a0) * j / 6), rr, z - drop_ * math.sin(math.pi * j / 6)) for j in range(7)]
            low = row(top - .205, r + .075, .075)
            bent(f"Skirt{s}{k}", [row(top, r), row(top - .10, r + .045, .03), low], IRON if k % 2 == 0 else EDGE, .036)
            trim(f"SkirtRim{s}{k}", low, .011, SIL)
            stud(f"SkirtRivet{s}{k}", around(s * (a0 + 9), r + .06, top - .08), .020, COP)
    def tab(u, v):
        w = .30 - .05 * v + .07 * max(v - .6, 0)
        point = .16 * (1 - abs(u - .5) * 2) * (v ** 8)
        return V(((u - .5) * w, -.335 - .20 * math.sin(math.pi * min(v * .8, .8)) - .02 * math.sin(v * 9 + u * 5) * v, 1.93 - 1.28 * v - point))
    cloth("Tabard", tab, 8, 22, SC, .020)
    for u in (.0, 1.0):
        trim(f"TabardEdge{int(u)}", [tab(u, i / 14) + V((0, -.016, 0)) for i in range(15)], .012, SIL)
    trim("TabardHem", [tab(i / 8, 1) + V((0, -.016, 0)) for i in range(9)], .012, SIL)
    c = tab(.5, .42) + V((0, -.032, 0))
    trim("TabardRing", [c + V((math.cos(i * math.tau / 20) * .075, 0, math.sin(i * math.tau / 20) * .075)) for i in range(21)], .014, COP)
    stud("TabardMoon", c, .034, IRON)
    sheet_("CapeBack", 122, 238, .55, COAT, (0, .46, .12), 5, .07, .33, .36, SIL, 24)

if KEY == "L1":
    torn_coat()
if KEY == "L2":
    pelt_hip()
if KEY == "L3":
    plate_skirt()

tail = vsrc[vsrc.index("rest = src[cut:]"):]
tail = tail.replace('{"C2": V((0, -.2, 2.75))}.get(KEY, V((0, -.05, 3.36)))', 'V((0, -.24, 3.13))').replace('if KEY == "C2" else 1.35', 'if False else 1.45')
tail = tail.replace('(("head", (.45, -1, .06)), ("headside", (1, -.12, .04)))', '(("head", (.55, -1, .08)), ("headfront", (0, -1, .05)))')
exec(tail)
