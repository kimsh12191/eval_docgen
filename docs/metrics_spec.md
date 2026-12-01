# 서식 생성 평가 지표 명세 (현행판)

이 문서는 현재 채점 명령과 점수 해석을 설명한다. 최신 수치와 확인 범위는 [README](../README.md), 이미지 대조는 [현재 보고서](../reports/README.md)에 있다. 이전 버전의 설계와 수치는 검증 이력에 별도로 남아 있다.

## 0. 무엇을 평가하나

- 입력: **예시 문서 그림 1장(여러 쪽 가능)** → 생성기가 만든 **HTML 서식 여러 개** (값 칸은 `data-field="<id>"` 로 표시, 예시의 값을 채운 상태로 렌더할 수 있어야 함).
- 목적: 원본 보존, 다시 채웠을 때의 렌더 품질, 생성본 간 배치 차이를 측정한다. 필드와 주요 구역은 원본·생성 이미지의 독립 판독이 필요하다.
- 축: 충실도(필드 보존, 필드–값 관계 보존) · 생성 능력(내구성, 표 구조 재현) · 다양성 · 원본 대비 문서 전체 구조.
- 여섯 지표는 서로 다른 속성을 측정하므로 점수를 평균 내지 않는다. 선별 규칙은 [training_data_selection.md](training_data_selection.md).

## 1. 준비

```bash
pip install numpy opencv-python-headless pillow beautifulsoup4 apted
# Chromium: Playwright 번들 경로 예 /opt/pw-browsers/chromium-1243/chrome-linux64/chrome
```

필드·값 관계 및 전체 구조는 동일한 판독 지침을 원본 이미지와 생성 렌더 이미지 각각에 적용한다. `--keep-png`로 생성 렌더를 저장한다. [필드 판독](../expA/prompts/reader_fidelity_current.md) · [주요 구역 판독](../expA/prompts/reader_document_structure.md)

## 2. 한 번에 계산

```bash
python expA/tools/score_template.py \
  --template gen/t1.html --source-png example_p1.png \
  --source-read example_read.json --template-read t1_read.json \
  --peers gen/t2.html gen/t3.html \
  --chromium <chromium> --keep-png t1_png --output t1_scores.json
```

출력 키: `field_preservation`, `relation_preservation`, `robustness`, `diversity_to_peers`, `table_structure`, `document_structure`. 필드 판독 JSON이 없으면 필드·관계 결과를 생략한다. 구역 판독 JSON이 없으면 전체 구조에 `missing_structure_reads`를 표시한다. `--keep-png`로 렌더를 얻어 판독한 뒤 JSON을 전달해 다시 실행한다.

문서 전체 구조는 `--source-structure source-regions.json --template-structure generated-regions.json`을 함께 추가해 계산한다. [구역 판독 지침](../expA/prompts/reader_document_structure.md) · [여섯 지표의 이미지 대조 보고서](../reports/index.html)

## 3. 지표별 명세

### 3.1 필드 보존 (충실도)

| 항목 | 내용 |
|---|---|
| 뜻 | 예시에 보이는 필드(라벨이 붙은 입력 칸, 표의 데이터 칸)가 서식에도 칸으로 남았는가. 값이 비어도 칸이 있으면 보존 |
| 입력 | 예시 판독 JSON, 서식 렌더 판독 JSON |
| 계산 | [fidelity_current.py](../expA/tools/fidelity_current.py)가 표기를 정규화한다. 중복 라벨은 양쪽에서 일치하는 구역 역할을 우선하며, 같은 라벨의 후보를 머리글과 순서로 대응한다. 점수는 대응된 원본 필드 수를 판독된 원본 필드 수로 나눈다. |
| 보류 | 한쪽 판독이 `complete:false`이면 `field_preservation_final`은 null이다. 관측된 대응 비율과 미대응 수는 별도 출력한다. |
| 상태 | 원본 판독의 라벨 표기와 필드 단위에 민감하다. 대조군의 삭제·빈칸·미검출 결과는 현재 보고서를 참조한다. |
| 이전 | v7 짝짓기(fidelity.py)는 구역·머리글 정확 일치를 요구해 재판독도 0.13 까지 떨어졌음 ([v7 결과 3.1](expA_v7_results.md)) |

### 3.2 필드–값 관계 보존 (충실도)

| 항목 | 내용 |
|---|---|
| 뜻 | 짝 지은 칸에 예시의 그 칸 값이 들어 있는가. 빈 칸은 비어 있어야 함 |
| 계산 | 짝마다 correct / missing_value / wrong_value / unexpected_value / unreadable. 점수 = correct / (짝 − unreadable). 값 비교는 유니코드 정규화·공백 정리, `%`·`년` 단위 표기만 허용 |
| 상태 | 현재 명령은 대응을 확정한 뒤 값을 비교한다. 관측된 칸 중 일치율과 읽은 원본 전체에 대한 확인율을 함께 출력한다. 자동 판독과 행 대응이 주요 한계다. |
| 주의 | 짝이 된 칸만 본다. 필드 보존이 낮으면 분모가 작아진다 → 짝 수(`d`)를 같이 보고 |

### 3.3 내구성 (생성 능력)

| 항목 | 내용 |
|---|---|
| 뜻 | 값이 길어져도 깨지지 않는가 |
| 계산 | Chromium 렌더. 정상 값과 긴 값(원래 ×3, 최소 24자)으로 각각. **값 칸 내구성** = 잘림·겹침·쪽 너비 넘침 없는 값 칸 비율 (워터마크·체크 기호 제외). **쪽 관문** = 두 렌더 모두 A4 높이(×1.03)를 넘는 글자가 없음 |
| 도구 | [render_audit_v5.py](../expA/tools/render_audit_v5.py), `evaluate_v5.robust` |
| 상태 | 정상 줄바꿈과 잘림을 구별한 대조 사례가 있다. 값 요소 자체의 overflow를 놓친 사례도 있다. 전체 점수 외에 `clipped_field_count`와 `field_defects`를 확인한다. |
| 해석 | 둘을 따로 본다. `clip` 처럼 잘라서 쪽 넘침을 숨기는 서식은 쪽 관문은 통과하고 값 칸 점수가 떨어진다. 원본 서식도 긴 값에서 실패할 수 있다 (급여명세서·원천징수) |

### 3.4 다양성

| 항목 | 내용 |
|---|---|
| 뜻 | 같은 예시에서 나온 서식들이 배치가 얼마나 다른가 (모양·색·값 변화는 다양성 아님) |
| 계산 | [layout_v5.py](../expA/tools/layout_v5.py) `layout_distance`. 공통 필드의 페이지와 좌표를 사용한다. 같은 페이지의 공통 평행 이동을 보정한 뒤, 페이지 이동 또는 위치 변화 비율과 상대 관계 변화 비율을 평균한다. 공통 ID 4개 미만이면 null이다. |
| 사용 조건 | 같은 예시와 입력 데이터를 사용한 생성본을 비교한다. `--peer-input-manifest`에서 공통 입력을 확인하면 대응 앵커 4개 이상과 커버리지 80% 이상이 필요하다. manifest 없이 실행하면 렌더의 필드·값 일치를 비교 조건으로 사용한다. |
| 상태 | 전체 이동과 블록 이동을 구분하는 대조 결과가 있다. 공통 필드를 대응하지 못하면 보류하며, 문서 일부의 큰 변화가 전체 점수에 작게 나타날 수 있다. |
| 묶음 점수 | 관문(필수 필드·관계·내구성)을 통과한 서식들끼리의 쌍 평균. 통과 서식 1개면 점수 없음 |

### 3.5 표 구조 재현 Ĝ (생성 능력, 보조 Ŝ)

| 항목 | 내용 |
|---|---|
| 뜻 | 예시 표의 행별 칸 나뉨·열 정렬·병합이 서식 렌더에 얼마나 재현됐나 |
| 계산 | [grid2d.py](../expA/tools/grid2d.py): 두 그림에서 같은 방법으로 괘선 검출 → 전폭 가로선으로 구역 나눔 → 구역별 격자·병합 → GriTS_Top 방식 2D 맞춤. Ĝ = 2·Σ일치 / (양쪽 격자칸 수 합). Ŝ 는 행 띠별 칸 수 서열 비교 ([structure.py](../expA/tools/structure.py)) |
| 진단 | `local_change`, 원본·후보 각각의 변경 블록 수와 격자 위치 수를 기록한다. `python expA/tools/grid2d.py a.png b.png --explain out.png` 로 빨간 칸 그림 |
| 보류 | 예시 격자칸 15개 미만 (괘선 없는 서식) |
| 상태 | 장식선과 실제 경계 변화에 대한 대조 결과가 있다. 검출한 괘선이 격자 구조 변화로 반영되지 않아 단일 병합을 놓칠 수 있다. 가변 행·열은 6절의 규칙 기반 지표로 평가한다. |
| 선 검출 | [structure.py](../expA/tools/structure.py) `LINES="v8"`: 배경(90 백분위)보다 40 어두우면 선 후보, 두께 4px 이하만. v7 재현은 `LINES="v7"` (고정 기준 160) |
| 해석 | 원본 재현용 서식에만 기준으로 쓴다. 의도적 변형 서식은 낮은 게 정상 |

### 3.6 문서 전체 구조

| 항목 | 내용 |
|---|---|
| 입력 | 원본과 생성 렌더의 구역 판독 JSON 두 개 |
| 계산 | [document_structure.py](../expA/tools/document_structure.py)가 이름과 역할을 기준으로 구역을 대응한다. 구역 보존율, 읽는 순서와 배치·페이지·계층·연속 관계 일치율, 구역쌍의 관측 범위를 출력한다. |
| 해석 | 순서 관계가 같은 상태에서 구역 간 여백만 바뀌면 점수가 유지될 수 있다. 구역 대응이 부족하면 부분 결과 또는 보류를 낸다. |
| 상태 | 수동 구역 주석으로 계산을 확인했다. 자동 구역 탐지의 정확도는 확인되지 않았다. |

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
