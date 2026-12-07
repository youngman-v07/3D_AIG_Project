"""황제석: 아레나 장축 끝(theta=0) 객석 위에 얹는 로마 신전식 관람석.
미리보기 emperor_box_A6.py를 정식 스크립트로 옮긴 것. build_colosseo.main()이 add_emperor_box()를 부른다."""
import math
import random

import bmesh
import bpy
from mathutils import Vector

DF, DB = 5.5, 17.5          # 벽 앞면에서 데크 앞·뒤 끝까지의 거리
DECK = 15.0
W = 7.14                    # 가운데 방사형 계단 2개를 치운 자리 안쪽 반폭
TK = 0.184                  # 치운 계단의 바깥 가장자리 각도(rad)
BOX_SEED = 11
CUT_MIN_Z = 9.3             # 이 높이 위 객석 면만 걷어낸다(아레나 벽·바닥은 남긴다)


def removed_aisles(detail):
    return {0, detail.AISLES - 1}


def add_emperor_box(render, bc, detail):
    """render(합쳐진 아레나 메시)에서 황제석 자리를 걷어내고 황제석을 같은 메시에 더한다.
    detail.SEAT_REMOVED가 removed_aisles()와 같아야 좌석 블록이 합쳐져 있다."""
    rng = random.Random(BOX_SEED)  # 전역 시드를 건드리면 이후에 만드는 지오메트리가 바뀐다
    slots = {m.name: i for i, m in enumerate(render.data.materials)}
    A, B = bc.FLOOR_A, bc.FLOOR_B
    RR = (A + B) / 2
    WO = W + 1.0                 # 옆벽 두께 포함 바깥 반폭
    FL = DECK + 0.4              # 대리석 바닥 윗면
    def polar(x, y):
        lo, hi = -10.0, 200.0
        for _ in range(40):
            d = (lo + hi) / 2
            if (x / (A + d)) ** 2 + (y / (B + d)) ** 2 > 1: lo = d
            else: hi = d
        d = (lo + hi) / 2
        return d, math.atan2(y / (B + d), x / (A + d))

    bm = bmesh.new(); bm.from_mesh(render.data)
    # 객석 면이 방사 계단 한 칸(약 0.05rad)보다 굵게 잘려 있어, 중심 기준으로 걷어내면 옆벽 바깥에 구멍(안 보이는 띠)이 남는다.
    # 옆벽 바깥 가장자리(theta=+-TK)는 평면이라 그 자리에서 면을 먼저 쪼갠다.
    near = [f for f in bm.faces if f.calc_center_median().z > CUT_MIN_Z
            and f.calc_center_median().x > 0 and abs(polar(*f.calc_center_median().xy)[1]) < TK + 0.1]
    geom = set(near)
    for f in near: geom.update(f.edges)
    for sg in (-1, 1):
        t = sg * TK
        bmesh.ops.bisect_plane(bm, geom=[g for g in geom if g.is_valid], dist=1e-5,
                               plane_co=(A * math.cos(t), B * math.sin(t), 0.0),
                               plane_no=(-math.sin(t), math.cos(t), 0.0))
    kill = []
    for f in bm.faces:
        c = f.calc_center_median()
        d, t = polar(c.x, c.y)
        if c.x > 0 and DF - 0.1 < d < DB - 0.4 and abs(t) < TK and c.z > CUT_MIN_Z:
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(render.data); bm.free()

    bm = bmesh.new()
    def setmat(faces, mat):
        for f in faces: f.material_index = slots[mat]
    def box(d0, d1, s0, s1, z0, z1, mat):
        setmat(bc.box_between(bm, s0 / RR, s1 / RR, d0, d1, z0, z1), mat)
    def P(d, s, z): return bc.ring_point(s / RR, d, z)
    def cyl(d, s, z0, z1, r0, r1, mat, seg=14):
        res = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r0, radius2=r1, depth=z1 - z0)
        p = P(d, s, (z0 + z1) / 2)
        for v in res["verts"]: v.co += p
        setmat({f for v in res["verts"] for f in v.link_faces}, mat)
    def poly(pts, d0, d1, mat):
        """(s, z) 꼭짓점 목록(볼록)을 d0~d1로 눌러 뽑은 덩어리"""
        a = [bm.verts.new(P(d0, s, z)) for s, z in pts]
        b = [bm.verts.new(P(d1, s, z)) for s, z in pts]
        fs = [bm.faces.new(a[::-1]), bm.faces.new(b)]
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            fs.append(bm.faces.new((a[i], a[j], b[j], b[i])))
        setmat(fs, mat)
    def stand_h(d): return 9.0 + d * 0.6667
    def half_disc(s, z, r, n=10):
        return [(s + r * math.cos(math.pi * i / n), z + r * math.sin(math.pi * i / n)) for i in range(n + 1)]


    def mirror(fn):
        for sg in (-1, 1): fn(sg)

    # ---- 1) 기단: 객석 구역 하나에 꼭 맞는 쐐기형. 정면은 아레나 벽과 같은 석재 줄눈 ----
    box(DF, DB, -WO, WO, 6.0, DECK, "StoneDark")
    box(DF - 0.55, DF + 0.3, -WO - 0.3, WO + 0.3, 8.6, 9.4, "StoneDark")
    box(DF - 0.3, DF + 0.3, -WO - 0.15, WO + 0.15, 9.4, 9.6, "StoneLight")
    z_top = DECK - 1.7
    courses = int((z_top - 9.6) / 0.75)
    for c in range(courses):
        z0 = 9.6 + c * 0.75
        s = -WO
        while s < WO - 0.1:
            w = rng.choice((1.2, 1.6, 2.0))
            e = min(s + w, WO)
            box(DF - 0.2 + rng.uniform(-0.08, 0.05), DF + 0.4, s + 0.04, e - 0.04, z0, z0 + 0.72,
                rng.choice(("Stone", "Stone", "StoneLight", "StoneDark")))
            s = e
    box(DF - 0.15, DF + 0.4, -WO, WO, z_top, DECK - 0.55, "StoneDark")
    for k in range(-3, 4):
        box(DF - 0.35, DF + 0.4, k * 2.45 - 0.7, k * 2.45 + 0.7, z_top + 0.12, DECK - 0.67, "StoneLight")
        box(DF - 0.42, DF + 0.4, k * 2.45 - 0.2, k * 2.45 + 0.2, z_top + 0.4, z_top + 0.84, "Gold")
    for i in range(int(2 * WO / 0.55) + 1):
        s = -WO + 0.1 + i * 0.55
        if s < WO - 0.3: box(DF - 0.5, DF + 0.4, s, s + 0.3, DECK - 0.55, DECK - 0.15, "StoneLight")
    box(DF - 0.85, DF + 0.5, -WO - 0.3, WO + 0.3, DECK - 0.15, FL, "Marble")
    # 바닥 상감
    for i in range(-4, 4):
        for k in range(7):
            d = DF + 1.2 + k * 1.5
            box(d, d + 1.5, i * 1.5, i * 1.5 + 1.5, FL, FL + 0.03, "SlabDark" if (i + k) % 2 else "Marble")
    for s in (-6.1, 6.1): box(DF + 1.1, DB - 1.9, s - 0.08, s + 0.08, FL, FL + 0.05, "Gold")
    box(DF + 1.1, DF + 1.2, -6.1, 6.1, FL, FL + 0.05, "Gold")

    # ---- 2) 앞 난간과 모서리 기둥(화로) ----
    def rail(sg):
        s0, s1 = (0.0, W - 0.2)
        a, b = sorted((sg * s0, sg * s1))
        box(DF - 0.3, DF + 0.3, a, b, FL, FL + 0.35, "Stone")
        box(DF - 0.35, DF + 0.35, a, b, FL + 1.05, FL + 1.3, "StoneLight")
        s = a + 0.3
        while s < b - 0.2:
            cyl(DF, s, FL + 0.35, FL + 1.05, 0.13, 0.1, "Marble", 8); s += 0.55
        for p in (sg * 3.0, sg * 5.2, sg * (W - 0.1)):
            box(DF - 0.45, DF + 0.45, p - 0.4, p + 0.4, FL, FL + 1.8, "StoneLight")
            box(DF - 0.55, DF + 0.55, p - 0.5, p + 0.5, FL + 1.8, FL + 2.05, "Marble")
        p = sg * (W - 0.1)                                                       # 모서리 기둥 위 화로
        cyl(DF, p, FL + 2.05, FL + 2.45, 0.42, 0.32, "Bronze", 10)
        cyl(DF, p, FL + 2.45, FL + 3.1, 0.3, 0.08, "Flame", 8)
    mirror(rail)
    box(DF - 0.45, DF + 0.45, -0.4, 0.4, FL, FL + 1.8, "StoneLight")
    box(DF - 0.55, DF + 0.55, -0.5, 0.5, FL + 1.8, FL + 2.05, "Marble")

    # ---- 3) 옆벽: 객석 경사를 따라 올라가는 방사형 계단의 난간벽 역할 ----
    def wall(sg):
        a, b = sorted((sg * W, sg * WO))
        d = DF
        while d < DB:
            top = max(stand_h(d + 1.5) + 1.3, FL + 1.3)
            box(d, d + 1.5, a, b, 6.0, top, rng.choice(("Stone", "StoneDark", "StoneLight")))
            box(d - 0.05, d + 1.55, a - 0.1, b + 0.1, top, top + 0.22, "Marble")
            d += 1.5
    mirror(wall)

    # ---- 4) 뒷벽: 부조 패널 + 아치 벽감 + 조각상 ----
    DW = DB - 1.3
    box(DW, DB, -WO, WO, FL, FL + 12.5, "Stone")
    box(DW - 0.15, DW + 0.2, -WO, WO, FL, FL + 0.9, "StoneDark")
    def back(sg):
        a, b = sorted((sg * 3.4, sg * 5.1))
        box(DW - 0.1, DW, a - 0.1, b + 0.1, FL + 1.4, FL + 8.0, "StoneLight")
        box(DW - 0.2, DW, a + 0.05, b - 0.05, FL + 1.6, FL + 7.8, "SlabDark")
        box(DW - 0.28, DW, (a + b) / 2 - 0.4, (a + b) / 2 + 0.4, FL + 4.2, FL + 5.0, "Gold")
        sx, d = sg * 4.25, DW - 0.9                                                   # 신상
        box(d - 0.6, d + 0.6, sx - 0.6, sx + 0.6, FL, FL + 1.0, "StoneLight")
        box(d - 0.7, d + 0.7, sx - 0.7, sx + 0.7, FL + 1.0, FL + 1.2, "Marble")
        box(d - 0.35, d + 0.35, sx - 0.35, sx + 0.35, FL + 1.2, FL + 3.5, "Marble")
        box(d - 0.13, d + 0.13, sx + sg * 0.3, sx + sg * 0.7, FL + 2.2, FL + 4.4, "Bronze")
        box(d - 0.24, d + 0.24, sx - 0.24, sx + 0.24, FL + 3.5, FL + 4.0, "Marble")
        box(d - 0.27, d + 0.27, sx - 0.27, sx + 0.27, FL + 4.0, FL + 4.12, "Gold")
    def back2(sg):
        a, b = sorted((sg * 5.45, sg * 6.9))
        box(DW - 0.1, DW, a - 0.1, b + 0.1, FL + 1.4, FL + 8.0, "StoneLight")
        box(DW - 0.2, DW, a + 0.05, b - 0.05, FL + 1.6, FL + 7.8, "SlabDark")
        box(DW - 0.28, DW, (a + b) / 2 - 0.4, (a + b) / 2 + 0.4, FL + 4.2, FL + 5.0, "Gold")
    mirror(back)
    mirror(back2)
    poly(half_disc(0, FL + 6.5, 3.0, 12) + [(-3.0, FL), (3.0, FL)], DW - 0.12, DW + 0.4, "Gold")
    box(DW - 0.12, DW + 0.4, -3.0, 3.0, FL, FL + 6.5, "Gold")
    poly(half_disc(0, FL + 6.5, 2.6, 12), DW - 0.2, DW + 0.4, "Void")
    box(DW - 0.2, DW + 0.4, -2.6, 2.6, FL, FL + 6.5, "Void")
    for s in (-3.0, 3.0): cyl(DW - 0.2, s, FL, FL + 6.5, 0.24, 0.21, "Marble", 10)

    # ---- 5) 옥좌와 단 ----
    for k in range(3):
        box(DW - 4.0 + k * 0.7, DW, -2.4 + k * 0.35, 2.4 - k * 0.35, FL, FL + 0.28 * (3 - k), "Marble")
        box(DW - 4.0 + k * 0.7 - 0.05, DW, -2.4 + k * 0.35, 2.4 - k * 0.35, FL + 0.28 * (3 - k) - 0.05, FL + 0.28 * (3 - k), "Gold")
    tz = FL + 0.84
    box(DW - 2.5, DW - 0.9, -1.2, 1.2, tz, tz + 1.1, "Bronze")
    box(DW - 2.45, DW - 1.0, -0.9, 0.9, tz + 1.1, tz + 1.35, "Cloth")
    for s in (-1.05, 1.05):
        box(DW - 2.3, DW - 1.0, s - 0.17, s + 0.17, tz + 1.1, tz + 2.0, "Gold")
        box(DW - 2.55, DW - 2.05, s - 0.2, s + 0.2, tz, tz + 0.5, "Gold")
    box(DW - 1.25, DW - 0.9, -1.15, 1.15, tz + 1.1, tz + 6.4, "Gold")
    box(DW - 1.3, DW - 0.85, -0.75, 0.75, tz + 3.0, tz + 6.0, "Cloth")
    poly([(-1.15, tz + 6.4), (1.15, tz + 6.4), (0, tz + 7.4)], DW - 1.3, DW - 0.85, "Gold")
    box(DW - 2.2, DW - 1.4, -0.65, 0.65, tz + 1.35, tz + 3.4, "Iron")
    box(DW - 2.1, DW - 1.5, -0.33, 0.33, tz + 3.4, tz + 4.2, "Iron")
    box(DW - 2.15, DW - 1.45, -0.38, 0.38, tz + 4.2, tz + 4.6, "Gold")

    # ---- 6) 열주 4개 + 엔타블러처 + 페디먼트 (온전함) ----
    H_COL = 7.5
    ZB = FL
    ZT = ZB + H_COL
    def column(s):
        d = DF + 2.3
        box(d - 0.75, d + 0.75, s - 0.75, s + 0.75, ZB, ZB + 0.35, "StoneLight")
        cyl(d, s, ZB + 0.35, ZB + 0.72, 0.68, 0.58, "Marble", 16)
        cyl(d, s, ZB + 0.72, ZT - 1.0, 0.52, 0.44, "Marble", 16)
        for k in range(8):
            a = 2 * math.pi * k / 8
            ds, ss = 0.48 * math.cos(a), 0.48 * math.sin(a)
            box(d + ds - 0.025, d + ds + 0.025, s + ss - 0.025, s + ss + 0.025, ZB + 0.85, ZT - 1.15, "StoneLight")
        cyl(d, s, ZT - 1.0, ZT - 0.88, 0.5, 0.48, "Gold", 16)
        cyl(d, s, ZT - 0.88, ZT - 0.15, 0.45, 0.8, "Marble", 16)
        for k in range(8):
            a = 2 * math.pi * k / 8 + 0.2
            box(d + 0.42 * math.cos(a) - 0.08, d + 0.42 * math.cos(a) + 0.08, s + 0.42 * math.sin(a) - 0.08, s + 0.42 * math.sin(a) + 0.08, ZT - 0.85, ZT - 0.3, "StoneLight")
        box(d - 0.88, d + 0.88, s - 0.88, s + 0.88, ZT - 0.15, ZT + 0.1, "StoneLight")
    for s in (-6.15, -3.7, -1.25, 1.25, 3.7, 6.15): column(s)
    E0 = ZT + 0.1
    d0, d1 = DF + 0.6, DB - 1.4
    for z0, z1, dx in ((E0, E0 + 0.4, 0.0), (E0 + 0.4, E0 + 0.8, 0.08), (E0 + 0.8, E0 + 1.2, 0.16)):
        box(d0 - dx, d1, -WO, WO, z0, z1, "StoneLight")
    box(d0, d1, -WO, WO, E0 + 1.2, E0 + 2.1, "StoneDark")
    for k in range(-6, 7):
        box(d0 - 0.08, d0 + 0.3, k * 1.225 - 0.2, k * 1.225 + 0.2, E0 + 1.28, E0 + 2.02, "StoneLight")
    for k in range(-6, 6):
        box(d0 - 0.1, d0 + 0.3, k * 1.225 + 0.4, k * 1.225 + 0.8, E0 + 1.45, E0 + 1.85, "Gold")
    for i in range(int(2 * WO / 0.5)):
        s = -WO + 0.05 + i * 0.5
        if s < WO - 0.3: box(d0 - 0.3, d0 + 0.2, s, s + 0.26, E0 + 2.1, E0 + 2.38, "StoneLight")
    box(d0 - 0.75, d1, -WO - 0.35, WO + 0.35, E0 + 2.38, E0 + 2.85, "Marble")
    box(d0 - 0.8, d1, -WO - 0.35, WO + 0.35, E0 + 2.85, E0 + 3.0, "Gold")
    PZ, PH = E0 + 3.0, 2.5
    poly([(-WO - 0.35, PZ), (WO + 0.35, PZ), (0, PZ + PH)], d0 - 0.7, d0 + 0.3, "Marble")
    poly([(-WO + 0.6, PZ + 0.3), (WO - 0.6, PZ + 0.3), (0, PZ + PH - 0.6)], d0 - 0.6, d0 + 0.34, "StoneDark")
    box(d0 - 0.68, d0 + 0.34, -0.2, 0.2, PZ + 0.4, PZ + 1.3, "Gold")
    box(d0 - 0.68, d0 + 0.34, -1.6, 1.6, PZ + 0.75, PZ + 1.0, "Gold")
    poly([(-0.2, PZ + 1.3), (0.2, PZ + 1.3), (0, PZ + 1.65)], d0 - 0.68, d0 + 0.34, "Gold")
    box(d0 + 0.3, d1, -WO, WO, E0 + 3.0, E0 + 3.3, "StoneDark")

    # ---- 7) 휘장, 군기 ----
    def curtain(s0, s1, ztop, zbot, d):
        n = max(2, int((s1 - s0) / 0.45))
        for k in range(n):
            a = s0 + (s1 - s0) * k / n; b = s0 + (s1 - s0) * (k + 1) / n
            off = 0.1 if k % 2 else 0.0
            box(d + off, d + off + 0.06, a, b - 0.02, zbot + (0.22 if k % 3 == 0 else 0.0), ztop, "Cloth")
        box(d - 0.02, d + 0.16, s0, s1, zbot - 0.02, zbot + 0.12, "Gold")
        box(d - 0.02, d + 0.16, s0, s1, ztop - 0.14, ztop, "Gold")
    for sg in (-1, 1):
        a, b = sorted((sg * 1.55, sg * 3.4))
        curtain(a, b, E0 - 0.1, E0 - 5.4, DF + 2.0)
        curtain(*sorted((sg * 3.95, sg * 5.9)), E0 - 0.1, E0 - 4.2, DF + 2.0)
        s = sg * 2.7
        box(DW - 1.6, DW - 1.5, s - 0.05, s + 0.05, FL + 4.4, FL + 8.4, "Bronze")
        box(DW - 1.7, DW - 1.4, s - 0.7, s + 0.7, FL + 8.2, FL + 8.34, "Gold")
        box(DW - 1.65, DW - 1.45, s - 0.16, s + 0.16, FL + 8.34, FL + 8.85, "Gold")
        box(DW - 1.55, DW - 1.45, s - 0.4, s + 0.4, FL + 5.8, FL + 8.0, "Cloth")

    # ---- 8) 가벼운 풍화(좌우 대칭): 이끼만 ----
    for sg in (-1, 1):
        for dd, ss, w in ((DF + 3.0, 2.6, 0.9), (DF + 6.0, 3.6, 1.1), (DF + 8.0, 1.3, 0.8)):
            box(dd, dd + w, sg * ss, sg * ss + w, FL, FL + 0.05, "Moss")
        for k in range(3):
            h = 2.2 + k * 0.6
            s = sg * (WO - 0.9 - k * 1.3)
            for j in range(int(h / 0.7)):
                box(DF - 0.45, DF - 0.3, s + 0.13 * math.sin(j * 1.3), s + 0.13 * math.sin(j * 1.3) + 0.28, DECK - 1.7 - h + j * 0.7, DECK - 1.7 - h + j * 0.7 + 0.5, "Moss")

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    print(f"REPORT box_tris={sum(len(f.verts) - 2 for f in bm.faces)}")
    tmp = bpy.data.meshes.new("EmperorBoxTmp")
    bm.to_mesh(tmp); bm.free()
    bpy.ops.object.select_all(action="DESELECT")
    mesh_obj = bpy.data.objects.new("EmperorBoxTmp", tmp)
    bpy.context.scene.collection.objects.link(mesh_obj)
    for m in render.data.materials: tmp.materials.append(m)
    mesh_obj.select_set(True); render.select_set(True)
    bpy.context.view_layer.objects.active = render
    bpy.ops.object.join()
    return {"seat": P(DW - 1.8, 0.0, tz + 1.35), "jump": P(DF + 0.9, 0.0, FL + 0.1)}
