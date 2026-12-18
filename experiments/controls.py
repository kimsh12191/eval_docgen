"""Generate independent rendered interventions. No generated metadata enters evaluate()."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import time,csv,json
from astra_eval.engine import evaluate,public
from astra_eval.core.vision import observe,OCR

OUT=Path('results/controlled')
def render(name,semantic=0,local=0,move=0,owner=False,values=False,different=False):
    img=Image.new('RGB',(1200,1780),'white')
    d=ImageDraw.Draw(img)
    font=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',32)
    def text(x,y,s):d.text((x,y),s,fill='black',font=font,anchor='mm')
    def line(x,y,u,v):d.line((x,y,u,v),fill='black',width=3)
    groups=[['신청인','사업자번호','주민등록번호','전화번호'],['대리인','예금주','계좌번호','은행명'],['계약자','직급명','담당부서','직원번호']]
    if different:
        groups=[['공급자','단가','수량','금액'],['판매자','할인율','납부기한','품명']]
    keys=['납부기한','매출금액','신청일자']
    for i,g in enumerate(groups):
        y=80+530*i+(265 if i<move else 0)
        x=90 if not different else 275
        if different:y=400+i*380
        width=340 if not different else 215
        for k in (0,80,160,240):line(x,y+k,x+3*width,y+k)
        for k in range(4):line(x+k*width,y+(80 if k in (1,2) else 0),x+k*width,y+240)
        text(x+width*1.5,y+40,'보호자' if owner and not i else g[0])
        for j,key in enumerate(g[1:]):
            text(x+width*(j+.5),y+120,keys[j] if i==0 and j<semantic else key)
            if values:text(x+width*(j+.5),y+200,str(1001+j))
            if i==0 and j<local:line(x+width*(j+.5),y+160,x+width*(j+.5),y+240)
    img.save(OUT/(name+'.png'))

def main():
    OUT.mkdir(exist_ok=True)
    render('base')
    params={'same':{},'value':dict(values=True),'owner':dict(owner=True),'unrelated':dict(different=True),
            'combined':dict(semantic=1,local=2,move=1)}
    for k in ('semantic','local','move'):
        for n in range(1,4):params[k+str(n)]={k:n}
    engine=OCR()
    rows=[]
    for name,args in params.items():
        render(name,**args)
    Image.new('RGB',(1200,1780),'white').save(OUT/'blank.png')
    for name in list(params)+['blank','repeat']:
        pair=['base','combined' if name=='repeat' else name]
        start=time.perf_counter()
        a,b=[[observe(OUT/(f+'.png'),1,engine)] for f in pair]
        result=public(evaluate(a,b))
        m=result['metrics']
        (OUT/(name+'.json')).write_text(json.dumps(m,ensure_ascii=False),encoding='utf8')
        row=dict(case=name,seconds=round(time.perf_counter()-start,3))
        for k,v in m.items():
            row[k]=v['score']
            row[k+'_status']=v['status']
            for part in 'AB':row[k+part]=v[part]['defects'] if v[part]['score'] is not None else '?'
        rows.append(row)
        print(name,*[str(row[k]) for k in ('M1A','M1B','M2A','M2B','M3A','M3B')],flush=True)
    engine.close()
    with (OUT/'results.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

if __name__=='__main__':main()
