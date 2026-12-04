from PIL import Image, ImageDraw, ImageFont
BG = (38, 36, 40)
F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 30)
COLS = (("orig", "원본  전체 10.6만 / 모피 7.9만"), ("A", "A  전체 6.7만 / 모피 3.9만"), ("B", "B  전체 5.4만 / 모피 2.6만"), ("C", "C  전체 4.1만 / 모피 1.3만"))
for tag in ("full", "shoulder", "back"):
    im = Image.new("RGB", (1400, 1520), BG)
    for i, (key, label) in enumerate(COLS):
        c = Image.new("RGBA", (700, 760), (*BG, 255)); c.alpha_composite(Image.open(f"fur_opt/{tag}_{key}.png").convert("RGBA"))
        ImageDraw.Draw(c).text((16, 12), label, font=F, fill=(235, 230, 220))
        im.paste(c.convert("RGB"), (i % 2 * 700, i // 2 * 760))
    im.save(f"fur_{tag}.png")
print("ok")
