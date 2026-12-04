# 아밍 · 바스타드 · 츠바이핸더 골격 비교. 장식을 빼고 길이·손잡이·가드 구조만 다르게 한다.
SW_DIR = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
base2 = open(SW_DIR + "wolf_sword2.py", encoding="utf-8").read()
head, tail = base2.split('    if tag == "R1":', 1)
tail = tail[tail.index('base = open(SW_DIR + "wolf_sword.py"'):]
BRANCHES = """    def form(grip_len, blade_len, width, quillon, curve, pommel):
        half = grip_len / 2
        gx = g.x + half + .08
        x0 = gx + .11
        x1 = x0 + blade_len
        tube(0, grip_len, .075, .075, "S_Wrap")
        for dx in (-half + .04, half - .04):
            tube(dx, .08, .10, .10, "S_Trim")
        px = g.x - half - .14
        if pommel == "wheel":
            plate([(px + .17 * math.cos(i * math.tau / 12), .17 * math.sin(i * math.tau / 12)) for i in range(12)], .13, "S_Trim")
        else:
            tube(-half - .10, .22, .07, .15, "S_Trim")
            tube(-half - .26, .12, .15, .05, "S_Trim")
        both([(gx - .10, 0), (gx - .10, quillon * .55), (gx - .08 + curve, quillon), (gx + .08 + curve, quillon), (gx + .11, quillon * .5), (gx + .12, 0)], .16, "S_Dark")
        gem(gx + .01, 0, .12, (1, 1, 1.1), "S_Glow")
        return gx, x0, x1
    if tag == "M1":     # 아밍 소드: 한 손
        gx, x0, x1 = form(.62, 2.5, .17, .46, 0.0, "wheel")
        body([(x0, .18, .18), (x1 - 1.0, .14, .14), (x1 - .40, .11, .11), (x1, .002, .002)], "S_Dark", "S_Rim", .07)
        strip([(x0 + .1, 0), (x1 - 1.0, 0), (x1 - .7, 0)], [.028, .018, .001], "S_Glow", .145)
    elif tag == "M2":   # 바스타드 소드: 한 손 반
        gx, x0, x1 = form(1.15, 3.5, .21, .62, .12, "scent")
        body([(x0, .23, .23), (x1 - 1.3, .18, .18), (x1 - .55, .15, .15), (x1, .002, .002)], "S_Dark", "S_Rim", .08)
        strip([(x0 + .1, 0), (x1 - 1.3, 0), (x1 - .9, 0)], [.032, .022, .001], "S_Glow", .165)
    else:               # 츠바이핸더: 두 손, 가죽 감은 리카소와 받이 갈고리
        gx, x0, x1 = form(1.75, 4.55, .27, .88, .16, "scent")
        for s in (1, -1):
            ring = [Vector((gx + .30 + .17 * math.cos(a), y0 + s * (.30 + .17 * math.sin(a)), z0)) for a in (i * math.tau / 10 for i in range(11))]
            bm = bmesh.new()
            for a, b in zip(ring, ring[1:]):
                capsule(bm, a, .04, b, .04)
            done(bm, ["S_Dark"])
        body([(x0, .11, .11), (x0 + .92, .11, .11)], "S_Wrap", "S_Wrap", .08)
        both([(x0 + .86, .09), (x0 + .98, .30), (x0 + 1.34, .52), (x0 + 1.18, .27), (x0 + 1.16, .11)], .11, "S_Rim")
        body([(x0 + .92, .20, .20), (x0 + 1.10, .27, .27), (x1 - 1.4, .25, .25), (x1 - .75, .29, .29), (x1, .002, .002)], "S_Dark", "S_Rim", .09)
        strip([(x0 + 1.15, 0), (x1 - 1.4, 0), (x1 - .8, 0)], [.036, .028, .001], "S_Glow", .185)
"""
for a, b, n in (('("R1", "R2", "R3")', '("M1", "M2", "M3")', 1), ("""'"C_R"'""", """'"C_M"'""", 1),
                ("wolf_sword2_candidates.blend", "wolf_swordforms.blend", 1), ("sword2_done.txt", "forms_done.txt", 1)):
    assert tail.count(a) == n, a
    tail = tail.replace(a, b)
exec(head + BRANCHES + tail)
