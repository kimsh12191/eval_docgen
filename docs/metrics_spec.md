# 서식 생성 평가 지표 명세 (현행판)

현재 채점기의 변경 사항과 실물 대조 재실험은 [생성 결과의 변화와 지표 반응](current_metric_controls.md)에 정리했다. 아래 v9 수치는 당시 구현의 결과다.


이 문서 하나로 여섯 지표를 계산하고 해석할 수 있게 정리했다. 실험 경과는 각 절의 "근거" 링크에 있다. 최종 갱신: v9 ([실물 서식 결과](expA_v9_results.md)). **주의: v9 에서 실물 하나은행·정부 서식에 적용했을 때 생성기 순위를 판정과 맞게 매기지 못했다 (필드 보존 판독 잡음, Ĝ 구역 나누기, 빈 서식 내구성). 생성 성능 평가에는 아직 쓰지 말 것.** 행·열이 입력에 따라 늘어나는 표는 [6절](#6-가변-표-행열-확장).

## 0. 무엇을 평가하나

- 입력: **예시 문서 그림 1장(여러 쪽 가능)** → 생성기가 만든 **HTML 서식 여러 개** (값 칸은 `data-field="<id>"` 로 표시, 예시의 값을 채운 상태로 렌더할 수 있어야 함).
- 목적: 이 서식들이 KIE 학습 데이터 생성기로 쓸 만한가. 사람·정답 없이 점수로 낸다.
- 축: 충실도(필드 보존, 필드–값 관계 보존) · 생성 능력(내구성, 표 구조 재현) · 다양성 · 원본 대비 문서 전체 구조.
- 여섯 지표는 서로 다른 속성을 측정하므로 점수를 평균 내지 않는다. 선별 규칙은 [training_data_selection.md](training_data_selection.md).

## 1. 준비

```bash
pip install numpy opencv-python-headless pillow beautifulsoup4 apted
# Chromium: Playwright 번들 경로 예 /opt/pw-browsers/chromium-1243/chrome-linux64/chrome
```

판독기(필드 보존·관계 보존에만 필요): 그림을 읽는 VLM 에 [reader_fidelity_v5.md](../expA/prompts/reader_fidelity_v5.md) 를 주고 **예시 그림**과 **서식 렌더 그림**을 각각 따로(독립 호출) 읽혀 JSON 두 개를 얻는다. HTML 이나 정답은 보여주지 않는다. 서식 렌더 그림은 아래 명령의 `--keep-png` 로 얻는다.

## 2. 한 번에 계산

```bash
python expA/tools/score_template.py \
  --template gen/t1.html --source-png example_p1.png \
  --source-read example_read.json --template-read t1_read.json \
  --peers gen/t2.html gen/t3.html \
  --chromium <chromium> --keep-png t1_png --output t1_scores.json
```

출력 키: `field_preservation`, `relation_preservation`, `robustness`, `diversity_to_peers`, `table_structure`, `document_structure`. 판독 JSON 을 안 주면 앞의 둘은 빠진다. 판독은 렌더 그림이 있어야 하므로 보통 ① `--keep-png` 로 한 번 돌려 그림을 얻고 ② 판독 후 ③ 다시 돌린다.

문서 전체 구조는 `--source-structure source-regions.json --template-structure generated-regions.json`을 함께 추가해 계산한다. [구역 판독 지침](../expA/prompts/reader_document_structure.md) · [여섯 지표의 이미지 대조 보고서](../paper/six_metric_gallery/index.html)

## 3. 지표별 명세

### 3.1 필드 보존 (충실도)

| 항목 | 내용 |
|---|---|
| 뜻 | 예시에 보이는 필드(라벨이 붙은 입력 칸, 표의 데이터 칸)가 서식에도 칸으로 남았는가. 값이 비어도 칸이 있으면 보존 |
| 입력 | 예시 판독 JSON, 서식 렌더 판독 JSON |
| 계산 | **v8** [fidelity_v8.py](../expA/tools/fidelity_v8.py): 구역 이름은 안 씀, 같은 라벨끼리 순서 보존 정렬(점수 1 + 머리글 낱말 Jaccard), v5 별칭. **값·좌표는 짝짓기에 안 씀**. 점수 = 짝 지은 예시 필드 / 예시 필드. 판독은 [reader_fidelity_v5.md](../expA/prompts/reader_fidelity_v5.md) |
| 보류 | 한쪽 판독이 `complete:false` 이거나 후보가 여럿(모호)이면 `field_preservation_final` 은 null, 확인 비율만 냄 |
| 상태 | **조건부 사용 가능 (v8)**: 원본 재판독 0.96–1.00, 값 비움·교환에 불변. 남은 문제: 판독기가 영문 병기 라벨을 다르게 적으면 짝이 안 됨 (해외송금 0.86) → `missing` 목록을 함께 보고 라벨 표기 차이인지 확인 |
| 이전 | v7 짝짓기(fidelity.py)는 구역·머리글 정확 일치를 요구해 재판독도 0.13 까지 떨어졌음 ([v7 결과 3.1](expA_v7_results.md)) |

### 3.2 필드–값 관계 보존 (충실도)

| 항목 | 내용 |
|---|---|
| 뜻 | 짝 지은 칸에 예시의 그 칸 값이 들어 있는가. 빈 칸은 비어 있어야 함 |
| 계산 | 짝마다 correct / missing_value / wrong_value / unexpected_value / unreadable. 점수 = correct / (짝 − unreadable). 값 비교는 유니코드 정규화·공백 정리, `%`·`년` 단위 표기만 허용 |
| 상태 | **사용 가능 (v8)**: 비우거나 바꾼 값 53/53 검출, 오탐 0.7%. 머리글까지 같은 반복 칸들은 값 묶음으로 비교하므로 그 칸들 사이의 교환은 못 잡음 → 반복 표는 6절 방식 |
| 주의 | 짝이 된 칸만 본다. 필드 보존이 낮으면 분모가 작아진다 → 짝 수(`d`)를 같이 보고 |

### 3.3 내구성 (생성 능력)

| 항목 | 내용 |
|---|---|
| 뜻 | 값이 길어져도 깨지지 않는가 |
| 계산 | Chromium 렌더. 정상 값과 긴 값(원래 ×3, 최소 24자)으로 각각. **값 칸 내구성** = 잘림·겹침·쪽 너비 넘침 없는 값 칸 비율 (워터마크·체크 기호 제외). **쪽 관문** = 두 렌더 모두 A4 높이(×1.03)를 넘는 글자가 없음 |
| 도구 | [render_audit_v5.py](../expA/tools/render_audit_v5.py), `evaluate_v5.robust` |
| 상태 | **사용 가능 (v7 통과, 비맹검)**: 잘림 4/4, 쪽 넘침 4/4, 모양·워터마크 무반응 |
| 해석 | 둘을 따로 본다. `clip` 처럼 잘라서 쪽 넘침을 숨기는 서식은 쪽 관문은 통과하고 값 칸 점수가 떨어진다. 원본 서식도 긴 값에서 실패할 수 있다 (급여명세서·원천징수) |

### 3.4 다양성

| 항목 | 내용 |
|---|---|
| 뜻 | 같은 예시에서 나온 서식들이 배치가 얼마나 다른가 (모양·색·값 변화는 다양성 아님) |
| 계산 | [layout_v5.py](../expA/tools/layout_v5.py) `layout_distance`. 같은 필드 ID 의 칸 중심(쪽 기준 정규화)으로 (쪽 이동·7.5% 넘는 이동 비율 + 필드 쌍의 상대 위치 관계가 바뀐 비율)/2. 공통 ID 4개 미만이면 null |
| 사용 조건 | **비교하는 서식을 같은 값으로 채워 렌더**할 것 (값이 다르면 자동 표 배치가 바뀌어 0.12 까지 오른다, v7). 필드 ID 가 서식끼리 같은 뜻이어야 함 (다르면 대응표 필요, v5) |
| 상태 | **조건부 사용 가능**: 배치 변경 0.44–0.91 ≫ 모양 변경 0.00 (4/4 서식에서 순서 맞음). `score_template.py` 는 채운 값이 95% 이상 같지 않으면 null + 사유를 낸다 (v8). 건수·연도 수가 다른 렌더끼리는 비교하지 않고 건수·쪽 범위를 따로 기록 |
| 묶음 점수 | 관문(필수 필드·관계·내구성)을 통과한 서식들끼리의 쌍 평균. 통과 서식 1개면 점수 없음 |

### 3.5 표 구조 재현 Ĝ (생성 능력, 보조 Ŝ)

| 항목 | 내용 |
|---|---|
| 뜻 | 예시 표의 행별 칸 나뉨·열 정렬·병합이 서식 렌더에 얼마나 재현됐나 |
| 계산 | [grid2d.py](../expA/tools/grid2d.py): 두 그림에서 같은 방법으로 괘선 검출 → 전폭 가로선으로 구역 나눔 → 구역별 격자·병합 → GriTS_Top 방식 2D 맞춤. Ĝ = 2·Σ일치 / (양쪽 격자칸 수 합). Ŝ 는 행 띠별 칸 수 서열 비교 ([structure.py](../expA/tools/structure.py)) |
| 진단 | `different_cells`, `changed_blocks` (어느 블록 어느 칸이 다른지). `python expA/tools/grid2d.py a.png b.png --explain out.png` 로 빨간 칸 그림 |
| 보류 | 예시 격자칸 15개 미만 (괘선 없는 서식) |
| 상태 | **조건부 사용 가능 (v8 선 검출)**: 값·모양 1.00, 구조 변경은 원본보다 낮음, 합치기 단조, 연회색 괘선 1.00 (v7 에선 0). **회전 워터마크가 있으면 0.83–0.98 로 떨어짐** → 워터마크 요소를 지운 렌더로 잴 것. 작은 변화에는 0.93–0.99 로만 반응하므로 `different_cells` 를 같이 볼 것. **가변 영역(반복 행·열)에는 쓰지 말 것** (정상 확장을 0.69–0.89 로 깎음, 6절) |
| 선 검출 | [structure.py](../expA/tools/structure.py) `LINES="v8"`: 배경(90 백분위)보다 40 어두우면 선 후보, 두께 4px 이하만. v7 재현은 `LINES="v7"` (고정 기준 160) |
| 해석 | 원본 재현용 서식에만 기준으로 쓴다. 의도적 변형 서식은 낮은 게 정상 |

## 6. 가변 표 (행·열 확장)

정부·금융 서식에는 입력 건수만큼 행이 늘어나는 표(거래내역), 연도만큼 열이 늘어나는 표가 있다. 이 영역은 **원본 한 장의 모양이 아니라 "입력 데이터 + 서식 규칙"에서 기대되는 결과**로 평가한다. 근거: [v8 결과](expA_v8_results.md).

**서식 규칙 (구역마다 기록)**: 가변 방향(행/열), 건을 식별하는 기준, 유지할 관계(합계 행 위치, 머리글 반복 등), 쪽 처리(다음 쪽 연속·별지), 근거와 판정(`허용`: 공식 규정, 또는 생성기 선언 + 예시 그림의 흔적 / `조건부`: 생성기 선언만 / `미확정`: 근거 충돌). `조건부`·`미확정`은 누락·잘림만 채점하고 행 수 변화 적합성은 보류.

**평가용 입력**: 칸마다 서로 다른 4글자 이상 ASCII 추적값 (예 `R07C` = 7번째 건 C열, `I3Y2` = 3번째 항목 2번째 연도, 합계 `T91A`). 학습용 값과 분리한다. 건수는 첫 쪽 한계 −1, 한계, 쪽을 넘는 수(행이 실제로 다음 쪽에 가는지 그림으로 확인), 여러 쪽.

**지표** ([variable_metrics_v8.py](../expA/tools/variable_metrics_v8.py), 최종 그림만 사용):

| 지표 | 정의 | 판정 |
|---|---|---|
| V1 필드 보존 | 기대 추적값 중 정확히 한 번 보인 비율, 누락·중복 목록 | **누락·중복 0개**여야 통과 (비율 기준은 한 건 누락을 못 잡음, v8) |
| V2 관계 보존 | 한 번 보인 추적값이 자기 건의 행 띠 안 + 자기 열(쪽마다 정한 열 위치, 또는 가장 가까운 연도 머리글)에 있는 비율 | 1.00 |
| V3 내구성 | 정상 값 렌더의 쪽마다: 쪽 넘침 없음 + 잘린 값 칸 없음. 쪽 수 증가는 감점 아님 | 통과 |
| V4 다양성 | 같은 입력일 때만 비교, 건수가 다르면 null | — |
| V5 표 구조 | 규칙 점검 통과 비율: 반복 행 칸 수, 둘째 쪽부터 머리글 반복, 합계 행 위치 / 본문 행 칸 수 = 기준 + 늘어난 열, 연도 머리글이 하나의 상위 병합 칸 안 | 1.00 |

OCR: tesseract(eng), 괘선 제거, 배율·psm 5가지 판독을 자리별 다수결, 글자 높이 중앙값 1.6배 초과 상자 제외, 칸 구조도 OCR 과 **같은 2배 렌더**에서. 2글자 추적값·굵은 글자는 오인식이 잦다.

**상태**: 카드명세서(docgen)·연도별 실적표 확인 세트 13사례 중 12개 기대대로 (나머지 1개는 사례 설계 오류). 정상 확장(22→47건, 1→2쪽, 연도 2→6)에서 오탐 0, 버그(중복·누락·쪽 나눔 없음·머리글 반복 없음·값 밀림·머리글 뒤바뀜·상위 머리글 밖·오른쪽 잘림)는 해당 지표만 반응.

```bash
python expA/tools/variable_v8.py --docgen <document_gen> --n-fit 22 --confirm2
python expA/tools/render_v8.py --chromium <chrome> --tables card_c2 yearly_c2
python expA/tools/variable_metrics_v8.py --set confirm2 --output results.json
```

## 4. 검증 이력 요약

| 버전 | 문서 | 핵심 |
|---|---|---|
| 1–3차 | [expA_results.md](expA_results.md), [v2](expA_results_v2.md), [v3](expA_results_v3.md) | 추적값 정답으로 지표 정의 다듬기, Ĝ 도입 |
| v4 | [expA_fidelity_v4.md](expA_fidelity_v4.md) | 충실도를 필드 보존 / 관계 보존으로 분리 |
| v5 | [expA_metric_audit_v5.md](expA_metric_audit_v5.md) | 쪽 관문, ID 기반 다양성, 블록별 진단 |
| v6 | [expA_pixel_validation_v6.md](expA_pixel_validation_v6.md) | OCR·육안으로 생성물 27개 대조 (795/807) |
| v7 | [expA_v7_results.md](expA_v7_results.md) | 일부러 만든 높음·낮음 사례: 관계·내구성 통과, 필드 보존 실패, 다양성·표 구조 조건부 |
| v9 | [expA_v9_results.md](expA_v9_results.md) | 실물 서식 6종 × 생성기 3개 vs 독립 판정: 6개 가설 모두 실패. 조작 반응은 유지, 원인 3가지 특정 |
| v8 | [expA_v8_results.md](expA_v8_results.md) | 짝짓기 v8 로 필드 보존 회복(재판독 0.96–1.00), 연회색 괘선 해결·워터마크 미해결, 가변 표 지표 V1–V5 확인 |
