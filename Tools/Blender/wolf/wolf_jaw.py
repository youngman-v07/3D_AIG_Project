# 고른 얼굴 F1-1에서 아래턱 두께를 단계별로 비교한다. J0=현재
OUT0 = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
code = open(OUT0 + "wolf_face.py", encoding="utf-8").read()
levels = """PICK = dict(F1, face_w=1.09, snout=1.22, deep=1.12)     # 사용자가 고른 F1-1
W = dict(jaw_back=1.5, jaw_front=0.8)
VARIANTS = {"K0": PICK, "K1": dict(PICK, **W), "K2": dict(PICK, jaw_w=1.2, **W), "K3": dict(PICK, jaw_w=1.2, jowl=True, **W)}"""
for a, b in (('VARIANTS = {"F1": F1, "F2": F2, "F3": F3}', levels), ('f"face_{tag}_{name}.png"', 'f"jaw_{tag}_{name}.png"'),
             ('"face_marks.json"', '"jaw_marks.json"'), ('"wolf_face_candidates.blend"', '"wolf_jaw_candidates.blend"'),
             ('SCENE = "WolfFace"', 'SCENE = "WolfJaw"')):
    assert code.count(a) == 1, a
    code = code.replace(a, b)
exec(code)
