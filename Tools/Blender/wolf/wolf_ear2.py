# 긴 E2 귀의 귓속 털 방식을 비교한다. G0=현재
OUT0 = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
code = open(OUT0 + "wolf_face.py", encoding="utf-8").read()
levels = """PICK = dict(F1, face_w=1.09, snout=1.22, deep=1.12)     # 사용자가 고른 F1-1
PICK = dict(PICK, jaw_back=1.5, jaw_front=0.8)           # 사용자가 고른 턱 K1
PICK = dict(PICK, fur_style="clump")                    # 사용자가 고른 갈기 R1
E1 = dict(PICK, ear_h=.34, ear_base=1.1, ear_cut=.22, ear_dome=.6)
E2L = dict(E1, ear_rim=.34, ear_fur=True, ear_h=PICK["ear_h"])      # 사용자가 고른 긴 E2
VARIANTS = {"G0": E2L, "G1": dict(E2L, ear_fur="two"), "G2": dict(E2L, ear_fur="fan"), "G3": dict(E2L, ear_fur="base")}"""
for a, b in (('VARIANTS = {"F1": F1, "F2": F2, "F3": F3}', levels), ('f"face_{tag}_{name}.png"', 'f"ear2_{tag}_{name}.png"'),
             ('"face_marks.json"', '"ear2_marks.json"'), ('"wolf_face_candidates.blend"', '"wolf_ear2_candidates.blend"'),
             ('SCENE = "WolfFace"', 'SCENE = "WolfEar2"')):
    assert code.count(a) == 1, a
    code = code.replace(a, b)
exec(code)
