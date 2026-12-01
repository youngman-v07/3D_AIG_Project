import os
import random
import sys
import zlib

import bmesh
import bpy
from mathutils import Vector

# 원래 상자 골렘(Arena_RGolem.blend)의 조각 모양·위치·이름은 그대로 두고 디테일만 얹는다.
# 1단계(모양): 큰 상자를 돌 벽돌로 나눠 쌓기, 모서리 깨기, 모서리 살짝 깎기.
# 조각 원점과 부모 관절은 건드리지 않아 BossMotion·BossArmSegments가 그대로 동작한다.

SEED = 11
SPLIT_MIN = 1.1          # 가장 긴 변이 이보다 긴 조각을 나눈다(m)
SPLIT_PIECE = 0.7        # 나눈 한 덩어리의 목표 길이(m)
SPLIT_GAP = 0.0          # 덩어리 사이 틈(m). 홈처럼 보인다
SPLIT_JITTER = 0.03      # 덩어리마다 크기를 살짝 다르게(비율)
CHIPS = (1, 2)           # 덩어리마다 깨뜨릴 모서리 수
CHIP_DEPTH = (0.18, 0.32)  # 모서리에서 깎아 내는 깊이(덩어리 가장 얇은 변 대비)
BEVEL = 0.025            # 모서리 깎는 폭(m). 실루엣은 그대로, 빛만 걸리게
PIECE_RANGE = (0.45, 1.0)  # 돌 하나의 길이 범위(m). 무작위로 섞어 간격이 일정하지 않게
SIDE_SPLIT_MIN = 1.3     # 두 번째로 긴 변이 이보다 크면 옆으로도 나눈다
ROCK_OVERSIZE = 1.14     # 돌을 칸보다 이만큼 크게(서로 겹쳐 두께 유지)
ROCK_SHIFT = 0.04        # 돌마다 옆으로 어긋나는 정도(부위 폭 대비)
ROCK_STYLE = True        # 벽돌을 상자 대신 다면체 돌로 만든다
ROCK_POINTS = 22         # 돌 하나를 이루는 점 수. 많을수록 면이 잘다
ROCK_ROUND = 0.25        # 0이면 상자에 가깝고 1이면 둥근 돌
ROCK_INNER = 0.9         # 점이 표면에서 안쪽으로 들어갈 수 있는 정도(작을수록 울퉁불퉁)
SKIP = ("Rune", "Eye", "Core", "Crack", "Tusk", "Brow")   # 작은 발광·얼굴 조각은 그대로 둔다


def rng_for(name):
    return random.Random(SEED * 7919 + zlib.crc32(name.encode()))


def rock(bm, lo, hi, rng):
    # 벽돌 자리(상자) 안에 점을 흩뿌리고 그 점들을 감싸는 다면체를 만든다. 면 수와 각도가 제각각인 깎인 돌이 된다.
    size = hi - lo
    c = (lo + hi) / 2
    pts = []
    for _ in range(ROCK_POINTS):
        # 상자와 타원체 사이 어딘가: 모서리는 둥글게 빠지고 면은 넓게 남는다.
        d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        if d.length < 1e-6:
            continue
        box = Vector((d.x / max(abs(d.x), abs(d.y), abs(d.z)), d.y / max(abs(d.x), abs(d.y), abs(d.z)), d.z / max(abs(d.x), abs(d.y), abs(d.z))))
        sph = d.normalized()
        dirv = box.lerp(sph, ROCK_ROUND)
        r = rng.uniform(ROCK_INNER, 1.0)
        pts.append(c + Vector((dirv.x * size.x / 2 * r, dirv.y * size.y / 2 * r, dirv.z * size.z / 2 * r)))
    verts = [bm.verts.new(p) for p in pts]
    bmesh.ops.convex_hull(bm, input=verts)
    # 껍데기 안쪽에 남은 점은 면에 쓰이지 않으므로 지운다.
    loose = [v for v in verts if v.is_valid and not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")


def block(bm, lo, hi, rng):
    if ROCK_STYLE:
        rock(bm, lo, hi, rng)
        return
    size = hi - lo
    c = (lo + hi) / 2
    verts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                verts.append(bm.verts.new(c + Vector((sx * size.x / 2, sy * size.y / 2, sz * size.z / 2))))
    idx = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    new_faces = [bm.faces.new([verts[i] for i in f]) for f in idx]
    geom = list(verts) + list({e for f in new_faces for e in f.edges}) + new_faces
    # 모서리 깨기: 꼭짓점 쪽을 비스듬한 평면으로 잘라 낸다.
    small = min(size)
    for _ in range(rng.randint(*CHIPS)):
        corner = Vector((rng.choice((-1, 1)) * size.x / 2, rng.choice((-1, 1)) * size.y / 2, rng.choice((-1, 1)) * size.z / 2))
        n = Vector((corner.x / size.x, corner.y / size.y, corner.z / size.z)).normalized()
        n = (n + Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3)))).normalized()
        depth = small * rng.uniform(*CHIP_DEPTH)
        support = abs(n.x) * size.x / 2 + abs(n.y) * size.y / 2 + abs(n.z) * size.z / 2
        co = c + n * (support - depth)
        res = bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=co, plane_no=n, clear_outer=True)
        geom = [g for g in res["geom"] if g.is_valid]
        opened = [e for e in geom if isinstance(e, bmesh.types.BMEdge) and e.is_boundary]
        if opened:
            filled = bmesh.ops.holes_fill(bm, edges=opened, sides=0)["faces"]
            geom += filled
        geom = [g for g in geom if g.is_valid]
    edges = [g for g in geom if isinstance(g, bmesh.types.BMEdge) and g.is_valid]
    if BEVEL > 0 and edges:
        bmesh.ops.bevel(bm, geom=edges, offset=min(BEVEL, small * 0.2), offset_type="OFFSET", segments=1,
                        profile=0.5, affect="EDGES", clamp_overlap=True)


def random_cuts(start, end, rng):
    # 길이를 무작위(PIECE_RANGE)로 이어 붙여 나눌 위치를 정한다. 마지막 조각이 너무 짧으면 앞 조각에 합친다.
    length = end - start
    if length < SPLIT_MIN:
        return [start, end]
    cuts, pos = [start], start
    while end - pos > PIECE_RANGE[1]:
        pos += rng.uniform(*PIECE_RANGE)
        cuts.append(pos)
    if end - pos < PIECE_RANGE[0] * 0.6 and len(cuts) > 1:
        cuts.pop()
    cuts.append(end)
    return cuts


def rebuild(obj):
    me = obj.data
    pts = [v.co for v in me.vertices]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    size = hi - lo
    rng = rng_for(obj.name)
    axis = max(range(3), key=lambda i: size[i])
    cuts = random_cuts(lo[axis], hi[axis], rng)
    # 두꺼운 부위(몸통·어깨처럼 두 번째로 긴 변도 큰 것)는 옆으로도 나눠, 돌이 한 줄로만 늘어서지 않게 한다.
    side = max((k for k in range(3) if k != axis), key=lambda k: size[k])
    bm = bmesh.new()
    count = 0
    for i in range(len(cuts) - 1):
        cols = random_cuts(lo[side], hi[side], rng) if size[side] > SIDE_SPLIT_MIN else [lo[side], hi[side]]
        # 줄마다 옆 나눔 위치가 달라 벽돌처럼 엇갈린다.
        for j in range(len(cols) - 1):
            a = lo.copy()
            b = hi.copy()
            a[axis], b[axis] = cuts[i], cuts[i + 1]
            a[side], b[side] = cols[j], cols[j + 1]
            # 돌을 칸보다 조금 크게 만들어 서로 겹치게 한다. 겹쳐야 두께가 줄지 않고 틈이 비어 보이지 않는다.
            c = (a + b) / 2
            half = (b - a) / 2 * ROCK_OVERSIZE
            # 돌마다 옆으로 살짝 어긋나게 둔다.
            for k in range(3):
                if k != axis:
                    c[k] += rng.uniform(-ROCK_SHIFT, ROCK_SHIFT) * size[k]
            block(bm, c - half, c + half, rng)
            count += 1
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mat_index = me.polygons[0].material_index if me.polygons else 0
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.material_index = mat_index
        p.use_smooth = False
    return count


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    blend_out, preview = args[0], args[1]
    parts, split = 0, 0
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or obj.name.startswith(SKIP):
            continue
        n = rebuild(obj)
        parts += 1
        split += n > 1
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print(f"REPORT detailed_parts={parts} split_parts={split} tris={tris}")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    if preview != "-":
        render(preview)


def render(path):
    s = bpy.context.scene
    s.render.engine = "BLENDER_WORKBENCH"
    s.display.shading.light = "STUDIO"
    s.display.shading.color_type = "MATERIAL"
    s.display.shading.show_cavity = True
    s.display.shading.cavity_type = "BOTH"
    s.render.resolution_x, s.render.resolution_y = 900, 600
    for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]:
        bpy.data.objects.remove(o)
    cd = bpy.data.cameras.new("C")
    cd.lens = 40
    cam = bpy.data.objects.new("C", cd)
    s.collection.objects.link(cam)
    s.camera = cam
    target = Vector((0, 0, 2.6))
    cam.location = Vector((8, -11, 5))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


main()
