from PIL import Image, ImageDraw, ImageFont
D = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 26)
BG = (156, 138, 124, 255)
labels = open(D + "charge_frames/labels.txt", encoding="utf-8").read().split("\n")
def load(n):
    m = Image.open(D + "charge_frames/" + n).convert("RGBA")
    return Image.alpha_composite(Image.new("RGBA", m.size, BG), m).convert("RGB")
frames = []
for n, label in enumerate(labels):
    im = Image.new("RGB", (1120, 480))
    im.paste(load(f"a{n:03d}.png"), (0, 0)); im.paste(load(f"b{n:03d}.png"), (640, 0))
    d = ImageDraw.Draw(im)
    dash = label.startswith("돌진") and "예고" not in label
    d.rectangle((0, 0, 1120, 40), fill=(150, 30, 20) if dash else (24, 22, 24))
    d.text((12, 4), f"{n / 30:4.2f}초  {label}", font=F, fill=(240, 232, 220))
    d.line((640, 40, 640, 480), fill=(24, 22, 24), width=4)
    frames.append(im)
q = [f.quantize(colors=96, method=Image.MEDIANCUT, dither=Image.NONE) for f in frames]
q[0].save(D + "wolf_charge.gif", save_all=True, append_images=q[1:], duration=[30 if i % 3 else 40 for i in range(len(q))], loop=0, optimize=True)
def find(prefix, offset):
    return min(len(frames) - 1, next(i for i, l in enumerate(labels) if l == prefix) + offset)
picks = [find("돌진 1 예고 0.9초", 0), find("돌진 1 예고 0.9초", 19), find("돌진 1", 3), find("돌진 1", 9), find("돌진 2 예고 0.6초", 5), find("돌진 2 예고 0.6초", 13),
         find("돌진 3", 6), find("미끄러짐", 4), find("빈틈 2.5초", 12), find("빈틈 2.5초", 72)]
strip = Image.new("RGB", (2240, 2400), (24, 22, 24))
for i, n in enumerate(picks):
    strip.paste(frames[n], ((i % 2) * 1120, (i // 2) * 480))
strip.resize((1120, 1200), Image.LANCZOS).save(D + "wolf_charge_strip.png")
print(len(frames))
