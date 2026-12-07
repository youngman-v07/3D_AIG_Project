import sys
exec(open(r"D:/BossRaid_Arena/.superpowers/knight_new/sheet2.py", encoding="utf-8").read().split('grid("helms.png"')[0])
NAMES = {"H0": "H0 지금", "H1": "H1 면갑 늑대투구", "H2": "H2 첨두 사냥개투구", "H3": "H3 늑대 덮어쓴 투구"}
keys = sys.argv[1:] or list(NAMES)
grid("h_heads.png", [[(k + "_head", NAMES[k]) for k in keys], [(k + "_headfront", "정면") for k in keys], [(k + "_headside", "측면") for k in keys]], 2200)
grid("h_full.png", [[(k + "_c34", NAMES[k]) for k in keys]], 2400)
