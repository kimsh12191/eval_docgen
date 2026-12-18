"""Generate audit rows and confusion matrices, retaining abstentions."""
import csv,json
from pathlib import Path
from collections import Counter
from experiments.bench import KEYS

def export(name,rows):
    with Path(name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def main():
    details=[]
    counts=[]
    for folder in ['dev81','extra30']:
        root=Path('results',folder)
        with (root/'results.csv').open(encoding='utf-8-sig') as f:
            rows=list(csv.DictReader(f))
        for r in rows:
            m=json.loads((root/(r['eid']+'.json')).read_text(encoding='utf8'))
            for k in KEYS:
                part=m[k[:2]][k[3]]
                truth=r[k+'_truth']
                pred=r[k]
                outcome=('excluded' if truth not in ('down','keep') else 'unknown' if pred=='?'
                         else ('TP' if pred=='down' else 'TN') if pred==truth
                         else 'FP' if pred=='down' else 'FN')
                details.append(dict(split=folder,eid=r['eid'],mutation=r['mutation'],axis=k,
                    expected=truth,detected=pred,outcome=outcome,old=r.get(k+'_old',''),
                    status=part['status'],defects=part['defects'],score=part['score'],
                    reviews=len(part['review']),trace=f"{folder}/{r['eid']}.json"))
    for split in ['dev81','extra30','all']:
        for k in KEYS:
            sub=[d for d in details if d['axis']==k and split in (d['split'],'all')]
            c=Counter(d['outcome'] for d in sub)
            down=sum(d['expected']=='down' for d in sub)
            keep=sum(d['expected']=='keep' for d in sub)
            counts.append(dict(split=split,axis=k,down=down,keep=keep,
                   **{f:c[f] for f in ['TP','FP','FN','TN','unknown','excluded']},
                   review=sum(d['status']=='review' for d in sub),
                   detected_per_down=round(c['TP']/down,4) if down else '',
                   fp_per_keep=round(c['FP']/keep,4) if keep else ''))
    export('results/audit.csv',details)
    export('results/confusion.csv',counts)
if __name__=='__main__':main()
