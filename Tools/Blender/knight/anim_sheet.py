# knight_anim.py 미리보기 프레임을 GIF(3/4 + 옆)와 핵심 자세 모음으로 묶는다
import glob, os, re
from PIL import Image, ImageDraw, ImageFont

BG = (38, 36, 40)
FONT = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 22)
STEP = 3  # 60fps 에서 3프레임마다 렌더하고 파일 번호는 순번이다

def load(path):
    im = Image.open(path).convert("RGBA")
    base = Image.new("RGBA", im.size, (*BG, 255))
    base.alpha_composite(im)
    return base.convert("RGB")

def frames(name, view):
    out = {}
    for p in glob.glob(f"anim_frames/{name}_{view}*.png"):
        out[int(re.search(r"(\d+)\.png$", p).group(1))] = p
    return dict(sorted(out.items()))

def pair(a, b, label):
    a, b = load(a), load(b)
    im = Image.new("RGB", (a.width + b.width, a.height), BG)
    im.paste(a, (0, 0)); im.paste(b, (a.width, 0))
    ImageDraw.Draw(im).text((12, 8), label, font=FONT, fill=(235, 230, 220))
    return im

for name, label in (("Idle", "대기"), ("Walk", "걷기"), ("Combo", "연속 베기"), ("Wave", "검기"), ("Leap", "도약 내려찍기"), ("Fall", "쓰러짐")):
    a, b = frames(name, "a"), frames(name, "b")
    seq = [pair(a[n], b[n], f"{label}  {n * STEP / 60:.2f}s") for n in a]
    ms = [STEP * 1000 // 60] * len(seq)
    if name == "Fall":
        ms[-1] = 1200       # 마지막 자세는 다음 장면까지 유지된다
    seq[0].save(f"anim_{name}.gif", save_all=True, append_images=seq[1:], duration=ms, loop=0)
    print(name, len(seq), min(a), max(a), seq[0].size, os.path.getsize(f"anim_{name}.gif") // 1024, "KB")

def sheet(out, name, picks, cols=4):
    a, b = frames(name, "a"), frames(name, "b")
    cells = []
    for sec, label in picks:
        n = min(a, key=lambda k: abs(k * STEP / 60 - sec))
        cells.append(pair(a[n], b[n], f"{label} {sec:.2f}s"))
    w, h = cells[0].size
    im = Image.new("RGB", (w * min(cols, len(cells)), h * ((len(cells) + cols - 1) // cols)), BG)
    for i, c in enumerate(cells):
        im.paste(c, (i % cols * w, i // cols * h))
    if im.width > 2400:
        im = im.resize((2400, im.height * 2400 // im.width), Image.LANCZOS)
    im.save(out)

sheet("anim_combo_keys.png", "Combo", ((.65, "1타 예고"), (.80, "1타"), (1.35, "2타 예고"), (1.50, "2타"),
                                        (2.50, "3타 예고"), (2.70, "3타"), (3.25, "후딜"), (4.50, "복귀")), 2)
sheet("anim_walk_keys.png", "Walk", ((0, "걷기"), (.25, "걷기"), (.50, "걷기"), (.75, "걷기")), 2)
sheet("anim_wave_keys.png", "Wave", ((0, "대기"), (.50, "끌어 모음"), (.85, "발사 직전"), (1.00, "발사"),
                                      (1.15, "휘두른 뒤"), (1.60, "후딜")), 2)
sheet("anim_leap_keys.png", "Leap", ((.15, "고쳐 쥠"), (.30, "웅크림"), (.55, "이륙"), (.90, "정점"), (1.15, "내려옴"), (1.30, "착지"),
                                      (2.00, "빈틈"), (2.60, "당김"), (2.85, "뽑는 중"), (2.95, "뽑음"), (3.10, "고쳐 쥠"), (3.30, "복귀")), 2)
sheet("anim_fall_keys.png", "Fall", ((.00, "대기"), (.40, "휘청"), (.80, "반대로 휘청"), (1.20, "무릎 꺾임"), (1.40, "버팀"),
                                      (1.85, "검 치켜듦"), (2.10, "검 꽂음"), (2.45, "무릎 꿇음"), (2.70, "일어서려 함"), (3.00, "무너짐")), 2)
