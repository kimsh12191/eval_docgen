from html import escape
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from common import EXP, dump


def main():
    selected = json.loads((EXP / 'selection/selected.json').read_text(encoding='utf-8'))
    cards = []
    panels = []
    font = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 16)
    for item in selected:
        links = ''.join(f'<a target="_blank" href="../{im}">{n+1}쪽</a> ' for n, im in enumerate(item['images']))
        cards.append(f'<article><h2>{escape(item["title"])}</h2><p>{escape(item["reason"])} · {item["pages"]}쪽</p><p>{links}</p><a href="../{item["images"][0]}"><img loading="lazy" src="../{item["images"][0]}"></a></article>')
        panel = Image.new('RGB', (310, 470), 'white')
        img = Image.open(EXP / item['images'][0]).convert('RGB')
        img.thumbnail((300, 410))
        panel.paste(img, ((310-img.width)//2, 45))
        ImageDraw.Draw(panel).text((6, 5), item['id'], font=font, fill='black')
        panels.append(panel)
    (EXP / 'preview').mkdir(exist_ok=True)
    html = '<!doctype html><meta charset="utf-8"><title>M2·M3 선정 서식</title><style>body{font:15px sans-serif;background:#f4f5f7;margin:30px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(350px,1fr));gap:20px}article{background:white;padding:18px}h2{font-size:17px}img{width:100%;max-height:650px;object-fit:contain}a{margin-right:10px}</style><h1>M2·M3 선정 서식 16종</h1><p>기존 10종 + 추가 6종. 합성값 문서. 사람 검수 완료를 의미하지 않음.</p><main>' + ''.join(cards) + '</main>'
    (EXP / 'preview/index.html').write_text(html, encoding='utf-8')
    for i in range(0, len(panels), 8):
        sheet = Image.new('RGB', (1240, 940), '#dddddd')
        for n, p in enumerate(panels[i:i+8]): sheet.paste(p, ((n%4)*310, (n//4)*470))
        sheet.save(EXP / f'preview/selection_{i//8+1}.jpg')


if __name__ == '__main__': main()
