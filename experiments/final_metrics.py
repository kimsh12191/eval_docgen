"""Build final paired counts from observed predictions; never materialize truth in inference."""
import csv,json,statistics
from collections import Counter
from pathlib import Path

root=Path('results/transfer')
def read(f):
    with f.open(encoding='utf-8-sig') as h:return list(csv.DictReader(h))
def table():
    last={x['eid'] for x in read(Path('results/m1_study/current/audit.csv')) if x['group']=='confirmation'}
    groups={s:read(root/s/'audit.csv') for s in ('final201','final92','stability40','v3','v3-extra')}
    inst={(x['eid'],x['axis']):x for x in read(root/'instances.csv')}
    if len(inst)!=666:raise RuntimeError('incomplete instance replay')
    all_rows=[]
    for g,rs in groups.items():
        for r in rs:
            if g.startswith('v3'):
                assert r['m2_m3_identical']=='True'
                prev,final=r['previous'],r['current']
            else:
                assert r['structural_regression_checked']=='True'
                step=inst[r['eid'],r['axis']]
                assert step['old']==r['current']
                prev,final=r['prev'],step['new']
            all_rows.append(dict(group=g,eid=r['eid'],axis=r['axis'],expected=r['truth'],previous=prev,final=final))
    assert len({(r['eid'],r['axis']) for r in all_rows})==866
    with (root/'final.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(all_rows[0]))
        w.writeheader()
        w.writerows(all_rows)
    lines=['# M1 최종 비교','','직전 그래프 버전 → 현재 구현. ?는 미측정이다. 분모는 각 세부 항목에 대해 down 또는 keep으로 표시된 수다. check와 na는 비교에서 제외한다. 최초 45쌍은 기존 201쌍에 포함된다.','','|표본|축|하락 탐지|하락 미측정|유지 오탐|유지 미측정|','|---|---|---:|---:|---:|---:|']
    for g,name in [('final201','기존 201'),('last','↳ 이전 확인군 45'),('final92','추가 92'),('stability40','보존 40'),('v3','v3 개발 64'),('v3-extra','v3 추가 36')]:
        for ax in 'AB':
            def report(t,p):
                subset=[z for z in all_rows if z['axis']==ax and (z['eid'] in last if g=='last' else z['group']==g) and z['expected']==t]
                if not subset:return '—'
                return ' → '.join(str(sum(z[k]==p for z in subset))+'/'+str(len(subset)) for k in ['previous','final'])
            lines.append('|'+name+'|'+ax+'|'+'|'.join(report(t,p) for t in ['down','keep'] for p in ['down','?'])+'|')
    lines+=['','## 남은 오류와 유보','', '|자료|쌍|축|기대|판정|','|---|---|---|---|---|']
    for r in all_rows:
        if r['expected'] not in ('down','keep') or r['final']==r['expected'] or (r['expected']=='keep' and r['final']=='?'):continue
        lines.append('|{group}|[{eid}]({group}/{eid}.m1.json)|{axis}|{expected}|{final}|'.format(**r))
    (root/'FINAL.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
if __name__=='__main__':table()
