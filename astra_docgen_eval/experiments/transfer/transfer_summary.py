"""Research only. Report paired outcomes including abstentions and route load."""
from pathlib import Path
import csv,json,statistics

root=Path('results/transfer')
def read(path):
    with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def main():
    from experiments.prepare import cases
    labels={r['eid']:r['mutation'] for r in cases()}
    groups={g:read(root/g/'audit.csv') for g in ['final201','final92','stability40']}
    sets=[{r['eid'] for r in rs} for rs in groups.values()]
    assert len(set.union(*sets))==sum(map(len,sets))==333
    assert all(r['structural_regression_checked']=='True' for rs in groups.values() for r in rs)
    last={r['eid'] for r in read(Path('results/m1_study/current/audit.csv')) if r['group']=='confirmation'}
    unseen={i for i,v in json.loads((root/'split.json').read_text()).items() if v=='new_form'}
    rows=['# 로컬 M1 비교','',
          '각 수치는 직전 그래프 버전 → 새 버전이다. 하락·유지 기대 분모에 미측정도 포함한다. review 상태이면서 수치가 있으면 확인한 결함에 따라 분류한다. check는 제외한다. 두 부분집합은 총계에 다시 더하지 않는다.','',
          '|표본|축|하락 탐지|하락 유보|유지 오탐|유지 유보|',
          '|---|---|---:|---:|---:|---:|']
    tables=[('기존 201',groups['final201']),('↳ 마지막 45',[r for r in groups['final201'] if r['eid'] in last]),
            ('92 최초 실험',read(root/'reserve/audit.csv')),('92 수정 후',groups['final92']),
            ('↳ 새로운 서식 코드 14',[r for r in groups['final92'] if r['eid'] in unseen]),
            ('보존 40',groups['stability40'])]
    for label,subset in tables:
        for k in 'AB':
            def rate(t,p):
                a=[r for r in subset if r['axis']==k and r['truth']==t]
                if not a:return '—'
                return ' → '.join(str(sum(r[v]==p for r in a))+'/'+str(len(a)) for v in ['prev','current'])
            rows.append('|'+label+'|'+k+'|'+'|'.join(rate(t,p) for t in ['down','keep'] for p in ['down','?'])+'|')
    rows+=['','## 선택적 모델 검토의 예상 범위','',
           '실제 모델 호출은 없다. 이 표는 대응률이 45% 미만인 경우와 그래프 유보·판독 검토를 모두 포함하는 경우를 비교한다. 미탐 포착은 모델이 읽어볼 후보에 들어갔다는 뜻이며 정답을 맞힌 수가 아니다.','',
           '|표본|낮은 대응률 쌍|포함된 하락 미탐|전체 검토 후보 쌍|포함된 하락 미탐|',
           '|---|---:|---:|---:|---:|']
    for group,sub in groups.items():
        low=set()
        broad=set()
        for e in {r['eid'] for r in sub}:
            m=json.loads((root/group/(e+'.m1.json')).read_text(encoding='utf8'))
            if m['status']!='measured':broad.add(e)
            n,a,b=m.get('transport',{}).get('support',[0,0,0])
            if max(a,b)>=8 and n/max(a,b)<.45:low.add(e)
        missed=[r['eid'] for r in sub if r['truth']=='down' and r['current']!='down']
        row=[group]
        for match in [low,broad|low]:
            row.extend([str(len(match)),str(sum(e in match for e in missed))+'/'+str(len(missed)) if missed else '—'])
        rows.append('|'+'|'.join(row)+'|')
    rows+=['','## 남은 미탐과 오탐','', '|문서|축|조작|기대|판정|','|---|---|---|---|---|']
    for group,sub in groups.items():
        for r in sub:
            if r['truth'] not in ('keep','down') or r['current']==r['truth'] or (r['truth']=='keep' and r['current']=='?'):continue
            rows.append(('|[{eid}]('+group+'/{eid}.m1.json)|{axis}|{mutation}|{truth}|{current}|').format(mutation=labels[r['eid']],**r))
    (root/'SUMMARY.md').write_text('\n'.join(rows)+'\n',encoding='utf8')

if __name__=='__main__':main()
