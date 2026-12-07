from PIL import Image, ImageDraw, ImageFont
F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
labels = ("1.05초 옆(모피 숨김)", "1.50초 옆(모피 숨김)", "1.50초 앞", "1.50초 왼쪽")
s = Image.new("RGB", (1200, 1120), (134, 122, 115))
for i, l in enumerate(labels):
    im = Image.open(f"leap_opt/fall{i}.png").convert("RGBA"); bg = Image.new("RGBA", im.size, (134, 122, 115, 255)); bg.alpha_composite(im)
    s.paste(bg.convert("RGB"), (i % 2 * 600, i // 2 * 560)); ImageDraw.Draw(s).text((i % 2 * 600 + 12, i // 2 * 560 + 8), l, font=F, fill=(255, 250, 240))
s.save("fall_close.png")
