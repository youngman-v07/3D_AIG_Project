from PIL import Image, ImageDraw, ImageFont
D = r"D:/BossRaid_Arena/.superpowers/knight_new/"
F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 36)
def card(n):
    m = Image.open(D + n + ".png").convert("RGBA")
    g = Image.new("RGBA", m.size); d = ImageDraw.Draw(g)
    for y in range(m.height):
        t = y / m.height
        d.line([(0, y), (m.width, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip((172, 158, 148), (100, 88, 84))) + (255,))
    return Image.alpha_composite(g, m).convert("RGB")
def union(r):
    bs = [Image.open(D + n + ".png").getchannel("A").getbbox() for n, _ in r]
    top, bot = max(min(b[1] for b in bs) - 25, 0), min(max(b[3] for b in bs) + 25, 1200)
    half = max(max(500 - b[0], b[2] - 500) for b in bs) + 15
    half = min(half, 500)
    return (500 - half, top, 500 + half, bot)
def grid(out, rows, width):
    crop = lambda r: None if "head" in r[0][0] else union([r_ for r_ in r])
    cells = []
    for r in rows:
        box = crop(r)
        cells.append([(card(n).crop(box) if box else card(n), c) for n, c in r])
    w = max(sum(m.width for m, _ in r) for r in cells); h = sum(r[0][0].height + 64 for r in cells)
    s = Image.new("RGB", (w, h), (24, 22, 24)); d = ImageDraw.Draw(s); y = 0
    for r in cells:
        x = 0
        for m, c in r:
            s.paste(m, (x, y + 64)); d.text((x + 18, y + 8), c, font=F, fill=(244, 236, 224)); x += m.width
        y += r[0][0].height + 64
    s.resize((width, int(width * h / w)), Image.LANCZOS).save(D + out)
grid("helms.png", [[("A_head", "지금 A (첨탑 가면)"), ("A1_head", "H1 면갑 투구 + 붉은 깃털"), ("A2_head", "H2 첨두 바시넷 + 사슬"), ("A3_head", "H3 왕관 대투구")],
                   [("A_headside", "지금 A · 옆"), ("A1_headside", "H1 · 옆"), ("A2_headside", "H2 · 옆"), ("A3_headside", "H3 · 옆")]], 2000)
grid("a_helms_full.png", [[("A1_c34", "A + H1"), ("A2_c34", "A + H2"), ("A3_c34", "A + H3")]], 1800)
grid("c_armor.png", [[("C_front", "지금 C · 정면"), ("C2_front", "C 판금 보강 · 정면"), ("C_c34", "지금 C · 3/4"), ("C2_c34", "C 판금 보강 · 3/4")]], 2400)
grid("a_vs_c.png", [[("A1_front", "A + H1 · 정면"), ("C2_front", "C 판금 보강 · 정면"), ("A1_c34", "A + H1 · 3/4"), ("C2_c34", "C 판금 보강 · 3/4")]], 2400)
