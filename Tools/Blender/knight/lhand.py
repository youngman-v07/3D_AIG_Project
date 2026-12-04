# 왼손 근접 렌더: 앞 / 바깥 / 위 / 안쪽
import bpy, sys
from mathutils import Vector as V
D = r"D:/BossRaid_Arena/.superpowers/knight_new/"
TAG = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath=D + "knight_rig.blend")
sc = bpy.context.scene; cam = sc.camera; rig = bpy.data.objects["ARM_BlackKnight"]
h = (rig.pose.bones["L_hand"].head + rig.pose.bones["L_hand"].tail) / 2
for k, d, clip in (("front", (-.15, -1, .15), None), ("outer", (1, -.35, .15), None), ("top", (.1, -.25, 1), None), ("inner", (-1, -.45, .2), 1.0)):
    d = V(d).normalized(); sc.render.resolution_x, sc.render.resolution_y = 700, 700
    dist = clip or 25      # 안쪽은 몸통에 가리므로 카메라를 가까이 두고 잘라 본다
    cam.data.ortho_scale = .95; cam.location = h + d * dist; cam.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); cam.data.clip_start = .05
    sc.render.filepath = D + f"lhand_{TAG}_{k}.png"; bpy.ops.render.render(write_still=True)
print("ok")
