"""Only used to inspect previously scored examples, never during inference."""
from experiments.prepare import pages
from PIL import Image
from pathlib import Path
from PIL import ImageDraw
groups=[
[(302,(86,575,990,870)),(257,(92,527,650,745)),(311,(75,394,990,554)),(173,(106,690,1060,970)),(367,(106,626,1060,1240))],
[(268,(70,242,910,430)),(134,(170,235,755,417)),(276,(170,235,755,417)),(209,(105,369,1567,710)),(210,(105,369,1567,710)),(422,(97,505,1573,869)),(314,(97,505,1573,869))],
[(183,(60,287,988,1035)),(220,(46,245,1035,892)),(338,(88,330,1024,950))],
[(137,None),(291,None),(406,None)],[(341,'bottom'),(402,'bottom'),(427,'bottom')]]
for k,group in enumerate(groups):
    lines=[]
    for num,box in group:
        eid=f'E{num:04}'
        pair=[]
        for s in ['src','gen']:
            im=Image.open(pages(s,eid)[0]).convert('RGB')
            if box=='bottom':im=im.crop((0,int(im.height*.58),im.width,im.height))
            elif box:im=im.crop(box)
            im.thumbnail((480 if k!=3 else 330,427))
            pair.append(im)
        w=max(i.width for i in pair)
        row=Image.new('RGB',(2*w+5,max(i.height for i in pair)+16),'#c9dce5')
        ImageDraw.Draw(row).text((4,0),eid,fill='black')
        for j,i in enumerate(pair):row.paste(i,(j*(w+5),16))
        lines.append(row)
    canvas=Image.new('RGB',(max(i.width for i in lines),sum(i.height for i in lines)),'#f1f5f9')
    top=0
    for i in lines:canvas.paste(i,(0,top));top+=i.height
    canvas.save(Path('results/transfer')/f'review{k}.png')
