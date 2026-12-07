import bpy, re
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=r"D:/BossRaid_Arena/.superpowers/knight_new/concept_P1.blend")
def old(n):
    m = re.match(r"[A-Za-z]+?(-?1)", n); return "R" if m and m.group(1) == "-1" else "L"
def new(n):
    m = re.match(r"[A-Za-z]+?\d*?(-?1)", n); return "R" if m and m.group(1) == "-1" else "L"
pat = r"(Upper|Rere|Couter|Elbow|Vam|Cuff|Thigh|Cuisse|KneeWing|Knee|Greave|CalfTop|Shin|Ankle|Foot|Sab|Claw|Spur)"
for o in bpy.context.scene.objects:
    if o.type != "MESH" or not re.match(pat, o.name): continue
    x = (o.matrix_world @ (sum((Vector(b) for b in o.bound_box), Vector()) / 8)).x
    want = "R" if x < 0 else "L"
    if old(o.name) != want or new(o.name) != want:
        print("BAD", o.name, round(x, 2), "old", old(o.name), "new", new(o.name))
print("ok")
