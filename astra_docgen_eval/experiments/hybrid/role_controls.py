"""Create controlled KIE tables, then run image-only OCR and inference."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from astra_eval.engine import evaluate
from astra_eval.m1.refinement import prepare
from astra_eval.core.vision import observe,OCR
import json
root=Path('results/hybrid/roles/controls')
def draw(name,rows):
    image=Image.new('RGB',(1240,670),'white')
    d=ImageDraw.Draw(image)
    font=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',28)
    for j,row in enumerate(rows):
        for i,text in enumerate(row):
            x=60+i*280
            y=65+j*88
            d.rectangle((x,y,x+280,y+88),fill='#c7d7df' if not j else 'white',outline='black',width=3)
            d.text((x+140,y+44),text,anchor='mm',font=font,fill='black')
    path=root/(name+'.png')
    image.save(path)
    return path

def run():
    root.mkdir(exist_ok=True,parents=True)
    base=[['구분','납부일자','청구금액','담당부서'],['접수','2021.03.11','987,650','관리팀'],
          ['출고','2021.04.23','340,000','총무팀'],['입금','2021.05.19','46,100','재무팀'],
          ['환불','2021.07.21','51,800','물류팀'],['정산','2021.09.30','49,100','회계팀']]
    def swap(rows,indices,columns=(1,2)):
        a,b=columns
        out=[row[:] for row in rows]
        for j in indices:out[j][a],out[j][b]=out[j][b],out[j][a]
        return out
    blank=[base[0]]+[[r[0],'','',r[3]] for r in base[1:]]
    rec=[row[:] for row in base]
    rec[1][1:3]=['2022.07.02','82,500']
    names=[row[:] for row in base]
    names[1][3],names[2][3]=names[2][3],names[1][3]
    result=[]
    o=OCR()
    try:
        for case,a,b,expected in [
          ('identical',base,base,'keep'),('newValues',base,rec,'keep'),
          ('swapValues',base,swap(base,[1]),'keep'),('swapText',base,names,'keep'),
          ('moveColumns',base,swap(base,range(len(base))),'keep'),
          ('swapHeaders',base,swap(base,[0]),'down'),
          ('blankColumns',blank,swap(blank,[0]),'review'),
          ('differentBody',base,swap(rec,[0]),'review')]:
            src=[observe(draw(case+'-src',a),1,o)]
            gen=[observe(draw(case+'-gen',b),1,o)]
            data=evaluate(src,gen)
            m=data['metrics']['M1']
            assert not data['issues']
            old,_=prepare(src,gen,m,roles=False)
            new,qs=prepare(src,gen,m)
            row=dict(case=case,expected=expected,prior=old['B']['defects'],current=new['B']['defects'],
                     status=new['B']['status'],questions=len(qs),checks=[c['binding']['decision'] for c in new.get('role_checks',[])])
            result.append(row)
            print(case,row['prior'],row['current'],row['checks'])
    finally:o.close()
    (root/'results.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':run()
