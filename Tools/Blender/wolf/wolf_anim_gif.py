from PIL import Image, ImageDraw, ImageFont
D = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 26)
BG = (156, 138, 124, 255)
HITS = (0.60, 1.25, 2.25)
def load(n):
    m = Image.open(D + "anim_frames/" + n).convert("RGBA")
    return Image.alpha_composite(Image.new("RGBA", m.size, BG), m).convert("RGB")
def phase(t):
    if t < .60: return "1타 예고 0.6초"
    if t < .75: return "1타"
    if t < 1.25: return "2타 예고 0.5초"
    if t < 1.40: return "2타"
    if t < 2.25: return "회전 베기 예고 1.0초"
    if t < 2.50: return "회전 베기"
    return "빈틈 1.8초"
frames = []
for n in range(130):
    t = n / 30
    im = Image.new("RGB", (1120, 480))
    im.paste(load(f"a{n:03d}.png"), (0, 0)); im.paste(load(f"b{n:03d}.png"), (640, 0))
    d = ImageDraw.Draw(im)
    hit = any(0 <= t - h < .13 for h in HITS)
    d.rectangle((0, 0, 1120, 40), fill=(150, 30, 20) if hit else (24, 22, 24))
    d.text((12, 4), f"{t:4.2f}초  {phase(t)}" + ("   ← 판정" if hit else ""), font=F, fill=(240, 232, 220))
    d.line((640, 40, 640, 480), fill=(24, 22, 24), width=4)
    frames.append(im)
q = [f.quantize(colors=96, method=Image.MEDIANCUT, dither=Image.NONE) for f in frames]
q[0].save(D + "wolf_slash.gif", save_all=True, append_images=q[1:], duration=[30 if i % 3 else 40 for i in range(len(q))], loop=0, optimize=True)
strip = Image.new("RGB", (1120 * 2, 480 * 5), (24, 22, 24))
for i, t in enumerate((0, .45, .60, .74, 1.15, 1.27, 2.10, 2.33, 2.43, 3.3)):
    strip.paste(frames[round(t * 30)], ((i % 2) * 1120, (i // 2) * 480))
strip.resize((1120, 1200), Image.LANCZOS).save(D + "wolf_slash_strip.png")
