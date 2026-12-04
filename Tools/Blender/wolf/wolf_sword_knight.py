# 일식검 손잡이와 기사검 손잡이를 섞고, 날은 곧게 뻗다가 비스듬히 모이는 기사검 날로 통일한다.
# K1 기사검 위주 · K2 반반 · K3 일식 위주
SW_DIR = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
s2 = open(SW_DIR + "wolf_sword2.py", encoding="utf-8").read()
head, tail = s2.split('    if tag == "R1":', 1)
tail = tail[tail.index('base = open(SW_DIR + "wolf_sword.py"'):]
BRANCHES = '''    cx = gx + .02
    def polar(r, deg):
        return (cx + r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)))
    def disc(r, mat, thick):
        plate([polar(r, i * 22.5) for i in range(16)], thick, mat)
    def eclipse(k, thick):
        # 청동 테 · 코로나 · 검은 태양 · 초승달
        disc(.325 * k, "S_Trim", thick); disc(.275 * k, "S_Glow", thick + .02); disc(.205 * k, "S_Black", thick + .045)
        arc = [-62, -36, -10, 16, 42, 66]
        for a, b in zip(arc, arc[1:]):
            wa, wb = (.115 * math.cos(math.radians(v * 1.35)) for v in (a, b))
            plate([polar(.205 * k, a), polar(.205 * k, b), polar((.205 - wb) * k, b), polar((.205 - wa) * k, a)], thick + .065, "S_Silver")
    def claws(k, spec):
        for deg, ln in spec:
            for s in (1, -1):
                plate([polar(.29 * k, s * (deg - 13)), polar(.29 * k + ln * .55, s * (deg - 4)), polar(.30 * k + ln, s * (deg + 17)),
                       polar(.29 * k + ln * .45, s * (deg + 13)), polar(.29 * k, s * (deg + 13))], .12, "S_Dark")
                plate([polar(.30 * k, s * (deg - 5)), polar(.29 * k + ln * .60, s * (deg + 5)), polar(.30 * k, s * (deg + 7))], .145, "S_Trim")
    def leather():
        tube(0, 1.25, .078, .078, "S_Wrap")
        for dx in (-.58, -.02, .56):
            tube(dx, .07, .102, .102, "S_Silver")
        for dx in (-.43, -.30, -.17, .13, .26, .39):
            tube(dx, .035, .088, .088, "S_Dark")
    def segmented():
        tube(0, 1.25, .072, .072, "S_Dark")
        for dx, r, ln in ((-.58, .115, .11), (-.40, .092, .05), (-.12, .108, .13), (.16, .092, .05), (.36, .108, .13), (.57, .12, .09)):
            tube(dx, ln, r, r, "S_Silver"); tube(dx + ln * .62, .035, r * .92, r * .92, "S_Trim")
    def wheel_pommel(x, r):
        for rr, mat, thick in ((r, "S_Silver", .13), (r * .70, "S_Dark", .15), (r * .38, "S_Glow", .17)):
            plate([(x + rr * math.cos(i * math.tau / 12), rr * math.sin(i * math.tau / 12)) for i in range(12)], thick, mat)
    if tag == "K1":     # 기사검 위주: 곧은 십자 가드에 작은 일식, 가죽 손잡이, 원반 폼멜
        leather(); wheel_pommel(g.x - .76, .17)
        both([(gx - .11, 0), (gx - .11, .66), (gx - .15, .76), (gx + .15, .76), (gx + .10, .66), (gx + .10, 0)], .15, "S_Dark")
        both([(gx - .05, .26), (gx - .05, .62), (gx + .04, .62), (gx + .04, .26)], .17, "S_Silver")
        eclipse(.72, .19)
    elif tag == "K2":   # 반반: 아래로 굽은 십자 가드 + 일식 원반과 짧은 코로나, 가죽 손잡이
        leather(); wheel_pommel(g.x - .78, .19)
        both([(gx - .12, .10), (gx - .10, .46), (gx + .06, .74), (gx + .34, .88), (gx + .22, .68), (gx + .13, .44), (gx + .12, .10)], .15, "S_Dark")
        both([(gx - .05, .30), (gx - .02, .48), (gx + .15, .72), (gx + .06, .46), (gx + .04, .30)], .17, "S_Trim")
        claws(.88, ((118, .24), (152, .20)))
        eclipse(.90, .19)
    else:               # 일식 위주: 일식 가드 전체에 짧은 십자 날개를 더하고 마디 손잡이 유지
        segmented()
        gem(g.x - .72, 0, .12, (1.1, 1, 1), "S_Trim")
        both([(g.x - .72, .08), (g.x - .86, .22), (g.x - .82, .06)], .07, "S_Trim")
        plate([(g.x - .78, -.08), (g.x - 1.12, 0), (g.x - .78, .08)], .09, "S_Silver")
        both([(gx - .08, .24), (gx - .07, .70), (gx - .13, .84), (gx + .02, .80), (gx + .17, .84), (gx + .11, .70), (gx + .12, .24)], .13, "S_Dark")
        both([(gx - .13, .84), (gx + .02, .80), (gx + .17, .84), (gx + .15, .775), (gx + .02, .735), (gx - .11, .775)], .15, "S_Blood")
        both([(gx + .10, .36), (gx + .095, .70), (gx + .055, .70), (gx + .065, .36)], .15, "S_Blood")
        claws(1.0, ((52, .24), (122, .34), (153, .28)))
        eclipse(1.0, .17)
    # 세 안 공통의 기사검 날: 거의 평행하게 뻗다가 비스듬히 모여 칼끝이 된다
    body([(x0, .235, .235), (x0 + .20, .22, .22), (x1 - 1.45, .19, .19), (x1 - .95, .184, .184), (x1 - .45, .170, .170), (x1, .147, .147), (x1 + .40, .116, .116),
          (x1 + .75, .080, .080), (x1 + 1.02, .045, .045), (x1 + 1.25, .002, .002)], "S_Dark", "S_Rim", .08)
    strip([(x0 + .22, 0), (x0 + 1.15, 0), (x1 - .60, 0), (x1 + .15, 0), (x1 + .75, 0)], [.028, .019, .014, .008, .001], "S_Glow", .175)
    plate([(x0 + 1.06, 0), (x0 + 1.15, .06), (x0 + 1.24, 0), (x0 + 1.15, -.06)], .18, "S_Glow")
'''
for a, b in (('("R1", "R2", "R3")', '("K1", "K2", "K3")'), ('\'"C_R"\'', '\'"C_K"\''),
             ("wolf_sword2_candidates.blend", "wolf_swordknight.blend"), ("sword2_done.txt", "knight_done.txt")):
    assert tail.count(a) == 1, a
    tail = tail.replace(a, b)
exec(head + BRANCHES + tail)
