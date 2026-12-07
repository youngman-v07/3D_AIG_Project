# C 판금 보강 확정 후 1단계: 허리 번들거림 수정 + 목 둘레(늑대와의 연결) 3안
# S0 지금(허리만 수정) / S1 붉은 목도리를 옷깃 밖으로 / S2 S1 + 오른어깨 흰 모피 / S3 흰 늑대 모피 깃
# 실행: blender --background --factory-startup --python c_stage.py -- S0|S1|S2|S3
vsrc = open(r"D:/BossRaid_Arena/.superpowers/knight_new/variants.py", encoding="utf-8").read()
a = vsrc.index('if KEY == "C2":\n    make_c2()')
exec(vsrc[:a])
import textwrap
exec(textwrap.dedent(vsrc[vsrc.index("\n", a) + 1:vsrc.index("\nelse:\n    make_a", a)]))

IRON, EDGE, COP, LEA = (M[n] for n in ("C_Iron", "C_Edge", "C_Copper", "C_Leather"))
SC, PELT, PELT2, SIL = (M[n] for n in ("C_Scarf", "C_Pelt", "C_Pelt2", "C_Silver"))

# 허리: 밝은 겹판이 조명을 그대로 튕기던 것을 어두운 쇠로 바꾸고, 겹판 위로 가죽 허리띠를 둘렀다
for o in sc.objects:
    if o.name.startswith("Fauld"):
        o.data.materials[0] = IRON
torso("Belt2", ((1.965, .282, .220, .025), (2.040, .266, .212, .020)), LEA)
trim("Belt2Rim", [(x * .275, .022 + y * .216, 2.04) for x, y in ((-1.0, -.30), (-.68, -.86), (0, -1.16), (.68, -.86), (1.0, -.30))], .011, COP)
stud("Buckle2", (0, -.245, 2.0), .056, COP); stud("Buckle2Eye", (0, -.292, 2.0), .024, M["C_Glow"])

def scarf_front():
    for k, (w, d, z, dip, r) in enumerate(((.335, .345, 2.855, .085, .050), (.295, .325, 2.915, .060, .044), (.245, .300, 2.965, .030, .036))):
        pts = []
        for i in range(33):
            a = math.radians(-180 + 360 * i / 32)
            c = max(math.cos(a), 0)
            pts.append(V((math.sin(a) * w, -.07 - math.cos(a) * d * (1 if math.cos(a) > 0 else .62), z - dip * c ** 3 + .012 * math.sin(a * 5 + k * 2))))
        path(f"Cowl{k}", pts, [r * (1 + .18 * math.sin(i * .9 + k)) for i in range(33)], SC, 6, .008)
    cloth("CowlEnd", lambda u, v: V((.12 + .09 * v + (u - .5) * .20 * (1 - .75 * v), -.455 - .075 * math.sin(math.pi * v * .8) - .012 * math.sin(u * 9), 2.80 - .50 * v - .05 * u * (v > .85))), 6, 14, SC, .020)

def shoulder_fur():
    drop("CWing-1", "CWingRim-1")
    rnd = random.Random(31)
    for row, (z, y0, ln, m, dy, oy) in enumerate(((3.11, .16, .62, PELT2, .45, .35), (3.15, -.04, .55, PELT, -.15, -.35), (3.07, -.25, .46, PELT, -.55, -.75))):
        for i in range(6):
            x = -.34 - .092 * i
            p = V((x, y0 + rnd.uniform(-.03, .03), z - .011 * i * i))
            fur(f"SFur{row}_{i}", p, V((-.28 - .13 * i, dy, -.80)), V((-.22 - .09 * i, oy, .85)), .095, ln * rnd.uniform(.82, 1.15), m, 900 + row * 10 + i, 11)

def fur_collar():
    rnd = random.Random(52)
    for row, (w, d, z, base, m) in enumerate(((.385, .365, 2.945, .36, PELT2), (.315, .320, 3.010, .27, PELT))):
        n = 17
        for i in range(n):
            a = math.radians(-168 + 336 * (i + .5) / n + rnd.uniform(-4, 4))
            p = V((math.sin(a) * w, -.07 - math.cos(a) * d * (1 if math.cos(a) > 0 else .62), z - .075 * max(math.cos(a), 0) ** 3))
            o = V((math.sin(a), -math.cos(a), .45))
            side = abs(math.sin(a))
            fur(f"CFur{row}_{i}", p, V((o.x * .55, o.y * .45, -1)), o, .078, base * (.75 + .55 * side) * rnd.uniform(.85, 1.18), m, 600 + row * 40 + i, 9)

def hair(name, root, down, out, w, ln, m, seed, n=19):
    """종잇장처럼 보이지 않게 가늘고 많은 가닥, 가닥마다 길이와 방향을 조금씩 흩뜨린다"""
    r = random.Random(seed); root, down, out = V(root), V(down).normalized(), V(out).normalized(); s = down.cross(out).normalized()
    for k in range(n):
        q = r.uniform(-1, 1); l = ln * r.uniform(.55, 1.12) * (1 - .25 * q * q); lift = r.uniform(-.012, .055); sway = r.uniform(-.14, .14)
        pts = [root - out * (.030 if t == 0 else 0) + s * (q * w * a + sway * l * t * t) + down * (t * l) + out * (lift * (1 - t) + .22 * l * (t * t - .42 * t))
               for t, a in ((0, .95), (.4, 1.12), (.75, .95), (1.0, .75))]
        th = w * r.uniform(.15, .25)
        path(f"{name}_{k}", pts, [.002, th, th * .55, .0015], m, 5)

def fur_mantle():
    """S4: 오른어깨는 갑옷 없이 모피만. 위에서 아래로 겹겹이 덮어 왼쪽 겹판과 비대칭을 만든다"""
    drop("Spaul-1", "SpaulRim-1", "SpaulEdge-1", "CWing-1", "CWingRim-1")
    C = V((-.57, -.04, 2.74))
    torso("MantleCore", ((2.52, .17, .19, -.04), (2.70, .27, .29, -.04), (2.87, .25, .27, -.02), (2.98, .12, .13, .0)), PELT2, C.x, bevel=0)
    rnd = random.Random(77)
    # (정수리에서 벌어진 각, 가닥 뭉치 수, 길이, 폭, 재질)  아래 줄부터 깔고 위 줄이 덮는다
    for row, (th, n, ln, w, m) in enumerate(((100, 15, .56, .105, PELT2), (78, 15, .52, .108, PELT), (56, 13, .46, .105, PELT2), (34, 9, .40, .100, PELT), (10, 5, .34, .095, PELT))):
        for i in range(n):
            phi = math.radians(360 * (i + .5 * (row % 2) + rnd.uniform(-.15, .15)) / n)
            t = math.radians(th + rnd.uniform(-6, 6))
            nr = V((math.sin(t) * math.cos(phi), math.sin(t) * math.sin(phi), math.cos(t)))
            if nr.x > .55:      # 목과 가슴 안쪽으로 파고드는 쪽은 비운다
                continue
            root = C + V((nr.x * .33, nr.y * .35, nr.z * .29))
            outer = max(-nr.x, 0)
            down = V((nr.x * .75 - .22, nr.y * .65 + .16, -1 + .55 * nr.z))
            hair(f"Mantle{row}_{i}", root, down, nr + V((0, 0, .25)), w, ln * (.85 + .45 * outer + .20 * max(nr.y, 0)) * rnd.uniform(.85, 1.18), m, 1000 + row * 40 + i)
    # 목 옆에서 솟는 갈기와 등으로 이어지는 흐름
    for i in range(6):
        y = -.22 + .10 * i
        hair(f"Crest{i}", (-.40 - .015 * i, y, 3.03 - .008 * i * i), (-.75, .15 + .13 * i, -.45), (-.25, -.15 + .08 * i, 1), .085, .40 + .05 * i, PELT if i % 2 else PELT2, 1400 + i, 15)
    for i in range(7):
        x = -.62 + .105 * i
        hair(f"Drape{i}", (x, .24 + .01 * i, 2.86 + .012 * i), (-.18, .45, -1), (-.15, 1, .35), .105, .78 - .055 * i, PELT2 if i % 2 else PELT, 1500 + i)

if KEY in ("S1", "S2", "S4"):
    scarf_front()
if KEY == "S2":
    shoulder_fur()
if KEY == "S4":
    fur_mantle()
if KEY == "S3":
    fur_collar()

tail = vsrc[vsrc.index("rest = src[cut:]"):]
tail = tail.replace('{"C2": V((0, -.2, 2.75))}.get(KEY, V((0, -.05, 3.36)))', 'V((0, -.2, 2.82))').replace('if KEY == "C2" else 1.35', 'if True else 1.35')
exec(tail)
