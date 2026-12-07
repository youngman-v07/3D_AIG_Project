exec(open(r"D:/BossRaid_Arena/.superpowers/knight_new/sheet2.py", encoding="utf-8").read().split('grid("helms.png"')[0])
N = {"P0": "P0 지금", "P1": "P1 황동·진홍", "P2": "P2 은·월광", "P3": "P3 흑철·핏빛"}
grid("p_full.png", [[(k + "_c34", N[k]) for k in N], [(k + "_back", "뒤") for k in N]], 2400)
grid("p_heads.png", [[(k + "_head", N[k]) for k in N], [(k + "_headfront", "정면") for k in N]], 2200)
