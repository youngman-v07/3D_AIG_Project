# 기사가 쓰고 검은 늑대가 이어받아 무는 대검 3안. 손잡이·가드 위치는 기존 물기 자세를 그대로 따른다.
SW_DIR = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
GRIPS = {}
SWORD_COLORS = {  # 1페이즈, 2페이즈
    "S_Steel": ((.17, .19, .24), (.030, .024, .030)),
    "S_Edge": ((.55, .58, .66), (.17, .11, .12)),
    "S_Trim": ((.36, .26, .10), (.11, .055, .045)),
    "S_Wrap": ((.085, .045, .032), (.030, .012, .012)),
    "S_Glow": ((.34, .37, .45), (1.0, .035, .008)),
}

def mysword(tag, g, blade, offset):
    GRIPS[tag] = g + offset
    mats = {k: material(k, v[0]) for k, v in SWORD_COLORS.items()}
    gx, y0, z0 = g.x + 0.70, g.y, g.z
    x0 = gx + 0.12
    x1 = x0 + blade

    def done(name, bm, mat):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        link(f"{tag}_Sword_{name}", bm, mats[mat], offset)

    def plate(name, pts, thick, mat, z=0.0):
        bm = bmesh.new()
        prism(bm, [(x, y0 + y) for x, y in pts], z0 + z, thick)
        done(name, bm, mat)

    def gem(name, x, y, r, scale, mat):
        bm = bmesh.new()
        ball(bm, Vector((x, y0 + y, z0)), r, scale, 1)
        done(name, bm, mat)

    def grip(pommel):
        bm = bmesh.new()
        rot = Matrix.Rotation(math.radians(90), 4, 'Y')
        bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.085, radius2=0.085, depth=1.25, matrix=Matrix.Translation(g) @ rot)
        done("Grip", bm, "S_Wrap")
        for i, dx in enumerate((-.56, -.36, .36, .56)):
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.103, radius2=0.103, depth=0.055,
                                  matrix=Matrix.Translation(g + Vector((dx, 0, 0))) @ rot)
            done(f"Band{i}", bm, "S_Trim")
        px = g.x - 0.72
        if pommel == "ring":
            ring = [Vector((px - .07 + .17 * math.cos(a), y0 + .17 * math.sin(a), z0)) for a in (i * math.tau / 10 for i in range(11))]
            bm = bmesh.new()
            for a, b in zip(ring, ring[1:]):
                capsule(bm, a, .05, b, .05)
            done("Pommel", bm, "S_Trim")
        elif pommel == "spike":
            gem("Pommel", px + .02, 0, .14, (.9, 1, 1), "S_Trim")
            plate("PommelTip", [(px - .05, -.09), (px - .44, 0), (px - .05, .09)], .09, "S_Edge")
        else:
            gem("Pommel", px + .02, 0, .13, (1, 1, 1), "S_Steel")
            for s in (-1, 1):
                plate(f"Claw{s}", [(px + .04, s * .08), (px - .14, s * .27), (px - .42, s * .13), (px - .16, s * .14), (px - .08, s * .04)], .09, "S_Edge")

    def body(stations, thick=.085):
        # (x, +y 폭, -y 폭): 마름모 단면에 날 면만 밝은 재질
        bm = bmesh.new()
        rings = []
        for x, a, b in stations:
            t = thick * min(1.0, (a + b) / .30)
            ring = [(a, 0), (a * .68, t * .62), (0, t), (-b * .68, t * .62), (-b, 0), (-b * .68, -t * .62), (0, -t), (a * .68, -t * .62)]
            rings.append([bm.verts.new((x, y0 + y, z0 + z)) for y, z in ring])
        edge_faces = (0, 3, 4, 7)
        for r, s in zip(rings, rings[1:]):
            for i in range(8):
                j = (i + 1) % 8
                f = bm.faces.new((r[i], r[j], s[j], s[i]))
                f.material_index = 1 if i in edge_faces else 0
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.001)
        done("Blade", bm, "S_Steel")
        sc.collection.objects[f"{tag}_Sword_Blade"].data.materials.append(mats["S_Edge"])

    def strip(name, path, half, mat, thick=.19):
        # 칼등 위로 살짝 뜬 빛줄기(양면)
        for i, ((xa, ya), (xb, yb)) in enumerate(zip(path, path[1:])):
            ha, hb = half[i], half[i + 1]
            plate(f"{name}{i}", [(xa, ya - ha), (xb, yb - hb), (xb, yb + hb), (xa, ya + ha)], thick, mat)

    if tag == "S1":     # 늑대왕의 대검: 곧고 넓은 날, 늘어진 날개 가드, 고리 폼멜
        grip("ring")
        body([(x0, .21, .21), (x0 + .30, .20, .20), (x0 + .42, .29, .29), (x0 + 1.4, .26, .26), (x1 - .95, .29, .29), (x1 - .55, .27, .27), (x1, .002, .002)])
        for s in (-1, 1):
            plate(f"Wing{s}", [(gx - .14, 0), (gx - .13, s * .34), (gx + .02, s * .56), (gx + .34, s * .70), (gx + .62, s * .66), (gx + .30, s * .52),
                               (gx + .15, s * .34), (gx + .16, 0)], .17, "S_Steel")
            plate(f"WingTrim{s}", [(gx - .06, s * .10), (gx - .05, s * .33), (gx + .09, s * .50), (gx + .07, s * .31), (gx + .08, s * .10)], .20, "S_Trim")
        gem("Gem", gx + .01, 0, .125, (1.25, 1, 1.05), "S_Glow")
        strip("Line", [(x0 + .12, 0), (x0 + .55, 0), (x1 - 1.15, 0), (x1 - .80, 0)], [.022, .040, .028, .002], "S_Glow")
        for k in range(4):
            x = x0 + .75 + k * .52
            plate(f"Rune{k}", [(x, -.125), (x + .07, -.085), (x + .20, -.085), (x + .13, -.125)], .16, "S_Glow")
    elif tag == "S2":   # 월식검: 초승달 가드와 붉은 달, 끝에서 넓어지는 날과 초승달 갈고리
        grip("spike")
        body([(x0, .15, .15), (x0 + .9, .17, .17), (x0 + 2.0, .22, .22), (x1 - 1.05, .29, .27), (x1 - .80, .47, .25), (x1 - .68, .20, .25),
              (x1 - .45, .30, .24), (x1, .002, .002)])
        outer = [(gx + .58, .70), (gx + .22, .66), (gx - .08, .46), (gx - .20, .22), (gx - .23, 0)]
        inner = [(gx + .58, .70), (gx + .27, .49), (gx + .15, .32), (gx + .09, .16), (gx + .08, 0)]
        for s in (-1, 1):
            for i in range(4):
                plate(f"Moon{s}{i}", [(outer[i][0], s * outer[i][1]), (outer[i + 1][0], s * outer[i + 1][1]),
                                      (inner[i + 1][0], s * inner[i + 1][1]), (inner[i][0], s * inner[i][1])], .16, "S_Trim")
        disc = [(gx + .02 + .17 * math.cos(i * math.tau / 12), .17 * math.sin(i * math.tau / 12)) for i in range(12)]
        plate("Disc", disc, .21, "S_Glow")
        plate("DiscShade", [(gx + .02 + (x - gx - .02) * .72 + .055, y * .72) for x, y in disc], .225, "S_Steel")
        strip("Line", [(x0 + .10, 0), (x0 + 1.0, 0), (x1 - 1.25, .01), (x1 - .95, .14), (x1 - .80, .33)], [.016, .030, .038, .028, .002], "S_Glow")
        for k, x in enumerate((x0 + .45, x0 + .72, x0 + .99)):
            gem(f"Phase{k}", x, 0, .055 + .012 * k, (1, 1, 1.75), "S_Glow")
    else:               # 균열 흑검: 한쪽은 곧고 한쪽은 톱니, 사선으로 깎인 끝, 갈라진 틈의 빛
        grip("claw")
        st = [(x0, .23, .22), (x0 + .45, .25, .24)]
        for k in range(4):
            x = x0 + .55 + k * .66
            st += [(x, .26, .20), (x + .52, .26, .40 - .015 * k), (x + .56, .26, .19)]
        st += [(x1 - .55, .28, .24), (x1 - .22, .30, .10), (x1, .30, -.292)]
        body(st, .095)
        plate("GuardBar", [(gx - .13, -.38), (gx + .15, -.34), (gx + .17, .36), (gx - .11, .42)], .19, "S_Steel")
        plate("HornUp", [(gx - .12, .34), (gx + .02, .60), (gx + .66, .80), (gx + .24, .55), (gx + .14, .32)], .15, "S_Edge")
        plate("HornDown", [(gx - .12, -.30), (gx - .30, -.55), (gx - .08, -.64), (gx + .30, -.52), (gx + .02, -.47), (gx + .14, -.28)], .15, "S_Edge")
        gem("Gem", gx + .01, .02, .11, (1.1, 1.1, 1.15), "S_Glow")
        crack = [(x0 + .06, .02), (x0 + .48, -.07), (x0 + .80, .09), (x0 + 1.34, -.03), (x0 + 1.62, .11), (x0 + 2.25, -.06), (x0 + 2.58, .07), (x1 - .75, -.02), (x1 - .42, .12)]
        strip("Crack", crack, [.040, .034, .030, .036, .028, .032, .024, .018, .002], "S_Glow", .21)
        for k, i in enumerate((2, 4, 6)):
            x, y = crack[i]
            strip(f"Branch{k}", [(x, y), (x + .24, y + .14)], [.018, .001], "S_Glow", .18)

src = open(SW_DIR + "wolf_color.py", encoding="utf-8").read().split("def shot(")[0]
for a, b in (('("W1", "W2", "W3", "B1", "B2", "B3")', '("S1", "S2", "S3")'),
             ("""('SCENE = "WolfFace"', 'SCENE = "WolfColor"')""", """('SCENE = "WolfFace"', 'SCENE = "WolfSword"')"""),
             ("exec(code)\n", """code = code.replace("sword(tag, grip, p['blade']", "mysword(tag, grip, p['blade']")\nexec(code)\n"""),
             ("for tag, (fur, dark, light, eye) in COLORS.items():", 'COLORS = {t: COLORS["B1"] for t in VARIANTS}\nfor tag, (fur, dark, light, eye) in COLORS.items():')):
    assert src.count(a) == 1, a
    src = src.replace(a, b)
exec(src)

def set_mood(m):
    world, *lights = MOOD[m]
    bg.inputs["Color"].default_value = (*world, 1)
    for data, (color, power) in zip((key, fill, rim), lights):
        data.color, data.energy = color, power

def set_phase(phase):
    for m in bpy.data.materials:
        base = m.name.split(".")[0][5:]
        if m.name.startswith("C_S") and base in SWORD_COLORS:
            m.diffuse_color = (*SWORD_COLORS[base][phase], 1)
            lit(m, 1.25 if phase and base == "S_Glow" else 0.0)

def shot(name, keep, direction, target, scale, size):
    for o in sc.objects:
        if o.type == 'MESH': o.hide_render = not keep(o)
    sc.render.resolution_x, sc.render.resolution_y = size
    d = Vector(direction).normalized()
    cam.location = target + d * 25
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    cam_data.ortho_scale = scale
    sc.render.filepath = OUT0 + f"sword_{name}.png"
    bpy.ops.render.render(write_still=True)

for i, tag in enumerate(VARIANTS):
    sword_only = lambda o: o.name.startswith(tag + "_Sword")
    for phase, mood in ((0, "W"), (1, "B")):
        set_mood(mood); set_phase(phase)
        shot(f"{tag}_p{phase + 1}", sword_only, (0, -0.16, 1), GRIPS[tag] + Vector((1.95, 0, 0)), 6.3, (1380, 360))
    shot(f"{tag}_wolf", lambda o: o.name.startswith(tag + "_") or o == floor, (-0.45, -1, 0.80),
         Vector((i * 30.0 + 1.2, -0.6, 1.5)), 9.4, (920, 640))
for o in sc.objects: o.hide_render = False
bpy.ops.wm.save_as_mainfile(filepath=OUT0 + "wolf_sword_candidates.blend", copy=True)
open(OUT0 + "sword_done.txt", "w").write("ok")
print("ok")
