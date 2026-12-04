# F1·F3의 얼굴 폭과 주둥이 굵기를 단계별로 비교한다. 0=현재, 1=넓게, 2=더 넓게
OUT0 = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
code = open(OUT0 + "wolf_face.py", encoding="utf-8").read()
levels = """STEPS = [dict(), dict(face_w=1.09, snout=1.22, deep=1.12), dict(face_w=1.16, snout=1.42, deep=1.24)]
VARIANTS = {f"{n}w{i}": dict(base, **step) for n, base in (("F1", F1), ("F3", F3)) for i, step in enumerate(STEPS)}"""
for a, b in (('VARIANTS = {"F1": F1, "F2": F2, "F3": F3}', levels), ('f"face_{tag}_{name}.png"', 'f"width_{tag}_{name}.png"'),
             ('"face_marks.json"', '"width_marks.json"'), ('"wolf_face_candidates.blend"', '"wolf_width_candidates.blend"'),
             ('SCENE = "WolfFace"', 'SCENE = "WolfWidth"')):
    assert code.count(a) == 1, a
    code = code.replace(a, b)
exec(code)
