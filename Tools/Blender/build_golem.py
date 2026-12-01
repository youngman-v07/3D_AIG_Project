import math
import os
import random
import sys
import zlib

import bmesh
import bpy
from mathutils import Matrix, Vector

# 설계서: docs/superpowers/specs/2026-12-01-golem-redesign-design.md
# 기존 .blend의 관절(빈 오브젝트)은 그대로 두고 메쉬만 모두 새로 만든다. 코드가 이름으로 찾는 조각 이름은 유지한다.

SEED = 7
BIG_SIDE = "_L"            # 골렘 자신의 오른팔 사슬. 비대칭으로 크게 만든다
BIG_ARM = 1.3              # 큰 팔의 팔뚝·주먹 단면 배율 (길이는 그대로라 주먹이 바닥에 닿는 높이는 같다)
BIG_UPPER_ARM = 1.15
BIG_CRYSTAL = 1.4
HEAD_SHIFT = Vector((0.0, -0.25, -0.15))   # 머리를 어깨 사이로 낮추고 뒤로 넣는다 (골렘 로컬: Y 위, Z 앞)
CORE_CUTS = 7
PLATE_CUTS = 4
CUT_DEPTH = (0.10, 0.28)
JITTER = 0.025
BEVEL = 0.0               # 조각 모서리 깎는 폭(조각의 가장 얇은 변 대비 비율)
PLATE_THICK = (0.14, 0.22)
PLATE_CELL = 0.6          # 돌판 한 장이 덮는 칸 크기(m). 작을수록 판이 잘고 많아진다
MAX_PLATES = 6            # 면 한 축에 놓는 최대 판 수
BAND_SEGMENTS = 7
TRI_BUDGET = 30000

CORE_FORWARD = 0.3        # 가슴 돌판이 코어를 덮지 않도록 코어와 테두리를 앞으로 뺀다
HEAD_PARTS = {"Skull", "Snout", "Jaw", "Brow_L", "Brow_R", "Eye_L", "Eye_R", "Tusk_L", "Tusk_R"}
SNAP_PARTS = {"Foot_L", "Foot_R", "FingerBlock_L", "FingerBlock_R"}
REQUIRED = ["Model", "TorsoPivot", "BreathPivot"] + [
    f"{p}{s}" for s in ("_L", "_R") for p in
    ("ArmPivot", "ElbowPivot", "WristPivot", "HipPivot", "KneePivot", "HockPivot", "Shoulder",
     "ArmSlab1", "ArmSlab2", "ArmSlab3", "ArmSlab4", "ArmSlab5", "Rune1", "Rune2", "Rune3", "Rune4", "Rune5")]

MAT_STONE, MAT_LIGHT, MAT_DARK, MAT_GLOW = "M_GolemStone", "M_GolemStoneLight", "M_GolemStoneDark", "M_GolemGlow"


class Builder:
    # 조각 하나의 메쉬를 파이썬 배열로 모았다가 마지막에 한 번에 만든다. 머티리얼 슬롯 순서는 MATS.
    MATS = [MAT_STONE, MAT_LIGHT, MAT_DARK, MAT_GLOW]

    def __init__(self):
        self.verts, self.faces, self.mats = [], [], []

    def add(self, bm, matrix, mat):
        base = len(self.verts)
        self.verts += [matrix @ v.co for v in bm.verts]
        for f in bm.faces:
            self.faces.append([base + v.index for v in f.verts])
            self.mats.append(self.MATS.index(mat))
        bm.free()

    def empty(self):
        return not self.faces

    def build(self, name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(v) for v in self.verts], [], self.faces)
        for slot in self.MATS:
            mesh.materials.append(bpy.data.materials[slot])
        for poly, m in zip(mesh.polygons, self.mats):
            poly.material_index = m
            poly.use_smooth = False
        mesh.validate()
        return mesh


def rng_for(name):
    return random.Random(SEED * 100003 + zlib.crc32(name.encode()))


def random_dir(rng):
    while True:
        v = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        if 0.1 < v.length <= 1.0:
            return v.normalized()


def chunk(size, rng, cuts, keep_bottom=False):
    # 상자를 무작위 평면으로 여러 번 깎아 각진 돌덩어리를 만든다. 잘린 면이 평평해서 깎은 돌처럼 보인다.
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size.x, v.co.y * size.y, v.co.z * size.z))
    for _ in range(cuts):
        n = random_dir(rng)
        if keep_bottom and n.y < -0.35:
            continue
        support = abs(n.x) * size.x / 2 + abs(n.y) * size.y / 2 + abs(n.z) * size.z / 2
        co = n * support * (1.0 - rng.uniform(*CUT_DEPTH))
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=co, plane_no=n, clear_outer=True)
        boundary = [e for e in bm.edges if e.is_boundary]
        if boundary:
            bmesh.ops.holes_fill(bm, edges=boundary, sides=0)
    small = min(size.x, size.y, size.z)
    # 모서리를 살짝 깎아 빛이 걸리게 한다. 날카로운 모서리만 있으면 면이 평평한 도형처럼 보인다.
    if BEVEL > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=BEVEL * small, offset_type="OFFSET", segments=1,
                        profile=0.5, affect="EDGES", clamp_overlap=True)
    for v in bm.verts:
        v.co += Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * JITTER * small
    # 흔들린 다각형 면은 평면이 아니게 되어 Unity가 버리므로 삼각형으로 나눠 둔다.
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.index_update()
    return bm


def crystal(rng, radius, height):
    # 끝이 뾰족한 육각기둥. Y축 방향으로 선다.
    bm = bmesh.new()
    lower, upper = [], []
    twist = rng.uniform(0, math.pi)
    for i in range(6):
        a = twist + i * math.pi / 3
        r0 = radius * rng.uniform(0.85, 1.1)
        lower.append(bm.verts.new((math.cos(a) * r0, 0.0, math.sin(a) * r0)))
        upper.append(bm.verts.new((math.cos(a) * r0 * 0.8, height * 0.72, math.sin(a) * r0 * 0.8)))
    apex = bm.verts.new((rng.uniform(-0.2, 0.2) * radius, height, rng.uniform(-0.2, 0.2) * radius))
    for i in range(6):
        j = (i + 1) % 6
        bm.faces.new((lower[i], lower[j], upper[j], upper[i]))
        bm.faces.new((upper[i], upper[j], apex))
    bm.faces.new(lower[::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.index_update()
    return bm


def look_matrix(position, normal, spin):
    # 판의 두께 방향(Z)을 normal에 맞춘다.
    z = normal.normalized()
    helper = Vector((0, 1, 0)) if abs(z.y) < 0.9 else Vector((1, 0, 0))
    x = helper.cross(z).normalized()
    y = z.cross(x)
    rot = Matrix((x, y, z)).transposed().to_4x4() @ Matrix.Rotation(spin, 4, "Z")
    return Matrix.Translation(position) @ rot


def up_matrix(position, direction):
    # 결정처럼 Y축이 direction을 향하게 세운다.
    y = direction.normalized()
    helper = Vector((0, 0, 1)) if abs(y.z) < 0.9 else Vector((1, 0, 0))
    x = y.cross(helper).normalized()
    z = x.cross(y)
    return Matrix.Translation(position) @ Matrix((x, y, z)).transposed().to_4x4()


def add_core(b, lo, hi, rng, mat, shrink=0.92, keep_bottom=False):
    size = (hi - lo) * shrink
    b.add(chunk(size, rng, CORE_CUTS, keep_bottom), Matrix.Translation((lo + hi) / 2), mat)


def add_shell(b, lo, hi, rng, mat, density=1.0):
    # 도안처럼 둥근 덩어리 위에 납작한 돌판을 타일처럼 덮는다. 상자 면 대신 타원체 위에 깔아야 실루엣이 둥글게 나온다.
    size = hi - lo
    c = (lo + hi) / 2
    r = size / 2 * 1.02
    cell = PLATE_CELL / math.sqrt(density)
    mean = (r.x + r.y + r.z) / 3
    n_lat = max(3, min(MAX_PLATES, round(math.pi * mean / cell)))
    for i in range(n_lat):
        # 위아래 극점은 판이 몰려 뭉개지므로 끝 띠는 비운다.
        t = -math.pi / 2 + (i + 0.5) * math.pi / n_lat
        ring = math.cos(t)
        n_lon = max(3, min(MAX_PLATES * 2, round(math.tau * mean * ring / cell)))
        offset = rng.uniform(0, math.tau)
        for j in range(n_lon):
            phi = offset + j * math.tau / n_lon + rng.uniform(-0.06, 0.06)
            d = Vector((math.cos(t) * math.cos(phi), math.sin(t), math.cos(t) * math.sin(phi)))
            p = c + Vector((d.x * r.x, d.y * r.y, d.z * r.z))
            normal = Vector((d.x / r.x, d.y / r.y, d.z / r.z)).normalized()
            w = math.tau * mean * ring / n_lon * rng.uniform(0.9, 1.05)
            h = math.pi * mean / n_lat * rng.uniform(0.9, 1.05)
            thick = rng.uniform(*PLATE_THICK)
            tangent = Vector((-math.sin(phi), 0, math.cos(phi)))
            z = (normal + random_dir(rng) * 0.05).normalized()
            x = (tangent - z * tangent.dot(z)).normalized()
            y = z.cross(x)
            m = Matrix.Translation(p) @ Matrix((x, y, z)).transposed().to_4x4()
            b.add(chunk(Vector((w, h, thick)), rng, PLATE_CUTS), m, mat)


def add_band(b, lo, hi, rng, mat):
    # 팔 석판을 도안처럼 팔을 두르는 고리 띠로: 안쪽 심 + 둘레에 돌판을 돌려 붙인다.
    size = hi - lo
    center = (lo + hi) / 2
    add_core(b, lo, hi, rng, mat, shrink=0.75)
    rx, rz = size.x / 2, size.z / 2
    for i in range(BAND_SEGMENTS):
        a = i * math.tau / BAND_SEGMENTS + rng.uniform(-0.1, 0.1)
        normal = Vector((math.cos(a), 0, math.sin(a)))
        pos = center + Vector((math.cos(a) * rx * 0.92, rng.uniform(-0.04, 0.04), math.sin(a) * rz * 0.92))
        arc = math.tau * (rx + rz) / 2 / BAND_SEGMENTS * 1.25
        m = look_matrix(pos, normal, math.pi / 2 + rng.uniform(-0.08, 0.08))
        b.add(chunk(Vector((size.y * 0.95, arc, rng.uniform(*PLATE_THICK))), rng, PLATE_CUTS), m, mat)


def add_cluster(b, base, normal, rng, count, scale):
    for _ in range(count):
        d = (normal + random_dir(rng) * 0.45).normalized()
        r = rng.uniform(0.07, 0.14) * scale
        h = rng.uniform(0.45, 1.0) * scale
        pos = base + random_dir(rng) * 0.18 * scale - d * h * 0.12
        b.add(crystal(rng, r, h), up_matrix(pos, d), MAT_GLOW)


def build_part(name, lo, hi, mat):
    # 원래 조각의 로컬 상자(lo~hi) 안에 새 모양을 만든다. 상자 크기 그대로 두어 관절 사이 위치가 어긋나지 않는다.
    rng = rng_for(name)
    b = Builder()
    big = name.endswith(BIG_SIDE)
    base = name.rsplit("_", 1)[0]

    def widen(factor):
        c = (lo + hi) / 2
        half = (hi - lo) / 2
        half = Vector((half.x * factor, half.y, half.z * factor))
        return c - half, c + half

    if base in ("ArmSlab1", "ArmSlab2", "ArmSlab3"):
        lo, hi = widen(BIG_UPPER_ARM if big else 1.0)
        add_band(b, lo, hi, rng, mat)
    elif base in ("ArmSlab4", "ArmSlab5"):
        lo, hi = widen((BIG_ARM if big else 1.0) * 1.12)
        add_band(b, lo, hi, rng, mat)
    elif base.startswith("Rune"):
        # 띠 사이 바깥쪽에 박힌 작은 결정 다발. 위치는 원래 표식 자리.
        c = (lo + hi) / 2
        outward = Vector((-1 if name.endswith("_L") else 1, 0, 0))
        add_cluster(b, c, outward + Vector((0, 0.3, 0)), rng, 3, 0.45 * (BIG_CRYSTAL if big else 1.0))
    elif base in ("HandBack",):
        lo, hi = widen(BIG_ARM if big else 1.0)
        add_core(b, lo, hi, rng, mat, shrink=0.8)
        add_shell(b, lo, hi, rng, MAT_STONE, density=0.8)
    elif base == "FingerBlock":
        lo, hi = widen(BIG_ARM if big else 1.0)
        size = hi - lo
        for i in range(3):
            x0 = lo.x + size.x * i / 3
            x1 = lo.x + size.x * (i + 1) / 3
            gap = size.x * 0.04
            seg_lo = Vector((x0 + gap, lo.y, lo.z))
            seg_hi = Vector((x1 - gap, hi.y, hi.z))
            mid = Vector((0, (lo.y + hi.y) / 2, 0))
            # 손가락 마디 두 개: 위 마디는 뒤로, 끝 마디는 앞으로 조금 굽혀 갈고리처럼 보이게 한다.
            add_core(b, Vector((seg_lo.x, mid.y, seg_lo.z)), Vector((seg_hi.x, seg_hi.y, seg_hi.z - size.z * 0.15)), rng, mat, 0.95)
            add_core(b, Vector((seg_lo.x, seg_lo.y, seg_lo.z + size.z * 0.1)), Vector((seg_hi.x, mid.y, seg_hi.z)), rng, mat, 0.95, keep_bottom=True)
    elif base == "Thumb":
        lo, hi = widen(BIG_ARM if big else 1.0)
        add_core(b, lo, hi, rng, mat, 1.0)
        tip = Vector(((lo.x + hi.x) / 2, lo.y, (lo.z + hi.z) / 2))
        b.add(crystal(rng, (hi.x - lo.x) * 0.45, (hi.y - lo.y) * 0.45), up_matrix(tip + Vector((0, 0.05, 0)), Vector((0, -1, 0.4))), MAT_DARK)
    elif base == "Shoulder":
        lo, hi = widen(BIG_UPPER_ARM if big else 1.0)
        add_core(b, lo, hi, rng, mat, shrink=0.8)
        add_shell(b, lo, hi, rng, MAT_STONE, density=1.2)
    elif base == "Foot":
        add_core(b, lo, hi, rng, mat, 1.0, keep_bottom=True)
        size = hi - lo
        for i in range(3):
            x = lo.x + size.x * (i + 0.5) / 3
            toe_lo = Vector((x - size.x * 0.14, lo.y, hi.z - size.z * 0.1))
            toe_hi = Vector((x + size.x * 0.14, lo.y + size.y * 0.9, hi.z + size.z * 0.25))
            add_core(b, toe_lo, toe_hi, rng, MAT_DARK, 1.0, keep_bottom=True)
    elif base in ("Core",):
        # 마름모 보석: 납작한 팔면체.
        c = (lo + hi) / 2
        s = (hi - lo)
        r = max(s.x, s.y) * 0.62
        bm = bmesh.new()
        ring = [bm.verts.new((c.x + math.cos(a) * r, c.y + math.sin(a) * r, c.z)) for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2)]
        front = bm.verts.new((c.x, c.y, c.z + s.z * 0.9))
        back = bm.verts.new((c.x, c.y, c.z - s.z * 0.3))
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((ring[i], ring[j], front))
            bm.faces.new((ring[j], ring[i], back))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.verts.index_update()
        b.add(bm, Matrix.Identity(4), MAT_GLOW)
    elif base in ("Eye", "Crack"):
        add_core(b, lo, hi, rng, MAT_GLOW, 1.0)
    elif base == "Tusk":
        c = (lo + hi) / 2
        b.add(crystal(rng, (hi.x - lo.x) * 0.9, (hi.y - lo.y) * 1.6), up_matrix(Vector((c.x, hi.y, c.z)), Vector((0, -1, 0.25))), MAT_LIGHT)
    elif base in ("Back", "Chest", "Belly", "Pelvis"):
        add_core(b, lo, hi, rng, mat, shrink=0.8)
        add_shell(b, lo, hi, rng, MAT_STONE if base != "Pelvis" else MAT_DARK, density=1.3)
    elif base in ("Thigh", "Shin", "Cannon"):
        add_core(b, lo, hi, rng, mat, shrink=0.8)
        add_shell(b, lo, hi, rng, MAT_DARK, density=0.9)
    else:
        add_core(b, lo, hi, rng, mat, 0.95)
        if (hi - lo).length > 0.8:
            add_shell(b, lo, hi, rng, mat, density=0.6)
    return b


def local_box(obj):
    pts = [Vector(c) for c in obj.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def descendants(obj):
    out = []
    for c in obj.children:
        out.append(c)
        out += descendants(c)
    return out


def golem_space_point(golem, obj, local_point):
    return golem.matrix_world.inverted() @ obj.matrix_world @ local_point


def add_extra(golem, parent_name, name, builder):
    parent = bpy.data.objects[parent_name]
    obj = bpy.data.objects.new(name, builder.build(name))
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    obj.matrix_parent_inverse = Matrix.Identity(4)
    obj["golem_generated"] = True
    return obj


def build_extras(golem):
    # 원래 없던 장식: 어깨·팔뚝·등 결정 다발과 등 균열. 부모 관절의 로컬 좌표로 만든다.
    for side in ("_L", "_R"):
        big = side == BIG_SIDE
        sx = -1 if side == "_L" else 1
        rng = rng_for("ShoulderCrystals" + side)
        b = Builder()
        add_cluster(b, Vector((0.25 * sx, 0.55, -0.1)), Vector((0.35 * sx, 1, -0.3)), rng, 11 if big else 7, 2.0 * (BIG_CRYSTAL if big else 1.0))
        add_extra(golem, "ArmPivot" + side, "ShoulderCrystals" + side, b)

        rng = rng_for("ForearmCrystals" + side)
        b = Builder()
        add_cluster(b, Vector((0.85 * sx * (BIG_ARM if big else 1.0), -0.5, 0.2)), Vector((sx, 0.4, 0.2)), rng, 6 if big else 4, 1.1 * (BIG_CRYSTAL if big else 1.0))
        add_extra(golem, "ElbowPivot" + side, "ForearmCrystals" + side, b)

    rng = rng_for("BackCrystals")
    b = Builder()
    for i in range(3):
        add_cluster(b, Vector((rng.uniform(-0.6, 0.6), 1.55 + i * 0.05, -0.6 - i * 0.35)), Vector((rng.uniform(-0.3, 0.3), 1, -0.4)), rng, 5, 1.5)
    add_extra(golem, "BreathPivot", "BackCrystals", b)

    rng = rng_for("BackCracks")
    b = Builder()
    for i in range(7):
        p = Vector((rng.uniform(-1.0, 1.0), rng.uniform(1.1, 1.6), rng.uniform(-1.4, -0.2)))
        m = look_matrix(p, Vector((0, 1, -0.5)), rng.uniform(0, math.tau))
        b.add(chunk(Vector((0.08, rng.uniform(0.35, 0.7), 0.05)), rng, 2), m, MAT_GLOW)
    add_extra(golem, "BreathPivot", "BackCracks", b)


def rebuild(golem):
    parts = []
    for obj in descendants(golem):
        if obj.type != "MESH":
            continue
        if obj.get("golem_generated"):
            continue
        lo, hi = local_box(obj)
        mat = obj.material_slots[0].material.name if obj.material_slots and obj.material_slots[0].material else MAT_STONE
        min_z = min((golem.matrix_world.inverted() @ obj.matrix_world @ Vector(c)).y for c in obj.bound_box)
        parts.append((obj.name, obj.parent, obj.matrix_parent_inverse.copy(), obj.location.copy(),
                      obj.rotation_euler.copy(), obj.scale.copy(), lo, hi, mat, min_z))
    for obj in [o for o in descendants(golem) if o.type == "MESH"]:
        bpy.data.objects.remove(obj)

    for name, parent, mpi, loc, rot, scale, lo, hi, mat, min_y in parts:
        builder = build_part(name, lo, hi, mat)
        obj = bpy.data.objects.new(name, builder.build(name))
        bpy.context.scene.collection.objects.link(obj)
        obj.parent = parent
        obj.matrix_parent_inverse = mpi
        obj.location = loc
        obj.rotation_euler = rot
        obj.scale = scale
        if name.split("_")[0] in HEAD_PARTS or name in HEAD_PARTS:
            obj.location = loc + HEAD_SHIFT
        if name in ("Core", "CoreHousing"):
            obj.location = loc + Vector((0, 0, CORE_FORWARD))
        if name in SNAP_PARTS:
            bpy.context.view_layer.update()
            # 주먹·발 바닥이 원래 높이와 같아야 걷기에서 미끄러지거나 떠 보이지 않는다.
            inv = golem.matrix_world.inverted()
            new_min = min((inv @ obj.matrix_world @ v.co).y for v in obj.data.vertices)
            shift_golem = Vector((0, min_y - new_min, 0))
            to_local = (inv @ obj.matrix_world).to_3x3().inverted()
            delta = to_local @ shift_golem
            for v in obj.data.vertices:
                v.co += delta
    bpy.context.view_layer.update()
    build_extras(golem)
    bpy.context.view_layer.update()
    clamp_to_ground(golem)


def clamp_to_ground(golem):
    # 쉬는 자세에서 바닥(골렘 로컬 Y=0) 아래로 내려간 점을 바닥 높이로 눌러 둔다. 정강이·엄지 갈고리가 바닥을 뚫지 않게 한다.
    inv = golem.matrix_world.inverted()
    for obj in descendants(golem):
        if obj.type != "MESH":
            continue
        to_golem = inv @ obj.matrix_world
        to_local = to_golem.inverted()
        for v in obj.data.vertices:
            p = to_golem @ v.co
            if p.y < 0.0:
                p.y = 0.0
                v.co = to_local @ p


def report(golem):
    meshes = [o for o in descendants(golem) if o.type == "MESH"]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes)
    missing = [n for n in REQUIRED if n not in bpy.data.objects]
    inv = golem.matrix_world.inverted()
    lows = {n: min((inv @ bpy.data.objects[n].matrix_world @ v.co).y for v in bpy.data.objects[n].data.vertices) for n in sorted(SNAP_PARTS)}
    print(f"REPORT parts={len(meshes)} tris={tris} budget={TRI_BUDGET} missing={missing}")
    print("REPORT ground " + " ".join(f"{k}={v:.3f}" for k, v in lows.items()))


def render_previews(golem, out_dir):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.show_cavity = True
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    pts = [o.matrix_world @ Vector(c) for o in descendants(golem) if o.type == "MESH" for c in o.bound_box]
    center = sum(pts, Vector()) / len(pts)
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 16.0
    # 골렘은 로컬 +Z(앞)가 월드 -Y를 향하므로 정면 카메라는 -Y 쪽에 둔다.
    shots = [("front", Vector((0, -20, 0))), ("side", Vector((20, 0, 0))), ("back34", Vector((-14, 14, 6))), ("front34", Vector((12, -14, 5)))]
    for name, offset in shots:
        cam.location = center + offset
        cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(out_dir, f"golem_{name}.png")
        bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    fbx_path, preview_dir, blend_out = args
    golem = bpy.data.objects["Golem"]
    rebuild(golem)
    report(golem)
    bpy.ops.object.select_all(action="DESELECT")
    golem.select_set(True)
    for o in descendants(golem):
        o.select_set(True)
    bpy.ops.export_scene.fbx(
        filepath=fbx_path, use_selection=True, object_types={"EMPTY", "MESH"},
        apply_scale_options="FBX_SCALE_ALL", mesh_smooth_type="FACE", use_mesh_modifiers=True,
    )
    if preview_dir != "-":
        render_previews(golem, preview_dir)
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)


if __name__ == "__main__":
    main()
