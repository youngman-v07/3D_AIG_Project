"""HUD용 룬석 텍스처 생성기.

골렘 바위 텍스처를 잘라 깎인 돌 테두리, 새겨진 룬 홈, 청록 발광을 얹는다.
AI 이미지 생성 키 없이 프로젝트 안의 텍스처만으로 같은 결과를 다시 만들 수 있게 스크립트로 남긴다.

실행: python Tools/UI/make_rune_hud.py   (PIL만 필요)
출력: Assets/_Project/Art/UI/UI_RuneFrame.png, UI_BarFill.png, UI_BarSlot.png, UI_RuneGem.png
"""
import os
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ROCK = os.path.join(ROOT, "Assets/_Project/Art/Textures/T_GolemRock_Albedo.png")
OUT = os.path.join(ROOT, "Assets/_Project/Art/UI")

# 9-slice 테두리 두께(px). Unity 임포트 설정의 sprite border와 같아야 한다.
FRAME_W, FRAME_H = 1024, 96
CAP, EDGE = 72, 18
GLOW = (90, 235, 255)


def stone(size, offset=(0, 0), darken=0.55):
    rock = Image.open(ROCK).convert("RGB")
    w, h = size
    crop = rock.crop((offset[0], offset[1], offset[0] + w, offset[1] + h)) if w <= rock.width and h <= rock.height \
        else rock.resize((max(w, rock.width), max(h, rock.height))).crop((0, 0, w, h))
    # 바위 원색은 흰 반점이 많아 HUD에서 지저분해 보여서, 살짝 흐리고 대비를 낮춘 뒤 어둡게 눌러 바가 먼저 읽히게 한다.
    crop = crop.filter(ImageFilter.GaussianBlur(1.2))
    crop = ImageEnhance.Color(crop).enhance(0.35)
    crop = ImageEnhance.Contrast(crop).enhance(0.8)
    crop = ImageEnhance.Brightness(crop).enhance(darken)
    # 청동빛이 도는 오래된 돌 색으로 물들인다.
    return ImageChops.multiply(crop, Image.new("RGB", crop.size, (255, 232, 200)))


def frame_mask():
    mask = Image.new("L", (FRAME_W, FRAME_H), 0)
    d = ImageDraw.Draw(mask)
    mid = FRAME_H // 2
    tip = 26
    # 양 끝을 뾰족하게 깎아 비석/석판 느낌을 준다.
    d.polygon([(0, mid), (tip, 0), (FRAME_W - tip, 0), (FRAME_W, mid), (FRAME_W - tip, FRAME_H), (tip, FRAME_H)], fill=255)
    # 가운데는 바가 보이도록 비운다.
    d.rectangle([CAP, EDGE, FRAME_W - CAP - 1, FRAME_H - EDGE - 1], fill=0)
    return mask


def bevel(mask, depth=5):
    # 마스크 가장자리에서 안쪽으로 들어갈수록 밝기가 바뀌는 경사를, 빛이 왼쪽 위에서 온다고 보고 만든다.
    blurred = mask.filter(ImageFilter.GaussianBlur(depth))
    light = ImageChops.offset(blurred, -2, -2)
    shade = ImageChops.offset(blurred, 2, 2)
    return ImageChops.subtract(light, shade, scale=1.0, offset=128)


def rune_diamond(draw, cx, cy, r, width, fill):
    draw.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], outline=fill, width=width)


def make_frame():
    base = stone((FRAME_W, FRAME_H), offset=(0, 300), darken=0.75).convert("RGBA")
    mask = frame_mask()

    # 경사면: 빛이 위에서 온다고 보고, 마스크 경계 중 위를 향한 면은 밝게, 아래를 향한 면은 어둡게 칠한다.
    up = ImageChops.subtract(mask, ImageChops.offset(mask, 0, 3)).filter(ImageFilter.GaussianBlur(1))
    down = ImageChops.subtract(mask, ImageChops.offset(mask, 0, -3)).filter(ImageFilter.GaussianBlur(1))
    frame = Image.composite(Image.new("RGBA", base.size, (200, 185, 160, 255)), base, up.point(lambda v: int(v * 0.7)))
    frame = Image.composite(Image.new("RGBA", base.size, (15, 12, 10, 255)), frame, down.point(lambda v: int(v * 0.8)))

    # 안쪽 가장자리 홈: 바가 돌 속에 박혀 보이게 하는 어두운 선.
    groove = Image.new("L", (FRAME_W, FRAME_H), 0)
    gd = ImageDraw.Draw(groove)
    gd.rectangle([CAP - 3, EDGE - 3, FRAME_W - CAP + 2, FRAME_H - EDGE + 2], outline=255, width=3)
    groove = groove.filter(ImageFilter.GaussianBlur(1.2))
    frame = Image.composite(Image.new("RGBA", frame.size, (12, 12, 14, 255)), frame, groove)

    # 바깥 테두리 어두운 선.
    outer = ImageChops.subtract(mask, mask.filter(ImageFilter.MinFilter(5)))
    frame = Image.composite(Image.new("RGBA", frame.size, (20, 18, 18, 255)), frame, outer.filter(ImageFilter.GaussianBlur(0.8)))

    # 양 끝 룬: 새긴 홈(어두움) + 그 안의 청록 발광.
    carve = Image.new("L", frame.size, 0)
    glow = Image.new("L", frame.size, 0)
    cd, gld = ImageDraw.Draw(carve), ImageDraw.Draw(glow)
    for cx in (CAP // 2 + 6, FRAME_W - CAP // 2 - 6):
        cy = FRAME_H // 2
        rune_diamond(cd, cx, cy, 20, 6, 255)
        rune_diamond(gld, cx, cy, 20, 2, 255)
        # 갈래 룬(ᛉ 모양): 세로 획 하나에 위로 벌어지는 두 가지.
        for draw, width in ((cd, 5), (gld, 2)):
            draw.line([(cx, cy - 9), (cx, cy + 10)], fill=255, width=width)
            draw.line([(cx, cy), (cx - 7, cy - 8)], fill=255, width=width)
            draw.line([(cx, cy), (cx + 7, cy - 8)], fill=255, width=width)
    frame = Image.composite(Image.new("RGBA", frame.size, (8, 8, 10, 255)), frame, carve.filter(ImageFilter.GaussianBlur(0.8)))
    halo = glow.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * 0.8))
    frame = Image.composite(Image.new("RGBA", frame.size, GLOW + (255,)), frame, halo)
    frame = Image.composite(Image.new("RGBA", frame.size, (170, 245, 255, 255)), frame, glow.point(lambda v: int(v * 0.85)))

    frame.putalpha(mask)
    frame.save(os.path.join(OUT, "UI_RuneFrame.png"))


def make_fill():
    w, h = 256, 32
    # 위가 밝고 아래가 어두운 둥근 막대. 색은 Image.color로 입히므로 흰색 계열로 만든다.
    grad = Image.linear_gradient("L").resize((w, h)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    grad = grad.point(lambda v: int(150 + v * 105 / 255))
    tex = ImageOps.grayscale(stone((w, h), offset=(600, 100), darken=1.0))
    tex = ImageOps.autocontrast(tex).point(lambda v: int(215 + v * 40 / 255))
    fill = ImageChops.multiply(grad, tex)
    d = ImageDraw.Draw(fill)
    d.line([(0, 2), (w, 2)], fill=255, width=2)
    d.line([(0, h - 2), (w, h - 2)], fill=110, width=2)
    Image.merge("RGBA", (fill, fill, fill, Image.new("L", (w, h), 255))).save(os.path.join(OUT, "UI_BarFill.png"))


def make_slot():
    w, h = 256, 32
    slot = stone((w, h), offset=(200, 700), darken=0.22).convert("RGBA")
    shadow = Image.linear_gradient("L").resize((w, h)).point(lambda v: int(max(0, 140 - v * 1.4)))
    slot = Image.composite(Image.new("RGBA", (w, h), (0, 0, 0, 255)), slot, shadow)
    slot.putalpha(235)
    slot.save(os.path.join(OUT, "UI_BarSlot.png"))


def make_gem():
    s = 64
    gem = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    halo = Image.new("L", (s, s), 0)
    ImageDraw.Draw(halo).polygon([(32, 4), (60, 32), (32, 60), (4, 32)], fill=170)
    halo = halo.filter(ImageFilter.GaussianBlur(5))
    gem.putalpha(halo)
    d = ImageDraw.Draw(gem)
    # 깎인 보석 면: 왼쪽 위가 밝고 오른쪽 아래가 어둡다. 색은 Image.color로 입힌다.
    d.polygon([(32, 12), (52, 32), (32, 52), (12, 32)], fill=(200, 200, 200, 255))
    d.polygon([(32, 12), (32, 32), (12, 32)], fill=(255, 255, 255, 255))
    d.polygon([(32, 12), (52, 32), (32, 32)], fill=(225, 225, 225, 255))
    d.polygon([(32, 52), (52, 32), (32, 32)], fill=(150, 150, 150, 255))
    d.polygon([(32, 12), (52, 32), (32, 52), (12, 32)], outline=(40, 40, 40, 255), width=2)
    gem.save(os.path.join(OUT, "UI_RuneGem.png"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    make_frame()
    make_fill()
    make_slot()
    make_gem()
    print("done")
