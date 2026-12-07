from PIL import Image, ImageDraw, ImageFont
D = r"D:/BossRaid_Arena/.superpowers/knight_new/"
F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 30)
def sheet(out, rows, w=600, h=667):
    cols = max(len(r) for r in rows)
    s = Image.new("RGB", (w * cols, (h + 46) * len(rows)), (24, 22, 24)); d = ImageDraw.Draw(s)
    for y, r in enumerate(rows):
        for x, (n, label) in enumerate(r):
            im = Image.open(D + n + ".png").convert("RGBA").resize((w, h), Image.LANCZOS)
            s.paste(Image.alpha_composite(Image.new("RGBA", im.size, (134, 122, 115, 255)), im).convert("RGB"), (x * w, y * (h + 46) + 46))
            d.text((x * w + 14, y * (h + 46) + 2), label, font=F, fill=(244, 236, 224))
    s.save(D + out)
sheet("grip_close.png", [[("grip_hand", "손 근접 (지금)"), ("grip_hand_nofur", "모피 숨기고 옆에서")]])
sheet("grip_options.png", [[("grip_G0_front", "G0 지금: 뒤로 끌기"), ("grip_G1_front", "G1 앞 아래로 겨눔"), ("grip_G2_front", "G2 세워 들기")],
                           [("grip_G0_side", "옆"), ("grip_G1_side", "옆"), ("grip_G2_side", "옆")]])
sheet("grip_g3.png", [[("grip_G1_front", "G1 (손목 꺾임)"), ("grip_G3_front", "G3 팔꿈치 뒤로"), ("grip_G4_front", "G4 팔꿈치 더 뒤로")],
                      [("grip_G1_side", "옆"), ("grip_G3_side", "옆"), ("grip_G4_side", "옆")]])
sheet("grip_g3_hand.png", [[("grip_G3_hand", "G3 팔·손"), ("grip_G4_hand", "G4 팔·손")]])
