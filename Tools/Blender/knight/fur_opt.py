# 모피 감량 비교: 원본 / A 단면만 3각 / B 가닥 2/3 / C 가닥 1/2 + 마디 줄이기. 대기 자세를 같은 각도로 렌더한다
# 실행: blender --background --factory-startup --python fur_opt.py
import bpy, bmesh, os, collections
from mathutils import Vector as V

D = r"D:/BossRaid_Arena/.superpowers/knight_new/"
SIDES, RINGS = 5, 4          # concepts 의 hair(): 5각 단면, 마디 4개
PICK = (0, 2, 3)             # 5각에서 남길 3각
# (이름, 가닥 n개 중 남길 k개, 남길 마디, 폭 배수)
OPTS = (("orig", None), ("A", ((1, 1), (0, 1, 2, 3), 1.20)), ("B", ((2, 3), (0, 1, 2, 3), 1.50)), ("C", ((1, 2), (0, 1, 3), 1.75)))

def strands(me):
    p = list(range(len(me.vertices)))
    def f(a):
        while p[a] != a:
            p[a] = p[p[a]]; a = p[a]
        return a
    for e in me.edges:
        p[f(e.vertices[0])] = f(e.vertices[1])
    g = collections.OrderedDict()
    for i in range(len(p)):
        g.setdefault(f(i), []).append(i)
    return list(g.values())

def reduce(o, keep, rings, wide):
    k, n = keep
    src = o.data
    mat = {}
    for poly in src.polygons:
        for i in poly.vertices:
            mat[i] = poly.material_index
    verts, faces, mats, weights = [], [], [], []
    def add(co, i):
        verts.append(co); weights.append([(g.group, g.weight) for g in src.vertices[i].groups]); return len(verts) - 1
    strand = 0
    for ids in strands(src):
        if len(ids) != SIDES * RINGS:       # 꼬리·어깨 속심은 그대로 둔다
            m = {i: add(src.vertices[i].co.copy(), i) for i in ids}
            for poly in src.polygons:
                if poly.vertices[0] in m:
                    faces.append([m[i] for i in poly.vertices]); mats.append(poly.material_index)
            continue
        strand += 1
        if (strand * k) // n == ((strand - 1) * k) // n:
            continue
        new = []
        for r in rings:
            ring = ids[r * SIDES:(r + 1) * SIDES]
            c = sum((src.vertices[i].co for i in ring), V()) / SIDES
            new.append([add(c + (src.vertices[ring[j]].co - c) * wide, ring[j]) for j in PICK])
        for a, b in zip(new, new[1:]):
            for j in range(3):
                faces.append([a[j], a[(j + 1) % 3], b[(j + 1) % 3], b[j]]); mats.append(mat[ids[0]])
    me = bpy.data.meshes.new("fur_" + str(wide)); me.from_pydata(verts, [], faces)
    for m in src.materials:
        me.materials.append(m)
    for poly, m in zip(me.polygons, mats):
        poly.material_index = m; poly.use_smooth = True
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    lay = bmesh.new(); lay.from_mesh(me); d = lay.verts.layers.deform.verify(); lay.verts.ensure_lookup_table()
    for v, w in zip(lay.verts, weights):
        for g, val in w:
            v[d][g] = val
    lay.to_mesh(me); lay.free()
    return me

def tris(o):
    o.data.calc_loop_triangles(); return len(o.data.loop_triangles)

os.makedirs(D + "fur_opt", exist_ok=True)
for name, opt in OPTS:
    bpy.ops.wm.open_mainfile(filepath=D + "knight_anim.blend")
    sc = bpy.context.scene
    rig = bpy.data.objects["ARM_BlackKnight"]
    act = bpy.data.actions["Knight_Idle"]
    rig.animation_data.action = act
    if act.slots:
        rig.animation_data.action_slot = act.slots[0]
    sc.frame_set(0)
    fur = bpy.data.objects["Knight_Fur"]
    if opt:
        fur.data = reduce(fur, *opt)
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
print("ok")
