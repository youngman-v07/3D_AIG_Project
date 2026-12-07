import sys
exec(open(r"D:/BossRaid_Arena/.superpowers/knight_new/grip_sheet.py", encoding="utf-8").read().split('sheet("grip_close.png"')[0])
V_ = (("front", "앞"), ("outer", "바깥"), ("top", "위"), ("inner", "안쪽"))
sheet("lhand.png", [[(f"lhand_{t}_{k}", f"{n} · {l}") for k, l in V_] for t, n in (("old", "전"), ("new", "후"))[:int(sys.argv[1])]], 450, 450)
