# 걷기 수정 전(위)·후(아래) 비교 GIF 와 후 버전 8장 모음
from PIL import Image, ImageDraw, ImageFont
FONT = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 22)
BG = (38, 36, 40)
def load(p):
    im = Image.open(p).convert("RGBA"); base = Image.new("RGBA", im.size, (*BG, 255)); base.alpha_composite(im); return base.convert("RGB")
def row(folder, n, label):
    a, b = load(f"{folder}/Walk_a{n:03d}.png"), load(f"{folder}/Walk_b{n:03d}.png")
    im = Image.new("RGB", (a.width * 2, a.height), BG); im.paste(a, (0, 0)); im.paste(b, (a.width, 0))
    ImageDraw.Draw(im).text((12, 8), label, font=FONT, fill=(255, 250, 240)); return im
def both(n):
    top, bot = row("walk_v1", n, "수정 전"), row("anim_frames", n, "수정 후")
    im = Image.new("RGB", (top.width, top.height * 2 + 4), BG); im.paste(top, (0, 0)); im.paste(bot, (0, top.height + 4)); return im
seq = [both(n) for n in range(20)]
seq[0].save("anim_Walk_compare.gif", save_all=True, append_images=seq[1:], duration=50, loop=0)
cells = [row("anim_frames", n, f"{n * .05:.2f}s") for n in (0, 3, 5, 8, 10, 13, 15, 18)]
w, h = cells[0].size
sheet = Image.new("RGB", (w * 2, h * 4), BG)
for i, c in enumerate(cells):
    sheet.paste(c, (i % 2 * w, i // 2 * h))
sheet.save("walk_v2_keys.png")
