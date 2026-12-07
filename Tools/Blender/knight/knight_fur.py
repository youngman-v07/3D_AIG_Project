# 확정 모피 K2: 가닥 묶음(15~19가닥) 하나를 끝이 셋으로 갈라진 덩어리로 바꾼다. knight_rig.py 가 exec 해서 쓴다
import bpy, bmesh, math, re, collections
from mathutils import Vector as V

LOBES, WIDE, THICK = 3, 1.05, 1.1

def mean(pts):
    return sum(pts, V()) / len(pts)

def lobe(strands):
    """가닥 몇 개를 감싸는 납작한 6각 덩어리: 뿌리 → 배 → 좁아짐 → 가장 긴 가닥 끝"""
    c = [mean([s[0][r] for s in strands]) for r in range(4)]
    d = (c[3] - c[0]).normalized()
    off = [s[0][1] - c[1] for s in strands]
    off = [o - d * o.dot(d) for o in off]
    side = max(off, key=lambda o: o.length)
    side = side.normalized() if side.length > 1e-4 else d.orthogonal().normalized()
    nrm = d.cross(side).normalized()
    r = max(s[2] for s in strands)
    a = max(max(abs(o.dot(side)) for o in off), r) * WIDE + r
    b = min(max(max(abs(o.dot(nrm)) for o in off), r) * THICK + r * .6, a * .62)
    tip = max((s[0][3] for s in strands), key=lambda p: (p - c[0]).dot(d))
    tip = c[3].lerp(tip, .8)
    rings = [[p + side * (math.cos(k * math.tau / 6) * a * s) + nrm * (math.sin(k * math.tau / 6) * b * s) for k in range(6)]
             for p, s in ((c[0], .62), (c[1], 1.0), (c[2], .66))]
    return rings, tip

def split(strands):
    c = mean([s[0][1] for s in strands]); d = mean([s[0][3] - s[0][0] for s in strands]).normalized()
    off = [s[0][1] - c for s in strands]; side = max((o - d * o.dot(d) for o in off), key=lambda o: o.length).normalized()
    order = sorted(strands, key=lambda s: (s[0][3] - c).dot(side))
    return [order[len(order) * i // LOBES:len(order) * (i + 1) // LOBES] for i in range(LOBES)]

def clump_fur(sc, meshes):
    """월드 좌표로 구운 가닥 오브젝트를 덩어리 오브젝트로 바꾼 목록을 돌려준다. 이름 앞부분은 가중치 규칙이 읽으므로 유지한다"""
    groups = collections.defaultdict(list); keep = []
    for o in meshes:
        if re.match(r"(Mantle|Crest|Drape|HipFur|TailFur)\d", o.name) and len(o.data.vertices) == 20:
            groups[o.name.rsplit("_", 1)[0]].append(o)
        else:
            keep.append(o)
    for name, objs in groups.items():
        strands = []
        for o in objs:
            pts = [v.co.copy() for v in o.data.vertices]
            c = [mean(pts[r * 5:r * 5 + 5]) for r in range(4)]
            strands.append((c, o.data.materials[0], (pts[5] - c[1]).length))
        mat = collections.Counter(s[1] for s in strands).most_common(1)[0][0]
        for o in objs:
            bpy.data.objects.remove(o)
        for i, part in enumerate(split(strands)):
            rings, tip = lobe(part)
            bm = bmesh.new()
            vr = [[bm.verts.new(p) for p in ring] for ring in rings]; t = bm.verts.new(tip)
            bm.faces.new(vr[0][::-1])
            for x, y in zip(vr, vr[1:]):
                for k in range(6):
                    bm.faces.new((x[k], x[(k + 1) % 6], y[(k + 1) % 6], y[k]))
            for k in range(6):
                bm.faces.new((vr[-1][k], vr[-1][(k + 1) % 6], t))
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            me = bpy.data.meshes.new(f"{name}_{i}"); bm.to_mesh(me); bm.free(); me.materials.append(mat)
            for p in me.polygons:
                p.use_smooth = True
            me.set_sharp_from_angle(angle=math.radians(38))
            o = bpy.data.objects.new(f"{name}_{i}", me); sc.collection.objects.link(o); keep.append(o)
    print("CLUMP groups", len(groups), "lobes", len(groups) * LOBES)
    return keep
