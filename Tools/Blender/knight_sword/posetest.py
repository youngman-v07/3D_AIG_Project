import sys; sys.path.insert(0, sys.argv[-4])
import numpy as np, unitymesh, bpy, mathutils
out = sys.argv[-1]
def rot(axis, deg, c):
    a = np.radians(deg); axis = np.array(axis) / np.linalg.norm(axis); K = np.array([[0,-axis[2],axis[1]],[axis[2],0,-axis[0]],[-axis[1],axis[0],0]])
    R = np.eye(3) + np.sin(a)*K + (1-np.cos(a))*K@K; M = np.eye(4); M[:3,:3] = R; M[:3,3] = c - R@c; return M
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
for k, (path, xoff) in enumerate([(sys.argv[-3], -0.7), (sys.argv[-2], 0.7)]):
    m = unitymesh.load(path); p = m["pos"]
    heads = np.array([np.linalg.inv(b)[:3, 3] for b in m["bind"]])
    Ms = np.tile(np.eye(4), (34, 1, 1))
    leg = rot((1, 0, 0), -45, heads[5]); Ms[5] = leg
    for b in (17, 18, 19): Ms[b] = leg
    hand = rot((0, 0, 1), 50, heads[20]) @ rot((1, 0, 0), -30, heads[20])
    for b in (20, 21, 22, 23, 24, 25, 26): Ms[b] = hand
    ph = np.c_[p, np.ones(len(p))]
    sk = np.zeros((len(p), 3))
    for j in range(4):
        sk += m["w"][:, j:j+1] * np.einsum("nij,nj->ni", Ms[m["bi"][:, j]], ph)[:, :3]
    V = np.stack([sk[:, 0] + xoff, sk[:, 2], sk[:, 1]], 1); T = m["tri"]
    me = bpy.data.meshes.new(f"m{k}"); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    me.loops.add(T.size); me.loops.foreach_set("vertex_index", T.ravel())
    me.polygons.add(len(T)); me.polygons.foreach_set("loop_start", np.arange(0, T.size, 3)); me.update()
    sc.collection.objects.link(bpy.data.objects.new(f"m{k}", me))
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x = 1200; sc.render.resolution_y = 800
cam = bpy.data.cameras.new("c"); cam.type = 'ORTHO'; cam.ortho_scale = 3.0
co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
for name, d3 in [("front", (0, 1, 0.15)), ("angle", (0.6, 1, 0.3))]:
    dv = mathutils.Vector(d3).normalized(); co.location = mathutils.Vector((0, 0.2, 0.8)) + dv * 6
    co.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f"{out}/pose_{name}.png"; bpy.ops.render.render(write_still=True)
