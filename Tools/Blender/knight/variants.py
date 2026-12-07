# 2차: A1~A3 = A안 + 기사 투구 3종 / C2 = C안 + 판금 갑옷
# 실행: blender --background --factory-startup --python variants.py -- A1|A2|A3|C2
src = open(r"D:/BossRaid_Arena/.superpowers/knight_new/concepts.py", encoding="utf-8").read()
cut = src.index('{"A": design_a')
exec(src[:cut])

def drop(*prefixes):
    for o in [o for o in sc.objects if o.name.startswith(prefixes)]:
        bpy.data.objects.remove(o)

M = bpy.data.materials

def front_row(z, w, d, y, beak=0.0, k=1.0):
    return [V((x * w * k, y + b * d * k - (beak if x == 0 else beak * .35 if abs(x) < .9 else 0), z)) for x, b in ((-1.0, -.28), (-.68, -.86), (0, -1.16), (.68, -.86), (1.0, -.28))]

def eye_slit(z, w, d, y, beak, glow, void):
    bent("SlitBed", [front_row(z - .030, w, d, y, beak, 1.03), front_row(z + .030, w, d, y, beak, 1.03)], void, .012, 0)
    for s in (-1, 1):
        def p(x, h):
            a = abs(x)
            by = -1.16 + (a / .68) * .30 if a <= .68 else -.86 + (a - .68) / .32 * .58
            return V((x * w * 1.10, y + by * d * 1.10 - beak * (1 - min(a / .68, 1) * .65), z + h))
        slab(f"Eye{s}", [p(s * .10, -.012), p(s * .62, -.010), p(s * .62, .014), p(s * .10, .010)], .016, glow)

def helm_armet():
    """H1 면갑 투구: 둥근 정수리, 여닫는 면갑, 정수리 볏, 붉은 깃털"""
    IRON, EDGE, SIL, VOID, GLOW, RED = M["A_Iron"], M["A_Edge"], M["A_Silver"], M["A_Void"], M["A_Glow"], M["A_Robe"]
    torso("HSkull", ((3.10, .105, .12, -.02), (3.22, .170, .185, -.025), (3.40, .190, .205, -.02), (3.53, .160, .180, -.01), (3.62, .095, .115, .0), (3.655, .012, .016, .01)), EDGE)
    bent("HVisor", [front_row(3.13, .12, .14, -.03, .02, 1.12), front_row(3.22, .178, .192, -.03, .085, 1.07), front_row(3.325, .192, .208, -.025, .055, 1.07)], IRON, .030)
    eye_slit(3.375, .193, .210, -.025, .028, GLOW, VOID)
    bent("HBrow", [front_row(3.42, .194, .212, -.022, .035, 1.08), front_row(3.50, .175, .195, -.015, .012, 1.07)], IRON, .032)
    trim("HBrowRim", front_row(3.418, .194, .212, -.022, .035, 1.13), .011, SIL)
    trim("HVisorRim", front_row(3.325, .192, .208, -.025, .055, 1.12), .010, SIL)
    trim("HKeel", [(0, -.205, 3.13), (0, -.365, 3.22), (0, -.325, 3.325)], .011, SIL)
    for s in (-1, 1):
        for i in range(4):
            x = s * (.040 + .028 * i)
            trim(f"HBreath{s}{i}", [(x, -.355 + .026 * i, 3.285), (x * .96, -.352 + .028 * i, 3.215)], .0065, VOID)
        stud(f"HPivot{s}", (s * .215, -.085, 3.375), .036, SIL)
    crest = [(0, y, z) for y, z in ((-.23, 3.50), (-.16, 3.64), (-.02, 3.715), (.13, 3.665), (.21, 3.52))]
    slab("HCrest", crest, .036, IRON)
    trim("HCrestRim", crest, .012, SIL)
    rnd = random.Random(9)
    for i in range(34):
        dx = rnd.uniform(-1, 1); ln = rnd.uniform(.45, .95); sw = rnd.uniform(-.06, .06)
        path(f"HPlume{i}", curve([(dx * .015, .03, 3.70), (dx * .07, .24 + sw, 3.79 + sw), (dx * .13, .45 + sw, 3.62 + sw), (dx * .17 + sw, .52 + sw, 3.62 - ln * .6), (dx * .2 + sw, .60 + sw, 3.62 - ln)], 12),
             [.012, .018, .022, .024, .023, .021, .019, .017, .014, .011, .008, .005, .002], RED, 4)
    for i in range(2):
        torso(f"HNeck{i}", ((3.045 + .05 * i, .155 - .015 * i, .165 - .015 * i, -.02), (3.095 + .05 * i, .135 - .015 * i, .145 - .015 * i, -.02)), IRON if i else EDGE)

def helm_bascinet():
    """H2 첨두 바시넷: 뒤로 솟은 뾰족 정수리, 원뿔 면갑, 사슬 목가리개"""
    IRON, EDGE, SIL, VOID, GLOW = M["A_Iron"], M["A_Edge"], M["A_Silver"], M["A_Void"], M["A_Glow"]
    torso("HSkull", ((3.12, .140, .155, -.02), (3.30, .182, .195, -.02), (3.45, .175, .190, -.01), (3.59, .125, .140, .02), (3.71, .062, .070, .06), (3.82, .004, .005, .10)), EDGE)
    bent("HVisor", [front_row(3.14, .135, .15, -.025, .045, 1.10), front_row(3.25, .180, .193, -.025, .175, 1.06), front_row(3.345, .186, .200, -.022, .085, 1.06)], IRON, .030)
    eye_slit(3.388, .187, .201, -.022, .040, GLOW, VOID)
    bent("HBrow", [front_row(3.43, .186, .200, -.015, .040, 1.08), front_row(3.495, .168, .184, -.008, .010, 1.07)], IRON, .030)
    trim("HBrowRim", front_row(3.428, .186, .200, -.015, .040, 1.13), .011, SIL)
    trim("HKeel", [(0, -.235, 3.14), (0, -.455, 3.25), (0, -.355, 3.345)], .012, SIL)
    trim("HRidge", [(0, -.255, 3.50), (0, -.19, 3.62), (0, -.015, 3.72), (0, .095, 3.815)], .013, SIL)
    for s in (-1, 1):
        for i in range(3):
            for j in range(2):
                stud(f"HHole{s}{i}{j}", (s * (.058 + .030 * i), -.385 + .040 * i + .035 * j, 3.275 - .050 * j), .0115, VOID)
        stud(f"HPivot{s}", (s * .207, -.075, 3.39), .034, SIL)
    for k in range(5):      # 사슬 목가리개
        z = 3.14 - .045 * k; w = .165 + .028 * k
        n = 46
        for i in range(n):
            a = math.radians(-35 + 250 * i / n + (k % 2) * 3)
            c = V((math.cos(a) * w, -.02 + math.sin(a) * w * 1.05, z))
            if c.y < -.10:
                continue
            t = V((-math.sin(a), math.cos(a), 0))
            path(f"HMail{k}_{i}", [c + t * .014 * math.cos(j * math.tau / 6) + V((0, 0, .022 * math.sin(j * math.tau / 6))) for j in range(7)], [.0055] * 7, EDGE, 3)

def helm_crown():
    """H3 왕관 대투구: 각진 통투구, 얼굴 십자 보강, 낮은 왕관 가시 (월식 느낌을 투구에 남긴다)"""
    IRON, EDGE, SIL, VOID, GLOW = M["A_Iron"], M["A_Edge"], M["A_Silver"], M["A_Void"], M["A_Glow"]
    torso("HSkull", ((3.09, .150, .165, -.03), (3.20, .175, .190, -.035), (3.52, .188, .200, -.02), (3.62, .150, .165, -.01), (3.66, .060, .070, .0)), EDGE)
    eye_slit(3.385, .187, .200, -.025, .012, GLOW, VOID)
    bent("HFace", [front_row(3.10, .152, .168, -.033, .010, 1.06), front_row(3.22, .178, .193, -.035, .022, 1.05), front_row(3.35, .183, .197, -.028, .018, 1.05)], IRON, .026)
    bent("HTop", [front_row(3.42, .186, .199, -.022, .018, 1.05), front_row(3.52, .190, .202, -.02, .012, 1.05)], IRON, .026)
    trim("HCrossV", [(0, -.272, 3.09), (0, -.307, 3.22), (0, -.292, 3.355)], .017, SIL)
    trim("HCrossV2", [(0, -.292, 3.415), (0, -.285, 3.53)], .017, SIL)
    trim("HCrossH", front_row(3.35, .183, .197, -.028, .018, 1.12), .012, SIL)
    for s in (-1, 1):
        for i in range(3):
            for j in range(3):
                stud(f"HHole{s}{i}{j}", (s * (.055 + .032 * i), -.305 + .030 * i + .006 * j, 3.285 - .050 * j), .0105, VOID)
    torso("HBand", ((3.50, .205, .218, -.02), (3.565, .200, .212, -.02)), SIL)
    for i in range(10):
        a = math.radians(-90 + 36 * i)
        base = V((math.cos(a) * .190, -.02 + math.sin(a) * .200, 3.555))
        front = max(0, -math.sin(a))
        tip = base + V((math.cos(a) * .075, math.sin(a) * .075, .16 + .20 * front ** 3 + (.06 if i % 2 == 0 else 0)))
        spike(f"HSpike{i}", base, tip, .040, IRON)
    torso("HNeck", ((3.04, .165, .175, -.025), (3.105, .160, .172, -.03)), IRON)

def make_a(helm):
    design_a()
    drop("Helm", "Mask", "Slit_", "Slit0", "Temple")
    for o in [o for o in sc.objects if o.name == "Slit" or o.name.startswith("Slit.")]:
        bpy.data.objects.remove(o)
    for o in sc.objects:
        if o.name.startswith("Collar"):
            for v in o.data.vertices:
                if v.co.z > 3.08:
                    v.co.z = 3.08 + (v.co.z - 3.08) * .52
    helm()

def make_c2():
    design_c()
    IRON, EDGE, COP, LEA = M["C_Iron"], M["C_Edge"], M["C_Copper"], M["C_Leather"]
    drop("Pec", "Harness", "Lame", "Cuisse", "Strap", "Greave", "CalfBlade", "Knee", "Rere", "Hip", "PldR", "Wrap")
    SC = M["C_Scarf"]
    for k in range(2):
        torso(f"Wrap{k}", ((2.90 + .045 * k, .190 - .025 * k, .180 - .018 * k, -.11), (2.94 + .045 * k, .165 - .025 * k, .16 - .018 * k, -.11)), SC, bevel=.015)
    # 흉갑 + 배갑 + 목가리개
    torso("Cuirass", ((2.30, .275, .215, -.055), (2.46, .430, .305, -.135), (2.68, .485, .305, -.135), (2.82, .345, .225, -.095)), IRON)
    torso("CuirassRim", ((2.30, .292, .232, -.056), (2.345, .335, .260, -.075)), COP)
    for k in range(3):
        z = 2.03 + .095 * k
        torso(f"Plack{k}", ((z, .215 + .022 * k, .170 + .018 * k, .015 - .028 * k), (z + .115, .228 + .026 * k, .182 + .022 * k, .002 - .028 * k)), EDGE if k % 2 == 0 else IRON)
    for k, (z, w, d) in enumerate(((2.80, .285, .235), (2.87, .220, .195))):
        torso(f"Gorget{k}", ((z, w, d, -.10), (z + .085, w * .72, d * .76, -.10)), EDGE if k == 0 else IRON)
    trim("CKeel", [(0, -.40, 2.31), (0, -.505, 2.47), (0, -.50, 2.68), (0, -.36, 2.82)], .015, COP)
    for s in (-1, 1):
        trim(f"CFlute{s}", [(s * .06, -.475, 2.40), (s * .22, -.425, 2.57), (s * .40, -.27, 2.72)], .012, EDGE)
        for i in range(3):
            stud(f"CRivet{s}{i}", (s * (.11 + .11 * i), -.475 + .06 * i + .012 * i * i, 2.755 - .012 * i), .019, COP)
    stud("CClasp", (0, -.50, 2.565), .070, COP); stud("CEye", (0, -.562, 2.565), .030, M["C_Glow"])
    # 허리 겹판과 발톱 허리판
    for k in range(3):
        top = 2.01 - .095 * k
        torso(f"Fauld{k}", ((top - .13, .290 + .045 * k, .225 + .030 * k, .03), (top, .250 + .042 * k, .190 + .030 * k, .03)), IRON if k % 2 == 0 else EDGE)
    for s in (-1, 1):
        for k, (o, drop_) in enumerate(((0, 0), (.035, -.0))):
            pts = [(s * (.10 + o), -.285 - o, 1.80 - .20 * k), (s * (.34 + o), -.215 - o, 1.82 - .20 * k), (s * (.455 + o), -.26 - o, 1.50 - .22 * k),
                   (s * (.38 + o), -.30 - o, 1.33 - .24 * k), (s * (.31 + o), -.31 - o, 1.47 - .22 * k), (s * (.22 + o), -.35 - o, 1.24 - .24 * k), (s * (.12 + o), -.32 - o, 1.50 - .22 * k)]
            slab(f"Tasset{s}{k}", pts, .052, IRON if k == 0 else EDGE)
            trim(f"TassetRim{s}{k}", [(x, y - .03, z) for x, y, z in pts[1:]], .012, COP)
    # 다리 판금
    SIL = mat("C_Silver", (.46, .47, .52), 1.0, .30)
    for s in (-1, 1):
        flap = [[(s * .04, -.31, 2.88), (s * .26, -.23, 2.88), (s * .29, .02, 2.90), (s * .06, .10, 2.92)],
                [(s * .09, -.37, 2.99), (s * .37, -.27, 3.07), (s * .40, .06, 3.20), (s * .09, .18, 3.16)]]
        bent(f"CCollar{s}", flap, EDGE, .034); trim(f"CCollarRim{s}", flap[1], .015, SIL)
        for k, (r, z, lift) in enumerate(((.30, 2.97, .27), (.40, 2.88, .12))):
            rows = [[(s * .36, -.27, z - .03), (s * (.36 + r * .55), -.31, z - .06), (s * (.40 + r), -.19, z + lift)],
                    [(s * .33, -.07, z + .10), (s * (.38 + r * .62), -.07, z + .08), (s * (.46 + r * 1.15), -.06, z + lift + .13)],
                    [(s * .36, .15, z - .02), (s * (.36 + r * .55), .19, z - .05), (s * (.40 + r), .09, z + lift)]]
            bent(f"CWing{s}{k}", rows, IRON if k else EDGE, .046)
            trim(f"CWingRim{s}{k}", [rows[0][0], rows[0][1], rows[0][2], rows[1][2], rows[2][2]], .017, SIL)
    legs = {-1: (V((-.19, .06, 1.80)), V((-.52, -.34, 1.10)), V((-.64, -.30, .24))),
            1: (V((.19, .08, 1.80)), V((.45, .14, 1.02)), V((.76, .52, .26)))}
    for s, (hip, knee, ank) in legs.items():
        beam(f"Cuisse{s}", hip, knee, ((.16, .170, .180), (.38, .215, .228), (.68, .188, .200), (.92, .130, .140)), IRON)
        d = (knee - hip).normalized(); _, f = frame(d)
        trim(f"CuisseRidge{s}", [hip.lerp(knee, t) + f * h for t, h in ((.18, .212), (.38, .268), (.68, .235), (.90, .170))], .013, COP)
        for t in (.50, .74):
            beam(f"CuisseLame{s}{int(t * 100)}", hip, knee, ((t, .222 - (t - .38) * .09, .236 - (t - .38) * .09), (t + .07, .214 - (t - .38) * .09, .228 - (t - .38) * .09)), EDGE)
        beam(f"Greave{s}", knee, ank, ((.04, .120, .135), (.22, .180, .205), (.45, .172, .198), (.76, .108, .122), (.98, .104, .115)), IRON)
        d = (ank - knee).normalized(); _, f = frame(d)
        trim(f"GreaveRidge{s}", [knee.lerp(ank, t) + f * h for t, h in ((.06, .165), (.22, .243), (.45, .235), (.76, .147), (.96, .138))], .013, COP)
        beam(f"Ankle{s}", knee, ank, ((.82, .128, .142), (.90, .124, .138)), EDGE)
        beam(f"CalfTop{s}", knee, ank, ((.14, .176, .196), (.19, .188, .212)), EDGE)
        kk = knee + V((0, -.10, 0))
        torso(f"Knee{s}", ((kk.z - .15, .075, .075, kk.y), (kk.z, .165, .150, kk.y - .03), (kk.z + .15, .095, .095, kk.y)), EDGE, kk.x)
        wing = [kk + V((s * x, y, z)) for x, y, z in ((.13, .0, .09), (.31, .07, .13), (.24, .09, -.01), (.30, .09, -.14), (.12, .02, -.09))]
        slab(f"KneeWing{s}", wing, .035, IRON); trim(f"KneeWingRim{s}", wing, .010, COP)
        ax = ank
        toe = V((s * .35, -1, 0)).normalized(); side = V((-toe.y, toe.x, 0))
        for i, a in enumerate((.02, .17, .31)):
            w, h = .135 - .020 * i, .285 - .065 * i
            skin(f"Sab{s}{i}", [[ank + toe * (a + da) + side * (dx * w * q) + V((0, 0, z * q + .005 - ank.z)) for dx, z in ((-1.05, .10), (-.78, h * .75), (0, h + .022), (.78, h * .75), (1.05, .10))] for da, q in ((0, 1.04), (.15, .86))], EDGE if i % 2 == 0 else IRON)
    # 어깨: 양쪽 모두 겹판 (왼쪽 송곳니 판은 그대로, 오른쪽은 모피 아래 큰 판)
    for s, n in ((-1, 3), (1, 2)):
        c = V((s * .57, -.07, 2.75 if s < 0 else 2.80))
        for k in range(n):
            o = V((s * .085 * k, 0, -.115 * k)); r = (1.16 if s < 0 else 1.22) - .11 * k
            rows = [[c + o + V((s * x * r, y * r, z * r)) for x, z in ((-.24, .09), (.02, .19), (.24, .06), (.33, -.15))] for y in (-.31, -.13, .13, .31)]
            for j in (1, 2):
                rows[j] = [p + V((0, 0, .05)) for p in rows[j]]
            if s < 0 or k > 0:
                bent(f"Spaul{s}{k}", rows, IRON if k % 2 == 0 else EDGE, .050)
                trim(f"SpaulRim{s}{k}", [rows[j][3] for j in range(4)], .015, COP)
                trim(f"SpaulEdge{s}{k}", [rows[0][i] + V((0, -.02, 0)) for i in range(4)], .012, COP)
    arms = {-1: (V((-.50, -.06, 2.68)), V((-.86, .16, 2.22)), V((-.98, -.20, 1.86))),
            1: (V((.52, -.08, 2.68)), V((.90, -.20, 2.24)), V((.74, -.78, 2.22)))}
    for s, (sh, el, hand) in arms.items():
        beam(f"Rere{s}", sh, el, ((.24, .150, .158), (.50, .158, .166), (.84, .118, .124)), IRON)
        beam(f"RereBand{s}", sh, el, ((.55, .166, .175), (.64, .156, .164)), EDGE)
        stud(f"Couter2{s}", el, .135, EDGE)
        out = (el - sh.lerp(hand, .5)).normalized()
        _, f = frame(hand - el)
        w = [el + out * a + (hand - el).normalized() * b for a, b in ((.06, -.13), (.27, -.05), (.17, .01), (.25, .13), (.06, .10))]
        slab(f"CouterWing{s}", w, .035, IRON); trim(f"CouterWingRim{s}", w, .010, COP)
        beam(f"VamPlate{s}", el, hand, ((.14, .125, .138), (.34, .158, .172), (.56, .145, .160), (.72, .098, .106)), IRON, front=(s, -.3, .5))

if KEY == "C2":
    make_c2()
    drop("Fur0_", "PldR")
    for o in sc.objects:
        if o.name.startswith("Fur"):
            for v in o.data.vertices:
                v.co.y += .20; v.co.z -= .04
        if o.name.startswith(("SpaulRim", "SpaulEdge", "TassetRim", "KneeWingRim", "CouterWingRim", "GreaveRidge", "CuisseRidge", "PldRim")):
            o.data.materials[0] = bpy.data.materials["C_Silver"]
    for n in bpy.data.materials["C_Iron"].node_tree.nodes:
        if n.type == "MIX_RGB":
            n.inputs["Color1"].default_value = (.035, .035, .045, 1); n.inputs["Color2"].default_value = (.085, .086, .105, 1)
else:
    make_a({"A1": helm_armet, "A2": helm_bascinet, "A3": helm_crown}[KEY])

rest = src[cut:]
rest = rest[rest.index("# ---- 조명·렌더"):]
# 투구를 크게 볼 수 있게 상반신 컷을 더 찍는다
rest = rest.replace('print("ok")', '''HEAD = {"C2": V((0, -.2, 2.75))}.get(KEY, V((0, -.05, 3.36)))
for name, d in (("head", (.45, -1, .06)), ("headside", (1, -.12, .04))):
    d = V(d).normalized(); sc.render.resolution_x, sc.render.resolution_y = 900, 900
    cam.data.ortho_scale = 2.1 if KEY == "C2" else 1.35
    cam.location = HEAD + d * 25; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    sc.render.filepath = OUT + f"{KEY}_{name}.png"; bpy.ops.render.render(write_still=True)
print("ok")''')
exec(rest)
