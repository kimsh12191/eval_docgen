"""Build reviewable Markdown and side-by-side HTML from preserved artifacts."""
from html import escape
import json
from collections import defaultdict
from common import EXP, dump


def load(name): return json.loads((EXP/name).read_text(encoding='utf-8-sig'))


def main():
    a = load('results/layer_a_summary.json')
    cv = load('results/opencv_summary.json')
    selected = load('selection/selected.json')
    verification = load('results/artifact_verification.json')
    natural = [json.loads(x) for x in (EXP/'natural_manifest.jsonl').read_text(encoding='utf-8').splitlines()]
    controlled = load('results/layer_a_rows.json')
    bpath = EXP/'results/independent_summary.json'
    b = load('results/independent_summary.json') if bpath.exists() else None
    md = ['# M2·M3 사용 가능성 검증 결과', '',
          'M2는 표의 물리 격자·상대 셀 좌표, M3는 페이지별 타입 영역의 점유 면적을 비교한다. 세 점수를 평균하지 않는다.', '',
          '## 현재 결론', '',
          ('정답 구조를 넣으면 두 계산기는 의도한 변화에 반응했다. 독립 이미지 판독에서는 M2 Topology가 상대적으로 안정적이고, M2 Geometry는 작은 차이 해석에 주의가 필요했다. M3는 큰 자연 문서 배치 변화에는 반응했지만 영역 인벤토리·타입·경계 판독이 불안정해 세밀한 순위나 자동 판정에 바로 쓰기 어렵다.' if b else '정답 구조를 넣으면 두 계산기는 이번 통제 사례에서 의도한 변화에 선택적으로 반응했다. 실제 이미지 판독을 포함한 사용 가능성은 별도 결과로 판단한다.'), '',
          '## 데이터', '',
          f'- 실제 서식 {len(selected)}종, 원천 {sum(x["pages"] for x in selected)}쪽. 기존 10종 + 추가 6종.',
          '- 추가: 가계용 대출거래약정서, 기업용 여신거래약정서, 근로소득 원천징수영수증, hf039 유가증권 수탁약정서, hf409 본인확인서 국문 설명서, hf414 공공마이데이터 동의서.',
          '- 통제 장면 10프로필 × 27조건 = 270쌍. 자연 서식을 본뜬 완성 문서가 아니라 구조 시험 장면이다.',
          '- 실제 서식 16종 × 5조건 = 80쌍. C0/가로 1%·3% 이동/90% 축소/추가 페이지. 픽셀을 HTML에 넣은 변환으로 재흐름은 없다.',
          '- 실제 문서 내부 셀 편집은 이번 실행에 포함하지 않았다. Local 민감도 주장은 통제 장면 범위다.',
          '- 미리보기: [선정 서식](preview/index.html), [기준선·변형 비교](comparison.html).', '',
          '## A. 계산기와 정답 입력', '',
          '| 검사 | 결과 |', '|---|---|',
          f'| 조건별 기대 방향 | {a["all_expected"]}/{a["pairs"]}쌍 일치 |',
          f'| M3 독립 정확 면적 계산 | 최대 오차 {a["global_exact_max_error"]:.3g} |',
          f'| 양방향 대칭성 | 위반 {len(a["symmetry_failures"])}건 |',
          f'| 병합·열 경계·이동 사다리 | {len(a["ladders"])}개 중 역전 {len(a["ladder_violations"])}건 |',
          f'| 미측정·빈 문서·추가 페이지 상태 | {sum(x["pass"] for x in a["status_checks"])}/{len(a["status_checks"])} 일치 |',
          '| 기존 계산기 단위 테스트 | 38/38 통과 |', '',
          'Topology·Geometry는 Local 변화에, Global은 페이지 배치 변화에 반응했다. 값·스타일·동일 타입의 내용 교환은 구조가 같으면 유지됐다.', '',
          '### M2의 실제 반례', '',
          '소형 격자 80쌍에서 모든 단조 행·열 대응을 열거한 최적값과 비교했다. 1쌍에서 현행 휴리스틱 0.416667, 정확 최적값 0.5였다(차이 0.083333). 상한은 0.5로 맞았다.',
          '명세가 공개한 휴리스틱 한계이며 이번 검증으로 계산기를 수정하지 않았다. 정밀 순위 비교에서 이 정도 차이가 발생할 수 있다는 반례다.',
          '근거: `results/exact_topology_cases.json`.', '',
          '## B. 독립 이미지 판독 파일럿', '']
    if b:
        md += [f'새 문맥의 에이전트가 무작위 ID 이미지만 읽었다. {b["documents"]}문서에 M2/M3를 별도로 읽고 기준선 7개를 한 번 더 읽어 총 {b["raw_reads"]}개 raw 판독을 보존했다.', '',
               '선정: 통제 simple/merged/mixed의 C0·병합·이동·결합 12문서 + 가족관계증명서/건강보험 자격득실/hf039/hf414의 C0·이동·축소 12문서.',
               '독립 파일럿 선정은 A 결과 이후 사용자 병렬 승인 후 정했으며, 최초 사전등록 전체 표본의 확증 결과로 부르지 않는다.', '',
               '### 동일 이미지 재판독', '',
               '| 점수 | 비교 가능한 반복 수 | 평균 손실(1−유사도) | 최대 손실 |', '|---|---:|---:|---:|']
        for k,v in b['noise_floors'].items():
            mean = f'{v["mean_loss"]:.4f}' if v['mean_loss'] is not None else 'null'
            mx = f'{v["maximum_observed_loss"]:.4f}' if v['maximum_observed_loss'] is not None else 'null'
            md.append(f'| {k} | {v["n"]} | {mean} | {mx} |')
        md += ['', '최대 손실은 이 7개 반복의 탐색적 관측치다. 다른 문서·모델에 적용할 보정 임계값이 아니다.', '',
               '자연 문서 4종만 보면 M3 재판독 유사도는 0.9046–0.9887이었다. 통제 장면에서는 0.6662–0.7782로 더 나빴다. 두 집단을 섞어 자연 문서의 잡음을 0.3338로 단정하지 않는다.', '',
               '### 원본 대비 변형', '', '| 항목 | Topology | Geometry | Global | 상태 |', '|---|---:|---:|---:|---|']
        grouped = defaultdict(dict)
        for row in b['rows']: grouped[row['item_id']][row['metric']] = row
        def fmt(v): return 'null' if v is None else f'{v:.4f}'
        for ident, group in sorted(grouped.items()):
            m2,m3 = group.get('m2',{}),group.get('m3',{})
            status = m2.get('status','missing')+'/'+m3.get('status','missing')
            if m2.get('clipping_confound') or m3.get('clipping_confound'): status += ' · clip flag'
            md.append(f'| {ident} | {fmt(m2.get("topology"))} | {fmt(m2.get("geometry"))} | {fmt(m3.get("global"))} | {status} |')
        md += ['', f'partial 또는 오류 비교는 {len(b["partial_or_error"])}건이다. null을 성공·0점으로 바꾸지 않았다.',
               '표 대응은 보이는 캡션/region_hint와 페이지 근거로 고정했고, 점수를 최대화하는 표 대응이나 raw 격자 수정은 하지 않았다.',
               '근거: `results/independent_summary.json`, `alignment/`, `reads/independent/raw_freeze.json`.', '']
        md += ['### 사용 가능성 판단', '',
               '| 용도 | 판단 | 근거 |', '|---|---|---|',
               '| M2 Topology로 표 구조 변화 진단 | 조건부 사용 가능 | 기준선 반복 7/7 동일, 측정 가능한 병합 6/6쌍에서 하락. 단 한 사례의 격자를 잘못 읽어 손상량을 과대평가 |',
               '| M2 Geometry로 작은 차이 순위 | 추가 보정 필요 | 동일 이미지 최대 손실 0.0131. 실제 이동·균일 축소도 판독 좌표 오차로 0.9796–0.9953 |',
               '| M3로 큰 배치 변화 확인 | 보조 지표로 가능성 | 자연 4종의 90% 축소에서 0.3564–0.5989로 하락, 반복 잡음보다 큼 |',
               '| M3로 작은 배치 변화·세밀 순위 | 현재 불안정 | 자연 문서 한 종은 3% 이동보다 재판독 손실이 큼. 통제 장면에서는 영역 분류가 크게 달라짐 |',
               '| M2/M3 단독 자동 합격 판정 | 근거 부족 | 사람 비교·임계값·다른 모델·자연 셀 편집 검증 없음 |', '',
               '### 실패 원인 사례', '',
               '- `simple__L1_merge_1`: 4×3 격자를 판독자가 4×4 atomic lattice로 읽고 존재하지 않는 x 경계를 추가했다. Topology가 원래 기대 0.9167 대신 0.6429까지 하락했다. 결함 탐지는 했지만 정도는 과대평가했다.',
               '- `mixed__G1_move_15`: 표 이동만 했는데 M2 판독자가 상단 경계를 확정하지 못해 partial. 이동 불변성을 이 사례에서는 확인하지 못했다.',
               '- `simple__C0` M3: 한 판독자는 회색 제목·본문 구획 전체, 다른 판독자는 글자 영역만 잡아 동일 이미지에서도 0.7782가 됐다.',
               '- `mixed__C0` M3: 한 판독자는 제목/부제와 표를 합친 큰 table 영역으로 기록하고 하단 안내·도형을 빠뜨렸다. 다른 판독자는 별도 heading/text/table/graphic으로 읽었다. 동일 이미지 0.6662. 이는 계산식 문제가 아닌 인벤토리/타입/경계 정의와 지시 이행 문제다.',
               '- raw 관찰을 정답에 맞게 고치지 않았다. 판독 지침을 고친 뒤에는 이 결과와 다른 새 버전/보류 사례에서 다시 검증해야 한다.', '']
    else:
        md += ['독립 판독 실행 중. 완료된 결과로 보고하지 않는다.', '']
    md += ['## 보조 점검', '',
           f'- OpenCV 이미지 전용 기준선: 통제 표 {cv["per_table_compared"]}개 중 {cv["exact_topology"]}개에서 정답 Topology와 일치. 평균 정답 대비 Geometry {cv["mean_geometry"]:.4f}. 표 삭제 10조건은 인벤토리 비교로 따로 보존.',
           '- 이 OpenCV 결과는 단순 실선 통제 장면의 추출 점검이다. VLM 또는 자연 문서 전체의 정확도로 해석하지 않는다.',
           '- 주 에이전트가 직접 읽은 2종·6쪽/4쌍은 비맹검 탐색 결과로 `results/visual_nonblind_summary.json`에 따로 남겼다. 독립 B에 합치지 않았다.', '',
           '## 한계·교락', '',
           '- 실제 서식 16종 전부를 독립 판독한 것이 아니다. 독립 파일럿의 자연 문서는 4종이다.',
           '- 동일 모델 계열, 기준선당 독립 판독 2회다. 모델 가족 간 재현성·충분한 반복 표본은 없다.',
           '- M3의 같은 타입·같은 점유 면적 내용 교환 미검출, 면적이 작은 요소의 낮은 영향은 정의상 한계다.',
           '- 인공 장면은 회색 배경 구획과 숫자 표를 쓴다. 영역 경계가 명시적이어도 M3가 글자만/배경 전체/큰 form 영역으로 다르게 읽었다. 자연 문서의 난도나 성공률로 일반화하지 않는다.',
           '- 실제 서식의 3% 가로 이동 중 아래 4종에는 페이지 가장자리 내용 잘림 가능성이 있다. 인쇄 표시나 본문 중 무엇인지 사람 감사 전에는 순수 이동으로 단정하지 않는다:',
           '  `hana_official_199`, `hf039`, `hf409`, `hf414`. 독립 파일럿에는 hf039/hf414 두 쌍이 포함된다.',
           '- 자연 다단 재흐름·그림/차트 중심 문서·셀 내부 실제 편집·쪽 걸친 표의 Local 대응은 후속 검증 대상이다.',
           '- 사람 유사도 순위, KIE 효용, 합격/불합격 임계값은 검증하지 않았다.', '',
           '## 파일·출처 검증', '',
           f'- 데이터/맹검 사본/사전 해시/원본 파일 검증: {verification["status"]}. 원본과 사본 {verification["source_and_snapshot_files_checked"]}개 파일, 사전 고정 {verification["frozen_files_checked"]}개 파일 확인.',
           '- 원본 서식·계산기 수정 없음. 자동 검증을 사람 검수 완료로 표기하지 않는다.',
           '- 재현 명령과 파일 구조: [README](README.md).']
    (EXP/'REPORT.md').write_text('\n'.join(md)+'\n',encoding='utf-8')

    # Searchable side-by-side browser; images are lazy loaded, not embedded again.
    cards = []
    score_map = {r['item_id']:r['scores'] for r in controlled}
    for item in controlled+natural:
        kind = item['tier']; group = item.get('profile',item.get('form'))
        ref_images = (EXP/'controlled'/group/'C0').glob('page_*.png') if kind=='controlled' else (EXP/'natural'/group/'C0').glob('page_*.png')
        refs = [str(x.relative_to(EXP)).replace('\\','/') for x in sorted(ref_images)]
        cand_images = [x.replace('\\','/') for x in item['images']]
        show = lambda images: ''.join(f'<a target="_blank" href="{escape(p)}"><img loading="lazy" src="{escape(p)}"></a>' for p in images)
        sc = score_map.get(item['item_id'])
        caption = 'Oracle A: '+json.dumps(sc) if sc else 'Natural: 독립 파일럿은 REPORT.md 참조'
        cards.append(f'<article data-kind="{kind}" data-group="{escape(group)}"><h2>{escape(item["item_id"])}</h2><p>{escape(caption)}</p><p>기대: {escape(json.dumps(item["expected"],ensure_ascii=False))}</p><div class="pair"><section><h3>C0</h3>{show(refs)}</section><section><h3>후보</h3>{show(cand_images)}</section></div></article>')
    groups = sorted({r.get('profile',r.get('form')) for r in controlled+natural})
    options = ''.join(f'<option>{escape(x)}</option>' for x in groups)
    html = '<!doctype html><meta charset="utf-8"><title>M2 M3 validation</title><style>body{font:14px sans-serif;margin:24px;background:#f2f4f7}header{position:sticky;top:0;background:#fff;padding:12px;z-index:2}article{background:white;margin:16px 0;padding:18px}h2{font-size:18px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:20px}.pair img{width:100%;max-height:1000px;object-fit:contain;border:1px solid #ddd}select,input{padding:8px}a{color:#185da5}</style><header><h1>M2·M3 기능 검증</h1><p><a href="preview/index.html">서식 선정</a> · <a href="REPORT.md">결과 보고서</a> · <a href="PREREGISTRATION.md">사전 설계</a></p><select id="kind"><option value="natural">실제 서식</option><option value="controlled">통제 장면</option><option value="">전체</option></select> <select id="group"><option value="">서식/프로필 전체</option>'+options+'</select> <input id="search" placeholder="조건/문서 검색"></header><main>'+''.join(cards)+'</main><script>function filter(){for(const a of document.querySelectorAll("article")){a.hidden=!!((kind.value&&a.dataset.kind!==kind.value)||(group.value&&a.dataset.group!==group.value)||(search.value&&!a.textContent.toLowerCase().includes(search.value.toLowerCase())))}}for(const x of [kind,group,search])x.addEventListener("input",filter);filter()</script>'
    (EXP/'comparison.html').write_text(html,encoding='utf-8')
    print('REPORT.md and comparison.html written; independent:',bool(b))


if __name__=='__main__': main()
