# 서식 생성 평가 지표 명세 (현행판)

이 문서 하나로 다섯 지표를 계산하고 해석할 수 있게 정리했다. 실험 경과는 각 절의 "근거" 링크에 있다. 최종 갱신: v7 ([결과](expA_v7_results.md)).

## 0. 무엇을 평가하나

- 입력: **예시 문서 그림 1장(여러 쪽 가능)** → 생성기가 만든 **HTML 서식 여러 개** (값 칸은 `data-field="<id>"` 로 표시, 예시의 값을 채운 상태로 렌더할 수 있어야 함).
- 목적: 이 서식들이 KIE 학습 데이터 생성기로 쓸 만한가. 사람·정답 없이 점수로 낸다.
- 축: 충실도(필드 보존, 필드–값 관계 보존) · 생성 능력(내구성, 표 구조 재현) · 다양성.
- 다섯 점수를 평균 내지 않는다. 선별 규칙은 [training_data_selection.md](training_data_selection.md).

## 1. 준비

```bash
pip install numpy opencv-python-headless pillow beautifulsoup4 apted
# Chromium: Playwright 번들 경로 예 /opt/pw-browsers/chromium-1243/chrome-linux64/chrome
```

판독기(필드 보존·관계 보존에만 필요): 그림을 읽는 VLM 에 [reader_fidelity_v4.md](../expA/prompts/reader_fidelity_v4.md) 를 주고 **예시 그림**과 **서식 렌더 그림**을 각각 따로(독립 호출) 읽혀 JSON 두 개를 얻는다. HTML 이나 정답은 보여주지 않는다. 서식 렌더 그림은 아래 명령의 `--keep-png` 로 얻는다.

## 2. 한 번에 계산

```bash
python expA/tools/score_template.py \
  --template gen/t1.html --source-png example_p1.png \
  --source-read example_read.json --template-read t1_read.json \
  --peers gen/t2.html gen/t3.html \
  --chromium <chromium> --keep-png t1_png --output t1_scores.json
```

출력 키: `field_preservation`, `relation_preservation`, `robustness`, `diversity_to_peers`, `table_structure`. 판독 JSON 을 안 주면 앞의 둘은 빠진다. 판독은 렌더 그림이 있어야 하므로 보통 ① `--keep-png` 로 한 번 돌려 그림을 얻고 ② 판독 후 ③ 다시 돌린다.

## 3. 지표별 명세

### 3.1 필드 보존 (충실도)

| 항목 | 내용 |
|---|---|
| 뜻 | 예시에 보이는 필드(라벨이 붙은 입력 칸, 표의 데이터 칸)가 서식에도 칸으로 남았는가. 값이 비어도 칸이 있으면 보존 |
| 입력 | 예시 판독 JSON, 서식 렌더 판독 JSON |
| 계산 | [fidelity.py](../expA/tools/fidelity.py) `score` + [fidelity_v5.py](../expA/tools/fidelity_v5.py) 별칭. 라벨(공백·대소문자 무시)·구역·머리글로 1:1 짝. **값·좌표는 짝짓기에 안 씀**. 점수 = 짝 지은 예시 필드 / 예시 필드 |
| 보류 | 한쪽 판독이 `complete:false` 이거나 후보가 여럿(모호)이면 `field_preservation_final` 은 null, 확인 비율만 냄 |
| 상태 | **사용 불가 (v7 실패)**. 판독기가 구역 이름·머리글을 매번 다르게 적어, 같은 원본 재판독도 0.13–1.00. 원인과 고칠 방향: [v7 결과 3.1](expA_v7_results.md) |
| 임시 사용 | 표가 적은 서식(재직증명서·해외송금)에서는 0.92–1.00 으로 안정. 표가 많은 서식에서는 점수 대신 `field_counts` 의 missing 목록을 사람이 훑는 진단용으로만 |

### 3.2 필드–값 관계 보존 (충실도)

| 항목 | 내용 |
|---|---|
| 뜻 | 짝 지은 칸에 예시의 그 칸 값이 들어 있는가. 빈 칸은 비어 있어야 함 |
| 계산 | 짝마다 correct / missing_value / wrong_value / unexpected_value / unreadable. 점수 = correct / (짝 − unreadable). 값 비교는 유니코드 정규화·공백 정리, `%`·`년` 단위 표기만 허용 |
| 상태 | **사용 가능 (v7 통과)**: 비우거나 바꾼 값 53/53 검출, 오탐 4% (체크 상자 표기 차이) |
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
| 상태 | **조건부 사용 가능**: 배치 변경 0.44–0.91 ≫ 모양 변경 0.00 (4/4 서식에서 순서 맞음) |
| 묶음 점수 | 관문(필수 필드·관계·내구성)을 통과한 서식들끼리의 쌍 평균. 통과 서식 1개면 점수 없음 |

### 3.5 표 구조 재현 Ĝ (생성 능력, 보조 Ŝ)

| 항목 | 내용 |
|---|---|
| 뜻 | 예시 표의 행별 칸 나뉨·열 정렬·병합이 서식 렌더에 얼마나 재현됐나 |
| 계산 | [grid2d.py](../expA/tools/grid2d.py): 두 그림에서 같은 방법으로 괘선 검출 → 전폭 가로선으로 구역 나눔 → 구역별 격자·병합 → GriTS_Top 방식 2D 맞춤. Ĝ = 2·Σ일치 / (양쪽 격자칸 수 합). Ŝ 는 행 띠별 칸 수 서열 비교 ([structure.py](../expA/tools/structure.py)) |
| 진단 | `different_cells`, `changed_blocks` (어느 블록 어느 칸이 다른지). `python expA/tools/grid2d.py a.png b.png --explain out.png` 로 빨간 칸 그림 |
| 보류 | 예시 격자칸 15개 미만 (괘선 없는 서식) |
| 상태 | **조건부 사용 가능**: 값·모양·워터마크 1.00, 구조 변경은 모두 원본보다 낮음, 합치기 단조. **연회색(#b4b4b4 등) 괘선은 못 봄 → 0** (v7). 작은 변화에는 0.93–0.99 로만 반응하므로 `different_cells` 를 같이 볼 것 |
| 해석 | 원본 재현용 서식에만 기준으로 쓴다. 의도적 변형 서식은 낮은 게 정상 |

## 4. 검증 이력 요약

| 버전 | 문서 | 핵심 |
|---|---|---|
| 1–3차 | [expA_results.md](expA_results.md), [v2](expA_results_v2.md), [v3](expA_results_v3.md) | 추적값 정답으로 지표 정의 다듬기, Ĝ 도입 |
| v4 | [expA_fidelity_v4.md](expA_fidelity_v4.md) | 충실도를 필드 보존 / 관계 보존으로 분리 |
| v5 | [expA_metric_audit_v5.md](expA_metric_audit_v5.md) | 쪽 관문, ID 기반 다양성, 블록별 진단 |
| v6 | [expA_pixel_validation_v6.md](expA_pixel_validation_v6.md) | OCR·육안으로 생성물 27개 대조 (795/807) |
| v7 | [expA_v7_results.md](expA_v7_results.md) | 일부러 만든 높음·낮음 사례: 관계·내구성 통과, 필드 보존 실패, 다양성·표 구조 조건부 |
