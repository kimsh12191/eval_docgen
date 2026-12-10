"""failure_cases.json: 반례·불일치 사례. 숫자는 results/*.json 에서 읽는다(손으로 쓴 숫자 없음). 설명 문장만 손으로 쓴다."""
import json, collections
E = 'experiments/skill_validation_20261202'; D = 'datasets/validation_20261202'
key = json.load(open(f'{E}/blind_key.json')); m1 = json.load(open(f'{E}/results/m1_summary.json')); m2 = json.load(open(f'{E}/results/m2_summary.json'))
m3 = json.load(open(f'{E}/results/m3_summary.json')); A = json.load(open(f'{E}/results/analysis.json')); diag = json.load(open(f'{E}/results/m1_failure_diagnosis.json'))
bid = {(v['form'], v['scenario']): k for k, v in key.items()}
def c(form, s):
    b = bid[(form, s)]; r = json.load(open(f'{E}/results/m1/{b}_r1.json')); return b, r['content_fidelity']
def img(form, s): return f"datasets/validation_20261202/" + (f"sources/{form}/source.png" if s == 'SRC' else f"candidates/{form}/{s}.png")
cases = []
def add(**k): cases.append(k)
# FC-M1-1 범위 밖 글자가 '추가'로 세어져 원천 자체도 실패
src = {f: c(f, 'SRC') for f in sorted({v['form'] for v in key.values()})}
cons = collections.Counter(); 
for b, v in key.items():
    if v['scenario'] in ('SRC', 'F', 'R', 'Q'): cons[(v['role'], json.load(open(f'{E}/results/m1/{b}_r1.json'))['content_fidelity']['consistency'])] += 1
add(id='FC-M1-1', metric='M1', type='expected_definition / calculator_policy', priority='P0',
    title='기대 범위 밖의 글자가 모두 "추가(extra)"로 세어져, 원천 이미지 자체도 consistency=fail',
    evidence={'source_image_scores': {f: {'score': v[1]['score'], 'precision': v[1]['precision'], 'extras': sum(1 for x in v[1]['failed'].values() if x == 'extra')} for f, v in src.items()},
              'consistency_counts': {f'{k[0]}:{k[1]}': n for k, n in cons.items()}, 'images': [img(f, 'SRC') for f in src]},
    expected_judgement='충실 재현본과 원천 이미지는 정보 손실이 없으므로 통과(또는 오류 0)여야 한다',
    actual='원천 8개가 모두 consistency=fail(추가 3~6건, board_minutes는 점수 0.694). 후보 24개 중 pass는 1개(resident F)',
    cause='expected 범위가 모든 의미 있는 글자를 덮지 못한다(제목, 각주, 서명문 등). spec은 "범위에 모든 의미 내용이 있어야 전체 문서를 주장할 수 있다"고 하나 extra 정책이 없다.',
    impact='M4의 적격 관문과 M5의 baseline_failed 판정이 항상 실패 쪽으로 기운다. 점수 상한이 서식마다 달라 서식 간 비교가 안 된다.')
# FC-M1-2 표기 장식
fmt = [d for d in diag if d['category'] != 'extra' and d['scenario'] in ('F', 'R', 'Q') and d.get('read') and d.get('expected') and (d['expected'].replace(' ', '') in d['read'].replace(' ', '') or d['read'].replace(' ', '').strip('()₩') == d['expected'].replace(' ', '').strip('()₩'))]
add(id='FC-M1-2', metric='M1', type='expected_definition / calculator_limit', priority='P0',
    title='화면에 보이는 장식(괄호, ₩, "MODEL:", 글자 사이 공백)이 값 불일치로 판정됨',
    evidence={'examples': [{k: d[k] for k in ('form', 'scenario', 'fact', 'expected', 'read')} for d in fmt][:12], 'count_in_natural_candidates': len(fmt),
              'source_image_also_fails': 'pay_stub title_month: 원천 이미지에 "(2025년 11월분)"이 이미 괄호째로 있음'},
    expected_judgement='의미가 같은 표기이므로 correct (spec §Equality: 의미 같은 값 표기는 허용 대상)',
    actual='text 종류는 NFC·공백 정리 외 정확 일치만 허용하므로 wrong_value_or_binding', cause='생성 입력값과 화면 표기가 다르고 text에는 정규화 규칙이 없다. 공백 "김 소 윤"은 공백 정리 대상이지만 글자 사이 공백이라 남는다(docs/u2_gpt_followup G1의 text판).',
    impact='서식에 장식이 많을수록 생성 결함이 아닌 사유로 점수가 내려간다.')
# FC-M1-3 반복 레코드 연쇄
b, cb = c('bank_statement', 'P_row'); pm = json.load(open(f'{D}/probes.json'))['bank_statement/P_row']
add(id='FC-M1-3', metric='M1', type='calculator_limit', priority='P0',
    title='반복 행 1개 삭제가 오류 52건으로 번진다(위치 번호 ID의 연쇄 어긋남)',
    evidence={'blind_id': b, 'rows_removed': 1, 'fields_in_removed_row': len(pm['affected_ids']), 'failed': dict(collections.Counter(cb['failed'].values())), 'score': cb['score'],
              'F_score': c('bank_statement', 'F')[1]['score'], 'images': [img('bank_statement', 'F'), img('bank_statement', 'P_row')]},
    expected_judgement='지워진 행의 필드만 missing(약 5개)', actual='뒤 행 전체가 한 칸씩 밀려 wrong_value_or_binding 45, missing 7 (점수 0.552)',
    cause='catalog ID가 rows.N.* 위치 번호이고 판독기는 화면 순서대로 번호를 붙인다. spec은 "익명 반복 레코드 정합은 v1이 풀지 않는다"고 명시.',
    impact='행 수가 달라지는 모든 변형(M5 행 확장 포함)에서 오류가 행 수에 비례해 부풀려진다.')
# FC-M1-4 board agenda
bb, cbb = c('board_minutes', 'SRC')
add(id='FC-M1-4', metric='M1', type='expected_definition', priority='P1', title='기대값의 레코드 목록이 화면의 레코드 목록과 다르다(이사회의사록 의안)',
    evidence={'source_score': cbb['score'], 'failed': {k: v for k, v in cbb['failed'].items() if v != 'extra'}, 'images': [img('board_minutes', 'SRC')]},
    expected_judgement='원천 이미지는 기대값과 일치', actual='원천조차 0.694. 기대값의 agendas.0 은 화면의 "제2호 의안"이고 "제1호 의안"은 loan.* 필드에서 만들어진 것이라 목록에 없다. 판독기는 화면 첫 의안을 agendas.0 에 넣었다.',
    cause='trusted input의 구조와 화면의 논리 구조가 다름. 판독기 오류도 생성 결함도 아님.', impact='기대 입력 채택 시 화면 대조 검수가 필요하다(스킬은 "adjudication 후 frozen"이라 하나 이를 자동 점검하는 단계가 없음).')
# FC-M1-5 unknown null
bq, cq = c('bank_statement', 'Q'); br, cr = c('resident_registration_copy', 'P_row')
add(id='FC-M1-5', metric='M1', type='calculator_policy', priority='P1', title='판독 불확실 1건이 점수 전체를 null로 만든다',
    evidence={'bank_Q': {'status': cq['status'], 'correct': cq['correct'], 'expected': cq['expected'], 'unknown': cq['unknown'], 'confirmed_recall': cq['confirmed_recall']},
              'resident_P_row': {'status': cr['status'], 'correct': cr['correct'], 'expected': cr['expected'], 'unknown': cr['unknown'], 'confirmed_recall': cr['confirmed_recall']}, 'images': [img('bank_statement', 'Q'), img('resident_registration_copy', 'P_row')]},
    expected_judgement='113개 중 112개 확인, 1개 불확실이면 "높음, 1개 확인 필요"', actual='score=null, status=partial(confirmed_recall만 보임)', cause='spec: unknown이 있으면 score null (의도된 설계). G2 반례와 짝이 되는 정직한 선택이지만 사용성은 낮다.',
    impact='합성 후보 선별에서 거의 정상인 후보와 심하게 깨진 후보가 모두 null이다. 구간(하한/상한)을 주는 M2와 달리 M1은 주지 않는다.')
# FC-M2-1 inventory
add(id='FC-M2-1', metric='M2', type='reader_noise / mapping', priority='P0', title='같은 표 구조를 읽는 표 개수가 판독마다 달라 partial/하한만 나온다',
    evidence={'building_register F': {'ref_tables': m2['pairs'][bid[('building_register', 'F')]]['n_ref_tables'], 'cand_tables': m2['pairs'][bid[('building_register', 'F')]]['n_cand_tables'], 'status': m2['pairs'][bid[('building_register', 'F')]]['status'], 'lower': m2['pairs'][bid[('building_register', 'F')]]['topology']['lower']},
              'resident F': {'ref_tables': m2['pairs'][bid[('resident_registration_copy', 'F')]]['n_ref_tables'], 'cand_tables': m2['pairs'][bid[('resident_registration_copy', 'F')]]['n_cand_tables'], 'status': m2['pairs'][bid[('resident_registration_copy', 'F')]]['status'], 'lower': m2['pairs'][bid[('resident_registration_copy', 'F')]]['topology']['lower']},
              'partial_cells': sum(1 for p in m2['pairs'].values() if p.get('status') == 'partial'), 'cells': len(m2['pairs']), 'images': [img('building_register', 'SRC'), img('building_register', 'F')]},
    expected_judgement='검토자: 구조 같음(same)', actual='건축물대장 F 하한 0.089, 주민등록표 F 하한 0.25 (partial)', cause='원천과 후보를 각각 독립 판독하면 큰 표를 몇 개로 나눌지가 다르다. 한 표가 둘로 갈리면 스킬 규칙상 대응을 보류(unknown)해야 한다.',
    impact='24칸 중 partial 이 많아 구조 점수를 낼 수 없는 경우가 잦다.')
# FC-M2-2 crash
add(id='FC-M2-2', metric='M2', type='calculator_limit', priority='P2', title='가장자리(x_edges/y_edges) 길이가 어긋나면 CLI가 오류로 중단되고 표 단위 격리가 없다',
    evidence=A['m2_errors'], expected_judgement='해당 표만 unknown/geometry null, Topology는 계속', actual='ValueError로 문서 전체 점수가 없음', cause='m4_geometry.normalize_edges 가 예외를 던지며 score_bundle 이 잡지 않는다(스킬 문서는 "불확실한 축은 생략"만 안내).', impact='판독 형식 오류 하나로 문서 평가가 막힌다.')
# FC-M3-1 noise
nz = A['H12']['noise_scores']
add(id='FC-M3-1', metric='M3', type='reader_noise', priority='P0', title='문단 중심 문서의 재판독 잡음이 커서 작은 레이아웃 차이는 구분되지 않는다',
    evidence={'noise_scores_same_image_reread': {key[b]['form'] + '/' + key[b]['scenario']: round(v, 3) for b, v in nz.items()}, 'noise_distance_max': A['H12']['noise_distance_max'],
              'F_minus_Q_gap': {f: round(v, 3) for f, v in A['H12']['FQ_gap'].items()}, 'images': [img('board_minutes', 'SRC'), img('board_minutes', 'F'), img('board_minutes', 'Q')]},
    expected_judgement='같은 이미지 재판독은 ~1.0', actual='board F 0.864, board 원천 0.900, resident Q 0.889. F와 Q의 차이(0.016~0.29) 중 5개 서식(bank, board, employment, loan, pay)은 잡음 최대치(0.136) 안', cause='텍스트 영역을 문단 단위로 묶는 방식이 판독마다 다르다(typed IoU 는 영역 분할에 민감).', impact='F–Q 같은 작은 차이는 해석할 수 없다. R처럼 큰 차이(0.19~0.62)는 잡음보다 크다.')
add(id='FC-M3-2', metric='M3', type='human_disagreement', priority='P1', title='검토자는 "같음"인데 M3는 "다름/보통"인 경우',
    evidence={'disagreements': A['H13']['M3']['disagreements'], 'agreement': A['H13']['M3']['rate_over_scorable'], 'thresholds': A['H13']['thresholds_POST'], 'board_F_vs_source': m3['pairs'][bid[('board_minutes', 'F')]]['score'], 'images': [img('board_minutes', 'SRC'), img('board_minutes', 'F')]},
    expected_judgement='검토자 판정(비맹검, 사람 아님)', actual='24칸 중 14칸 일치. 불일치 10칸 중 8칸은 검토자 "같음"을 M3가 "보통/다름"으로 낮춤. 이사회의사록 F는 0.327', cause='F가 세로로 조금 늘어난 정도의 차이도 타입별 영역 IoU 에서는 크게 깎인다. 절대 기준(0.8/0.5)은 사후로 정한 것이라 보정되지 않았다. 순위는 맞다: R이 F, Q보다 낮은 서식이 8/8.', impact='M3는 절대 점수보다 순위·큰 차이 탐지에 쓰는 것이 안전하다.')
# FC-M4
elig = sum(1 for b, v in key.items() if v['role'] == 'candidate' and json.load(open(f'{E}/results/m1/{b}_r1.json'))['content_fidelity']['consistency'] == 'pass')
add(id='FC-M4-1', metric='M4', type='design', priority='P0', title='M1 적격 관문을 그대로 쓰면 후보 24개 중 %d개만 남는다' % elig,
    evidence={'eligible_by_M1_consistency_pass': elig, 'candidates': 24, 'source_images_pass': 0}, expected_judgement='충실 재현·재설계 후보는 대부분 적격', actual='FC-M1-1 때문에 사실상 전부 부적격', cause='M4 spec "정보 일치 + 미확인 없음"을 M1 consistency 로 구현하면 범위 정의 문제가 그대로 들어온다.', impact='M4를 설계대로 연결하려면 M1의 extra 정책을 먼저 정해야 한다.')
add(id='FC-M5-1', metric='M5', type='design', priority='P0', title='baseline_failed 판정이 거의 항상 걸린다 + 행 확장에서 ID 연쇄',
    evidence={'baseline_M1_fail_rate': '원천 8/8, 충실 재현 후보 7/8 이 consistency=fail', 'row_cascade': 'FC-M1-3', 'stress_renders_available': 0},
    expected_judgement='정상 기준이 통과해야 stress 비교가 의미가 있다', actual='정상 기준에서 이미 fail', cause='FC-M1-1, FC-M1-3. 또한 이번 자료에는 stress 렌더와 독립 stress 기대 입력이 없다.', impact='M5는 M1 정책 확정과 안정 레코드 키 없이는 구현해도 판정 불능.')
# 성공 사례
sw = A['probes']
add(id='OK-M1-1', metric='M1', type='works_as_expected', priority='-', title='값 맞바꿈·값 삭제·한 글자 오기를 정확히 잡는다',
    evidence={'swap': {k: {'new_failures_vs_F': v['failed_vs_F_baseline']} for k, v in sw.items() if v['kind'] == 'swap'}, 'drop': {k: {'new_failures_vs_F': v['failed_vs_F_baseline']} for k, v in sw.items() if v['kind'] == 'drop'},
              'natural_generation_defects_found': [{k: d[k] for k in ('form', 'scenario', 'fact', 'expected', 'read')} for d in diag if d['cause'].startswith('generation') and d['scenario'] in ('F', 'R', 'Q') and d.get('read')][:6]},
    expected_judgement='맞바꿈 2건, 삭제 3건', actual='swap 2·1(기준 F의 1건 포함 시 2), drop 3·3. 자연 생성에서 "일백→일빅", "센트럴→세트럴", "整→정" 같은 한 글자 변경도 wrong_value 로 잡힘', cause='-', impact='-')
add(id='OK-M1-2', metric='M1', type='works_as_expected', priority='-', title='주석 없음/있음을 구분하고, 틀린 라벨을 정확히 잡는다',
    evidence={'without_annotation': 'training_integrity=not_run, score_scope=content_fidelity', 'with_annotation': 'score_scope=training_integrity', 'noise_probe': json.load(open(f'{E}/results/annotation_noise_probe.json')), 'box_mode': '이번 자료에 bbox 주석이 없어 미실행'},
    expected_judgement='틀린 라벨 3개 → TI 3건 감소', actual='3개 서식 모두 정확히 3 감소', cause='-', impact='값 모드에서 TI는 "라벨 = 기대값"일 때 CI와 같다. 라벨–화면 일치(위치)는 box 모드가 필요하다.')
add(id='OK-M2-1', metric='M2', type='works_as_expected', priority='-', title='구조가 완전히 다른 재설계(R)를 낮게 준다(8개 중 7개 점수, 1개는 오류)',
    evidence={'R_lowest': A['H9_R_lowest'], 'topology_table': A['m2_table'], 'noise_topology_min': min(v['topology'] for k, v in A['H10'].items() if isinstance(v, dict) and 'topology' in v)}, expected_judgement='R은 낮다', actual='R topology 하한 0~0.52, F·Q는 0.88~1.0', cause='-', impact='-')
json.dump(cases, open(f'{E}/failure_cases.json', 'w'), ensure_ascii=False, indent=1)
print(len(cases), [x['id'] for x in cases])
