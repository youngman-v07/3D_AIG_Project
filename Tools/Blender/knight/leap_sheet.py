from PIL import Image, ImageDraw, ImageFont
D = r"D:/BossRaid_Arena/.superpowers/knight_new/leap_opt/"
F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 30)
NAMES = (("now", "지금"), ("A", "A 양손 정수"), ("B", "B 양손 역수 내리꽂기"), ("C", "C 한 손 크게"))
def sheet(out, views, title):
    w, h = 480, 560
    s = Image.new("RGB", (w * 4, (h + 46) * len(views)), (24, 22, 24)); d = ImageDraw.Draw(s)
    for y, (v, lab) in enumerate(views):
        for x, (k, name) in enumerate(NAMES):
            im = Image.open(D + f"{k}_{v}.png").convert("RGBA").resize((w, h), Image.LANCZOS)
            s.paste(Image.alpha_composite(Image.new("RGBA", im.size, (134, 122, 115, 255)), im).convert("RGB"), (x * w, y * (h + 46) + 46))
            d.text((x * w + 12, y * (h + 46) + 2), f"{name} · {lab}", font=F if len(name) < 9 else ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24), fill=(244, 236, 224))
    s.save(D + "../" + out)
sheet("leap_opt_air.png", (("air_front", "공중"), ("air_side", "옆")), "")
sheet("leap_opt_land.png", (("land_front", "착지"), ("land_side", "옆")), "")
sheet("leap_opt_hand.png", (("air_hand", "손(공중)"), ("land_hand", "손(착지)")), "")
