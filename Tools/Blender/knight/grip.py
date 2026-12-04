# 검 쥔 방향 확인: 지금 자세의 근접 렌더 + 다른 대기 자세 두 가지
import bpy, math
from mathutils import Vector as V, Matrix, Quaternion
D = r"D:/BossRaid_Arena/.superpowers/knight_new/"
bpy.ops.wm.open_mainfile(filepath=D + "knight_rig.blend")
sc = bpy.context.scene; rig = bpy.data.objects["ARM_BlackKnight"]; pb = rig.pose.bones; arm = rig.data
def turn(bone, axis, deg):
    p = pb[bone]; p.rotation_mode = "QUATERNION"; m = arm.bones[bone].matrix_local.to_3x3()
    p.rotation_quaternion = (m.inverted() @ Matrix.Rotation(math.radians(deg), 3, axis) @ m).to_quaternion() @ p.rotation_quaternion
def aim(bone, ref, target):      # ref 뼈가 target(월드)을 향하도록 bone 을 돌린다
    bpy.context.view_layer.update()
    cur = (pb[ref].tail - pb[ref].head).normalized()
    q = cur.rotation_difference(V(target).normalized())
    p = pb[bone]; mw = p.matrix.copy(); head = mw.translation.copy()
    p.matrix = Matrix.Translation(head) @ q.to_matrix().to_4x4() @ Matrix.Translation(-head) @ mw
    bpy.context.view_layer.update()
def reset():
    for p in pb:
        p.rotation_mode = "QUATERNION"; p.rotation_quaternion = Quaternion(); p.location = (0, 0, 0)
def g0(): pass
def g1():       # 칼끝을 앞 아래로 겨눔
    aim("R_upper_arm", "R_upper_arm", (-.55, -.10, -.83)); aim("R_forearm", "R_forearm", (.02, -.93, -.36))
    aim("R_hand", "weapon", (.12, -.86, -.50))
def g2():       # 앞에 세워 든 자세 (칼날이 위)
    aim("R_upper_arm", "R_upper_arm", (-.55, -.20, -.81)); aim("R_forearm", "R_forearm", (.10, -.97, .20))
    aim("R_hand", "weapon", (-.20, -.30, .93))
cam = sc.camera
def shot(name, d, target, scale, size):
    d = V(d).normalized(); sc.render.resolution_x, sc.render.resolution_y = size
    cam.data.ortho_scale = scale; cam.location = V(target) + d * 25; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    sc.render.filepath = D + name + ".png"; bpy.ops.render.render(write_still=True)
for k, f in (("G0", g0), ("G1", g1), ("G2", g2)):
    reset(); f(); bpy.context.view_layer.update()
    me = bpy.data.objects["Knight_Sword"].evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = me.to_mesh(); print("LOW", k, round(min(v.co.z for v in m.vertices), 2)); me.to_mesh_clear()
    shot(f"grip_{k}_front", (-.25, -1, .12), (-.4, 0, 2.0), 5.8, (900, 1000))
    shot(f"grip_{k}_side", (-1, -.15, .10), (0, -.2, 2.0), 5.8, (900, 1000))
    if k == "G0":
        h = (pb["R_hand"].head + pb["R_hand"].tail) / 2
        shot("grip_hand", (-.65, -.75, .35), h, 1.9, (900, 1000))
        for o in sc.objects:
            if o.name in ("Knight_Fur",): o.hide_render = True
        shot("grip_hand_nofur", (-1, -.15, .25), h + V((-.1, .15, -.05)), 2.2, (900, 1000))
        for o in sc.objects: o.hide_render = False
print("ok")
