# 일곱 지표 명세 (현행)

생성기가 만든 HTML 서식이 **KIE 학습 데이터 생성기로 쓸 만한지**를 사람 정답 없이 점수로 낸다. 지표 정의는 이 문서에만 둔다. 계산 코드는 [skills/docgen-eval/scripts/metrics7.py](../skills/docgen-eval/scripts/metrics7.py)이고, 실행 명령은 [skills/docgen-eval/scripts/score7.py](../skills/docgen-eval/scripts/score7.py)다.

**상태 요약.** 이 상태는 u2 실험 결과다([u2_paper.md](u2_paper.md)). 한계는 [u2_critique.md](u2_critique.md)에 정리했다. 검증에 쓴 것은 우리가 만든 조작 대조군 4종 서식뿐이고, 지표마다 "변해야 하는" 사례가 4–10개다. 실제 생성기 출력과 사람 판정으로는 아직 검증하지 않았다.

| # | 지표 | 묻는 것 | 상태 | 변해야 하는 칸 (스킬 절차) |
|---|---|---|---|---|
| M1 | 필드 보존 | 원본 칸이 남았나 | 사용 가능 | 4/4 |
| M2 | 필드–값 관계 | 값이 맞는 칸에 붙었나 | 사용 가능 | 7/8 |
| M3 | 렌더 내구성 | 긴 값에도 다 보이나 | 사용 가능 (픽셀 판독 필수) | 잘린 칸 13/13 |
| M4 | 표 세부 구조 | 표 구조를 지켰나 | **사용 불가** | 1/5 |
| M5 | 배치 다양성 | 같은 입력의 서식들이 얼마나 다른가 | 조건부 (manifest 좌표 필수) | 7/10 |
| M6 | 문서 구조 | 구역·읽기 순서를 지켰나 | 사용 가능 | 3/4 |
| M7 | 주석–화면 일치 | 생성기가 내보낼 KIE 정답이 화면과 맞나 | 사용 가능 | 8/8 |

점수 일곱 개를 평균하지 않는다. 학습 후보를 고르는 규칙은 [training_data_selection.md](training_data_selection.md)에 있다.

## 1. 입력

평가기는 HTML을 실행하지 않는다. 다음 다섯 가지를 받는다.

| 입력 | 만드는 쪽 | 형식 |
|---|---|---|
| 기준 판독 `reference.json` | 원본 그림을 VLM이 [reader_prompt.md](../skills/docgen-eval/references/reader_prompt.md)로 한 번 읽고, 사람(또는 생성기 정답)이 값을 판정해 고정 | schema_version 1 (fields, tables, regions) |
| 후보 판독 `candidate.json` | 생성 그림을 VLM이 같은 지시문과 **카탈로그**(기준의 ID·라벨만, 값 없음)로 읽음 | 같은 형식 |
| render manifest | 생성 파이프라인이 렌더할 때 내보냄 | `{"fields":[{"id","value","page","bbox"}]}`, bbox는 쪽 비율 |
| 상자 판독 `boxes.json` | [boxes.py](../skills/docgen-eval/scripts/boxes.py) `make`로 manifest 위치를 잘라 번호 붙인 그림 → VLM이 [box_reader_prompt.md](../skills/docgen-eval/references/box_reader_prompt.md)로 읽음 → `collect` | `{"boxes":[{"id","text"}]}` |
| 스트레스 렌더 | 생성 파이프라인이 같은 템플릿에 긴 값(2–3배)을 넣어 다시 렌더 | manifest + 상자 판독 한 벌 더 |

카탈로그는 `python skills/docgen-eval/scripts/read.py --catalog-only --reference reference.json --images x --output catalog.json`으로 만든다.

## 2. 계산 전 정리 (`reconcile`)

1. **반복 행 정렬.** `prefix.N.suffix` 꼴 ID는 반복 행으로 보고, 후보 행을 값이 가장 많이 같은 기준 행에 맞춘다. 판독기가 남은 행을 위치 순으로 번호 매겨 생기는 연쇄 실패를 막는다. 행 안의 짝이 틀리면 여전히 오류로 남는다.
2. **복합 칸 분리.** 한 칸에 두 값이 붙은 경우("소속 / 직위")다. 읽은 값이 자기 기대값과, 판독기가 빠뜨린 칸 기대값을 이은 것과 같으면 둘로 나눈다.

## 3. 지표 정의

### M1 필드 보존
- **재현율** = 후보에 있는 기준 칸 ÷ 기준 칸. 정밀도(extra 칸)와 F1을 함께 보고한다.
- unknown이 5% 이하면 하한·상한의 중간값을 낸다. 5%를 넘으면 None이다.
- **한계:**
  - 라벨이 없는 칸(레터헤드 등)은 판독기가 내용으로 ID를 정한다. 그래서 값이 바뀌면 칸이 빠진 것처럼 보인다.
  - 같은 그림을 다시 읽어도 1칸씩 누락이 나온다.

### M2 필드–값 관계
- 값 있는 기준 칸마다 다음 중 하나로 분류한다.
  - correct
  - format_equiv: 쉼표·날짜 구분자만 다름
  - near: CER ≤ 0.2
  - altered
  - binding_error: 다른 칸의 기대값과 같음
  - value_missing
  - unreadable
- **주 점수** = (correct + format_equiv + near) ÷ 비교한 칸.
- 누락된 칸은 M1에서만 센다. 빈 서식은 N/A다(값을 채운 사본으로 잰다).
- **한계:** 단위 표기("2.87%" 대 "2.87")가 매번 같은 오차를 만든다.

### M3 렌더 내구성
- 템플릿마다 정상 렌더와 스트레스 렌더를 상자 판독한다.
- 정상에서 맞게 보이던 칸 중, 스트레스에서도 값이 그대로 보이는 비율(생존율)을 낸다. 조건이 여럿이면 최솟값을 쓴다.
- 정상 일치율이 0.9 미만이면 `baseline_failed`다.
- **한계:**
  - DOM만으로는 잴 수 없고, 픽셀을 읽어야 한다.
  - 어떤 칸을 얼마나 길게 하느냐에 따라 점수가 달라진다.

### M4 표 세부 구조 (사용 불가)

**신규 실험 경로:** [M4 simple grid / GriTS-Top](m4_grid.md). 아래는 U2 기존 구현의 정의다. 새 방식은 별도 선택 옵션으로 제공되며 합성 계산기 테스트만 통과했다. 실제 판독 및 일반화 검증 전에는 사용 불가 판정을 유지한다.
- 다음 다섯 집합 F1의 평균을 표별로 낸 뒤, 표들을 평균한다.
  - 셀 ID
  - 오른쪽 이웃
  - 아래 이웃
  - span
  - 머리글
- 편집 수(누락·추가 셀, span·머리글 변경)를 함께 보고한다.
- **사용 불가 이유:**
  - VLM의 셀 판독 잡음이 실제 구조 변화와 같은 크기다(같은 그림에서 2–148편집).
  - 카탈로그가 있으면 판독기가 카탈로그를 따라 그리고, 없으면 분산이 더 커진다.
  - 원래 재려던 것은 "값이 올바른 행·열 머리글 아래 있나"인데, 이 정의는 셀 기하만 본다.
- `score7.py`는 값을 내지만 `validated: false`로 표시한다.

### M5 배치 다양성 (조건부)
- 같은 입력의 두 생성물에서 필드 중심 좌표를 쓴다. **manifest 좌표가 있어야 한다.** VLM 좌표 오차는 중앙값 0.04–0.10쪽이다.
- 쪽마다 평행이동 + 균일 배율로 최소제곱 맞춤을 한 뒤, 다음 세 값의 **최댓값**을 낸다.
  - 구역 안 칸 잔차
  - 구역 중심 잔차
  - 칸 읽기 순서 Kendall 거리
- 잔차는 0.25쪽 = 1로 정규화하고 1에서 자른다.
- **관문:** 두 생성물 모두 M1 ≥ 0.95, binding 0, M7 ≥ 0.95여야 한다. 그렇지 않으면 계산하지 않는다.
- **한계:**
  - 상수 0.25, 0.012와 최댓값 집계는 근거 없이 정한 값이다.
  - 중간 크기 차이의 순서가 사람 판단과 맞는지 확인하지 않았다.
  - 시각 스타일(글꼴·괘선·색) 다양성은 재지 않는다.
  - 집합 수준 지표(`set_diversity`: 평균 쌍 거리, 최근접 거리, Vendi)는 구현만 했고 시험하지 않았다.

### M6 문서 구조

**신규 실험 경로:** [M6 coarse typed Layout IoU](m6_layout.md). 아래는 기존 U2 정의. 신규 경로는 별도 CLI이며 13개 합성 테스트와 기존 18개 단회 GPT 판독 실험을 수행했다. 반복 판독 검증 전 자동 승인에 쓰지 않는다.
- 다음 세 값의 평균이다.
  - 1 − 구역 읽기 순서 Kendall 거리
  - 이웃 구역 쌍의 공간 관계 일치율. 공간 관계는 투영 겹침으로 정하고, 0.4–0.6은 애매하다고 보고 뺀다.
  - parent / continuation F1(있을 때만)
- 구역 보존율, kind 일치, 기하(유사변환 후 최대 이동)는 따로 보고한다.
- **한계:**
  - 구역 경계를 판독기가 정한다.
  - 구역이 나뉘거나 합쳐지면 누락으로 처리된다.
  - parent는 카탈로그에 없어 체계적 오차를 만든다.

### M7 주석–화면 일치
- manifest의 값 있는 칸마다 두 가지를 확인한다.
  - (i) 그 위치에 값이 그대로 보이나. 상자 판독 결과로 판정하며, 결과는 ok / hidden / partial / mismatch 중 하나다.
  - (ii) 독립 판독이 같은 ID로 찾은 칸과 값이 같거나, bbox IoU가 0.3 이상인가. 아니면 semantic_mismatch다.
- **점수** = 통과한 칸 비율.
- 그림만 보는 M1–M6으로는 주석 오류를 볼 수 없다. 주석 ID만 바꾼 변형에서 M1–M6은 모두 그대로였다.
- **한계:**
  - 시험한 결함은 주석 ID 교환과 값 숨김 두 가지뿐이다.
  - 라벨 없는 칸과 단위 표기에서 오탐이 난다.

## 4. 실행

```bash
PYTHONPATH=skills/docgen-eval/scripts python -m unittest discover -s tests/unit -p 'test_*.py'
```

```bash
python skills/docgen-eval/scripts/boxes.py make --manifest gen.manifest.json --pages gen_p1.png --outdir work/boxes
```

VLM이 `work/boxes/sheet_*.png`를 `box_reader_prompt.md`로 읽어 `work/box_read.json`에 저장한다. 그다음 번호를 칸 ID로 되돌린다.

```bash
python skills/docgen-eval/scripts/boxes.py collect --key work/boxes/key.json --read work/box_read.json --output work/boxes.json
```

```bash
python skills/docgen-eval/scripts/score7.py --reference work/reference.json --candidate work/candidate.json \
  --manifest gen.manifest.json --boxes work/boxes.json \
  --stress long base.manifest.json base_boxes.json long.manifest.json long_boxes.json \
  --peer work/peer.json --peer-manifest peer.manifest.json --peer-boxes peer_boxes.json \
  --input-id run01 --peer-input-id run01 --output work/scores.json
```

입력이 없는 지표는 `not_run`이나 `no_peer`로 남는다. 값을 지어내지 않는다.
