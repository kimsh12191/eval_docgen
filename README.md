# eval_docgen

원천 문서를 보고 생성한 HTML 서식이 KIE 학습데이터로 쓸 만한지 평가하는 프로젝트다. M1–M5의 다섯 지표로 평가한다. 평가는 원본과 생성 문서를 **렌더한 이미지**로 한다. 모델(VLM)이 이미지를 읽고, 점수는 코드가 계산한다. HTML 소스는 정답으로 쓰지 않는다.

## 지표

| 지표 | 보는 것 | 동작 방식 | 상태 |
|---|---|---|---|
| M1 Semantic | 업무 필드와 관계, 기록의 의미가 보존됐는가 | 원본 섹션을 기준으로 생성본을 대조하고 필드 누락·추가, 관계 누락·추가, 기록 오류를 재확인한다 | 파이프라인 구현 |
| M2 Local | 표·키-값 영역 내부가 보존됐는가 | 대응 영역의 라벨 위치와 공통 격자에서의 셀 분할·병합·재구획을 검사한다 | 파이프라인 구현 |
| M3 Global | 문서 전체의 배치가 보존됐는가 | 최상위 블록의 원본 위치와의 겹침 및 블록 쌍의 가로·세로 관계를 검사한다 | 파이프라인 구현 |
| M4 Diversity | 같은 내용으로 여러 개를 생성했을 때 구조가 충분히 다양한가 | M1로 내용이 같은지 확인한 뒤, M2·M3 결과와 그룹 구성을 써서 생성물 집합의 다양성을 계산한다 | 연구용 계산기 구현, 운영 기준 미정 |
| M5 Robustness | 값이 길어지거나 행·페이지가 늘어도 내용과 렌더링이 유지되는가 | 같은 서식에 정해진 확장 조건을 넣어 렌더하고, 조건마다 M1으로 보존 여부를 확인한다 | 설계 단계, 계산기 없음 |

[M1~M3 파이프라인 평가 가이드](docs/index.html)를 브라우저에서 열면 계산식과 판정 예시를 볼 수 있다. 각 지표의 종합점수는 세부 결함 수를 합산해 계산한다. 지표 간 통합 점수는 없다. [이전 5개 지표 명세](legacy/docs/metrics.md)는 보관용이다.

## 실행 위치

| 지표 | 스킬 (에이전트가 지시문을 따라 실행) | 파이프라인 (단계를 코드로 고정) |
|---|---|---|
| M1 | [skills/docgen-m1-semantic](skills/docgen-m1-semantic/SKILL.md) | [pipelines/m1_semantic](pipelines/m1_semantic/README.md) |
| M2 | [skills/docgen-m2-local](skills/docgen-m2-local/SKILL.md) | [pipelines/m2_local](pipelines/m2_local/README.md) |
| M3 | [skills/docgen-m3-global](skills/docgen-m3-global/SKILL.md) | [pipelines/m3_global](pipelines/m3_global/README.md) |
| M4 | [skills/docgen-m4-diversity](skills/docgen-m4-diversity/SKILL.md) | 없음 |
| M5 | [skills/docgen-m5-robustness](skills/docgen-m5-robustness/SKILL.md) | 없음 |
| 여러 지표를 한 번에 | [skills/docgen-eval](skills/docgen-eval/SKILL.md) (요청한 지표의 스킬로 연결) | 없음 |

- **스킬:** 에이전트(Claude Code 등)가 `SKILL.md`를 읽고 판독, 대응, 계산을 수행한다. 판단 순서와 세부 재량은 에이전트에게 맡긴다.
- **파이프라인:** 모델이 하는 일을 정해진 호출로 나누고 집계는 Python이 한다. 모델 호출이 어댑터 한 곳에만 있어서, 내부망 vLLM 같은 다른 모델로 바꿔 실행할 수 있다. 공통 사용법과 설정은 [pipelines/README.md](pipelines/README.md)에 있다.
- **M1 측정과 보고서:** 원본 폴더와 생성 폴더를 주면 이름이 같은 문서끼리 짝지어 측정하고, 쌍별 점수와 이미지를 담은 `report.html`을 만든다. 원본은 PNG, 생성 문서는 PNG 또는 HTML이다.
- **M1 지표 검증:** 조작 내용을 아는 통제 데이터 336쌍([datasets/m1_controlled_v41](datasets/m1_controlled_v41/README.md))으로 측정한 뒤, [정답 대조 도구](experiments/EVALUATION/m1_controlled_validation/README.md)로 측정이 맞는지 확인한다.

M1에서 두 방식을 같은 모델로 비교한 결과는 [실험 결과](experiments/EVALUATION/m1_skill_vs_pipeline/RESULTS.md)에 있다. 두 방식의 결과는 같지 않았다. 가장 큰 원인은 독립 판독마다 필드를 나누는 단위가 달라지는 것이었다.

## 폴더

| 경로 | 내용 |
|---|---|
| `skills/` | 지표별 스킬: 지시문, 명세, 계산 스크립트 |
| `pipelines/` | 지표별 고정 파이프라인 코드와 지표 공통 코드 ([pipelines/README.md](pipelines/README.md)). 현재 M1, M2 작업 중 |
| `docs/` | M1~M3 파이프라인 평가 가이드 |
| `datasets/` | 평가에 쓰는 원본·생성 문서 쌍 |
| `experiments/` | 지표 검증 실험: 판독 결과, 코드, 결과 문서 |
| `technical_report/` | 지표별 기술 보고서 |
| `reports/` | 비교 보고서 |
| `legacy/` | 이전 체계의 코드·실험·문서·보고서·테스트 ([legacy/README.md](legacy/README.md)). 현행 평가는 읽지 않는다 |
| `tests/` | 현행 스킬 회귀 테스트 (구 코드 테스트는 `legacy/tests/`) |
| `history/` | 의사결정 기록, 인수인계 |

과거 번호 체계와 이전 실행기는 [legacy/README.md](legacy/README.md)와 [legacy/docs/metrics7_legacy.md](legacy/docs/metrics7_legacy.md)에 있다. 의사결정 기록은 [history/README.md](history/README.md)에 있다.
