import bpy, collections
bpy.ops.wm.open_mainfile(filepath=r"D:/BossRaid_Arena/.superpowers/knight_new/knight_anim.blend")
tot = 0
for o in [o for o in bpy.data.objects if o.name.startswith("Knight_")]:
    me = o.data; me.calc_loop_triangles(); tot += len(me.loop_triangles)
    print("MESH", o.name, len(me.loop_triangles), [m.name for m in me.materials])
me = bpy.data.objects["Knight_Fur"].data
p = list(range(len(me.vertices)))
def f(a):
    while p[a] != a: p[a] = p[p[a]]; a = p[a]
    return a
for e in me.edges: p[f(e.vertices[0])] = f(e.vertices[1])
g = collections.defaultdict(list)
for i in range(len(p)): g[f(i)].append(i)
print("SIZES", collections.Counter(len(v) for v in g.values()).most_common(12))
print("TOTAL", tot, [x.name for x in bpy.data.objects if x.type in ("CAMERA", "LIGHT")], bpy.context.scene.render.engine)
