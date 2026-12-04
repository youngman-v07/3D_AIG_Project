exec(open(r"D:/BossRaid_Arena/.superpowers/knight_new/sheet2.py", encoding="utf-8").read().split('grid("helms.png"')[0])
L = (("S0", "S0 지금 (허리만 수정)"), ("S1", "S1 붉은 목도리를 앞으로"), ("S2", "S2 목도리 + 오른어깨 흰 모피"), ("S3", "S3 흰 늑대 모피 깃"))
grid("c_neck_bust.png", [[(k + "_head", c) for k, c in L]], 2400)
grid("c_neck_full.png", [[(k + "_c34", c) for k, c in L]], 2400)
