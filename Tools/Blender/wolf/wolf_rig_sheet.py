from PIL import Image, ImageDraw, ImageFont
D = r"D:/BossRaid_Arena/.superpowers/wolf3d/"
F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 28)
def load(n):
    m = Image.open(D + n).convert("RGBA")
    return Image.alpha_composite(Image.new("RGBA", m.size, (156, 138, 124, 255)), m).convert("RGB")
cols = (("P0", "대기"), ("P1", "베기 준비"), ("P2", "베기 타격"), ("P3", "휘두른 뒤"), ("P4", "변형 점검"))
rows = (("c34", 640), ("top", 800), ("side", 560), ("front", 600), ("near", 700))
W = 900
sheet = Image.new("RGB", (W * len(cols), 60 + sum(h for _, h in rows)), (24, 22, 24)); d = ImageDraw.Draw(sheet)
for i, (tag, cap) in enumerate(cols):
    d.text((i * W + 14, 12), cap, font=F, fill=(240, 232, 220))
    y = 60
    for n, h in rows:
        m = load(f"rig_{tag}_{n}.png")
        cell = Image.new("RGB", (W, h), (156, 138, 124)); cell.paste(m, ((W - m.width) // 2, 0))
        sheet.paste(cell, (i * W, y)); y += h
    d.line([(i * W, 0), (i * W, sheet.height)], fill=(24, 22, 24), width=6)
sheet.resize((sheet.width * 2 // 5, sheet.height * 2 // 5), Image.LANCZOS).save(D + "wolf_rig_sheet.png")
