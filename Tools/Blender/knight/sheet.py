from PIL import Image, ImageDraw, ImageFont

D = r"D:/BossRaid_Arena/.superpowers/knight_new/"
F = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 38)
f = ImageFont.truetype("C:/Windows/Fonts/malgun.ttf", 28)
NAMES = {"A": ("A 월식 서약기사", "가늘고 긴 세로 실루엣 · 얼굴 없는 첨탑 가면 · 깨진 월식 고리"),
         "B": ("B 설원 수문장", "넓고 무거운 실루엣 · 십자 틈 통투구 · 흰 늑대 모피와 사슬"),
         "C": ("C 송곳니 검객", "날렵한 사선 실루엣 · 늑대 주둥이 면갑 · 붉은 목도리와 긴 코트")}

def card(n):
    m = Image.open(D + n + ".png").convert("RGBA")
    g = Image.new("RGBA", m.size); d = ImageDraw.Draw(g)
    for y in range(m.height):
        t = y / m.height
        d.line([(0, y), (m.width, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip((172, 158, 148), (100, 88, 84))) + (255,))
    return Image.alpha_composite(g, m).convert("RGB")

def sheet(out, items, width):
    s = Image.new("RGB", (1000 * len(items), 1310), (24, 22, 24)); d = ImageDraw.Draw(s)
    for i, (n, head, sub) in enumerate(items):
        s.paste(card(n), (i * 1000, 110))
        d.text((i * 1000 + 20, 8), head, font=F, fill=(244, 236, 224)); d.text((i * 1000 + 20, 62), sub, font=f, fill=(190, 180, 170))
    s.resize((width, int(width * s.height / s.width)), Image.LANCZOS).save(D + out)

sheet("concepts_front.png", [(k + "_front", *NAMES[k]) for k in "ABC"], 2100)
sheet("concepts_34.png", [(k + "_c34", *NAMES[k]) for k in "ABC"], 2100)
for k in "ABC":
    sheet(f"turn_{k}.png", [(f"{k}_{v}", NAMES[k][0] + " · " + c, "") for v, c in (("front", "정면"), ("c34", "3/4"), ("side", "측면"), ("back", "뒤"))], 2400)
