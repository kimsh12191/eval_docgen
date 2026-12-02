# 현행 일곱 지표 명세

공식 실행 진입점은 `skills/docgen-eval/scripts/score7.py`다. M4는 Topology/Geometry, M6는 Typed Layout IoU를 사용한다. 과거 U2 구조 점수를 기본값으로 쓰지 않는다.

## 지표와 구현

| 지표 / 결과 키 | 평가 대상 | 계산 코드 | 필요한 입력 |
|---|---|---|---|
| M1 `M1_field_preservation` | 원천 필드 보존 | `metrics7.py` | 고정 기준·후보 필드 판독 |
| M2 `M2_relation` | 필드–값 연결 | `metrics7.py` | 기대 값이 포함된 기준·후보 판독 |
| M3 `M3_robustness` | 긴 값 등의 렌더 내구성 | `metrics7.py` | 정상/스트레스 manifest + 픽셀 상자 판독 |
| M4 `M4_table_structure` | 표 내부 Local 물리 구조 | `m4_grid.py`, `m4_geometry.py`, `m4_effective.py` | 독립 grid/축 판독 + 선택적 훼손 감사 근거 |
| M5 `M5_diversity` | 유효한 생성본들의 배치 다양성 | `metrics7.py` | 같은 입력의 복수 생성본 + manifest + 주석 검증 |
| M6 `M6_document_structure` | 문서 전체 Global 배치 | `m6_layout.py` | 독립 typed region 판독 |
| M7 `M7_annotation` | 학습 주석과 화면 일치 | `metrics7.py` | manifest + 픽셀 상자 판독 + 독립 필드 판독 |

코드 경로는 모두 `skills/docgen-eval/scripts/` 기준이다. M1/M2/M3/M5/M7와 reconcile의 기존 계산식은 변경하지 않았다. 세부 U2 계산 설명은 [교체 전 명세](../history/legacy_u2/metrics_spec_before_integration.md)에 보존했다.

### M1/M2/M3/M5/M7의 유지 범위

- M1: 기준 필드 재현율과 정밀도/F1, unknown의 하한·상한. unknown 비율 5%를 넘으면 주 점수 null.
- M2: correct/format_equiv/near를 기존 구현대로 성공에 포함한다. 누락 필드는 별도 집계하고 빈 서식은 N/A다. 이 규칙의 숫자·누락·빈칸 반례는 미해결이다.
- M3: 정상 렌더에서 맞던 필드가 스트레스에서도 보이는 생존율. 정상 일치율 0.9 미만은 baseline_failed. 누락 판독 반례는 미해결이다.
- M5: 기존 manifest 기반 배치 거리와 관문을 유지했다. 새 집합 다양성 설계와 관문 결함 수정은 별도 작업이다.
- M7: manifest 위치의 값과 독립 판독의 필드 의미를 비교하는 기존 구현을 유지했다. 미판독·의미 판정 반례는 미해결이다.

이 정의는 현재 구현을 설명한다. 안전성 승인 또는 KIE 학습 효과 검증을 뜻하지 않는다. [G1–G7 반례](u2_gpt_followup.md).

## M4: Local Topology / Geometry

- `topology`: 익명 셀 grid의 GriTS-Top. 표 내부 병합·행·열 구조를 비교한다.
- `geometry`: 표 내부 축을 정규화한 GriTS-Loc. 셀 상대 폭·높이와 구조 차이가 반영된다. 문서 내 표의 절대 위치는 비교하지 않는다.
- 두 점수는 별도로 보고한다. M4의 최상위 `score`는 null이며 임의의 평균 점수를 만들지 않는다.
- `effective`: 독립적인 훼손 감사 근거를 제공했을 때만 계산한다. 실제 구조 훼손/누락은 0점, 미판독은 별도 상태로 남기고 보수 하한·상한·coverage를 함께 표시한다.
- 상위 `status`: 두 구성요소가 측정되면 compared, 일부 미판독/축 누락/범위 미확정이면 partial, 닫힌 빈 표 인벤토리 쌍이면 not_applicable.
- 표준 grid 입력만 있고 축이 없으면 Topology는 계산하되 Geometry는 unknown/partial로 남는다.

[Grid 정의](m4_grid.md), [Geometry와 훼손 정책](m4_geometry.md), [판독 프롬프트](../skills/docgen-eval/references/m4_reader_prompt.md).

## M6: Global Typed Layout IoU

heading/table/text/graphic 영역을 페이지별로 비교한다. 타입별 교집합 면적 합 ÷ 합집합 면적 합을 계산하고 페이지 평균을 낸다. 누락·추가 페이지는 0점이다. 불완전 판독은 partial 및 score null, 닫힌 빈 문서 쌍은 not_applicable이다.

M6는 표 내부 셀이나 필드 의미, 렌더 결함을 대신 측정하지 않는다. [상세 정의](m6_layout.md), [판독 프롬프트](../skills/docgen-eval/references/m6_reader_prompt.md).

## 입력 스키마

| 입력 | 스키마 / 좌표 |
|---|---|
| `--reference`, `--candidate` | schema_version 1, fields/tables/regions, bbox [0,1]. 기준은 판정 후 고정 |
| `--m4-reference`, `--m4-candidate` | complete / unknown_ids / tables[id,grid,x_edges,y_edges]. 축은 표 내부에서 정규화 |
| `--damage-evidence` | table ID → 실제 관찰한 구조 훼손 사유의 JSON 객체 |
| `--m6-reference`, `--m6-candidate` | complete / pages[regions[type,bbox]], bbox [0,100] |
| manifest / boxes / stress / peer | 기존 U2 스키마와 CLI 인수 유지 |

필드 판독의 tables/regions를 새 구조 입력으로 자동 변환하지 않는다. 서로 다른 판독 목적과 스키마다. 모든 입력은 같은 원천·후보 문서 쌍을 가리켜야 한다.

## 통합 실행

```bash
python skills/docgen-eval/scripts/score7.py \
  --reference work/reference.json --candidate work/candidate.json \
  --m4-reference work/original_grid.json --m4-candidate work/generated_grid.json \
  --damage-evidence work/damage.json \
  --m6-reference work/original_layout.json --m6-candidate work/generated_layout.json \
  --manifest gen.manifest.json --boxes work/boxes.json \
  --output work/scores.json
```

- 각 구조 입력의 reference/candidate는 쌍으로 제공한다. 하나만 주면 실행 오류다.
- M4/M6 판독 입력이 없으면 해당 지표는 `not_run`. 과거 구조 점수로 대체하지 않는다.
- 감사하지 않았다면 `--damage-evidence`를 생략한다. `{}`는 감사 결과 확인된 훼손이 없다는 뜻이다. M4 판독 없이 훼손 근거만 제공할 수 없다.
- M3: `--stress NAME BASE_MANIFEST BASE_BOXES STRESS_MANIFEST STRESS_BOXES`를 반복 제공한다.
- M5: `--peer`, `--peer-manifest`, `--peer-boxes`, `--input-id`, `--peer-input-id`.

상자 판독과 카탈로그 생성은 [SKILL.md](../skills/docgen-eval/SKILL.md)의 명령을 따른다. 숫자는 결과 JSON에서 가져온다. 일곱 점수를 평균하지 않는다.

## 독립 실행과 이전 버전

M4/M6 독립 계산 명령은 그대로 유지하며, 통합 실행과 같은 계산 함수를 사용한다. M4 독립 결과에도 최상위 metric/status/score/validated 메타데이터를 추가했고, 기존 topology/geometry/effective 키는 유지했다.

과거 U2 결과 재현은 [history/legacy_u2](../history/legacy_u2/README.md)에서 한다. 기존 `--m4-reference/--m4-candidate` 옵션은 이제 최신 Topology+Geometry 입력이다. Topology만 따로 계산하려면 `m4_grid.py`를 실행한다.

M4/M6 `validated: false`는 유지한다. 계산기 연결 검증과 Reader/측정 타당성 검증은 별개다. [통합 검증 기록](../experiments/structure_integration_20261202/README.md).

## M5 experimental v2 (latest design, standalone)

[Semantic Component Diversity v2](m5_component_diversity.md) is the latest experimental M5 definition. Four distances: inventory, semantic local pattern, identity-matched placement and directional relation. Strict external audit and trusted input contract; no scalar average. The earlier physical M5 and U2 peer path are legacy. `score7.py` is not yet connected to v2; run the independent v2 CLI. [Controlled experiment](../experiments/m5_component_20261202/README.md). M4/M6 unchanged.
