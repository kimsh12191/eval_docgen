"""Image-only tests of record identity, transport, format changes and ambiguity."""
from pathlib import Path
from PIL import Image,ImageFont,ImageDraw
from astra_eval.core.vision import OCR,observe
from astra_eval.m1.records.comparison import compare
from astra_eval.engine import evaluate
from astra_eval.m1.refinement import prepare
import json

root=Path('results/hybrid/owners/controls')
def draw(path,rows,card=False):
    im=Image.new('RGB',(1170,780),'white')
    f=ImageFont.truetype('C:/Windows/Fonts/malgun.ttf',32)
    d=ImageDraw.Draw(im)
    def cell(x,y,w,h,text,key):
        d.rectangle((x,y,x+w,y+h),fill='#d4e4e8' if key else 'white',outline='black',width=3)
        d.text((x+w/2,y+h/2),text,font=f,fill='#101820',anchor='mm')
    if not card:
        for i,row in enumerate([('성명','고객번호','구분')]+rows):
            for j,v in enumerate(row):cell(60+350*j,90+i*95,350,95,v,i==0)
    else:
        for i,row in enumerate(rows):
            for j,v in enumerate(['성명',row[0],'고객번호',row[1]]):
                cell(60+260*j,80+i*145,260,90,v,j%2==0)
    im.save(path)
    return path

def run():
    root.mkdir(exist_ok=True,parents=True)
    base=[('김민수','81234567','가'),('박서연','65320984','나'),('이정훈','42516083','다'),('최영수','33527846','라')]
    def exchange(rows,idx):
        return [(r[0],rows[j][1],r[2]) for r,j in zip(rows,idx)]
    duplicate=[(base[0][0],base[1][1],'나') if i==1 else r for i,r in enumerate(base)]
    swapped=exchange(base,[1,0,2,3])
    cases=[
        ('equal',base,base,False,False,'keep'),
        ('reorder',base,base[::-1],False,False,'keep'),
        ('new_number',base,[('김민수','12345678','가')]+base[1:],False,False,'keep'),
        ('remove_record',base,base[1:],False,False,'keep'),
        ('pair_exchange',base,swapped,False,False,'down'),
        ('cycle',base,exchange(base,[1,2,0,3]),False,False,'down'),
        ('exchange_reorder',base,swapped[::-1],False,False,'down'),
        ('same_names',duplicate,exchange(duplicate,[1,0,2,3]),False,False,'unknown'),
        ('to_cards',base,base[::-1],False,True,'keep'),
        ('to_cards_exchange',base,swapped,False,True,'down'),
        ('card_reorder',base,base[::-1],True,True,'keep'),
        ('card_exchange',base,swapped,True,True,'down')]
    engine=OCR()
    results=[]
    try:
        for name,first,last,a,b,expected in cases:
            src=[observe(draw(root/(name+'-src.png'),first,a),1,engine)]
            gen=[observe(draw(root/(name+'-gen.png'),last,b),1,engine)]
            data=evaluate(src,gen)
            prev,_=prepare(src,gen,data['metrics']['M1'],owners=False)
            current,_=prepare(src,gen,data['metrics']['M1'])
            events,traces=compare(src,gen)
            entry=dict(case=name,expected=expected,ocr_issues=data['issues'],
                       prior=prev['B']['defects'],current=current['B']['defects'],
                       ownership=[e['reason'] for e in events],traces=traces)
            results.append(entry)
            print(name,expected,entry['prior'],entry['current'],entry['ownership'],[t.get('unique_owners') for t in traces])
    finally:engine.close()
    (root/'results.json').write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':run()
