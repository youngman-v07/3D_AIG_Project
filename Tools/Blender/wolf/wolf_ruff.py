# 고른 얼굴 F1-1·턱 K1에서 볼 갈기 방식을 비교한다. R0=현재
OUT0 = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
code = open(OUT0 + "wolf_face.py", encoding="utf-8").read()
levels = """PICK = dict(F1, face_w=1.09, snout=1.22, deep=1.12)     # 사용자가 고른 F1-1
PICK = dict(PICK, jaw_back=1.5, jaw_front=0.8)           # 사용자가 고른 턱 K1
VARIANTS = {"R0": PICK, "R1": dict(PICK, fur_style="clump"), "R2": dict(PICK, fur_style="clump", clear=0.13, ruff=0.92),
            "R3": dict(PICK, fur_style="lock", clear=0.13)}"""
for a, b in (('VARIANTS = {"F1": F1, "F2": F2, "F3": F3}', levels), ('f"face_{tag}_{name}.png"', 'f"ruff_{tag}_{name}.png"'),
             ('"face_marks.json"', '"ruff_marks.json"'), ('"wolf_face_candidates.blend"', '"wolf_ruff_candidates.blend"'),
             ('SCENE = "WolfFace"', 'SCENE = "WolfRuff"')):
    assert code.count(a) == 1, a
    code = code.replace(a, b)
exec(code)
