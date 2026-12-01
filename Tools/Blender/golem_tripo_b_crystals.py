import os
import sys

import bmesh
import bpy
from mathutils import Vector

# B단계: 몸에서 튀어나온 가시(결정)를 색이 아니라 모양으로 찾아 하나씩 떼어 낸다. 지우지 않고 같은 자리에 둔 채
# 각 가시를 발광 재질의 별도 오브젝트로 만들어, 나중에 관절에 그대로 꽂는다.
# 찾는 법: 몸을 크게 뭉개(스무딩) 가시가 사라진 몸통 면을 만들고, 원래 정점이 그 면에서 많이 벗어난 곳을 가시로 본다.

SMOOTH_REPEAT = 40          # 뭉개는 횟수. 가시는 사라지고 큰 덩어리는 남을 만큼
SPIKE_OFFSET = 0.17         # 가시 끝: 뭉갠 면에서 이 거리(m) 이상 튀어나온 정점
SPIKE_MAX_LENGTH = 1.6      # 끝에서 이보다 깊이(가시 축 방향) 내려가지 않는다
CONE_TIP_RADIUS = 0.08      # 원뿔 끝 반지름(m)
CONE_SLOPE = 0.45           # 깊이 1m당 굵어지는 반지름(m). 가시 옆면 기울기
SIDE_FACING = 0.6           # 면이 가시 축과 이만큼 같은 쪽을 보면 옆면이 아니라 몸 표면으로 본다
SPIKE_MIN_Z = 1.5           # 결정은 엉덩이 위에만 있다. 발·무릎의 튀어나온 곳은 가시로 보지 않는다
FORWARD_LIMIT = 0.6         # 축의 앞(-Y) 성분이 이보다 크면 얼굴 돌출로 본다
HEAD_HALF_WIDTH = 0.6       # 이 폭 안(머리 가운데)의 가시는 떼지 않는다
SPIKE_MIN_FACES = 12        # 이보다 작은 덩어리는 가시가 아니라 돌기로 보고 몸에 남긴다
GLOW_MAT = "M_GolemGlow"


def main():
    blend_in, blend_out, preview_dir = sys.argv[sys.argv.index("--") + 1:][:3]
    bpy.ops.wm.open_mainfile(filepath=blend_in)
    body = bpy.data.objects["GolemTripo"]

    # 뭉갠 사본에서 정점별로 얼마나 움직였는지 잰다. 정점 순서가 같아서 번호로 바로 비교된다.
    smooth = body.copy()
    smooth.data = body.data.copy()
    bpy.context.scene.collection.objects.link(smooth)
    mod = smooth.modifiers.new("Smooth", "SMOOTH")
    mod.factor = 1.0
    mod.iterations = SMOOTH_REPEAT
    deps = bpy.context.evaluated_depsgraph_get()
    ev = smooth.evaluated_get(deps).data
    moves = [v.co - ev.vertices[i].co for i, v in enumerate(body.data.vertices)]
    offsets = [m.length for m in moves]
    bpy.data.objects.remove(smooth)

    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.verts.ensure_lookup_table()
    tips = {f for f in bm.faces if f.calc_center_median().z > SPIKE_MIN_Z
            and all(offsets[v.index] > SPIKE_OFFSET for v in f.verts)}

    # 끝을 가시 하나씩으로 묶고, 가시마다 끝이 향하는 방향(축)을 잡는다.
    spikes, claimed = [], set()
    for start in tips:
        if start in claimed:
            continue
        tip_group, stack = [], [start]
        claimed.add(start)
        while stack:
            f = stack.pop()
            tip_group.append(f)
            for e in f.edges:
                for nf in e.link_faces:
                    if nf in tips and nf not in claimed:
                        claimed.add(nf)
                        stack.append(nf)
        tip_verts = {v for f in tip_group for v in f.verts}
        axis = sum((moves[v.index] for v in tip_verts), Vector()).normalized()
        apex = max((v.co for v in tip_verts), key=lambda p: p.dot(axis))
        # 결정은 위나 옆으로 솟는다. 거의 정면(-Y)을 향하는 돌출(이마·코)은 얼굴이라 건너뛴다.
        if axis.y < -FORWARD_LIMIT:
            continue
        # 머리 가운데 가시는 자라면서 얼굴까지 번져 이마가 빛나 보여서 돌로 남긴다.
        if abs(apex.x) < HEAD_HALF_WIDTH:
            continue
        # 끝에서 옆면을 따라 내려간다. 면이 가시 방향과 같은 쪽을 보기 시작하면 몸 표면(밑동)이라 멈춘다.
        group = set(tip_group)
        frontier = list(tip_group)
        while frontier:
            f = frontier.pop()
            for v in f.verts:
                for nf in v.link_faces:
                    if nf in group or nf in claimed:
                        continue
                    c = nf.calc_center_median()
                    depth = (apex - c).dot(axis)
                    # 가시는 끝에서 멀어질수록 굵어지는 원뿔이라, 축에서 그 원뿔 반지름보다 먼 면은 몸으로 본다.
                    radial = ((c - apex) + axis * depth).length
                    if (depth > SPIKE_MAX_LENGTH or nf.normal.dot(axis) > SIDE_FACING
                            or radial > CONE_TIP_RADIUS + depth * CONE_SLOPE):
                        continue
                    group.add(nf)
                    frontier.append(nf)
        claimed |= group
        if len(group) >= SPIKE_MIN_FACES:
            spikes.append(list(group))

    glow_index = body.data.materials.find(GLOW_MAT)
    made = 0
    for i, group in enumerate(spikes):
        sb = bmesh.new()
        uv_src = bm.loops.layers.uv.active
        uv_dst = sb.loops.layers.uv.new("UVMap")
        vmap = {}
        for f in group:
            vs = []
            for v in f.verts:
                if v not in vmap:
                    vmap[v] = sb.verts.new(v.co)
                vs.append(vmap[v])
            try:
                nf = sb.faces.new(vs)
            except ValueError:
                continue
            for l_src, l_dst in zip(f.loops, nf.loops):
                l_dst[uv_dst].uv = l_src[uv_src].uv
            nf.material_index = 0
        mesh = bpy.data.meshes.new(f"Crystal_{i:02d}")
        sb.to_mesh(mesh)
        sb.free()
        mesh.materials.append(bpy.data.materials[GLOW_MAT])
        obj = bpy.data.objects.new(f"Crystal_{i:02d}", mesh)
        bpy.context.scene.collection.objects.link(obj)
        made += 1
    # 몸에서 가시 면을 빼고, 밑동 구멍만 메운다(가시가 그 위를 덮고 있어 보이지 않는다).
    removed = [f for g in spikes for f in g]
    bmesh.ops.delete(bm, geom=removed, context="FACES")
    holes = [e for e in bm.edges if e.is_boundary]
    if holes:
        filled = bmesh.ops.holes_fill(bm, edges=holes, sides=0)["faces"]
        # 밑동을 메운 다각형은 평면이 아니어서 Unity가 버리므로 삼각형으로 나눈다.
        bmesh.ops.triangulate(bm, faces=filled)
    bm.to_mesh(body.data)
    bm.free()
    print(f"REPORT spikes={made} spike_faces={len(removed)} max_offset={max(offsets):.2f}")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)

    if preview_dir != "-":
        scene = bpy.context.scene
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.shading.color_type = "MATERIAL"
        scene.render.resolution_x = scene.render.resolution_y = 500
        body.data.materials[0].diffuse_color = (0.45, 0.43, 0.41, 1)
        bpy.data.materials[GLOW_MAT].diffuse_color = (0.1, 0.9, 0.95, 1)
        cd = bpy.data.cameras.new("C")
        cd.type = "ORTHO"
        cd.ortho_scale = 8
        cam = bpy.data.objects.new("C", cd)
        scene.collection.objects.link(cam)
        scene.camera = cam
        t = Vector((0, 0, 2.7))
        cam.location = t + Vector((0, -20, 0))
        cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(preview_dir, "b_crystals_front.png")
        bpy.ops.render.render(write_still=True)


main()
