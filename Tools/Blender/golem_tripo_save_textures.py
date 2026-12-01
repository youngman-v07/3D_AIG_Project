import os
import sys

import bpy

# Tripo GLB에 들어 있는 텍스처를 Unity 프로젝트 폴더에 PNG로 저장한다. FBX에는 텍스처를 넣지 않고 Unity 재질에서 연결한다.

glb, out_dir = sys.argv[sys.argv.index("--") + 1:][:2]
os.makedirs(out_dir, exist_ok=True)
bpy.ops.import_scene.gltf(filepath=glb)
names = {"basecolor": "GolemTripo_BaseColor.png", "normal": "GolemTripo_Normal.png"}
for img in bpy.data.images:
    for key, file in names.items():
        if key in img.name.lower():
            img.filepath_raw = os.path.join(out_dir, file)
            img.file_format = "PNG"
            img.save()
            print(f"REPORT saved {file} {img.size[0]}x{img.size[1]}")
