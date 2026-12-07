import bpy
from mathutils import Vector as V
bpy.ops.wm.open_mainfile(filepath=r"D:/BossRaid_Arena/.superpowers/wolf3d/wolf_final.blend")
rows = []
for o in bpy.data.objects:
    if o.name.startswith("KB_Sword") and o.type == "MESH":
        cs = [o.matrix_world @ V(c) for c in o.bound_box]
        lo = [min(c[i] for c in cs) for i in range(3)]; hi = [max(c[i] for c in cs) for i in range(3)]
        rows.append((lo[0], hi[0], hi[1]-lo[1], hi[2]-lo[2], o.name, [m.name for m in o.data.materials][:2]))
x0 = min(r[0] for r in rows)
print("TOTAL len", round(max(r[1] for r in rows) - x0, 2), "grip at", 1.12)
for r in sorted(rows):
    print("PART %5.2f~%5.2f wy %.2f wz %.2f %s %s" % (r[0]-x0, r[1]-x0, r[2], r[3], r[4], r[5]))
