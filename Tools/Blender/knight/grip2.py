# 사용자 요청: G1 처럼 칼끝을 앞 아래로, 손목은 G2 그대로, 팔꿈치를 뒤로 뺀다
exec(open(r"D:/BossRaid_Arena/.superpowers/knight_new/grip.py", encoding="utf-8").read().split('for k, f in (("G0"')[0])
def update(): bpy.context.view_layer.update()
reset(); g2(); update()
Q2 = pb["R_hand"].rotation_quaternion.copy()      # 손목(팔뚝 기준 손 회전)은 G2 값을 그대로 쓴다
def blade(): return (pb["weapon"].tail - pb["weapon"].head).normalized()
def pose(upper, fore, want):
    reset(); aim("R_upper_arm", "R_upper_arm", upper); aim("R_forearm", "R_forearm", fore)
    pb["R_hand"].rotation_quaternion = Q2; update()
    base = pb["R_forearm"].rotation_quaternion.copy(); want = V(want).normalized(); best = None
    for deg in range(-180, 180, 3):       # 손목은 두고 팔뚝 비틀기만으로 칼날 방향을 찾는다
        pb["R_forearm"].rotation_quaternion = base @ Quaternion((0, 1, 0), math.radians(deg)); update()
        s = blade().dot(want)
        if best is None or s > best[0]: best = (s, deg)
    pb["R_forearm"].rotation_quaternion = base @ Quaternion((0, 1, 0), math.radians(best[1])); update()
    b = blade(); f = (pb["R_forearm"].tail - pb["R_forearm"].head).normalized()
    print("BLADE", [round(x, 2) for x in b], "elev", round(math.degrees(math.asin(b.z))), "wrist", round(math.degrees(b.angle(f))), "twist", best[1], "hand", [round(x, 2) for x in pb["R_hand"].head], "elbow", [round(x, 2) for x in pb["R_forearm"].head])
POSE = {"G3": ((-.50, .45, -.74), (-.02, -.40, -.92), (0, -.94, -.34)),
        "G4": ((-.48, .72, -.50), (-.06, -.22, -.97), (0, -.95, -.30))}
for k, a in POSE.items():
    pose(*a)
    me = bpy.data.objects["Knight_Sword"].evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = me.to_mesh(); print("LOW", k, round(min(v.co.z for v in m.vertices), 2)); me.to_mesh_clear()
    shot(f"grip_{k}_front", (-.25, -1, .12), (-.4, 0, 2.0), 5.8, (900, 1000))
    shot(f"grip_{k}_side", (-1, -.15, .10), (0, -.2, 2.0), 5.8, (900, 1000))
    shot(f"grip_{k}_hand", (-1, -.45, .25), (pb["R_hand"].head + pb["R_forearm"].head) / 2, 2.0, (900, 1000))
    shot(f"grip_{k}_handf", (-.25, -1, .30), pb["R_hand"].head, 1.5, (900, 1000))
    for o in sc.objects:
        if o.name == "Knight_Fur": o.hide_render = True
    shot(f"grip_{k}_handn", (-1, -.45, .25), pb["R_hand"].head, 1.5, (900, 1000))
    for o in sc.objects: o.hide_render = False
print("ok")
