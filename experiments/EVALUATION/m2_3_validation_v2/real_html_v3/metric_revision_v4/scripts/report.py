"""Render the final report from the saved independent image scores."""
from pathlib import Path
import json
import os
from html import escape

ROOT = Path(__file__).resolve().parents[1]
FORMS = dict(health_insurance_qualification='건강보험 자격득실확인서', family_relation_certificate='가족관계증명서', building_register='건축물대장', corporate_registry='법인 등기사항증명서', hana_official_058='하나 058', hana_official_001='하나 001')
GROUPS = [
    ('값 변경', ['values'], '유지', '유지'),
    ('셀 병합', ['merge_columns', 'merge_rows'], '하락', '대체로 유지'),
    ('행·열 제거', ['delete_rows', 'delete_columns'], '하락', '표 외곽 유지 시 대체로 유지'),
    ('표 이동', ['move_table'], '유지', '하락'),
    ('표·구획 자리 교환', ['swap_tables'], '유지', '하락'),
    ('안내문·등기소 정보 교환', ['swap_body_contents'], '유지', '역할 위치 변화로 하락'),
]

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def score(value):
    return '미측정' if value is None else f'{value:.3f}'

def render(destination, cases, ladder):
    def figure(path, caption):
        assert path.is_file(), path
        url = escape(os.path.relpath(path, destination.parent).replace(os.sep, '/'))
        return f'<figure><figcaption>{caption}</figcaption><a href="{url}"><img loading="lazy" alt="{caption}" src="{url}"></a></figure>'
    def picture(row, crop=False):
        if crop:
            source = read(ROOT.parent/'results/independent'/f"{row['id']}.json")
            paths = [ROOT.parent/'blind/m2'/source['m2_'+s]/'page_1.png' for s in ('reference','candidate')]
            if not all(p.exists() for p in paths):
                crop = False
        if not crop:
            paths = [ROOT.parent/row[s+'_images'][0] for s in ('reference','candidate')]
        return '<div class="pair">'+figure(paths[0],'원본')+figure(paths[1],'변형')+'</div>'
    by_id = {r['id']:r for r in cases}
    parts = ['''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>M2·M3는 어떤 변화에 반응하는가?</title><style>
    *{box-sizing:border-box}body{margin:0;color:#172b3b;font:16px/1.6 "Malgun Gothic",sans-serif}main{max-width:1040px;margin:auto;padding:32px 20px 60px}h1,h2,h3{line-height:1.35;text-wrap:balance}h1{font-size:clamp(25px,4vw,36px)}h2{margin:40px 0 8px;font-size:23px}p{margin:8px 0 15px}table{border-collapse:collapse;width:100%;margin:12px 0}th,td{text-align:left;padding:8px;border-bottom:1px solid #d6dfe3}th{background:#edf3f4}.pair,.strip{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.strip{grid-template-columns:repeat(3,minmax(0,1fr))}figure{margin:0}figcaption,small{font-size:14px;color:#425b68}img{width:100%;display:block;border:1px solid #dae1e3;margin:5px 0 12px}article{padding:14px 0;border-bottom:1px solid #cdd6dd}summary{cursor:pointer;padding:9px 0;color:#245775}.observed{color:#005c52;font-weight:bold}details{margin:12px 0}a{color:#236480}@media(max-width:620px){.strip,.pair{grid-template-columns:1fr}main{padding:15px}th,td{padding:5px;font-size:13px}}</style><main>
    <h1>M2·M3는 어떤 변화에 반응하는가?</h1><p><b>M2</b>는 표 내부의 셀 구조를, <b>M3</b>는 페이지에서 각 블록이 놓인 위치를 비교한다. 1은 원본과 일치한다. 아래 점수는 실제 이미지를 독립적으로 읽어 계산했다.</p>''']
    parts.append("""<h2>표 1. 실제 서식 17쌍에서 기대한 방향과 관측한 점수</h2>
    <p>각 행은 같은 조작을 한 서식 쌍을 묶었다. 기대는 편집 전에 알 수 있는 변화 방향이고, 실제 값은 문서 쌍별 점수의 범위다. M2는 셀 구조 점수, M3는 문서 전체 점수다.</p>
    <table><thead><tr><th>조작 (쌍)</th><th>M2 기대 → 관측</th><th>M3 기대 → 관측</th><th>M3 산출</th></tr></thead><tbody>""")
    for label,groups,m2_expect,m3_expect in GROUPS:
        subset=[x for x in cases if x['group'] in groups]
        def interval(values):
            if not values:
                return '미측정'
            low,high=min(values),max(values)
            return score(low) if low==high else f'{score(low)}–{score(high)}'
        local=[x['new_m2']['structure_score'] for x in subset]
        global_scores=[x['new_m3']['score'] for x in subset if x['new_m3']['score'] is not None]
        parts.append(f'<tr><td>{label} ({len(subset)})</td><td>{m2_expect} → {interval(local)}</td><td>{m3_expect} → {interval(global_scores)}</td><td>{len(global_scores)}/{len(subset)}</td></tr>')
    parts.append("""</tbody></table>
    <p><b>M2.</b> 셀 구조를 유지한 9쌍은 모두 1.000이었다. 셀을 병합하거나 행·열을 제거한 8쌍은 모두 하락했다(0.571–0.962). 이 표본에서는 변경 유무를 구별했다. 한 쌍 병합에도 0.962가 남으므로 점수만으로 완전 일치를 판정하기는 어렵다.</p>
    <p><b>M3.</b> 문서 전체 점수는 4/17쌍에서 산출됐다. 값만 바꾼 2쌍과 표만 이동한 2쌍은 모두 미측정이었다. 따라서 이 두 조건에서 문서 점수의 불변성과 민감도는 확인할 수 없다.</p>""")
    merge=by_id['corporate_registry__merge_rows']
    blocks=merge['new_m3']['pages'][0]['blocks']
    matched=[b for b in blocks if b['status']=='matched']
    mean=sum(b['score'] for b in matched)/len(matched)
    parts.append(f'<article><h2>그림 1. 표 외곽을 유지하고 내부 셀만 병합한 경우</h2><p>법인 등기사항증명서 · 기대 M2 하락, M3 유지</p>{picture(merge,True)}<p><b>M2 {score(merge["new_m2"]["structure_score"])}.</b> 셀 경계가 사라진 표에서 구조 점수가 내려갔다.</p><p><b>M3 {score(merge["new_m3"]["score"])}.</b> 대응된 {len(matched)}개 블록의 평균 위치 IoU는 {score(mean)}였다. 나머지 {len(blocks)-len(matched)}개 항목은 대응되지 않아 0점이었다. 같은 주식 표도 한쪽 판독에만 변경연월일·등기연월일이 역할명에 들어가 누락과 추가로 집계됐다. 이 사례에서 문서 점수는 배치 보존을 낮게 평가했다.</p><details><summary>M3가 읽은 원본·변형 전체 페이지</summary>{picture(merge)}</details></article>')
    parts.append(f'<p><b>왜 0.897인가?</b> 원본 15셀에서 두 셀을 합치면 후보는 14셀이고, 그대로 대응된 셀은 13개다. M2 = 2 × 13 ÷ (15 + 14) = 0.897이다. 같은 한 쌍 병합도 40셀 표에서는 2 × 38 ÷ (40 + 39) = 0.962다.</p><p><b>전체 배치는 얼마나 유사한가?</b> 동일 판독에서 블록 종류별 점유 면적의 IoU는 {score(merge["old_m3_on_new_reads"]["score"])}였다. 역할명을 대응시킨 M3에서는 대응되지 않은 항목도 동일 가중으로 평균해 0.535를 냈다.</p>')
    swap=by_id['building_register__swap_major_tables']
    parts.append(f'<article><h2>그림 2. 셀 구조를 유지하고 두 표의 자리를 바꾼 경우</h2><p>건축물대장 · 기대 M2 유지, M3 하락</p>{picture(swap)}<p><b>M2 1.000 · M3 0.295.</b> 왼쪽의 전유부분과 공용부분 순서가 뒤집혔다. 해당 블록의 위치 IoU는 각각 0.000과 0.125로, 두 표의 이동을 검출했다. 전체 17개 비교 항목 중 9개는 대응되지 않았으므로 0.295에는 판독 차이도 포함된다.</p></article>')
    parts.append('<h2>그림 3. 병합·분할 강도에 따른 M2의 반응</h2><p>건강보험 표에서 1곳, 3곳, 6곳을 바꿨다. 각 이미지 위 점수는 원본과 변형의 독립 판독을 조합한 여섯 점수의 평균이다.</p>')
    for op,label in [('merge_horizontal','가로 병합'),('split_further_horizontal','추가 분할')]:
        rows=sorted((r for r in ladder if r['document']=='health_insurance_qualification' and r['operation']==op), key=lambda r:r['severity_k'])
        parts.append(f'<h3>{label}</h3><div class="strip">')
        for row in rows:
            value=score(row['assays']['structure_score']['scores']['mean'])
            parts.append(figure(ROOT.parent/'m2_sensitivity'/row['candidate_image'],f"{label} {row['severity_k']}곳 · M2 {value}"))
        parts.append('</div>')
    parts.append('<p>별도 강도 실험 25조건 모두에서 M2 구조 변화가 같은 이미지의 관측 반복 차이보다 컸다. 후보 이미지 판독 50회 중 정답 격자와 일치한 것은 47회였다. 변화의 검출과 정확한 구조 판독은 구별된다.</p><h2>적용 범위</h2><p>이번 실제 서식에서 M2는 셀 구조의 유지와 변화를 구별했다. 선 위치만 달라지는 정렬 오류는 별도의 경계 위치 검사가 필요하다. M3는 식별된 블록의 이동을 확인하는 데 쓸 수 있었지만, 전체 문서 배치 점수는 역할 대응과 측정 누락의 영향을 크게 받았다. 이 결과는 지표 개발에 사용한 서식에서 얻었다.</p><details><summary>부록 · 17쌍의 개별 점수와 원본·변형 이미지</summary>')
    for label,groups,m2,m3 in GROUPS:
        parts.append(f'<h3>{label}</h3><small>기대 M2 {m2} · M3 {m3}</small>')
        for row in cases:
            if row['group'] in groups:
                parts.append(f'<details><summary>{FORMS[row["form"]]} · {label}　 M2 {score(row["new_m2"]["structure_score"])}　 M3 {score(row["new_m3"]["score"])}</summary>{picture(row)}</details>')
    edge = ROOT.parent.parent/'edge_validation'
    if (edge/'results.json').exists():
        link = os.path.relpath(edge/'report.html', destination.parent).replace(os.sep,'/')
        labels={'copy':'원본처럼 재현','align':'일직선으로 맞춤','reverse':'어긋남 방향 반전','split':'원래 경계 유지 + 다른 셀 분할'}
        section=['<h2>표 2. 경계선을 움직이면 어떤 점수가 변하는가?</h2><p>실제 건축물대장 서식에서 아래 행의 경계를 위 행보다 4px 오른쪽에 둔 통제 원본을 사용했다. 지정한 두 선 사이의 상대 위치가 원본과 얼마나 달라졌는지 렌더 이미지에서 측정했다.</p><table><thead><tr><th>변형</th><th>아랫선 위치</th><th>M2 구조</th><th>정렬 오차</th></tr></thead><tbody>']
        for row in read(edge/'results.json')['rows']:
            section.append(f'<tr><td>{labels[row["case"]]}</td><td>{row["offset_px"]:+g}px</td><td>{score(row["structure_score"])}</td><td>{row["error_reference_px"]:g}px</td></tr>')
        section.extend(['</tbody></table><div class="pair">',figure(edge/'source.png','원본 · 아래 행 경계 +4px'),figure(edge/'align.png','변형 · 위아래 경계를 일직선으로 맞춤'),f'</div><p>선만 이동한 두 후보는 셀 구조가 유지되어 M2 구조 점수가 1.000이었다. 정렬 오차는 각각 4px와 8px였다. 네 후보의 문서 전체 M3는 측정하지 않았다. <a href="{link}">네 후보 이미지 보기</a></p>'])
        position=next(i for i,text in enumerate(parts) if '<h2>적용 범위' in text)
        parts.insert(position,''.join(section))
        parts.append(f'<p><a href="{link}">표 경계 재현 4사례와 M3 블록별 결과 보기</a></p>')
    parts.append('</details></main></html>')
    destination.write_text('\n'.join(parts),encoding='utf-8')

if __name__ == '__main__':
    cases = read(ROOT/'results/main_cases.json')['rows']
    ladder = read(ROOT/'results/m2_sensitivity.json')['rows']
    for path in (ROOT/'report.html',ROOT.parent.parent/'report.html'):
        render(path,cases,ladder)

