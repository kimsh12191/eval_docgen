"""Summarize M1 prediction changes. v1 is frozen, v2 is current."""
from collections import Counter
from pathlib import Path
import csv, statistics

root=Path('results/m1_study/current')
def report():
    with (root/'audit.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    assert all(r['m2_equal']==r['m3_equal']=='True' for r in rows)
    ids=[r['eid'] for r in rows if r['axis']=='A']
    assert len(ids)==len(set(ids))
    table=['# M1 비교 결과','', '각 셀은 이전 → 현재 순서다. 기대 하락·유지 건수에는 유보도 포함했다. check와 na는 제외했다. 방향 비교에서 review 점수가 있으면 확인된 결함 수를 사용했고, 점수가 없는 경우에만 유보로 집계했다.','',
           '|구간|축|하락 중 탐지|하락 중 유보|유지 중 오탐|유지 중 유보|',
           '|---|---|---:|---:|---:|---:|']
    for name,groups in [('기존 111',{'dev81','extra30'}),('개발 추가 45',{'challenge'}),('최종 확인 45',{'confirmation'}),('전체',set(r['group'] for r in rows))]:
        for k in 'AB':
            sub=[r for r in rows if r['group'] in groups and r['axis']==k]
            if not sub:continue
            def rate(t,p):
                items=[r for r in sub if r['truth']==t]
                return ' → '.join(str(sum(r[v]==p for r in items))+'/'+str(len(items)) for v in ['v1','v2'])
            table.append('|'+name+'|'+('필드' if k=='A' else '관계')+'|'+'|'.join(rate(t,p) for t,p in [('down','down'),('down','?'),('keep','down'),('keep','?')])+'|')
    n=sum(int(r['ocr']) for r in rows if r['axis']=='A')
    t=statistics.median(float(r['seconds']) for r in rows if r['axis']=='A')
    table+=['',f"검증한 {len(ids)}쌍은 M2·M3의 전체 판정 JSON이 모두 동일했다. OCR 관측 {n}회분을 두 방법에 공통 적용했다. 추론의 생성 모델 호출과 토큰은 각각 0이다. 관측 시간과 현 판정 시간을 합한 중앙값은 쌍당 {t:.2f}초다. 신규 관측과 저장 관측을 섞어 계산했으며 동시 작업 부하가 있어 속도 비교용은 아니다.",'',
            '## 남은 불일치와 하락 유보','', '|쌍|구간|축|조작|기대|판정|','|---|---|---|---|---|---|']
    for r in rows:
        if r['truth'] not in ['down','keep'] or r['v2']==r['truth'] or (r['truth']=='keep' and r['v2']=='?'):continue
        table.append('|[{eid}]({eid}.json)|{group}|{axis}|{mutation}|{truth}|{v2}|'.format(**r))
    (root/'SUMMARY.md').write_text('\n'.join(table)+'\n',encoding='utf8')
if __name__=='__main__':report()
