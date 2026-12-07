from PIL import Image, ImageDraw, ImageFont
BG = (38, 36, 40)
F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 30)
COLS = (("orig", "지금(가닥)  모피 7.9만"), ("K1", "K1 큰 덩어리  모피 0.6만"), ("K2", "K2 갈라진 뭉치  모피 1.7만"), ("K3", "K3 뭉치+겉 가닥  모피 2.6만"))
for tag in ("full", "shoulder", "back"):
    im = Image.new("RGB", (1400, 1520), BG)
    for i, (key, label) in enumerate(COLS):
        c = Image.new("RGBA", (700, 760), (*BG, 255)); c.alpha_composite(Image.open(f"fur_opt/{tag}_{key}.png").convert("RGBA"))
        ImageDraw.Draw(c).text((16, 12), label, font=F, fill=(235, 230, 220))
        im.paste(c.convert("RGB"), (i % 2 * 700, i // 2 * 760))
    im.save(f"clump_{tag}.png")
print("ok")
