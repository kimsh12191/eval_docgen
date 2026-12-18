"""Offline review only. Generate side-by-side pixel evidence for baseline misses."""
from pathlib import Path
from PIL import Image
from experiments.prepare import pages
from PIL import ImageDraw
root=Path('results/m1_study')
root.mkdir(exist_ok=True)
sets=[
[(42,(411,181,806,276)),(187,(51,270,834,462)),(304,(51,272,898,628)),(418,(66,119,923,297)),(119,(60,362,920,529)),(372,(80,1021,594,1104)),(157,(73,230,601,504))],
[(7,(97,488,1580,838)),(30,(96,345,1562,702)),(80,(96,345,1562,702)),(36,(98,551,1092,1135))],
[(102,(86,246,891,510)),(133,(72,244,895,723)),(233,(72,244,895,723))],
[(4,None),(27,None),(315,None)]]
for n,items in enumerate(sets):
    lines=[]
    for num,box in items:
        eid=f'E{num:04}'
        pair=[]
        for s in ['src','gen']:
            im=Image.open(pages(s,eid)[0]).convert('RGB')
            if box:im=im.crop(box)
            im.thumbnail((545 if n!=3 else 369,560))
            pair.append(im)
        w=max(i.width for i in pair)
        row=Image.new('RGB',(2*w+5,max(i.height for i in pair)+16),'#c9dce5')
        ImageDraw.Draw(row).text((4,0),eid,fill='black')
        for j,i in enumerate(pair):row.paste(i,(j*(w+5),16))
        lines.append(row)
    canvas=Image.new('RGB',(max(i.width for i in lines),sum(i.height for i in lines)),'#f1f5f9')
    top=0
    for i in lines:canvas.paste(i,(0,top));top+=i.height
    canvas.save(root/f'cases{n}.png')
