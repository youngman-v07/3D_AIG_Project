import sys; sys.path.insert(0, sys.argv[-3])
import numpy as np, unitymesh, bpy, mathutils
m = unitymesh.load(sys.argv[-2]); out = sys.argv[-1]; p = m["pos"]; n = m["n"]
ax = np.load(sys.argv[-3] + "/../axis.npy"); tip = ax[:3]
a, w, nn = np.load(sys.argv[-3] + "/../frame.npy")
d = p - tip; t = d @ a; perp = d - np.outer(t, a); r = np.linalg.norm(perp, axis=1); pw = perp @ w; pn = perp @ nn
G0, G1 = float(sys.argv[-6]), float(sys.argv[-5]); GN = float(sys.argv[-4])
blade = (t > -0.01) & (t < G0) & (pw > -0.05) & (pw < 0.12) & (pn > -0.03) & (pn < 0.026)
W = m["w"]; BI = m["bi"]; w20 = np.where(BI == 20, W, 0).sum(1)
guard = (t >= G0) & (t < G1) & (r < GN) & (w20 >= 0.5) & ~blade
grip = (t >= G1) & (t < 1.62) & (r < 0.03)
isl = np.load(sys.argv[-3] + "/../isl.npy"); pommel = ((t >= 1.62) & (t < 2.02) & (r < 0.075)) | (isl == 955)
quill = (t >= 1.28) & (t < 1.50) & (np.abs(pn) < 0.045) & (r >= 0.09) & (r < 0.30)
guard = guard | quill
sel = blade | guard | grip | pommel
print("blade", blade.sum(), "guard", guard.sum(), "grip", grip.sum(), "pommel", pommel.sum())
np.save(sys.argv[-3] + "/../sel.npy", sel)
bpy.ops.wm.read_factory_settings(use_empty=True)
V = np.stack([p[:, 0], p[:, 2], p[:, 1]], 1); T = m["tri"]
me = bpy.data.meshes.new("hi"); me.vertices.add(n); me.vertices.foreach_set("co", V.ravel())
me.loops.add(T.size); me.loops.foreach_set("vertex_index", T.ravel())
me.polygons.add(len(T)); me.polygons.foreach_set("loop_start", np.arange(0, T.size, 3)); me.update()
c = np.ones((n, 4)) * 0.6; c[:, 3] = 1
c[blade, :3] = (1, .1, .1); c[guard, :3] = (.1, .4, 1); c[grip, :3] = (1, 1, 0); c[pommel, :3] = (1, 0, 1)
ca = me.color_attributes.new("c", 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set("color", c.ravel())
ob = bpy.data.objects.new("hi", me); bpy.context.scene.collection.objects.link(ob)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'VERTEX'
sc.render.resolution_x = 700; sc.render.resolution_y = 700
cam = bpy.data.cameras.new("c"); cam.type = 'ORTHO'; co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
for name, d3, ctr, s_ in [("front", (0, 1, 0), (0, .35, .9), 2.2), ("hand", (1, .3, .2), (.33, .2, .9), 0.6), ("hand2", (-0.3, 1, .3), (.33, .2, .9), 0.6), ("hand3", (.3, -1, .2), (.33, .2, .9), 0.6)]:
    dv = mathutils.Vector(d3).normalized(); cam.ortho_scale = s_; co.location = mathutils.Vector(ctr) + dv * 5
    co.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f"{out}/s2_{name}.png"; bpy.ops.render.render(write_still=True)
