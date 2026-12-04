import bpy, re
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"D:/BossRaid_Arena/.superpowers/knight_new/concept_P1.blend")
g = {}
for o in bpy.data.objects:
    if o.type != "MESH": continue
    k = re.sub(r"[-_]?\d+([._]\d+)*$", "#", o.name)
    k = re.sub(r"^((Mantle|HipFur|TailFur|Crest|Drape)).*", r"\1*", k)
    if o.name.startswith("Sword") or o.name.startswith("KB_"): k = "SWORD*"
    c = o.matrix_world @ (sum((Vector(v) for v in o.bound_box), Vector()) / 8)
    g.setdefault(k, []).append((o.name, tuple(round(x, 2) for x in c)))
for k, v in sorted(g.items()):
    print(k, len(v), "|", "; ".join(f"{n} {c}" for n, c in v[:4]))
