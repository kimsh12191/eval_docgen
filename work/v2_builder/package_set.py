from build import B,D,keys,types,labels,forms
import json,collections
from pathlib import Path
pairs=json.loads((B/'cases.json').read_text(encoding='utf8'))
sub=collections.defaultdict(list)
def put(id,*names):
 for name in names:sub[name].append(id)
for p in pairs:
 k=p['kind'];n=len(p['changes']);p['size']=size='경미' if n<=3 else '중간' if n<=8 else '복잡' if n<=15 else '심각'
 p['keys']=sorted(set(x for o in p['changes'] for x in o['keys']))
 # Component reactions are hypotheses, not detector labels.
 direct=[{0},{1},{2},{3},{4},{5},{6},{0,1,2,3,4},{0,1,2,6},{3,4,6},{0,1,2,3,4,6},set(range(7))][k]
 potential=[{1,3,4},{0,3,4},{4,5},{1},{1,3},set(),{5},{5},{3,4,5},{1,5},{5},set()][k]
 p['expected']=['down' if j in direct else 'check' if j in potential else 'keep' for j in range(7)]
 p['group']=group=['M1','M1','M1','M2','M2','M3','M3','M1 + M2','M1 + M3','M2 + M3','M1 + M2 + M3','M1 + M2 + M3'][k]
 put(p['id'],'all',keys[k],['minor','moderate','complex','severe'][['경미','중간','복잡','심각'].index(size)],'type_%02d'%(k+1),'page_'+str(p['pages']))
 if any(o['op']=='align' for o in p['changes']):put(p['id'],'column_align')
 if k<7:put(p['id'],group.lower())
 for key in p['keys']:put(p['id'],'related_'+keys[int(key)])
for i,l in enumerate(forms):
 z=next(p for p in pairs if p['form']==l[0].split('|')[0] and p['kind']==i%12)
 put(z['id'],'smoke')
(D/'subsets').mkdir(exist_ok=True)
for name,ids in sub.items():
 (D/'subsets'/f'{name}.txt').write_text(''.join(i+'\n' for i in sorted(ids)),encoding='utf8',newline='\n')
template=(B/'view.html').read_text(encoding='utf8')
data=json.dumps(dict(cases=pairs,labels=labels,types=types),ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')
(D/'comparison.html').write_text(template.replace('__DATA__',data),encoding='utf8',newline='\n')
print('cases',len(pairs),'edits',sum(len(p['changes']) for p in pairs),len(sub))
print({k:len(v) for k,v in sub.items() if not k.startswith('type')})

