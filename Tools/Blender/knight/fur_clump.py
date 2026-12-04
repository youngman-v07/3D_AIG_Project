# 모피를 가닥 대신 뭉치 덩어리로: K1 큰 덩어리 / K2 끝이 셋으로 갈라진 덩어리 / K3 K2 + 겉 가닥 약간
# 원본 가닥 묶음(hair 호출 하나 = 15~19가닥)을 덩어리 하나로 바꾼다
# 실행: blender --background --factory-startup --python fur_clump.py
import bpy, bmesh, math, os, re, sys, collections
from mathutils import Vector as V, kdtree

D = r"D:/BossRaid_Arena/.superpowers/knight_new/"

# ---- 1. 확정 색(P1) 장면을 렌더 없이 다시 만들어 가닥 묶음을 읽는다 -------------------
argv = sys.argv
sys.argv = ["blender", "--", "P1"]
psrc = open(D + "p_stage.py", encoding="utf-8").read()
g = {"__name__": "stage"}
exec(psrc[:psrc.index("def paint(")], g)
sys.argv = argv
bpy.context.view_layer.update()
GROUPS = collections.defaultdict(list)
for o in bpy.context.scene.objects:
    if o.type != "MESH" or not re.match(r"(Mantle|Crest|Drape|HipFur|TailFur)\d", o.name) or len(o.data.vertices) != 20:
        continue
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    GROUPS[o.name.rsplit("_", 1)[0]].append(([sum(pts[r * 5:r * 5 + 5], V()) / 5 for r in range(4)], o.data.materials[0].name.split(".")[0],
                                               (pts[5] - sum(pts[5:10], V()) / 5).length))
GROUPS = dict(GROUPS)
print("GROUPS", len(GROUPS), "strands", sum(len(v) for v in GROUPS.values()))

def mean(pts):
    return sum(pts, V()) / len(pts)

def lobe(strands, wide, thick):
    """가닥 몇 개를 감싸는 납작한 6각 덩어리: 뿌리 → 배 → 좁아짐 → 가장 긴 가닥 끝"""
    c = [mean([s[0][r] for s in strands]) for r in range(4)]
    d = (c[3] - c[0]).normalized()
    off = [s[0][1] - c[1] for s in strands]
    off = [o - d * o.dot(d) for o in off]
    side = max(off, key=lambda o: o.length)
    side = side.normalized() if side.length > 1e-4 else d.orthogonal().normalized()
    nrm = d.cross(side).normalized()
    r = max(s[2] for s in strands)
    a = max(max(abs(o.dot(side)) for o in off), r) * wide + r
    b = min(max(max(abs(o.dot(nrm)) for o in off), r) * thick + r * .6, a * .62)
    tip = max((s[0][3] for s in strands), key=lambda p: (p - c[0]).dot(d))
    tip = c[3].lerp(tip, .8)
    rings = [[p + side * (math.cos(k * math.tau / 6) * a * s) + nrm * (math.sin(k * math.tau / 6) * b * s) for k in range(6)]
             for p, s in ((c[0], .62), (c[1], 1.0), (c[2], .66))]
    return rings, tip

def split(strands, n):
    c = mean([s[0][1] for s in strands]); d = mean([s[0][3] - s[0][0] for s in strands]).normalized()
    off = [s[0][1] - c for s in strands]; side = max((o - d * o.dot(d) for o in off), key=lambda o: o.length).normalized()
    order = sorted(strands, key=lambda s: (s[0][3] - c).dot(side))
    return [order[len(order) * i // n:len(order) * (i + 1) // n] for i in range(n)]

# (이름, 묶음당 갈래, 폭, 두께, 겉에 남길 가닥 간격)
OPTS = (("K1", 1, .86, .95, 0), ("K2", 3, 1.05, 1.1, 0), ("K3", 3, .85, .9, 4))

def build(src_obj, parts, wide, thick, keep):
    src = src_obj.data
    kd = kdtree.KDTree(len(src.vertices))
    for v in src.vertices:
        kd.insert(v.co, v.index)
    kd.balance()
    mats = [m.name.split(".")[0] for m in src.materials]
    verts, faces, fmat, weights = [], [], [], []
    def weight_of(p):
        return [(x.group, x.weight) for x in src.vertices[kd.find(p)[1]].groups]
    def add(p, w):
        verts.append(p); weights.append(w); return len(verts) - 1
    # 꼬리·어깨 속심(20정점이 아닌 섬)은 그대로
    parent = list(range(len(src.vertices)))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for e in src.edges:
        parent[find(e.vertices[0])] = find(e.vertices[1])
    size = collections.Counter(find(i) for i in range(len(src.vertices)))
    core = {}
    for v in src.vertices:
        if size[find(v.index)] != 20:
            core[v.index] = add(v.co.copy(), [(x.group, x.weight) for x in v.groups])
    for p in src.polygons:
        if p.vertices[0] in core:
            faces.append([core[i] for i in p.vertices]); fmat.append(p.material_index)
    for name, strands in GROUPS.items():
        m = mats.index(collections.Counter(s[1] for s in strands).most_common(1)[0][0])
        for part in split(strands, parts) if parts > 1 else [strands]:
            rings, tip = lobe(part, wide, thick)
            w = weight_of(mean(rings[1]))       # 덩어리 하나는 휘지 않게 통째로 같은 가중치
            idx = [[add(p, w) for p in ring] for ring in rings]
            faces.append(idx[0][::-1]); fmat.append(m)
            for x, y in zip(idx, idx[1:]):
                for k in range(6):
                    faces.append([x[k], x[(k + 1) % 6], y[(k + 1) % 6], y[k]]); fmat.append(m)
            t = add(tip, w)
            for k in range(6):
                faces.append([idx[-1][k], idx[-1][(k + 1) % 6], t]); fmat.append(m)
        if keep:
            for s in strands[::keep]:
                c = s[0]; d = (c[3] - c[0]).normalized(); u = d.orthogonal().normalized(); o = d.cross(u); r = s[2]
                w = weight_of(c[1])
                ring = lambda p, k_: [add(p + (u * math.cos(k * math.tau / 3) + o * math.sin(k * math.tau / 3)) * r * k_, w) for k in range(3)]
                idx = [ring(c[0], .8), ring(c[1], 1.1), ring(c[2], .7)]
                for x, y in zip(idx, idx[1:]):
                    for k in range(3):
                        faces.append([x[k], x[(k + 1) % 3], y[(k + 1) % 3], y[k]]); fmat.append(m)
                t = add(c[3], w)
                for k in range(3):
                    faces.append([idx[-1][k], idx[-1][(k + 1) % 3], t]); fmat.append(m)
    me = bpy.data.meshes.new("fur_clump"); me.from_pydata(verts, [], faces)
    for mm in src.materials:
        me.materials.append(mm)
    for p, m in zip(me.polygons, fmat):
        p.material_index = m; p.use_smooth = True
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    lay = bm.verts.layers.deform.verify(); bm.verts.ensure_lookup_table()
    for v, w in zip(bm.verts, weights):
        for gi, val in w:
            v[lay][gi] = val
    bm.to_mesh(me); bm.free()
    me.set_sharp_from_angle(angle=math.radians(38))
    return me

def tris(o):
    o.data.calc_loop_triangles(); return len(o.data.loop_triangles)

os.makedirs(D + "fur_opt", exist_ok=True)
for name, *opt in OPTS:
    bpy.ops.wm.open_mainfile(filepath=D + "knight_anim.blend")
    sc = bpy.context.scene
    rig = bpy.data.objects["ARM_BlackKnight"]
    act = bpy.data.actions["Knight_Idle"]
    rig.animation_data.action = act
    if act.slots:
        rig.animation_data.action_slot = act.slots[0]
    sc.frame_set(0)
    fur = bpy.data.objects["Knight_Fur"]
    fur.data = build(fur, *opt)
    bpy.context.view_layer.update()
    total = sum(tris(o) for o in bpy.data.objects if o.name.startswith("Knight_"))
    print("OPT", name, "fur", tris(fur), "total", total)
    cam = sc.camera; cam.data.type = "ORTHO"
    sc.eevee.taa_render_samples = 24; sc.eevee.use_raytracing = False; sc.render.film_transparent = True
    sc.render.image_settings.color_mode = "RGBA"
    for tag, d, target, scale, size in (("full", (-.50, -1, .30), (0, 0, 1.9), 5.0, (700, 760)),
                                        ("shoulder", (-.75, -1, .35), (-.55, -.1, 2.7), 1.9, (700, 760)),
                                        ("back", (-.45, 1, .28), (-.2, .3, 1.8), 4.4, (700, 760))):
        d = V(d).normalized(); sc.render.resolution_x, sc.render.resolution_y = size
        cam.data.ortho_scale = scale; cam.location = V(target) + d * 25; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        sc.render.filepath = D + f"fur_opt/{tag}_{name}.png"; bpy.ops.render.render(write_still=True)
    if name == "K2":
        bpy.ops.wm.save_as_mainfile(filepath=D + "fur_opt/clump_K2.blend", copy=True)
print("ok")
