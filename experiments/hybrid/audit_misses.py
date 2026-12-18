"""Review-only contact sheets from truth coordinates. Excluded from inference."""
import json
from html import escape
from PIL import Image,ImageDraw,ImageOps
from experiments.hybrid.bench_hybrid import base,source,D

def tile(e,side,areas):
    out=Image.new('RGB',(478,174),'#f2f4f6')
    if not areas:
        ImageDraw.Draw(out).text((12,12),'No annotated position',fill='black')
        return out
    page=areas[0][0]
    with Image.open(source(side,e)[page-1]) as raw:
        img=ImageOps.exif_transpose(raw).convert('RGB')
    w,h=img.size
    rects=[(round(x*w/1120),round(y*h/1584),round((x+u)*w/1120),round((y+v)*h/1584))
           for p,x,y,u,v in areas if p==page]
    draw=ImageDraw.Draw(img)
    for rect in rects:
        draw.rectangle(rect,outline='#1275ba' if side=='src' else '#dd3d22',width=2)
    x,y,u,v=[f(a) for f,a in zip((min,min,max,max),zip(*rects))]
    region=img.crop((max(0,x-142),max(0,y-80),min(w,u+142),min(h,v+80)))
    region.thumbnail(out.size)
    out.paste(region,((478-region.width)//2,(174-region.height)//2))
    return out

def run():
    target=base/'misses'
    target.mkdir(exist_ok=True)
    truth={r['id']:r for r in json.loads((D/'ground_truth/v3_v7.json').read_text(encoding='utf8'))['cases']}
    rows=[json.loads(l) for l in (base/'offline/audit.jsonl').read_text(encoding='utf8').splitlines()]
    html=['<meta charset=utf-8><title>v3 M1 기존 미탐</title><style>body{margin:auto;max-width:960px;font:16px/1.6 Malgun Gothic}h2{border-top:1px solid #aaa;padding-top:16px}a{color:#036967}img{width:100%}</style><h1>v3 기존 미탐과 유보</h1><p>파랑은 원본, 빨강은 생성본의 실험 주석입니다. 변경별 첫 표기 페이지를 보여줍니다. 축별 탐지와 후보 위치는 서로 다릅니다. 후보 위치는 원본 주석 중심이 후보 안에 있는지 검사한 결과입니다.</p>']
    index=[]
    n=0
    for r in sorted(rows,key=lambda row:row['eid']):
        missing=[i for i,z in enumerate(r['expected']) if z=='down' and r['baseline'][i]!='down']
        if not missing:continue
        e=r['eid']
        t=truth[e]
        index.append(f'<a href="#{e}">{e}</a>')
        html.append(f'<h2 id="{e}">{e} · {escape(t["form"])}</h2><a href="../offline/review.html#{e}">검토 요청과 대조</a>')
        for i in missing:
            a='AB'[i]
            status=('로컬에서 하락 탐지' if r['local'][i]=='down' else '변경 위치 후보' if a in r['located']
                    else '다른 위치 후보' if a in r['routed'] else '후보 없음')
            html.append(f'<p><b>{a} · {status}</b></p>')
            for c in t['changes']:
                if str(i) not in c['keys']:continue
                image=Image.new('RGB',(960,174),'white')
                for j,s in enumerate(('src','gen')):
                    image.paste(tile(e,s,c[s]),(j*482,0))
                n+=1
                image.save(target/f'{n}.png')
                html.append(f'<p>{escape(c["desc"])}</p><img loading="lazy" src="{n}.png">')
    html.insert(1,' '.join(index))
    (target/'index.html').write_text(''.join(html),encoding='utf8')
    print(len(index),n)

if __name__=='__main__':run()
