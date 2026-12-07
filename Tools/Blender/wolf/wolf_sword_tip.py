# 일식검(R1)의 칼끝이 잘린 것처럼 보여, 날 끝 모양만 바꿔 비교한다.
# T1 사선 칼끝(sw5) · T2 창끝 · T3 세 갈래 끝
SW_DIR = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
s2 = open(SW_DIR + "wolf_sword2.py", encoding="utf-8").read()
a = s2.index('        body([(x0 + .20, .15, .15)')
b = s2.index('        cx = gx + .13')
TIPS = '''        shaft = [(x0 + .20, .15, .15), (x0 + .75, .17, .17), (x0 + L * .55, .245, .245), (tip - .50, .335, .335)]
        if tag == "T1":     # 넓어지다가 사선으로 날이 서며 위 모서리에서 뾰족해진다
            end = [(tip - .16, .42, .42), (tip + .02, .48, .45), (tip + .22, .53, -.17), (tip + .52, .58, -.576)]
        elif tag == "T2":   # 넓어진 뒤 가운데 한 점으로 모인다
            end = [(tip - .14, .44, .44), (tip + .08, .40, .40), (tip + .60, .002, .002)]
        else:               # 가운데 칼끝과 양옆 뿔
            end = [(tip - .22, .33, .33), (tip + .50, .002, .002)]
            both([(tip - .62, .30), (tip - .08, .47), (tip + .34, .66), (tip + .04, .36), (tip - .20, .24)], .06, "S_Rim")
        body(shaft + end, "S_Dark", "S_Rim", .07)
'''
s2 = s2[:a] + TIPS + s2[b:]
for old, new in (('    if tag == "R1":', '    if tag.startswith("T"):'),
                 ('(tip - .42, 0), (tip - .20, 0)], [.026, .017, .013, .002]', '(tip - .30, 0), (tip + .12, 0)], [.026, .017, .013, .002]'),
                 ('(\'("S1", "S2", "S3")\', \'("R1", "R2", "R3")\', 1)', '(\'("S1", "S2", "S3")\', \'("T1", "T2", "T3")\', 1)'),
                 ('\'"C_R"\'', '\'"C_T"\''),
                 ('wolf_sword2_candidates.blend', 'wolf_swordtip.blend'), ('sword2_done.txt', 'tip_done.txt')):
    assert s2.count(old) == 1, old
    s2 = s2.replace(old, new)
exec(s2)
