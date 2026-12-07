from PIL import Image, ImageDraw, ImageFont
import os
D = r"D:/BossRaid_Arena/.superpowers/wolf3d/"; F = D + "more_frames/"
font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 20)
def sheet(out, rows, bg):
    img = Image.new("RGB", (420 * 5, 326 * len(rows)), (28, 26, 30)); d = ImageDraw.Draw(img)
    for r, (clip, label) in enumerate(rows):
        y = r * 326; d.text((8, y + 2), label, font=font, fill=(240, 232, 220))
        for i in range(5):
            f = Image.open(F + f"{clip}_{i}.png").convert("RGBA")
            cell = Image.new("RGBA", f.size, bg + (255,)); cell.alpha_composite(f)
            img.paste(cell.convert("RGB"), (i * 420, y + 26))
    img.save(D + out)
sheet("wolf_black_new_sheet.png", [("Wolf_Idle", "대기"), ("Wolf_Run", "달리기"), ("Wolf_Leap", "도약(월식의 포효 이동)"), ("Wolf_Sink", "그림자로 가라앉기"),
    ("Wolf_Emerge", "그림자에서 솟아 베기"), ("Wolf_Howl", "하울링"), ("Wolf_TakeSword", "검 뽑아 물기")], (150, 122, 110))
sheet("wolf_white_sheet.png", [("WhiteWolf_Idle", "대기"), ("WhiteWolf_Run", "달리기"), ("WhiteWolf_Windup", "돌진 예고"), ("WhiteWolf_Gallop", "돌진"),
    ("WhiteWolf_Skid", "돌진 끝"), ("WhiteWolf_Pounce", "덮치기"), ("WhiteWolf_Stagger", "기절")], (96, 80, 76))
print("ok")
