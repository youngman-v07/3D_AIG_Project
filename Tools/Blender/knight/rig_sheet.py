from PIL import Image, ImageDraw, ImageFont
D = r"D:/BossRaid_Arena/.superpowers/knight_new/"
F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 26)
N = {"S0": "휴식", "S1": "검 머리 위", "S2": "깊은 런지", "S3": "허리 비틀기", "S4": "무릎 올리기"}
out = Image.new("RGB", (480 * 5, 40 + 540 * 3), (24, 22, 24)); d = ImageDraw.Draw(out)
for c, (k, label) in enumerate(N.items()):
    d.text((c * 480 + 14, 2), label, font=F, fill=(244, 236, 224))
    for r, v in enumerate(("c34", "side", "back")):
        im = Image.open(D + f"rig_{k}_{v}.png").convert("RGBA").resize((480, 540), Image.LANCZOS)
        bg = Image.new("RGBA", im.size, (134, 122, 115, 255))
        out.paste(Image.alpha_composite(bg, im).convert("RGB"), (c * 480, 40 + r * 540))
out.save(D + "rig_poses.png")
