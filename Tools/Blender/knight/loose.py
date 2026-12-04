# 자세를 취했을 때 다른 부품에서 떨어져 떠 있는 조각을 찾는다
import bpy, bmesh
from mathutils.bvhtree import BVHTree
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"D:/BossRaid_Arena/.superpowers/knight_new/knight_anim.blend")
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
act = bpy.data.actions["Knight_Combo"]
arm.animation_data.action = act
if getattr(act, "slots", None):
    arm.animation_data.action_slot = act.slots[0]
for f in (0, 150):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    isl = []
    for name in ("Knight_Body", "Knight_Cloth"):
        o = bpy.data.objects[name]; ev = o.evaluated_get(dg); me = ev.to_mesh()
        bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
        seen = set()
        for v in bm.verts:
            if v.index in seen: continue
            stack = [v]; seen.add(v.index); vs = []
            while stack:
                a = stack.pop(); vs.append(a)
                for e in a.link_edges:
                    b = e.other_vert(a)
                    if b.index not in seen: seen.add(b.index); stack.append(b)
            faces = {fc for a in vs for fc in a.link_faces}
            co = [ev.matrix_world @ a.co for a in vs]
            idx = {a.index: i for i, a in enumerate(vs)}
            tree = BVHTree.FromPolygons(co, [[idx[a.index] for a in fc.verts] for fc in faces])
            groups = o.data.vertices[vs[0].index].groups
            bones = [(o.vertex_groups[g.group].name, round(g.weight, 2)) for g in groups]
            lo = Vector([min(c[i] for c in co) for i in range(3)]); hi = Vector([max(c[i] for c in co) for i in range(3)])
            isl.append((name, co, tree, bones + [("rest", [round(x, 3) for x in sum((o.data.vertices[a.index].co for a in vs), Vector()) / len(vs)], sorted({o.vertex_groups[g.group].name for a in vs for g in o.data.vertices[a.index].groups}))], lo, hi))
        bm.free(); ev.to_mesh_clear()
    for i, (name, co, tree, bones, lo, hi) in enumerate(isl):
        best = 9.0
        for j, (_, co2, tree2, _, lo2, hi2) in enumerate(isl):
            if i == j or any(lo[k] > hi2[k] + best or lo2[k] > hi[k] + best for k in range(3)): continue
            if tree.overlap(tree2): best = 0; break
            best = min(best, min(tree2.find_nearest(c)[3] for c in co))
        if best > .06:
            c = (lo + hi) / 2
            print(f"LOOSE f{f} {name} gap {best:.2f} size {max(hi - lo):.2f} at {[round(x, 2) for x in c]} {bones} n{len(co)}")
print("ok")
