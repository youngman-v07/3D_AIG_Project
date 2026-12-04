# 쓰러짐 마지막 자세의 다리와 손을 가까이서 확인한다(모피 숨김 옆모습 포함)
exec(open(r"D:/BossRaid_Arena/.superpowers/knight_new/leap_close.py", encoding="utf-8").read().split("for i, t in")[0].replace('"Knight_Leap"', '"Knight_Fall"'))
sc.render.resolution_x, sc.render.resolution_y = 600, 560
for i, (t, d, fur) in enumerate(((1.05, (-1, -.05, .08), False), (1.50, (-1, -.05, .08), False), (1.50, (-.45, -1, .2), True), (1.50, (1, -.4, .25), True))):
    sc.frame_set(int(round(t * 60))); bpy.data.objects["Knight_Fur"].hide_render = not fur
    d = V(d).normalized(); cam.data.ortho_scale = 4.6
    cam.location = V((0, -.5, 1.4)) + d * 25; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    sc.render.filepath = D + f"leap_opt/fall{i}.png"; bpy.ops.render.render(write_still=True)
print("ok")
