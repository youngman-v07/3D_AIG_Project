exec(open(r"D:/BossRaid_Arena/.superpowers/knight_new/sheet2.py", encoding="utf-8").read().split('grid("helms.png"')[0])
N = {"L0": "L0 지금", "L1": "L1 찢긴 긴 코트", "L2": "L2 오른허리 모피·꼬리", "L3": "L3 판금 치마·휘장"}
grid("l_full.png", [[(k + "_front", N[k]) for k in N], [(k + "_c34", "3/4") for k in N], [(k + "_back", "뒤") for k in N]], 2400)
grid("l_collar.png", [[("H1_head", "옷깃 낮추기 전"), ("L0_head", "낮춘 뒤")], [("H1_headfront", "전 · 정면"), ("L0_headfront", "후 · 정면")]], 1500)
