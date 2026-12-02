"""Create the visual audit contact sheet from local originals and the safe render outputs."""

import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

work = Path(sys.argv[1])
dest = Path(sys.argv[2])
font = ImageFont.truetype(
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 17, index=1
)
labels = ["원본", "SmolVLM 복원", "SmolVLM 재배치", "Qwen2-VL 복원", "Qwen2-VL 재배치"]
names = ["hf244", "hf043", "gov_business_proof", "gov_business_registration"]
forms = [
    "자본재 등 도입물품명세",
    "비과세저축 변경신고",
    "사업자등록증명",
    "사업자등록 관련 서식",
]
w, h = 252, 334
sheet = Image.new("RGB", (5 * w, 4 * (h + 32) + 40), "white")
draw = ImageDraw.Draw(sheet)
for j, s in enumerate(labels):
    draw.text((j * w + 5, 4), s, font=font, fill="#184a53")
for i, (form, cap) in enumerate(zip(names, forms)):
    top = 40 + i * (h + 32)
    draw.text((5, top), form + "  " + cap, font=font, fill="#184a53")
    names2 = [form] + [
        f"{m}_{form}_{s}" for m in ("SmolVLM", "Qwen2") for s in ("faithful", "reorder")
    ]
    for j, name in enumerate(names2):
        im = Image.open(work / (name + ".png")).convert("RGB")
        im.thumbnail((w - 12, h - 5))
        left = j * w + 4
        sheet.paste(im, (left, top + 27))
        draw.rectangle(
            (left, top + 27, left + im.width, top + 27 + im.height), outline="#b6c4c6"
        )
sheet.save(dest)
