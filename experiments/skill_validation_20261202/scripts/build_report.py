import json
E = 'experiments/skill_validation_20261202'; D = 'datasets/validation_20261202'
key = json.load(open(f'{E}/blind_key.json')); A = json.load(open(f'{E}/results/analysis.json'))
m1 = json.load(open(f'{E}/results/m1_summary.json')); m2 = json.load(open(f'{E}/results/m2_summary.json')); m3 = json.load(open(f'{E}/results/m3_summary.json'))
bid = {(v['form'], v['scenario']): k for k, v in key.items()}; forms = sorted({v['form'] for v in key.values()})
f2 = lambda x: '—' if x is None else f'{x:.2f}'
def c1(f, s): return (m1[f'{bid[(f, s)]}_r1'].get('content_fidelity') or {})
t1 = '| 서식 | 원천 이미지 | F | R | Q |\n|---|---|---|---|---|\n' + '\n'.join(
    f"| {f} | {f2(c1(f,'SRC')['score'])} | " + ' | '.join((f2(c1(f, s)['score']) if c1(f, s)['score'] is not None else 'null(partial)') for s in 'FRQ') + ' |' for f in forms)
def m2c(f, s):
    p = m2['pairs'][bid[(f, s)]]
    if 'error' in p: return '오류'
    t, g = p['topology'], p['geometry']
    return f"{t['score']:.2f}/{g['score']:.2f}" if p['status'] == 'compared' else f"partial(하한 {t['lower']:.2f})"
t2 = '| 서식 | F | R | Q |\n|---|---|---|---|\n' + '\n'.join(f"| {f} | " + ' | '.join(m2c(f, s) for s in 'FRQ') + ' |' for f in forms)
t3 = '| 서식 | F | R | Q |\n|---|---|---|---|\n' + '\n'.join(f"| {f} | " + ' | '.join(f2(m3['pairs'][bid[(f, s)]]['score']) for s in 'FRQ') + ' |' for f in forms)
noise3 = ', '.join(f"{key[b]['form']}/{key[b]['scenario']} {v['score']:.2f}" for b, v in m3['noise'].items())
H = A
txt = f"""# 스킬(지표)별 측정 타당성 검증 보고서

브랜치 `exp-a/u2-gpt-followup`, 2026-12-02. 목적: 5개 지표 스킬이 **실제 이미지**에서 의도한 것을 재는지 독립적으로 확인한다. 계산식과 스킬 문서는 수정하지 않았다. 반례는 `failure_cases.json`, 이미지와 점수는 `comparison.html`에 있다.

## 0. 먼저 결론: 평가가 가능한가

| 스킬 | 이번 자료에서 평가 가능? | 한 줄 근거 |
|---|---|---|
| M1 Semantic | **조건부 가능** | 값 맞바꿈·삭제·한 글자 오기를 정확히 잡고, 같은 이미지 재판독의 기대 ID 일치율은 100%. 그러나 원천 이미지 자체가 0.69~0.98에 그치고(범위 밖 글자가 "추가"로 셈) 반복 행은 위치 ID 때문에 연쇄 오류가 난다. 절대 점수·적격 판정으로 쓰기엔 이르다 |
| M2 Local | **조건부 가능(순위·큰 차이)** | 구조가 완전히 다른 재설계를 7/8에서 낮게 주고, 점수가 나온 칸에서는 검토자와 86% 일치. 그러나 24칸 중 10칸은 판독의 표 개수 불일치·오류로 점수가 없다 |
| M3 Global | **큰 차이만 가능** | 재설계(R)가 8/8에서 가장 낮다. 같은 이미지 재판독 잡음이 최대 0.14(문단 문서)라 F–Q 같은 작은 차이(5개 서식)는 구분되지 않는다. 검토자와 일치 58% |
| M4 Diversity | **불가(설계 단계)** | 방향(원시 거리 재사용)은 이번 자료에서 부정되지 않았다. 그러나 M1 적격 관문을 그대로 쓰면 후보 24개 중 1개만 남는다 |
| M5 Robustness | **불가(설계 단계)** | stress 렌더와 독립 기대 입력이 없고, 정상 기준(M1)이 대부분 baseline_failed 가 된다. 행 확장은 위치 ID 연쇄에 막힌다 |

**한계를 먼저 밝힌다.** 서식은 합성 8종(실제 문서 아님)이고 후보 24개, 판독은 모두 같은 모델 가족(sonnet)이다. "사람 판정"은 사람이 아니라 Claude의 비맹검 이미지 판정이다. 통계적 일반화가 아니라 **사례 수준** 확인이다.

## 1. 방법

- **원천 8종(새로 생성)**: `document_gen` 합성기로 서로 다른 유형을 골랐다(키-값, 표, 반복 거래 20행, 영문 송장, 체크박스·격자, 가로형 밀집 표, 문단 중심, 반복 세대원). 기록은 `datasets/validation_20261202/`.
- **후보 30개**: 모델이 원천 이미지 **한 장만** 보고 만든 자연 생성 24개(F 충실 재현, R 재설계, Q 빠른 초안), 그리고 F를 직접 고친 설계 프로브 6개(값 맞바꿈 2, 값 삭제 2, 반복 행 삭제 2). 프로브는 보조이며 타당성 주장의 근거가 아니다.
- **판독**: 문서마다 새 에이전트가 무작위 ID 이미지만 보고 읽음(기대값·HTML·다른 후보 비공개). M1 41건(후보 30 + 재판독 3 + 원천 기준선 8), 구조(M2·M3) 40건, 표 대응 24건(판독과 분리된 단계). 판독 결과는 고치지 않았다.
- **채점**: 스킬 안의 계산기를 CLI로 그대로 호출(`semantic_calculator.py`, `m4_geometry.py`, `m6_layout.py`).
- **사전 등록**: `PREREGISTRATION.md`(커밋 dd2dabf)에 가설 H1~H15와 기각 조건을 측정 전에 적었다. 사후에 추가·정한 것: 원천 이미지 M1 기준선, 재판독 3건 추가, H13의 3단계 기준값(0.8/0.5).

## 2. 스킬 실행 검증

| 확인 | 결과 |
|---|---|
| 전체 단위·회귀 테스트(`python -m unittest discover -s tests`) | 115개 통과 |
| 독립 실행(스킬 폴더를 저장소 밖에 복사) | M1·M2·M3 계산기 실행됨(M2 Geometry 는 `x_edges/y_edges` 필요) |
| 상위 스킬의 호출 경로 | `docgen-eval` 은 라우팅 문서뿐이고 CLI 가 없다(문서에 명시). 구 경로(`skills/docgen-eval/scripts/m1_semantic.py` 등)는 11~16줄 전달 코드로 정본을 호출하며 로직 중복은 없다 |
| 입출력 규격 일관성 | 출력에 `metric_schema_version: docgen-5-v1` 은 M1에만 있고 M2·M3 계산기 출력은 구 엔진 ID(`M4_..`, `M6_..`)를 그대로 쓴다(문서에 예고된 사항) |
| 중복 | `docgen-eval/references/m1_semantic_reader_prompt.md` 는 정본을 가리키는 포인터(중복 아님). 라이선스 파일은 같은 내용이 두 곳 |
| 새 score5 CLI | 없음(문서에 명시). 호스트의 스킬 자동 발견·호출은 **검증하지 않았다** |

## 3. 지표별 결과

### M1 Semantic

**평가 목적**: 정보·값·관계의 보존과 (있으면) 학습 라벨 일치.
**실제 측정 방식**: 기대 사실(ID, 의미, 종류, 값)과 독립 판독 사실을 ID로 대응해 같은 값 개수 / 기대 수·판독 수의 F1. 판독에서 못 본 것은 missing, 기대에 없는 것은 extra, unknown 이 있으면 score null.

{t1}

(F1, `content_fidelity`. 원천 이미지 열은 **원천 이미지를 같은 방식으로 읽은 기준선**이다.)

**정상 동작**
- 값 맞바꿈 2건 → 새 오류 {H['H4']['detail']}, 값 삭제 3건 → {H['H5']['detail']}(`value_missing`으로 구분). 자연 생성의 한 글자 변경도 잡았다: "일백이십팔억→일빅이십팔억", "삼익센트럴→삼익세트럴", "整→정".
- 같은 이미지를 새 문맥에서 다시 읽어도 기대 ID의 값 일치 100%(3개 서식, 기대 ID 188개 중 0건 차이). 새로 붙이는 `extra:` ID 이름만 바뀐다.
- 학습 라벨: 값 모드에서 `training_integrity` 계산, 없으면 `not_run`. 틀린 라벨 3개를 넣으면 3개 서식에서 정확히 3 감소.
- 재설계(R)가 구조가 달라도 F와 비슷하다(차이 최대 {-H['H2']['min']:.3f}).

**실패·반례**(상세는 `failure_cases.json`)
1. **FC-M1-1 (P0)** 기대 범위 밖의 글자(제목·각주·서명문)가 전부 "추가"로 세어진다. 원천 이미지 8개가 모두 `consistency=fail`, 후보 24개 중 `pass` 1개(주민등록표 F). 서식마다 점수 상한이 달라 서식 간 비교가 안 된다.
2. **FC-M1-2 (P0)** 화면의 장식(괄호, ₩, `MODEL:`, 이름 글자 사이 공백)이 값 불일치로 판정된다. 원천 이미지에도 `(2025년 11월분)` 괄호가 이미 있다.
3. **FC-M1-3 (P0)** 반복 행 1개 삭제(필드 5개) → 오류 52건(0.98→0.55). 위치 번호 ID(`rows.N.*`)라서 뒤 행이 전부 밀린다. 스펙이 "익명 반복 레코드 정합은 v1이 풀지 않는다"고 밝힌 한계를 수치로 확인했다.
4. **FC-M1-4 (P1)** 이사회의사록은 원천 이미지도 0.694. 기대값의 `agendas.0`은 화면의 "제2호 의안"이고 "제1호 의안"은 다른 필드에서 만든 것이다. 판독기 오류도 생성 결함도 아닌 **기대 입력의 구조 문제**다.
5. **FC-M1-5 (P1)** 판독 불확실 1건이 점수를 null 로 만든다(은행 Q: 113 중 112 확인, null).
6. 통화 접두(`JPY 13,944,000`), 영문 월 날짜(`November 06, 2025`), 한글·숫자 혼합 금액 10개 사실은 `decimal`/`date` 가 받지 못해 `text` 로 내려야 했다.
7. Q(빠른 초안, haiku)가 정보를 거의 잃지 않아 H3("Q가 F보다 낮다")는 7개 중 {len(H['H3']['Q_lower_than_F'])}개 — **누락 검출 능력을 이 시나리오로는 시험하지 못했다**. 프로브(삭제)로만 확인했다.

**측정 타당성**: 결함 검출 동작(맞바꿈·삭제·오기)은 타당하다. 그러나 절대 점수와 적격 판정은 범위·표기·반복 레코드 정책이 정해지기 전에는 타당하다고 보기 어렵다.

**수정 필요(우선순위)** — 코드는 고치지 않았고, 근거가 있는 제안만 적는다.
- P0 extra 정책: 범위 밖 사실을 오류가 아닌 별도 `out_of_scope` 로 보고하거나 기대 범위를 문서 전체로 확정하는 절차를 둔다(FC-M1-1). 효과 검증: 원천 이미지 기준선이 1.0 근처로 올라가는지.
- P0 안정 레코드 키: 반복 행은 순번이 아니라 행 내 독립 키(날짜+금액 등)로 ID를 매기는 규칙(FC-M1-3).
- P0 text 정규화 규칙(장식, 글자 사이 공백)과 접두 통화/영문 날짜 지원(FC-M1-2).
- P1 unknown 을 하한/상한 구간으로 보고(M2 처럼)(FC-M1-5). P1 기대 입력과 화면 대조 검수 단계(FC-M1-4).

### M2 Local (Topology / Geometry)

**평가 목적**: 표 내부 물리 구조(격자) 재현.
**실제 측정 방식**: 원천과 후보를 각각 독립 판독한 익명 격자(+경계 좌표)를 별도 단계에서 표 대응시킨 뒤 GriTS-Top/Loc 을 계산. 대응이 모호하면 unknown(partial), 추가/누락 표는 0점.

{t2}

(Topology/Geometry, `partial` 은 하한)

**정상 동작**: 재설계(R)를 가장 낮게 줌(R이 F·Q 둘 다보다 낮은 서식 7/8, 나머지 1개는 계산기 오류). 같은 이미지 재판독 Topology 잡음 ≥0.996, Geometry 0.955~1.0 — F–R 차이보다 훨씬 작다. 점수가 나온 14칸에서 검토자 3단계와 Topology 86% 일치.

**실패·반례**
- **FC-M2-1 (P0)** 같은 구조를 읽어도 표 개수가 다르게 나뉜다(건축물대장 원천 5개 vs F 3개, 주민등록표 원천 2 vs 후보 3). 규칙대로 대응을 보류하면 partial: 24칸 중 {sum(1 for p in m2['pairs'].values() if p.get('status')=='partial')}칸이 partial, 1칸이 오류. 건축물대장 F 는 검토자 "같음"인데 하한 0.09.
- **FC-M2-2 (P2)** 건축물대장 R: 판독의 경계 좌표 길이가 어긋나 CLI 가 `ValueError` 로 문서 전체를 중단한다. 표 단위 격리 없음.
- Geometry 는 Q에서 "보통"(0.55~0.80)으로 내려가 검토자 "같음"과 4칸 불일치(경계 좌표의 작은 이동에 민감).

**측정 타당성**: 구조가 크게 다르다/같다의 구분은 타당하다. 표 인벤토리가 판독마다 달라지는 문제 때문에 문서 단위 점수를 항상 낼 수는 없다.
**수정 필요**: P0 표 인벤토리 일관성(분할 판독 허용 대응 규칙 또는 영역 단위 병합) — 규칙을 바꾸면 "점수를 높이는 대응 선택 금지" 조항과 충돌하므로 설계 결정이 필요. P2 형식 오류의 표 단위 격리.

### M3 Global (Typed Layout IoU)

**평가 목적**: 문서 전체 배치(heading/table/text/graphic 영역) 재현.

{t3}

**정상 동작**: R(구조가 다른 재설계)이 F·Q보다 낮은 서식 8/8. F–R 차이(0.19~0.62)는 재판독 잡음 최대치(0.136)보다 크다.
**실패·반례**
- **FC-M3-1 (P0)** 같은 이미지 재판독 점수: {noise3}. 문단 중심(이사회의사록 0.86~0.90)에서 잡음이 크다. F–Q 차이가 잡음 안인 서식이 5개(bank, board, employment, loan, pay).
- **FC-M3-2 (P1)** 검토자(비맹검) 판정과 24칸 중 14칸(58%) 일치. 불일치 10칸 중 8칸은 검토자 "같음"을 M3 가 "보통/다름"으로 낮춤. 이사회의사록 F 는 0.327 (F 가 세로로 조금 늘어난 정도). 기준값(0.8/0.5)은 사후이며 보정되지 않았다.
**측정 타당성**: **순위·큰 차이 탐지**는 타당, 절대 점수는 아직 아니다.
**수정 필요**: P1 임계값 보정(검토자 라벨 확대), P1 문단 영역 묶음 규칙 고정으로 재판독 잡음 축소.

## 4. M4·M5 설계 검토(미구현 자체는 결함으로 보지 않음)

**M4 Diversity** — 목적(내용 보존 조건에서 구조 다양성)과 계산 방향(M2/M3 원시 유사도 재사용)은 이번 자료와 충돌하지 않는다.
- 원시 거리는 잡음보다 크게 나온다: M3 후보 쌍 {H['H14']['pairs_above_noise']}/{H['H14']['pairs']}가 잡음 최대치(0.136) 초과. 단 F–Q 쌍은 {H['H14']['FQ_pairs_above_noise']}/8만 초과 — "눈으로 같은 것"을 같다고 보려면 잡음 이하 거리를 0으로 보는 하한이 필요하다.
- **적격 관문이 병목**: M1 `consistency=pass` 후보가 24개 중 1개(FC-M4-1). extra 정책(FC-M1-1)이 먼저다.
- 후보끼리 표 대응 단계(M2)가 따로 없어 M2 쪽 쌍별 거리는 이번에 계산하지 못했다.
- 같은 원천·같은 입력 가정에 맞는 자료(여러 후보)는 확보 가능했다(F/R/Q 3개씩).

**M5 Robustness** — 목적(값·행·쪽 확장에서 정보·렌더 유지)은 타당하나 선행조건이 없다.
- stress 렌더와 독립 stress 기대 입력이 이번 자료에 없다(합성기로 긴 값·행 증가 입력을 만들 수 있으나 이번에는 만들지 않았다).
- 정상 기준(M1)이 대부분 baseline_failed(FC-M5-1). 행 확장은 위치 ID 연쇄(FC-M1-3) 때문에 오류가 행 수에 비례해 부풀려진다. 안정 레코드 키가 선행 조건이다.
- 스킬의 "DOM/manifest로 가시성을 추정하지 말고 실제 이미지를 감사" 방침은 이번 결과(건축물대장 Q 의 세로로 깨진 칸을 M1 이 못 보고 M3 만 가시화)와 일치한다 — M1 은 렌더 결함을 보지 못한다.

## 5. 가설 판정 요약

| 가설 | 판정 | 근거 |
|---|---|---|
| H1 F≥0.90 (6/8) | 충족(6/8) | 상한 문제 동반 |
| H2 R이 F보다 0.10 넘게 낮지 않음 | 충족 | 최대 -{-H['H2']['min']:.3f} |
| H3 Q<F (6/8) | 기각 | 4/7, Q 가 정보를 안 잃음 |
| H4 맞바꿈 2건 | 충족 | |
| H5 삭제 3건 | 충족 | |
| H6 행 1개 삭제 오류 ≤2배 | 기각 | 5필드 → 52 오류 |
| H7 재판독 일치 | 충족 | 기대 ID 100% |
| H8 주석 유무 구분 | 충족(값 모드) | box 모드 미실행 |
| H9 M2 F>Q,R (6/8) | 기각 | F=Q 동률이 많음. R 최저 7/8 |
| H10 M2 잡음<F–R | 충족 | |
| H11 M3 F>R,Q (6/8) | 충족 | 8/8 |
| H12 M3 잡음<F–R | 충족 | F–Q는 5개 서식에서 잡음 안 |
| H13 검토자 일치 70% | 기각 | M3 58%. M2 Topology 86%(점수 있는 14칸) |
| H14 M4 원시 거리>잡음 | 충족(약함) | M3만, M2 미계산 |
| H15 M5 설계 검토 | 수행 | §4 |

## 6. 이 검증의 한계

- 서식 8종·후보 24개·합성 문서. 실제 스캔, 다중 쪽, 손글씨는 없다.
- 판독기는 모두 같은 모델(sonnet) 새 문맥. 다른 모델 가족과의 일치도, 반복 판독 횟수(2회까지)는 부족하다.
- 검토자 판정은 사람이 아니며 M3 점수를 본 뒤에 매겼다(비맹검). `reviewer_judgments.json` 과 `comparison.html` 로 사용자가 다시 판정할 수 있다.
- H13 의 3단계 기준값은 사후로 정했다. 임계값을 바꾸면 일치율이 바뀐다.
- M1 box 모드(위치 주석 + 상자 판독), M2 후보 간 표 대응, M5 stress 는 실행하지 않았다.
- 오류 원인 분류(`m1_failure_diagnosis.json`)는 후보 HTML 의 글자와 대조한 **진단용** 이며 점수 보정에 쓰지 않았다. 프로브의 원인은 구성상 알려져 있어 HTML 대조 분류가 맞지 않는다.

## 7. 재현

```bash
python -m unittest discover -s tests -p 'test_*.py'
python experiments/skill_validation_20261202/scripts/build_expected.py
python experiments/skill_validation_20261202/scripts/render_candidates.py
python experiments/skill_validation_20261202/scripts/make_probes.py
python experiments/skill_validation_20261202/scripts/build_jobs.py        # 맹검 사본·작업 목록(판독은 에이전트가 수행, reads/ 에 보관)
python experiments/skill_validation_20261202/scripts/score_m1.py
python experiments/skill_validation_20261202/scripts/score_m1_annotation.py
python experiments/skill_validation_20261202/scripts/annotation_noise_probe.py
python experiments/skill_validation_20261202/scripts/score_m2.py
python experiments/skill_validation_20261202/scripts/score_m3.py
python experiments/skill_validation_20261202/scripts/diagnose_m1.py
python experiments/skill_validation_20261202/scripts/analyze.py
python experiments/skill_validation_20261202/scripts/build_failure_cases.py
python experiments/skill_validation_20261202/scripts/build_comparison.py
python experiments/skill_validation_20261202/scripts/build_report.py
```

| 경로 | 내용 |
|---|---|
| `datasets/validation_20261202/` | 새 자료(원천, 후보, 대응표, 체크섬) |
| `experiments/skill_validation_20261202/PREREGISTRATION.md` | 사전 등록 |
| `reads/m1`, `reads/m2`, `reads/m3`, `reads/m2map` | 맹검 판독 원본(수정 없음) |
| `results/` | 계산기 출력, `analysis.json`, `m1_failure_diagnosis.json`, `m1_summary.json` 등 |
| `failure_cases.json`, `comparison.html`, `validation_report.md` | 보고서 3종 |
| `figures/overview_*.png` | 원천·F·R·Q 나란히 보기 |
"""
open(f'{E}/validation_report.md', 'w', encoding='utf-8').write(txt); print(len(txt))
