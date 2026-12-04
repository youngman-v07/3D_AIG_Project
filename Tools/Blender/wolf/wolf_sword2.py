# 사용자가 res에 올린 검 레퍼런스를 바탕으로 한 대검 3안. 형태를 베끼지 않고 특징만 가져온다.
# R1 일식검(sw5) · R2 흑관 대검(swr2, swr1) · R3 가시 홍검(sw3, swr7)
SW_DIR = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
GRIPS = {}
SWORD_COLORS = {  # 1페이즈, 2페이즈
    "S_Dark": ((.060, .056, .075), (.022, .015, .022)),
    "S_Rim": ((.24, .24, .30), (.15, .065, .075)),
    "S_Silver": ((.52, .54, .60), (.12, .085, .095)),
    "S_Black": ((.006, .005, .007), (.004, .002, .003)),
    "S_Trim": ((.34, .17, .060), (.13, .045, .028)),
    "S_Wrap": ((.075, .045, .040), (.028, .010, .012)),
    "S_Ivory": ((.55, .50, .40), (.15, .10, .095)),
    "S_Glow": ((.27, .12, .045), (1.0, .035, .008)),
    "S_Blood": ((.46, .48, .54), (.40, .006, .016)),
    "S_Hot": ((.68, .70, .76), (1.0, .36, .34)),
}
EMIT = {"S_Glow": 1.25, "S_Blood": 1.0, "S_Hot": 1.15}

def mysword(tag, g, blade, offset):
    GRIPS[tag] = g + offset
    mats = {k: material(k, v[0]) for k, v in SWORD_COLORS.items()}
    gx, y0, z0 = g.x + 0.70, g.y, g.z
    x0 = gx + 0.12
    x1 = x0 + blade + 0.30
    L = x1 - x0
    count = [0]

    def done(bm, names):
        count[0] += 1
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        o = link(f"{tag}_Sword_{count[0]:03d}", bm, mats[names[0]], offset)
        for n in names[1:]:
            o.data.materials.append(mats[n])

    def plate(pts, thick, mat, z=0.0):
        bm = bmesh.new()
        prism(bm, [(x, y0 + y) for x, y in pts], z0 + z, thick)
        done(bm, [mat])

    def gem(x, y, r, scale, mat):
        bm = bmesh.new()
        ball(bm, Vector((x, y0 + y, z0)), r, scale, 1)
        done(bm, [mat])

    def tube(dx, length, r1, r2, mat, sides=8):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r1, radius2=r2, depth=length,
                              matrix=Matrix.Translation(g + Vector((dx, 0, 0))) @ Matrix.Rotation(math.radians(90), 4, 'Y'))
        done(bm, [mat])

    def body(stations, core, edge, thick=.085):
        # (x, +y 폭, -y 폭): 마름모 단면, 날 면만 edge 재질
        bm = bmesh.new()
        rings = []
        for x, a, b in stations:
            t = thick * min(1.0, abs(a + b) / .30)
            m = (a - b) / 2
            h = (a + b) / 2
            ring = [(m + h, 0), (m + h * .66, t * .62), (m, t), (m - h * .66, t * .62), (m - h, 0), (m - h * .66, -t * .62), (m, -t), (m + h * .66, -t * .62)]
            rings.append([bm.verts.new((x, y0 + y, z0 + z)) for y, z in ring])
        for r, s in zip(rings, rings[1:]):
            for i in range(8):
                j = (i + 1) % 8
                bm.faces.new((r[i], r[j], s[j], s[i])).material_index = 1 if i in (0, 3, 4, 7) else 0
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.001)
        done(bm, [core, edge])

    def strip(path, half, mat, thick=.19):
        for i, ((xa, ya), (xb, yb)) in enumerate(zip(path, path[1:])):
            plate([(xa, ya - half[i]), (xb, yb - half[i + 1]), (xb, yb + half[i + 1]), (xa, ya + half[i])], thick, mat)

    def both(pts, thick, mat, z=0.0):
        for s in (1, -1):
            plate([(x, s * y) for x, y in pts], thick, mat, z)

    if tag == "R1":     # 일식검: 검은 태양 가드, 끝으로 갈수록 넓어지는 날, 오목한 칼끝
        tube(0, 1.25, .072, .072, "S_Dark")
        for dx, r, ln in ((-.58, .115, .11), (-.40, .092, .05), (-.12, .108, .13), (.16, .092, .05), (.36, .108, .13), (.57, .12, .09)):
            tube(dx, ln, r, r, "S_Silver"); tube(dx + ln * .62, .035, r * .92, r * .92, "S_Trim")
        gem(g.x - .72, 0, .12, (1.1, 1, 1), "S_Trim")
        both([(g.x - .72, .08), (g.x - .86, .22), (g.x - .82, .06)], .07, "S_Trim")
        plate([(g.x - .78, -.08), (g.x - 1.12, 0), (g.x - .78, .08)], .09, "S_Silver")
        tip = x1
        body([(x0 + .20, .15, .15), (x0 + .75, .17, .17), (x0 + L * .55, .245, .245), (tip - .50, .335, .335), (tip - .16, .43, .43), (tip, .52, .50)], "S_Dark", "S_Rim", .07)
        # 오목한 칼끝: 배경색 대신 뾰족한 두 뿔을 내밀어 표현
        both([(tip - .02, .50), (tip + .26, .53), (tip - .01, .30)], .05, "S_Rim")
        plate([(tip - .02, -.31), (tip + .09, 0), (tip - .02, .31)], .05, "S_Dark")
        cx = gx + .13
        def polar(r, deg, dx=0.0):
            return (cx + dx + r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)))
        plate([polar(.325, i * 22.5) for i in range(16)], .17, "S_Trim")
        plate([polar(.275, i * 22.5) for i in range(16)], .19, "S_Glow")
        plate([polar(.205, i * 22.5) for i in range(16)], .215, "S_Black")
        arc = [-62, -36, -10, 16, 42, 66]
        for i in range(len(arc) - 1):
            a, b = arc[i], arc[i + 1]
            wa, wb = .115 * math.cos(math.radians(a * 1.35)), .115 * math.cos(math.radians(b * 1.35))
            plate([polar(.205, a), polar(.205, b), polar(.205 - wb, b), polar(.205 - wa, a)], .235, "S_Silver")
        for deg, ln in ((52, .24), (84, .34), (118, .40), (153, .30)):
            for s in (1, -1):
                plate([polar(.29, s * (deg - 13)), polar(.29 + ln * .55, s * (deg - 4)), polar(.30 + ln, s * (deg + 17)),
                       polar(.29 + ln * .45, s * (deg + 13)), polar(.29, s * (deg + 13))], .12, "S_Dark")
                plate([polar(.30, s * (deg - 5)), polar(.29 + ln * .60, s * (deg + 5)), polar(.30, s * (deg + 7))], .145, "S_Trim")
        for k in range(3):   # 날 뿌리의 청동 장식
            x = x0 + .30 + k * .24
            both([(x, .02), (x + .10, .15 - k * .02), (x + .16, .14 - k * .02), (x + .12, .06), (x + .34, .015)], .165, "S_Trim")
        strip([(x0 + .22, 0), (x0 + 1.15, 0), (tip - .42, 0), (tip - .20, 0)], [.026, .017, .013, .002], "S_Glow", .165)
        for x in (x0 + 1.10, tip - .62):
            plate([(x - .09, 0), (x, .065), (x + .09, 0), (x, -.065)], .17, "S_Glow")
    elif tag == "R2":   # 흑관 대검: 검은 파편 왕관 가드, 어깨 가시, 길고 곧게 뾰족해지는 검은 날
        tube(0, 1.25, .075, .075, "S_Dark", 6)
        for dx in (-.50, -.30, -.10, .10, .30, .50):
            tube(dx, .05, .092, .092, "S_Rim", 6)
        tube(g.x - g.x - .70, .22, .07, .17, "S_Dark", 6)
        tube(-.88, .16, .15, .07, "S_Rim", 6)
        plate([(g.x - .95, -.07), (g.x - 1.14, 0), (g.x - .95, .07)], .09, "S_Dark")
        body([(x0, .17, .17), (x0 + .22, .19, .19), (x0 + .55, .36, .36), (x0 + .72, .24, .24), (x0 + L * .52, .27, .27), (x0 + L * .80, .22, .22), (x1, .002, .002)], "S_Dark", "S_Rim", .10)
        both([(gx - .16, .10), (gx - .24, .36), (gx - .52, .66), (gx - .10, .50), (gx + .02, .78), (gx + .12, .44), (gx + .20, .20)], .13, "S_Dark")
        both([(gx - .06, .14), (gx + .10, .36), (gx + .62, .60), (gx + .36, .36), (gx + .74, .34), (gx + .30, .17)], .17, "S_Dark")
        both([(gx - .20, .27), (gx - .43, .57), (gx - .14, .43)], .15, "S_Rim")
        both([(gx + .06, .30), (gx + .50, .52), (gx + .22, .30)], .19, "S_Rim")
        plate([(gx - .30, 0), (gx - .06, .24), (gx + .42, 0), (gx - .06, -.24)], .21, "S_Dark")
        plate([(gx - .15, 0), (gx - .01, .095), (gx + .19, 0), (gx - .01, -.095)], .235, "S_Glow")
        both([(x0 + .22, .05), (x0 + .62, .20), (x0 + .55, .09), (x0 + .98, .035)], .20, "S_Rim")
        strip([(x0 + .38, 0), (x0 + .80, 0), (x0 + L * .66, 0), (x0 + L * .80, 0)], [.040, .034, .016, .001], "S_Glow", .205)
    else:               # 가시 홍검: 마름모 끝 십자 가드, 상아 손잡이, 검은 뿌리에서 붉게 달아오르는 장검
        tube(-.08, .98, .058, .088, "S_Ivory")
        for dx, r in ((-.58, .10), (.46, .10), (.58, .11)):
            tube(dx, .09, r, r, "S_Dark")
        def diamond(x, y, r, mat, thick):
            plate([(x - r, y), (x, y + r), (x + r, y), (x, y - r)], thick, mat)
        diamond(g.x - .76, 0, .18, "S_Dark", .17); diamond(g.x - .76, 0, .085, "S_Glow", .19)
        both([(gx - .09, 0), (gx - .10, .45), (gx - .02, .72), (gx + .09, .70), (gx + .06, .42), (gx + .13, .12), (gx + .13, 0)], .14, "S_Dark")
        both([(gx - .05, .12), (gx - .055, .55), (gx - .01, .55), (gx + .03, .14)], .16, "S_Silver")
        for s in (1, -1):
            diamond(gx + .035, s * .80, .125, "S_Dark", .16); diamond(gx + .035, s * .80, .055, "S_Glow", .18)
        diamond(gx + .02, 0, .15, "S_Dark", .20); diamond(gx + .02, 0, .068, "S_Glow", .225)
        body([(x0, .15, .15), (x0 + .18, .21, .21), (x0 + .48, .15, .15), (x0 + 1.25, .17, .17)], "S_Dark", "S_Rim", .085)
        body([(x0 + 1.25, .17, .17), (x0 + L * .56, .175, .175)], "S_Blood", "S_Dark", .085)
        body([(x0 + L * .56, .175, .175), (x0 + L * .76, .145, .145)], "S_Blood", "S_Blood", .08)
        body([(x0 + L * .76, .145, .145), (x1, .002, .002)], "S_Hot", "S_Blood", .075)
        for x, s, ln in ((x0 + .62, 1, .30), (x0 + 1.08, -1, .26), (x0 + 1.46, -1, .16), (x0 + 1.72, 1, .15)):
            plate([(x - .09, s * .13), (x + .13, s * (.15 + ln)), (x + .09, s * .14)], .09, "S_Dark")
        crack = [(x0 + .30, 0), (x0 + .95, .02), (x0 + 1.30, -.03), (x0 + 1.62, .04), (x0 + 1.95, -.02), (x0 + L * .58, .01)]
        strip(crack, [.018, .020, .028, .032, .034, .040], "S_Blood", .175)

base = open(SW_DIR + "wolf_sword.py", encoding="utf-8").read()
rest = base[base.index('src = open(SW_DIR + "wolf_color.py"'):]
for a, b, n in (('("S1", "S2", "S3")', '("R1", "R2", "R3")', 1), ('"C_S"', '"C_R"', 1),
                ('1.25 if phase and base == "S_Glow" else 0.0', 'EMIT.get(base, 0.0) if phase else 0.0', 1),
                ('6.3, (1380, 360)', '7.2, (1380, 420)', 1), ('Vector((1.95, 0, 0))', 'Vector((2.1, 0, 0))', 1),
                ('Vector((i * 30.0 + 1.2, -0.6, 1.5)), 9.4', 'Vector((i * 30.0 + 1.55, -0.6, 1.5)), 10.3', 1),
                ('wolf_sword_candidates.blend', 'wolf_sword2_candidates.blend', 1), ('sword_done.txt', 'sword2_done.txt', 1)):
    assert rest.count(a) == n, a
    rest = rest.replace(a, b)
exec(rest)
