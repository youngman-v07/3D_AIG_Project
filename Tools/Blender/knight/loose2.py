import bpy
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"D:/BossRaid_Arena/.superpowers/knight_new/knight_anim.blend")
o = bpy.data.objects["Knight_Body"]; me = o.data
gi = o.vertex_groups["L_forearm"].index
adj = {}
for e in me.edges:
    a, b = e.vertices; adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
seen = set(); rest = []
for v in me.vertices:
    if v.index in seen or not any(g.group == gi and g.weight > .99 for g in v.groups): continue
    st = [v.index]; seen.add(v.index); vs = []
    while st:
        a = st.pop(); vs.append(a)
        for b in adj.get(a, []):
            if b not in seen: seen.add(b); st.append(b)
    if len(vs) == 12:
        co = [o.matrix_world @ me.vertices[i].co for i in vs]
        c = sum(co, Vector()) / len(co); rest.append(c)
        print("ISL", [round(x, 3) for x in c])
bpy.ops.wm.open_mainfile(filepath=r"D:/BossRaid_Arena/.superpowers/knight_new/concept_P1.blend")
for s in bpy.context.scene.objects:
    if s.type != "MESH": continue
    c = s.matrix_world @ (sum((Vector(b) for b in s.bound_box), Vector()) / 8)
    for r in rest:
        if (c - r).length < .12:
            print("SRC", [round(x, 3) for x in r], s.name, [round(x, 3) for x in c], len(s.data.vertices), [round(x, 2) for x in s.dimensions])
print("ok")
