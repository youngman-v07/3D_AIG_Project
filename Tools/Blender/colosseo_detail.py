# 확정한 맵 디테일: 석재벽+돌난간+정문, 2층 회랑과 좌석·계단, 상단 두 층 폐허(높은 창 벽 한 구간), 중앙 문양 바닥, 폐허 소품.
# 설계: docs/superpowers/specs/2026-11-29-arena-colosseo-design.md. 난수 시드를 바꾸면 무너진 자리가 달라진다.
import math
import random

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from build_colosseo import (ARCH_DEPTH, BAYS, DECK_D, DECK_H, DECK_RECESS, FLOOR_A, FLOOR_B, LOW_H, MID_D,
                            MID_WALK_D, MID_WALL_H, PILLAR_FRAC, ROWS_BACK, ROWS_FRONT, ROWS_UPPER, STEP_DEPTH,
                            STEP_RISE, TOP_D, TOP_H, WALKWAY_D, WALL_H, box_between, ring_point)

COLORS = {
    "Sand": (0.42, 0.29, 0.17), "Stone": (0.40, 0.29, 0.19), "StoneLight": (0.52, 0.40, 0.27),
    "StoneDark": (0.24, 0.17, 0.12), "Void": (0.015, 0.01, 0.008), "Wood": (0.085, 0.045, 0.022),
    "Iron": (0.035, 0.035, 0.04), "Moss": (0.07, 0.11, 0.025), "Slab": (0.34, 0.25, 0.17),
    "SlabDark": (0.25, 0.18, 0.125), "Crack": (0.12, 0.08, 0.05), "Cloth": (0.30, 0.018, 0.012),
    "Gold": (0.55, 0.33, 0.06), "Flame": (1.0, 0.30, 0.02), "FlameCore": (1.0, 0.72, 0.15),
    "Bronze": (0.16, 0.09, 0.035), "Marble": (0.66, 0.58, 0.45), "SeatStone": (0.25, 0.17, 0.11),
    "SeatWood": (0.13, 0.062, 0.028),
}
NAMES = list(COLORS)            # 순서가 FBX 머티리얼 슬롯 순서다. Sand=0, Stone=1은 바닥·관중석이 쓴다.

R = (FLOOR_A + FLOOR_B) / 2
# 크기·벽 높이를 바꿔도 장식 비율이 따라오도록, 비교 렌더에서 고른 90x87m·벽 6m를 기준(1.0)으로 둔다.
SIZE = R / 44.25
TALL = WALL_H / 6.0
CIRC = 2 * math.pi * R
GATE_THETAS = (math.pi / 2, 3 * math.pi / 2)
GATE_HALF = 6.0 * TALL
ARC = CIRC / 2 - 2 * GATE_HALF
STONE_TOP = WALL_H - 0.75                # 그 위는 처마와 난간
COURSES = round(STONE_TOP / 0.75)
COURSE_H = STONE_TOP / COURSES
STEP = 2 * math.pi / BAYS
D0, D1 = TOP_D + WALKWAY_D - ARCH_DEPTH, TOP_D + WALKWAY_D
RADIUS = (1 - PILLAR_FRAC) * 2 * math.pi * (R + (D0 + D1) / 2) / BAYS / 2
SAMPLES = 6
SLOPE_BAYS = 3
Z1 = TOP_H + 2.2 * TALL + RADIUS + 0.9          # 상단 1층 윗면
Z2 = Z1 + 1.6 * TALL + RADIUS + 0.9             # 상단 2층 윗면
# 예고 원판이 지면에서 0.02m 위에 그려지므로 바닥 장식은 그 아래에 있어야 가려지지 않는다.
Z_SLAB, Z_MARK = 0.008, 0.012
BRAZIER_S, BRAZIER_D, BRAZIER_R = 7.4 * TALL, -0.75, 0.62
SMALL_ROCK = 0.3
AISLES, AISLE_W = 20, 2.4         # 방사형 계단 수와 폭
GATE_CLEAR = 6.5 * TALL           # 정문 구조물이 차지하는 반폭. 앞줄의 좌석과 계단은 비운다
# 문짝 뒷면의 깊이(약 1m 두께). 앞면은 철창에 닿지 않게 두고 두께는 뒤로만 늘린다.
DOOR_BACK = 0.52
# 경첩은 경기장 쪽 앞면에 둔다. 뒷면에 두면 안쪽으로 열릴 때 두께만큼 문설주를 파고든다.
DOOR_HINGE = -0.2

FIRES = []                      # 실시간 조명을 둘 불꽃 위치
GATE_PARTS = []                 # Unity에서 따로 움직이는 정문 부품: (이름, bmesh, 원점)
UPPER = {}
LEAF_COUNT = [0]


class Wall:
    """벽 좌표계: s = 정문 중심에서 벽을 따라간 거리(m), z = 높이, d = 벽면에서 바깥(+)/경기장 안(-)."""

    def __init__(self, bm, theta):
        self.bm, self.theta = bm, theta

    def p(self, s, d, z):
        return ring_point(self.theta - s / R, d, z)

    def prism(self, poly, d0, d1, mat):
        a = [self.bm.verts.new(self.p(s, d0, z)) for s, z in poly]
        b = [self.bm.verts.new(self.p(s, d1, z)) for s, z in poly]
        faces = [self.bm.faces.new(a), self.bm.faces.new(b[::-1])]
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            faces.append(self.bm.faces.new((a[j], a[i], b[i], b[j])))
        for f in faces:
            f.material_index = NAMES.index(mat)

    def box(self, s0, s1, z0, z1, d0, d1, mat="Stone"):
        n = max(1, int((s1 - s0) / 3.0) + 1)
        for k in range(n):
            u, v = s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n
            self.prism([(u, z0), (v, z0), (v, z1), (u, z1)], d0, d1, mat)

    def arch_fill(self, s, half, spring, d0, d1, mat, z0=0.0, n=14):
        # 한 장의 넓은 면은 벽의 곡률을 따르지 못해 앞에 있는 문짝을 뚫고 나오므로 세로 띠로 나눈다.
        pts = [(s + half * math.cos(math.pi * i / n), spring + half * math.sin(math.pi * i / n)) for i in range(n + 1)]
        for (x1, z1), (x0, h0) in zip(pts, pts[1:]):
            self.prism([(x0, z0), (x1, z0), (x1, z1), (x0, h0)], d0, d1, mat)

    def voussoirs(self, s, half, spring, thick, depth, mat, n=11, jitter=0.0, missing=()):
        for i in range(n):
            if i in missing:
                continue
            a0, a1 = math.pi * i / n + 0.012, math.pi * (i + 1) / n - 0.012
            t = thick * (1 + random.uniform(-jitter, jitter))
            if i == n // 2:
                t *= 1.35
            quad = [(s + r * math.cos(a), spring + r * math.sin(a)) for r, a in
                    ((half, a0), (half + t, a0), (half + t, a1), (half, a1))]
            self.prism(quad, -depth * (1 + random.uniform(-jitter, jitter)), 0.05, mat)

    def jambs(self, s, half, spring, thick, depth, mat, course=0.75):
        for side in (-1, 1):
            z = 0.0
            k = 0
            while z < spring - 0.01:
                h = min(course, spring - z)
                w = thick * (1.25 if k % 2 == 0 else 1.0)
                a, b = sorted((s + side * half, s + side * (half + w)))
                self.box(a, b, z + 0.02, z + h - 0.02, -depth, 0.05, mat)
                z += h
                k += 1

    def column(self, s, r, z0, z1, mat, n=8):
        lo, hi = [], []
        for i in range(n + 1):
            a = math.pi * i / n
            lo.append(self.bm.verts.new(self.p(s + r * math.cos(a), -r * math.sin(a), z0)))
            hi.append(self.bm.verts.new(self.p(s + r * math.cos(a), -r * math.sin(a), z1)))
        for i in range(n):
            f = self.bm.faces.new((lo[i], hi[i], hi[i + 1], lo[i + 1]))
            f.material_index = NAMES.index(mat)
        f = self.bm.faces.new(hi[::-1])
        f.material_index = NAMES.index(mat)


class GateWall(Wall):
    """정문은 6m 벽 기준으로 잡은 치수를 벽 높이에 맞춰 통째로 키운다."""

    def p(self, s, d, z):
        return super().p(s * TALL, d, z * TALL)


def rock(bm, center, size, mat):
    scale = Vector((random.uniform(0.7, 1.4), random.uniform(0.7, 1.4), random.uniform(0.45, 0.8)))
    jitter = [random.uniform(0.75, 1.25) for _ in range(12)]
    if size < SMALL_ROCK:
        # 작은 돌은 팔면체로 만들어 삼각형을 아낀다.
        axes = ((1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
        verts = [bm.verts.new(Vector((a[0] * scale.x, a[1] * scale.y, a[2] * scale.z)) * size * j + center)
                 for a, j in zip(axes, jitter)]
        faces = []
        for i in range(4):
            k = (i + 1) % 4
            faces.append(bm.faces.new((verts[i], verts[k], verts[4])))
            faces.append(bm.faces.new((verts[k], verts[i], verts[5])))
    else:
        verts = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=size)["verts"]
        for v, j in zip(verts, jitter):
            v.co = Vector((v.co.x * scale.x, v.co.y * scale.y, v.co.z * scale.z)) * j + center
        faces = {f for v in verts for f in v.link_faces}
    for f in faces:
        f.material_index = NAMES.index(mat)


def rubble(w, s, spread, count, big):
    for _ in range(count):
        size = random.uniform(0.12, big)
        pos = w.p(s + random.uniform(-spread, spread), -random.uniform(0.05, 0.75), size * 0.3)
        rock(w.bm, pos, size, random.choice(("Stone", "StoneDark", "StoneLight")))


def moss_clump(w, s, z, count):
    for _ in range(count):
        rock(w.bm, w.p(s + random.uniform(-0.8, 0.8), -random.uniform(0.05, 0.3), z + random.uniform(-0.1, 0.15)),
             random.uniform(0.1, 0.26), "Moss")


def portcullis(w, half, spring, d, spike=0.4):
    # 바닥 속으로 내려가는 철창이라 창끝은 위를 향한다. 창끝이 아치선에 닿도록 살은 그만큼 짧다.
    x = -half + 0.25
    while x < half - 0.1:
        top = spring + math.sqrt(max(0.0, half * half - x * x)) - spike
        w.box(x - 0.06, x + 0.06, 0.0, top, d - 0.08, d + 0.02, "Iron")
        w.prism([(x + 0.1, top), (x, top + spike), (x - 0.1, top)], d - 0.07, d, "Iron")
        x += 0.5
    z = 0.25
    while z < spring + half - spike - 0.2:
        high = z - spring + spike
        reach = half if high <= 0 else math.sqrt(max(0.0, half * half - high * high))
        w.box(-reach, reach, z - 0.05, z + 0.05, d - 0.1, d - 0.02, "Iron")
        z += 0.55


def wood_door(left, right, half, spring):
    # 문짝이 따로 열리도록 가운데(s=0)에 걸친 부재는 잘라서 양쪽에 나눠 담는다.
    def split(s0, s1, z0, z1, d0, d1, mat):
        if s0 < 0:
            left.box(s0, min(s1, 0.0), z0, z1, d0, d1, mat)
        if s1 > 0:
            right.box(max(s0, 0.0), s1, z0, z1, d0, d1, mat)

    x = -half
    while x < half - 0.05:
        x1 = min(half, x + 0.46)
        mid = (x + x1) / 2
        top = spring + math.sqrt(max(0.0, half * half - mid * mid))
        split(x + 0.02, x1 - 0.02, 0.0, top, -0.14 - random.uniform(0, 0.025), DOOR_BACK, "Wood")
        x = x1
    for z in (0.7, 2.2, 3.7):
        split(-half + 0.05, half - 0.05, z, z + 0.2, -0.21, -0.1, "Iron")
        x = -half + 0.3
        while x < half - 0.2:
            split(x, x + 0.1, z + 0.05, z + 0.15, -0.26, -0.2, "Iron")
            x += 0.46
    split(-0.04, 0.04, 0.0, spring + half - 0.1, -0.19, -0.1, "Iron")


def gate_part(theta, name, s, d, z):
    bm = bmesh.new()
    w = GateWall(bm, theta)
    side = "N" if theta == GATE_THETAS[0] else "S"
    GATE_PARTS.append((f"Gate_{side}_{name}", bm, w.p(s, d, z)))
    return w


def broken_crown(w, s0, s1, z, low, high, d0=-0.1, d1=0.7, mat="Stone"):
    x = s0
    while x < s1 - 0.2:
        width = min(s1 - x, random.uniform(0.6, 1.5))
        h = random.uniform(low, high)
        if h > 0.15:
            w.box(x + 0.03, x + width - 0.03, z, z + h, d0, d1, mat)
        x += width


def gate_niche(bm):
    for theta in GATE_THETAS:
        w = GateWall(bm, theta)
        half, spring = 2.9, 4.4
        for side in (-1, 1):
            c = side * 4.9
            w.box(c - 1.1, c + 1.1, 0.0, 9.2, -0.2, 1.6, "Stone")
            w.box(c - 1.3, c + 1.3, 0.0, 0.9, -0.5, 0.1, "StoneDark")
            w.column(c, 0.5, 0.9, 7.4, "StoneLight")
            w.box(c - 0.8, c + 0.8, 7.4, 7.9, -0.65, 0.1, "StoneLight")
            w.box(c - 1.35, c + 1.35, 9.2, 9.65, -0.45, 1.7, "StoneLight")
        w.box(-3.8, 3.8, 7.9, 9.2, -0.15, 1.5, "Stone")
        # 아치와 상인방 사이로 뒤의 객석이 비쳐 보이지 않게 막는다.
        w.box(-3.8, 3.8, 5.9, 7.9, 0.02, 0.4, "Stone")
        gate_part(theta, "Back", 0.0, -0.03, 0.0).arch_fill(0, half, spring, -0.06, 0.0, "Void")
        # L/R은 경기장 안에서 문을 마주 본 기준. 원점은 바깥쪽 경첩이다.
        wood_door(gate_part(theta, "DoorL", -half, DOOR_HINGE, 0.0), gate_part(theta, "DoorR", half, DOOR_HINGE, 0.0),
                  half, spring)
        # 전투 중 모습인, 바닥에서 아치까지 막은 상태로 만든다.
        portcullis(gate_part(theta, "Portcullis", 0.0, -0.3, 0.0), half, spring, -0.3)
        w.jambs(0, half, spring, 0.62, 0.48, "StoneLight")
        w.voussoirs(0, half, spring, 0.8, 0.5, "StoneLight", n=13, jitter=0.07)
        w.box(-3.9, 3.9, 9.2, 9.65, -0.45, 1.6, "StoneLight")
        w.prism([(-3.6, 9.65), (3.6, 9.65), (1.3, 10.9), (0.4, 10.7), (-0.2, 11.4)], -0.25, 0.8, "Stone")
        rubble(w, 4.6, 1.4, 14, 0.42)


def band(w, s0, s1, z0, z1, d0, d1, mat):
    # 긴 띠는 3m 간격이면 곡률이 티 나지 않아 삼각형을 아낀다.
    n = max(1, int(math.ceil((s1 - s0) / 3.0)))
    for k in range(n):
        u, v = s0 + (s1 - s0) * k / n, s0 + (s1 - s0) * (k + 1) / n
        w.prism([(u, z0), (v, z0), (v, z1), (u, z1)], d0, d1, mat)


def sections():
    """정문 사이 반원 둘레를 약 5m 구간으로 나누고 무너진 구간을 정한다. (theta, s0, s1, 무너짐, 번호)"""
    n = int(round(ARC / 5.0))
    step = ARC / n
    for theta in GATE_THETAS:
        broken = set()
        for start in random.sample(range(2, n - 3), 3):
            broken.update(range(start, start + random.choice((1, 1, 2))))
        for k in range(n):
            yield theta, GATE_HALF + step * k, GATE_HALF + step * (k + 1), k in broken, k


def ashlar(bm, theta, broken_ranges):
    w = Wall(bm, theta)
    for course in range(COURSES):
        z = course * COURSE_H
        x = GATE_HALF
        first = 0.9 if course % 2 else 0.0
        while x < GATE_HALF + ARC - 0.2:
            width = first or random.uniform(1.3, 2.9)
            first = 0.0
            width = min(width, GATE_HALF + ARC - x)
            hole = any(a < x + width / 2 < b for a, b in broken_ranges) and course >= COURSES - 2 and random.random() < 0.28
            hole = hole or (course > 0 and random.random() < 0.018)
            if hole:
                # 빠진 돌 자리는 검은 구멍 대신 깊이만 들어간 속돌로 보이게 한다.
                w.box(x, x + width, z, z + COURSE_H, -0.025, 0.02, "StoneDark")
            else:
                w.box(x + 0.035, x + width - 0.035, z + 0.03, z + COURSE_H - 0.03, -random.uniform(0.05, 0.19), 0.03,
                      random.choices(("Stone", "StoneLight", "StoneDark"), (6, 2.5, 1.5))[0])
            x += width


def plinth(w, s0, s1):
    band(w, s0 + 0.02, s1 - 0.02, 0.0, 0.42, -0.32, 0.02, "StoneDark")


def cornice(w, s0, s1, dentils=True):
    band(w, s0, s1, STONE_TOP, STONE_TOP + 0.2, -0.28, 0.1, "Stone")
    if dentils:
        band(w, s0, s1, STONE_TOP + 0.2, STONE_TOP + 0.33, -0.36, 0.1, "StoneLight")
        x = s0 + 0.12
        while x < s1 - 0.22:
            w.prism([(x, STONE_TOP + 0.33), (x + 0.22, STONE_TOP + 0.33), (x + 0.22, STONE_TOP + 0.55),
                     (x, STONE_TOP + 0.55)], -0.33, 0.02, "Stone")
            x += 0.5
        band(w, s0, s1, STONE_TOP + 0.55, WALL_H + 0.1, -0.42, 0.5, "StoneLight")
    else:
        band(w, s0, s1, STONE_TOP + 0.2, WALL_H + 0.08, -0.4, 0.5, "StoneLight")


def damage(w, s0, s1):
    broken_crown(w, s0, s1, STONE_TOP, -0.1, 0.95, -0.2, 0.45)
    mid, half = (s0 + s1) / 2, (s1 - s0) / 2
    rubble(w, mid, half, 13, 0.34)
    if random.random() < 0.7:
        moss_clump(w, mid + random.uniform(-1, 1), 0.12, 10)
    if random.random() < 0.5:
        moss_clump(w, mid, STONE_TOP + 0.1, 6)


# ---- B: 처마 위에 돌난간(난간동자 + 손스침)을 올림 --------------------------------
def wall_b(bm):
    parts = list(sections())
    for theta in GATE_THETAS:
        ashlar(bm, theta, [(a, b) for t, a, b, br, _ in parts if t == theta and br])
    base_z = WALL_H + 0.08
    for theta, s0, s1, broken, k in parts:
        w = Wall(bm, theta)
        plinth(w, s0, s1)
        if broken:
            damage(w, s0, s1)
            x = s0 + 0.5
            while x < s1 - 0.5:
                if random.random() < 0.25:
                    w.box(x, x + 0.2, STONE_TOP + 0.2, STONE_TOP + random.uniform(0.7, 1.3), -0.2, 0.05, "StoneLight")
                x += 0.65
            continue
        cornice(w, s0, s1, dentils=False)
        w.box(s0, s0 + 0.55, base_z, base_z + 1.25, -0.36, 0.2, "Stone")
        w.box(s0 - 0.08, s0 + 0.63, base_z + 1.25, base_z + 1.4, -0.44, 0.28, "StoneLight")
        x = s0 + 0.85
        while x < s1 - 0.3:
            if random.random() > 0.07:
                w.prism([(x - 0.07, base_z), (x + 0.07, base_z), (x + 0.15, base_z + 0.3), (x + 0.06, base_z + 0.92),
                         (x - 0.06, base_z + 0.92), (x - 0.15, base_z + 0.3)], -0.26, -0.02, "StoneLight")
            x += 0.55
        band(w, s0 + 0.55, s1, base_z + 0.92, base_z + 1.14, -0.34, 0.08, "StoneLight")


def tag(faces, mat):
    for f in faces:
        f.material_index = NAMES.index(mat)


def block(bm, t0, t1, d0, d1, h0, h1, mat="Stone"):
    tag(box_between(bm, t0, t1, d0, d1, h0, h1), mat)


def pillar(bm, t, z0, z1, mat="Stone"):
    half = STEP * PILLAR_FRAC / 2
    block(bm, t - half, t + half, D0, D1, z0, z1, mat)


def arch(bm, k, z0, spring, extra=0.55):
    """k번째 칸의 아치(기둥 제외). 윗면 높이를 돌려준다."""
    half = STEP * PILLAR_FRAC / 2
    ta, tb = k * STEP + half, (k + 1) * STEP - half
    top = z0 + spring + RADIUS + extra
    rows = []
    for i in range(SAMPLES + 1):
        x = -1 + 2 * i / SAMPLES
        t = ta + (tb - ta) * i / SAMPLES
        h = z0 + spring + RADIUS * math.sqrt(max(0.0, 1 - x * x))
        rows.append([bm.verts.new(ring_point(t, d, z)) for d, z in ((D0, h), (D1, h), (D0, top), (D1, top))])
    faces = []
    for a, b in zip(rows, rows[1:]):
        faces.append(bm.faces.new((a[0], b[0], b[2], a[2])))
        faces.append(bm.faces.new((b[1], a[1], a[3], b[3])))
        faces.append(bm.faces.new((b[0], a[0], a[1], b[1])))
        faces.append(bm.faces.new((a[2], b[2], b[3], a[3])))
    tag(faces, "Stone")
    return top


def story(bm, k, z0, spring):
    spring *= TALL
    top = z0 + spring + RADIUS + 0.55
    pillar(bm, k * STEP, z0, top)
    arch(bm, k, z0, spring)
    # 층 경계 돌림띠
    block(bm, k * STEP, (k + 1) * STEP, D0 - 0.35, D1, top, top + 0.35, "StoneLight")
    return top + 0.35


def end_pillar(bm, k, z0, top):
    pillar(bm, k * STEP, z0, top)


def jagged(bm, k, z, low, high):
    """칸 위에 부서진 돌덩이를 얹는다."""
    t = k * STEP
    while t < (k + 1) * STEP - 0.004:
        w = min((k + 1) * STEP - t, random.uniform(0.012, 0.026))
        h = random.uniform(low, high)
        if h > 0.2:
            block(bm, t + 0.001, t + w - 0.001, D0, D1, z, z + h, random.choice(("Stone", "Stone", "StoneDark")))
        t += w


def debris(bm, k, count, big):
    for _ in range(count):
        size = random.uniform(0.25, big)
        t = (k + random.random()) * STEP
        d = random.uniform(TOP_D - 6.0, TOP_D + 0.6)
        z = TOP_H - max(0.0, TOP_D - d) * (0.5 / 0.75) + size * 0.4
        rock(bm, ring_point(t, d, z), size, random.choice(("Stone", "StoneDark")))


def stump(bm, k, z0, low, high):
    h = random.uniform(low, high)
    pillar(bm, k * STEP, z0, z0 + h)
    block(bm, k * STEP - 0.006, k * STEP + 0.01, D0 + 0.1, D1 - 0.1, z0 + h, z0 + h + random.uniform(0.2, 0.8), "StoneDark")


def spans(count, lengths):
    broken = set()
    step = BAYS // count
    for i in range(count):
        start = i * step + random.randrange(3, step - 6)
        broken.update((start + j) % BAYS for j in range(random.choice(lengths)))
    return broken


def attic(bm, k, z0):
    t0, t1 = k * STEP, (k + 1) * STEP
    top = z0 + 3.8 * TALL
    block(bm, t0, t1, D0 + 0.15, D1, z0, top, "Stone")
    block(bm, t0 - 0.004, t0 + 0.006, D0 - 0.1, D0 + 0.2, z0, top, "StoneLight")
    if k % 2 == 0:
        block(bm, t0 + STEP * 0.38, t0 + STEP * 0.66, D0 + 0.08, D0 + 0.2, z0 + 1.6 * TALL, z0 + 2.7 * TALL, "Void")
    block(bm, t0 + STEP * 0.25, t0 + STEP * 0.37, D0 - 0.2, D0 + 0.2, z0 + 2.9 * TALL, z0 + 3.2 * TALL, "StoneLight")
    block(bm, t0, t1, D0 - 0.45, D1 + 0.2, top, top + 0.45, "StoneLight")
    return top + 0.45


def wedge(bm, k, direction, z0, z_high, z_end):
    """칸 경계 k에서 direction 쪽으로 흘러내리는 매끈한 경사벽. 1층 아치는 가리지 않게 z0 위에만 만든다."""
    n = 10
    for i in range(n):
        ta = k * STEP + direction * STEP * SLOPE_BAYS * i / n
        tb = k * STEP + direction * STEP * SLOPE_BAYS * (i + 1) / n
        ha = z_high - (z_high - z_end) * i / n
        hb = z_high - (z_high - z_end) * (i + 1) / n
        (t0, h0), (t1, h1) = sorted(((ta, ha), (tb, hb)))
        v = [bm.verts.new(ring_point(t, d, z)) for t, d, z in
             ((t0, D0 - 0.35, z0), (t1, D0 - 0.35, z0), (t1, D0 - 0.35, h1), (t0, D0 - 0.35, h0),
              (t0, D1 + 0.15, z0), (t1, D1 + 0.15, z0), (t1, D1 + 0.15, h1), (t0, D1 + 0.15, h0))]
        quads = [(0, 1, 2, 3), (5, 4, 7, 6), (3, 2, 6, 7)]
        if i == 0:
            quads.append((4, 0, 3, 7) if direction > 0 else (1, 5, 6, 2))
        tag([bm.faces.new([v[j] for j in q]) for q in quads], "Stone")
        # 경사면 위 갓돌
        c = [bm.verts.new(ring_point(t, d, z)) for t, d, z in
             ((t0, D0 - 0.55, h0), (t1, D0 - 0.55, h1), (t1, D1 + 0.3, h1), (t0, D1 + 0.3, h0),
              (t0, D0 - 0.55, h0 + 0.3), (t1, D0 - 0.55, h1 + 0.3), (t1, D1 + 0.3, h1 + 0.3), (t0, D1 + 0.3, h0 + 0.3))]
        tag([bm.faces.new([c[j] for j in q]) for q in ((0, 1, 5, 4), (4, 5, 6, 7), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7))],
            "StoneLight")


def mixed(high_ranges, broken_attic):
    def build_upper(bm):
        high = {k % BAYS for a, b in high_ranges for k in range(a, b)}
        slopes = {k % BAYS for a, b in high_ranges for k in
                  list(range(a - SLOPE_BAYS - 1, a)) + list(range(b, b + SLOPE_BAYS + 1))}
        second_gone = {k for k in spans(round(5 * SIZE), (3, 5, 7)) if k not in high} | slopes
        first_gone = {k for k in second_gone - slopes if (k - 1) % BAYS in second_gone and (k + 1) % BAYS in second_gone
                      and random.random() < 0.3}
        damaged = {k for k in high if random.random() < broken_attic
                   and (k - 2) % BAYS in high and (k + 2) % BAYS in high}
        damaged |= {(k + 1) % BAYS for k in damaged if (k + 3) % BAYS in high}
        for k in range(BAYS):
            if k in first_gone:
                stump(bm, k, TOP_H, 0.6, 3.0)
                debris(bm, k, 8, 0.9)
                continue
            top1 = story(bm, k, TOP_H, 2.2)
            end_pillar(bm, (k + 1) % BAYS, TOP_H, top1)
            if k in second_gone:
                if k not in slopes:
                    if (k - 1) % BAYS not in second_gone:
                        end_pillar(bm, k, top1, top1 + random.uniform(2.2, 3.4))
                    elif random.random() < 0.6:
                        stump(bm, k, top1, 0.4, 1.6)
                    jagged(bm, k, top1, -0.4, 0.7)
                    debris(bm, k, 3, 0.7)
                continue
            top2 = story(bm, k, top1, 1.6)
            end_pillar(bm, (k + 1) % BAYS, top1, top2)
            if k not in high:
                edge = (k - 1) % BAYS in second_gone or (k + 1) % BAYS in second_gone
                jagged(bm, k, top2, -0.3 if edge else -1.0, 1.4 if edge else 0.7)
            elif k in damaged:
                block(bm, k * STEP, (k + 1) * STEP, D0 + 0.15, D1, top2, top2 + random.uniform(0.6, 1.8))
                jagged(bm, k, top2 + 0.6, -0.2, 1.9)
                debris(bm, k, 4, 0.8)
            else:
                top3 = attic(bm, k, top2)
                if random.random() < 0.18:
                    jagged(bm, k, top3, 0.1, 0.7)
        for a, b in high_ranges:
            for edge_bay, direction in ((a, -1), (b, 1)):
                wedge(bm, edge_bay % BAYS, direction, Z1, Z2 + 4.2 * TALL, Z1 + 0.4)
                debris(bm, (edge_bay + direction * 3) % BAYS, 9, 0.9)
    return build_upper


def fp(r, t, z):
    return Vector((r * math.cos(t) * FLOOR_A / R, r * math.sin(t) * FLOOR_B / R, z))


def flat(bm, pts, mat):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    f.material_index = NAMES.index(mat)


def slab(bm, r0, r1, t0, t1, mat, gap=0.05, jit=0.16, z=Z_SLAB):
    def j():
        return random.uniform(-jit, jit)
    g0 = gap / max(r0, 1.0)
    g1 = gap / max(r1, 1.0)
    tm = (t0 + t1) / 2
    flat(bm, [fp(r0 + gap + j(), t0 + g0 + j() / max(r0, 3), z), fp(r1 - gap + j(), t0 + g1 + j() / max(r1, 3), z),
              fp(r1 - gap + j(), tm, z), fp(r1 - gap + j(), t1 - g1 + j() / max(r1, 3), z),
              fp(r0 + gap + j(), t1 - g0 + j() / max(r0, 3), z), fp(r0 + gap + j(), tm, z)], mat)


def paving(bm, r_start, r_end, size, keep, mats=("Slab", "Slab", "SlabDark")):
    r = r_start
    while r < r_end - 0.4:
        depth = min(r_end - r, random.uniform(size * 0.75, size * 1.2))
        n = max(6, int(2 * math.pi * (r + depth / 2) / (size * 1.35)))
        off = random.uniform(0, 1)
        cuts = [2 * math.pi * (i + off + random.uniform(-0.22, 0.22)) / n for i in range(n)]
        cuts.append(cuts[0] + 2 * math.pi)
        for t0, t1 in zip(cuts, cuts[1:]):
            if keep(r + depth / 2, (t0 + t1) / 2):
                slab(bm, r, r + depth, t0, t1, random.choice(mats))
        r += depth


def line(bm, pts, width, mat="Crack", z=Z_MARK):
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        d = (b - a).normalized()
        side = Vector((-d.y, d.x, 0))
        w0 = width * (1 - i / len(pts))
        w1 = width * (1 - (i + 1) / len(pts))
        flat(bm, [Vector((a.x, a.y, z)) + side * w0, Vector((b.x, b.y, z)) + side * w1,
                  Vector((b.x, b.y, z)) - side * w1, Vector((a.x, a.y, z)) - side * w0], mat)


def edge_pebbles(bm, count, mats=("Stone", "StoneDark")):
    # 부딪히지 않는 장식이라 전투에 방해되지 않게 벽 가까이에만 둔다.
    for _ in range(count):
        t = random.uniform(0, 6.283)
        r = R - abs(random.gauss(0.6, 1.1))
        size = random.uniform(0.06, 0.2)
        rock(bm, fp(r, t, size * 0.25), size, random.choice(mats))


def ring(bm, r0, r1, n, mat, gap=0.05, jit=0.03, keep=1.0, z=Z_SLAB):
    for i in range(n):
        if random.random() < keep:
            slab(bm, r0, r1, 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n, mat, gap=gap, jit=jit, z=z)


def diamond(bm, size, mat, z):
    flat(bm, [Vector((size, 0, z)), Vector((0, size, z)), Vector((-size, 0, z)), Vector((0, -size, z))], mat)


def floor_layer(count, size_min, size_max):
    def build_floor(bm):
        ring(bm, 3.8, 5.0, 24, "Slab")
        ring(bm, 5.0, 8.0, 18, "SlabDark", keep=0.93)
        ring(bm, 8.1, 8.8, 48, "StoneLight", keep=0.94)
        ring(bm, 8.9, 11.4, 30, "Slab", jit=0.09, keep=0.88)
        ring(bm, 11.5, 12.4, 56, "SlabDark", keep=0.86)
        diamond(bm, 3.6, "StoneLight", Z_SLAB)
        diamond(bm, 2.9, "Crack", Z_SLAB + 0.001)
        diamond(bm, 2.45, "Slab", Z_SLAB + 0.002)
        diamond(bm, 1.1, "StoneLight", Z_SLAB + 0.003)
        for k in range(8):
            t = math.pi / 8 + k * math.pi / 4
            flat(bm, [fp(5.2, t - 0.075, Z_MARK), fp(7.8, t, Z_MARK), fp(5.2, t + 0.075, Z_MARK)], "StoneLight")
        ring(bm, 27.0 * SIZE, 28.1 * SIZE, round(96 * SIZE), "Slab", keep=0.75, jit=0.08)
        paving(bm, 37.0 * SIZE, R - 0.35, 1.9, lambda r, t: random.random() < 0.72)
        # 한쪽에 몰리지 않게 둘레를 나눠 무리를 놓는다.
        patches = [(random.uniform(15, 35 * SIZE), 6.283 * (i + random.uniform(0.1, 0.9)) / count,
                    random.uniform(size_min, size_max)) for i in range(count)]

        def keep(r, t):
            p = fp(r, t, 0)
            for pr, pt, size in patches:
                dist = (p - fp(pr, pt, 0)).length / size
                if dist < 1.0:
                    return random.random() < (0.95 if dist < 0.65 else 0.5)
            return random.random() < 0.02

        mats = ("Slab", "Slab", "Slab", "SlabDark")
        paving(bm, 13.0, 27.0 * SIZE - 0.1, 2.1, keep, mats)
        paving(bm, 28.1 * SIZE + 0.1, 37.0 * SIZE - 0.1, 2.1, keep, mats)
        edge_pebbles(bm, round(380 * SIZE))
    return build_floor


def spaced_cracks(bm, count, spacing, seed):
    random.seed(seed)
    placed = []
    for _ in range(4000):
        if len(placed) == count:
            break
        # 중앙 문양(반지름 12.4m)은 깨끗하게 두고 그 바깥에만 둔다.
        p = fp(random.uniform(16, 37 * SIZE), random.uniform(0, 6.283), 0)
        if any((p - q).length < spacing for q in placed):
            continue
        placed.append(p)
        angle = random.uniform(0, 6.283)
        for branch in (0, 1):
            a = angle + branch * 2.7 + random.uniform(-0.3, 0.3)
            pts = [p.copy()]
            for _ in range(random.randrange(3, 6)):
                a += random.uniform(-0.55, 0.55)
                pts.append(pts[-1] + Vector((math.cos(a), math.sin(a), 0)) * random.uniform(0.5, 1.1))
            line(bm, pts, 0.065)


def setm(faces, mat):
    for f in faces:
        f.material_index = NAMES.index(mat)


def tube(bm, p0, p1, r0, r1, mat, n=8, caps=True):
    axis = (p1 - p0).normalized()
    u = axis.orthogonal().normalized()
    v = axis.cross(u)
    rings = [[bm.verts.new(p + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * r)
              for i in range(n)] for p, r in ((p0, r0), (p1, r1))]
    faces = [bm.faces.new((rings[0][i], rings[0][(i + 1) % n], rings[1][(i + 1) % n], rings[1][i])) for i in range(n)]
    if caps:
        faces += [bm.faces.new(rings[0][::-1]), bm.faces.new(rings[1])]
    setm(faces, mat)


def flame(bm, base_point, size):
    up = Vector((0, 0, 1))
    mid = base_point + up * size * 0.55 + Vector((random.uniform(-.06, .06), random.uniform(-.06, .06), 0))
    tip = base_point + up * size * 1.7 + Vector((random.uniform(-.14, .14), random.uniform(-.14, .14), 0))
    tube(bm, base_point, mid, size * 0.32, size * 0.45, "Flame", 7, False)
    tube(bm, mid, tip, size * 0.45, 0.01, "Flame", 7, False)
    tube(bm, base_point + up * 0.05, base_point + up * size * 0.9, size * 0.3, 0.01, "FlameCore", 6, False)


def torch(w, s, z=3.5):
    w.box(s - 0.14, s + 0.14, z - 0.75, z - 0.2, -0.3, -0.05, "Iron")
    tube(w.bm, w.p(s, -0.22, z - 0.55), w.p(s, -0.58, z + 0.05), 0.06, 0.06, "Bronze", 6)
    tube(w.bm, w.p(s, -0.6, z), w.p(s, -0.6, z + 0.3), 0.14, 0.3, "Iron", 8)
    flame(w.bm, w.p(s, -0.6, z + 0.28), 0.42)
    FIRES.append(w.p(s, -1.0, z + 0.7))


def brazier(w, s):
    tube(w.bm, w.p(s, BRAZIER_D, 0.0), w.p(s, BRAZIER_D, 0.35), 0.55, 0.45, "StoneDark")
    tube(w.bm, w.p(s, BRAZIER_D, 0.35), w.p(s, BRAZIER_D, 1.35), 0.22, 0.2, "StoneLight")
    tube(w.bm, w.p(s, BRAZIER_D, 1.35), w.p(s, BRAZIER_D, 1.75), 0.28, BRAZIER_R, "Bronze", 10)
    flame(w.bm, w.p(s, BRAZIER_D, 1.72), 0.85)
    FIRES.append(w.p(s, -1.4, 2.7))


def banner(w, s, top, length, width, d):
    n = 8
    bottoms = [top - length + random.uniform(-0.1, 0.1) + 0.35 * abs(i - n / 2) / (n / 2) for i in range(n + 1)]
    for i in range(n):
        if random.random() < 0.45:
            bottoms[i] += random.uniform(0.15, 0.75)
    for i in range(n):
        a, b = s - width / 2 + width * i / n, s - width / 2 + width * (i + 1) / n
        da, db = d - 0.07 * math.sin(i * 1.7), d - 0.07 * math.sin((i + 1) * 1.7)
        pts = ((a, da, bottoms[i]), (b, db, bottoms[i + 1]), (b, db, top), (a, da, top))
        setm([w.bm.faces.new([w.bm.verts.new(w.p(*p)) for p in pts])], "Cloth")
    w.box(s - width / 2 - 0.15, s + width / 2 + 0.15, top - 0.04, top + 0.1, d - 0.14, d + 0.06, "Bronze")
    cz, r = top - length * 0.4, width * 0.26
    w.prism([(s - r, cz), (s, cz - r * 1.25), (s + r, cz), (s, cz + r * 1.25)], d - 0.13, d - 0.09, "Gold")
    for side in (-1, 1):
        x = s + side * (width / 2 - 0.1)
        w.box(x - 0.035, x + 0.035, top - length * 0.62, top - 0.05, d - 0.13, d - 0.09, "Gold")


def fallen_column(w, s, length):
    r = 0.34
    x = s - length / 2
    while x < s + length / 2 - 0.4:
        seg = random.uniform(0.6, 1.2)
        d = -random.uniform(0.45, 0.7)
        tube(w.bm, w.p(x, d, r * 0.85), w.p(x + seg, d + random.uniform(-0.15, 0.15), r * 0.85 + random.uniform(-.06, .1)),
             r, r * 0.96, "StoneLight", 8)
        x += seg + random.uniform(0.08, 0.35)


def blocks_pile(w, s):
    for _ in range(random.randrange(4, 8)):
        sx = s + random.uniform(-1.2, 1.2)
        h = random.uniform(0.25, 0.55)
        z = 0.0 if random.random() < 0.7 else 0.35
        d = -random.uniform(0.2, 0.75)
        wd = random.uniform(0.35, 0.8)
        w.prism([(sx, z), (sx + wd, z + random.uniform(-.05, .2)), (sx + wd - 0.08, z + h + random.uniform(-.1, .15)),
                 (sx + 0.05, z + h)], d - 0.2, d + 0.2, random.choice(("Stone", "StoneLight", "StoneDark")))


def along(every, offset):
    """두 정문 사이 반원을 따라 일정 간격의 (Wall, s)."""
    n = max(1, int(round(ARC / every)))
    for theta in GATE_THETAS:
        for k in range(n):
            yield theta, GATE_HALF + ARC * (k + offset) / n


def leaf(w, s, d, z, size):
    LEAF_COUNT[0] += 1
    if LEAF_COUNT[0] % 4 == 0:
        return
    pts = ((s - size, d, z), (s, d - 0.04, z - size * 0.8), (s + size, d, z), (s, d - 0.02, z + size * 0.8))
    setm([w.bm.faces.new([w.bm.verts.new(w.p(*p)) for p in pts])], "Moss")


def vines(w, s):
    # 줄기를 벽면에 붙이고 잎을 겹쳐야 허공에 뜬 알갱이처럼 보이지 않는다.
    for _ in range(6):
        x = s + random.uniform(-1.4, 1.4)
        z = random.uniform(WALL_H - 0.7, WALL_H)
        d = -0.47
        for _ in range(random.randrange(4, 10)):
            nx, nz = x + random.uniform(-0.12, 0.12), z - random.uniform(0.2, 0.34)
            w.prism([(x - 0.025, z), (x + 0.025, z), (nx + 0.025, nz), (nx - 0.025, nz)], d, d + 0.03, "Moss")
            for _ in range(4):
                leaf(w, x + random.uniform(-0.17, 0.17), d - 0.02, z - random.uniform(0, 0.28), random.uniform(0.08, 0.15))
            x, z = nx, nz
            d = -0.25 if z < WALL_H - 0.8 else d


def arena_ruin(bm):
    kinds = (lambda w, s: fallen_column(w, s, random.uniform(2.8, 4.5)), blocks_pile, vines)
    for i, (theta, s) in enumerate(along(8.0, 0.5)):
        w = Wall(bm, theta)
        kinds[(i * 2 + 1) % 3](w, s + random.uniform(-1, 1))
        if i % 3 == 0:
            vines(w, s + 3.2)
    blocks_pile(Wall(bm, GATE_THETAS[0]), 7.9 * TALL)
    blocks_pile(Wall(bm, GATE_THETAS[1]), -7.6 * TALL)


def arena_fire(bm):
    # 경기장 안의 불은 4개: 정면 정문 양옆 화로 2개 + 좌우 벽 횃불 2개.
    front = Wall(bm, GATE_THETAS[0])
    for side in (-1, 1):
        brazier(front, side * BRAZIER_S)
    for theta in (0.0, math.pi):
        torch(Wall(bm, theta), 0.0, 3.5 * TALL)


def standing(t, z):
    """해당 방향·높이에 상단 구조물이 실제로 남아 있는지 확인한다."""
    origin = Vector((0, 0, z))
    target = ring_point(t, D0 - 0.2, z)
    hit = UPPER["bvh"].ray_cast(origin, (target - origin).normalized(), (target - origin).length + 0.9)
    return hit[0] is not None


def upper_banners(bm, spacing):
    story_top = TOP_H + 2.2 * TALL + RADIUS + 0.9
    last = -99
    for k in range(BAYS):
        t = k * STEP
        if k - last < spacing:
            continue
        if standing(t, story_top - 0.6) and standing(t, TOP_H + 1.2):
            attic_here = standing(t + STEP * 0.15, Z2 + 1.5)
            top, length = (Z2 + 3.6 * TALL, 4.4 * TALL) if attic_here else (story_top - 0.1, 4.0 * TALL)
            banner(Wall(bm, t), 0.0, top, length + random.uniform(-0.4, 0.3), 1.65 * TALL, D0 - 0.62)
            last = k


def stand_z(d):
    """1층 객석에서 벽 가장자리부터 d만큼 떨어진 곳의 바닥 높이."""
    if d < MID_D:
        return WALL_H + int(d / STEP_DEPTH) * STEP_RISE
    front = WALL_H + ROWS_FRONT * STEP_RISE
    if d < MID_D + MID_WALK_D:
        return front
    return min(LOW_H, front + MID_WALL_H + int((d - MID_D - MID_WALK_D) / STEP_DEPTH) * STEP_RISE)


def stand_point(theta, d, lift=0.0):
    return ring_point(theta, d, stand_z(d) + lift)


def bush(bm, theta, d):
    for _ in range(random.randrange(5, 11)):
        t = theta + random.uniform(-0.016, 0.016)
        dd = d + random.uniform(-0.5, 0.5)
        size = random.uniform(0.35, 0.8)
        rock(bm, stand_point(t, dd, size * 0.7), size, "Moss")


def column_stump(bm, theta, d):
    base_pt = stand_point(theta, d)
    h = random.uniform(1.8, 4.2)
    tube(bm, base_pt, base_pt + Vector((0, 0, 0.3)), 1.0, 1.0, "StoneDark", 8)
    tube(bm, base_pt + Vector((0, 0, 0.3)), base_pt + Vector((0, 0, h)), 0.68, 0.62, "StoneLight", 8)
    if random.random() < 0.7:
        lie = stand_point(theta + 0.022, d - 0.2, 0.4)
        tube(bm, lie, stand_point(theta + 0.05, d + random.uniform(-.6, .6), 0.4), 0.62, 0.6, "StoneLight", 8)


def statue(bm, k):
    """남아 있는 1층 아치 안의 석상."""
    t = (k + 0.5) * STEP
    p = ring_point(t, D0 + 0.45, TOP_H)
    up = Vector((0, 0, 1.35))
    tube(bm, p, p + up * 0.55, 0.52, 0.5, "StoneDark", 8)
    tube(bm, p + up * 0.55, p + up * 1.9, 0.46, 0.24, "StoneLight", 8)
    tube(bm, p + up * 1.9, p + up * 2.35, 0.3, 0.34, "StoneLight", 8)
    rock(bm, p + up * 2.68, 0.24, "StoneLight")


def stand_decor(bm, bushes, stumps, statues):
    for i in range(bushes):
        bush(bm, 6.283 * (i + random.random() * 0.7) / bushes, random.uniform(2.0, 13.0))
    for i in range(stumps):
        column_stump(bm, 6.283 * (i + 0.3 + random.random() * 0.4) / stumps, random.uniform(3.0, 11.5))
    if statues:
        step = BAYS // statues
        for i in range(statues):
            for k in range(i * step, i * step + step):
                if standing(k * STEP, TOP_H + 1.2) and standing((k + 1) * STEP, TOP_H + 1.2):
                    statue(bm, k)
                    break


def prop_layer(banner_gap, bushes, stumps, statues):
    def build_props(bm):
        arena_ruin(bm)
        arena_fire(bm)
        upper_banners(bm, banner_gap)
        stand_decor(bm, bushes, stumps, statues)
    return build_props


def upper_layer(bm):
    mixed([(round(27 * BAYS / 90), round(43 * BAYS / 90))], 0.12)(bm)
    bm.faces.ensure_lookup_table()
    UPPER["bvh"] = BVHTree.FromBMesh(bm)


def stone_layer(bm):
    wall_b(bm)
    gate_niche(bm)


def floor_with_cracks(bm):
    floor_layer(round(11 * SIZE * SIZE), 5.0, 8.0)(bm)
    spaced_cracks(bm, round(9 * SIZE * SIZE), 15.0, 17)


# ---- 2층 회랑 -------------------------------------------------------------------
class DeckWall(Wall):
    """회랑 정면 좌표: s는 정면의 실제 길이, z는 1층 객석 꼭대기부터."""

    def p(self, s, d, z):
        return ring_point(self.theta - s / (R + DECK_D), DECK_D + d, LOW_H + z)


def deck_layer(bm):
    r = R + DECK_D
    n = round(2 * math.pi * r / 5.2)
    half = math.pi * r / n
    broken = set()
    for start in random.sample(range(n), 9):
        broken.update((start + j) % n for j in range(random.choice((1, 1, 2))))
    for k in range(n):
        w = DeckWall(bm, 2 * math.pi * k / n)
        top = DECK_H - 0.6
        rad = half - 0.55
        spring = top - rad - 0.45
        for i in range(6):
            u, v = -rad + 2 * rad * i / 6, -rad + 2 * rad * (i + 1) / 6
            zu = spring + math.sqrt(max(0.0, rad * rad - u * u))
            zv = spring + math.sqrt(max(0.0, rad * rad - v * v))
            w.prism([(u, zu), (v, zv), (v, top), (u, top)], -0.05, 0.55, "Stone")
        w.column(-half, 0.42, 0.35, spring, "StoneLight")
        w.box(-half - 0.55, -half + 0.55, 0.0, 0.35, -0.55, 0.55, "StoneDark")
        w.box(-half - 0.55, -half + 0.55, spring, top, -0.12, 0.6, "Stone")
        w.box(-half - 0.58, -half + 0.58, spring - 0.1, spring + 0.25, -0.55, 0.55, "StoneLight")
        if k % 3 != 1:
            w.arch_fill(0, 0.85, 1.9, DECK_RECESS - 0.07, DECK_RECESS + 0.02, "Void", n=8)
        # 위층 가장자리: 돌림띠와 돌난간
        z = DECK_H
        if k in broken:
            broken_crown(w, -half, half, z - 0.55, -0.1, 0.9, -0.35, 0.5)
            for _ in range(16):
                size = random.uniform(0.2, 0.65)
                rock(bm, w.p(random.uniform(-half, half), -random.uniform(0.4, 2.2), size * 0.35), size,
                     random.choice(("Stone", "StoneDark", "StoneLight")))
            moss_clump(w, random.uniform(-1, 1), z - 0.2, 8)
            continue
        band(w, -half, half, z - 0.35, z + 0.12, -0.45, 0.3, "StoneLight")
        w.box(-half - 0.3, -half + 0.3, z + 0.12, z + 1.4, -0.38, 0.15, "Stone")
        x = -half + 0.75
        while x < half - 0.4:
            w.prism([(x - 0.1, z + 0.12), (x + 0.1, z + 0.12), (x + 0.2, z + 0.45), (x + 0.08, z + 1.05),
                     (x - 0.08, z + 1.05), (x - 0.2, z + 0.45)], -0.28, -0.04, "StoneLight")
            x += 0.8
        band(w, -half + 0.3, half - 0.3, z + 1.05, z + 1.3, -0.36, 0.1, "StoneLight")
        if random.random() < 0.12:
            for _ in range(5):
                x = random.uniform(-half + 0.5, half - 0.5)
                zz = z - 0.3
                for _ in range(random.randrange(4, 10)):
                    for _ in range(3):
                        leaf(w, x + random.uniform(-0.25, 0.25), -0.5, zz - random.uniform(0, 0.35),
                             random.uniform(0.14, 0.24))
                    zz -= 0.35
    # 2층 객석 위의 덤불과 잔해
    for i in range(34):
        t = 2 * math.pi * (i + random.random() * 0.7) / 34
        d = DECK_D + random.uniform(0.8, ROWS_UPPER * STEP_DEPTH - 0.8)
        h = LOW_H + DECK_H + int((d - DECK_D) / STEP_DEPTH) * STEP_RISE
        moss = i % 3 == 0
        for _ in range(random.randrange(3, 8)):
            size = random.uniform(0.25, 0.7)
            rock(bm, ring_point(t + random.uniform(-0.012, 0.012), d + random.uniform(-0.4, 0.4), h + size * 0.5),
                 size, "Moss" if moss else random.choice(("Stone", "StoneDark")))


# ---- 좌석과 방사형 계단 ----------------------------------------------------------
def seat_rows():
    """(줄 앞쪽 d, 디딤판 높이, 구역 0=1층 앞 1=1층 뒤 2=2층, 구역 안 줄 번호). 난간 뒤에 가리는 첫 줄은 뺀다."""
    for i in range(1, ROWS_FRONT):
        yield i * STEP_DEPTH, WALL_H + i * STEP_RISE, 0, i
    for i in range(ROWS_BACK):
        yield MID_D + MID_WALK_D + i * STEP_DEPTH, WALL_H + (ROWS_FRONT + i) * STEP_RISE + MID_WALL_H, 1, i
    for i in range(1, ROWS_UPPER):
        yield DECK_D + i * STEP_DEPTH, LOW_H + DECK_H + i * STEP_RISE, 2, i


def stand_at(theta, s, d, z):
    return ring_point(theta + s / (R + d), d, z)


def oriented(bm, pts, mat, toward):
    # 열린 판이라 법선 재계산을 믿을 수 없어 보여야 하는 쪽을 직접 지정한다.
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.normal_update()
    if f.normal.dot(toward(f.calc_center_median())) < 0:
        f.normal_flip()
    f.material_index = NAMES.index(mat)


def ledge(bm, theta, s0, s1, d0, d1, z0, z1, mat, front=True, ends=(False, False)):
    """객석 위에 얹는 돌출부. 객석에 묻히는 바닥·뒷면과 안 보이는 옆면은 만들지 않는다."""
    if front:
        oriented(bm, [stand_at(theta, s0, d0, z0), stand_at(theta, s1, d0, z0),
                      stand_at(theta, s1, d0, z1), stand_at(theta, s0, d0, z1)], mat, lambda c: Vector((-c.x, -c.y, 0)))
    oriented(bm, [stand_at(theta, s0, d0, z1), stand_at(theta, s1, d0, z1),
                  stand_at(theta, s1, d1, z1), stand_at(theta, s0, d1, z1)], mat, lambda c: Vector((0, 0, 1)))
    for s, sign, wanted in ((s0, -1, ends[0]), (s1, 1, ends[1])):
        if wanted:
            t = theta + s / (R + d0)
            side = Vector((-math.sin(t), math.cos(t), 0)) * sign
            oriented(bm, [stand_at(theta, s, d, z) for d, z in ((d0, z0), (d1, z0), (d1, z1), (d0, z1))], mat,
                     lambda c: side)


def near_gate(theta, s, d):
    t = theta + s / (R + d)
    return d < 2.3 and any(abs(math.remainder(t - g, 2 * math.pi)) * R < GATE_CLEAR for g in GATE_THETAS)


# 황제석이 자리를 차지하는 통로 번호. 비어 있으면 기존 경기장과 똑같이 만든다.
SEAT_REMOVED = set()


def seat_layer(bm):
    removed = SEAT_REMOVED
    sector = 2 * math.pi / AISLES
    thetas = [sector * (i + 0.5) for i in range(AISLES)]
    for d, h, zone, i in seat_rows():
        for ti, theta in enumerate(thetas):
            # 계단: 좌석 한 줄을 두 단으로 쪼개고 밝은 돌 + 양옆 어두운 경계석으로 구분한다.
            if ti not in removed and not near_gate(theta, 0.0, d):
                half = AISLE_W / 2
                ledge(bm, theta, -half, half, d + 0.005, d + 0.375, h, h + 0.04, "Marble", front=False)
                ledge(bm, theta, -half, half, d + 0.375, d + STEP_DEPTH, h, h + 0.27, "Marble")
                for side in (-1, 1):
                    a, b = sorted((side * half, side * (half + 0.32)))
                    ledge(bm, theta, a, b, d, d + STEP_DEPTH, h, h + 0.62, "StoneDark", ends=(True, True))
            # 좌석: 맨 앞은 대리석(귀빈석), 1층은 돌, 2층은 나무
            nxt = (ti + 1) % AISLES
            gone = (ti in removed) + (nxt in removed)
            if gone == 1:
                continue  # 치운 통로 옆 블록은 양쪽을 다 치운 가운데 블록에 합친다
            mid = theta + sector / 2
            span = (3 if gone == 2 else 1) * sector * (R + d) / 2 - AISLE_W / 2 - 0.55
            mat = "Marble" if zone == 0 and i < 4 else ("SeatWood" if zone == 2 else "SeatStone")
            n = max(1, int(2 * span / 3.0) + 1)
            cuts = [-span + 2 * span * j / n for j in range(n + 1)]
            kept = [not (random.random() < 0.06 or near_gate(mid, (cuts[j] + cuts[j + 1]) / 2, d)) for j in range(n)]
            for j in range(n):
                if kept[j]:
                    ledge(bm, mid, cuts[j], cuts[j + 1], d + 0.36, d + 0.72, h, h + 0.27, mat,
                          ends=(j == 0 or not kept[j - 1], j == n - 1 or not kept[j + 1]))
    # 중간 통로 턱 위의 갓돌
    walk_end = MID_D + MID_WALK_D
    n = round(2 * math.pi * (R + walk_end) / 3.0)
    zc = WALL_H + ROWS_FRONT * STEP_RISE + MID_WALL_H
    for j in range(n):
        t = 2 * math.pi * j / n
        if any(abs(math.remainder(t - a, 2 * math.pi)) * (R + walk_end) < AISLE_W for ai, a in enumerate(thetas) if ai not in removed) or random.random() < 0.05:
            continue
        w = math.pi * (R + walk_end) / n
        ledge(bm, t, -w, w, walk_end - 0.2, walk_end + 0.1, zc - 0.22, zc + 0.12, "Marble", ends=(True, True))


def double_sided(bm):
    """깃발·잎처럼 홑겹인 면은 Unity의 뒷면 제거에 사라지지 않게 뒤집은 면을 하나 더 만든다."""
    sheets = [f for f in bm.faces if all(len(e.link_faces) == 1 for e in f.edges)]
    for f in sheets:
        back = bm.faces.new([bm.verts.new(v.co) for v in reversed(f.verts)])
        back.material_index = f.material_index


def build_layers():
    """(이름, bmesh) 목록. 순서와 시드는 비교 렌더에서 고른 것과 같다."""
    FIRES.clear()
    GATE_PARTS.clear()
    LEAF_COUNT[0] = 0
    layers = []
    for name, seed, fill in (("Wall", 41, stone_layer), ("Upper", 8, upper_layer), ("Floor", 5, floor_with_cracks),
                             ("Props", 9, prop_layer(11, round(16 * SIZE), round(5 * SIZE), 0)),
                             ("Deck", 23, deck_layer), ("Seats", 31, seat_layer)):
        bm = bmesh.new()
        random.seed(seed)
        fill(bm)
        if name not in ("Floor", "Seats"):
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if name in ("Props", "Deck"):
            double_sided(bm)
        layers.append((name, bm))
    return layers


def brazier_colliders(bm):
    for side in (-1, 1):
        w = Wall(bm, GATE_THETAS[0])
        ring_lo = [bm.verts.new(w.p(side * BRAZIER_S + BRAZIER_R * math.cos(i * math.pi / 4),
                                    BRAZIER_D + BRAZIER_R * math.sin(i * math.pi / 4), 0.0)) for i in range(8)]
        ring_hi = [bm.verts.new(v.co + Vector((0, 0, 2.0))) for v in ring_lo]
        faces = [bm.faces.new(ring_lo), bm.faces.new(ring_hi[::-1])]
        faces += [bm.faces.new((ring_lo[(i + 1) % 8], ring_lo[i], ring_hi[i], ring_hi[(i + 1) % 8])) for i in range(8)]
        bmesh.ops.recalc_face_normals(bm, faces=faces)
