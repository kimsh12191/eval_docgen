# eval_docgen

원천 문서에서 생성한 HTML 템플릿이 KIE 학습데이터 생산에 적합한지 평가한다. 에이전트/VLM은 실제 렌더 이미지를 독립 판독하고 Python이 계산한다. 평가기는 HTML을 실행하지 않는다.

## 공식 5개 지표

| 번호 | 지표 | 평가 대상 | 현재 구현 |
|---|---|---|---|
| M1 | Semantic | 정보·값·논리 관계 및 주석 | [독립 스킬](skills/docgen-m1-semantic/SKILL.md); 29개 단위 테스트 통과 |
| M2 | Local | 표 내부 세부 구조 | [독립 스킬](skills/docgen-m2-local/SKILL.md), 기존 GriTS 엔진 |
| M3 | Global | 문서 전체 배치 | [독립 스킬](skills/docgen-m3-global/SKILL.md), 기존 Layout IoU 엔진 |
| M4 | Diversity | 동일 Semantic에서 Local/Global의 구조 다양성 | [독립 스킬](skills/docgen-m4-diversity/SKILL.md), 계산기 미구현 |
| M5 | Robustness | 값·규모 확장 시 의미 및 렌더 유지 | [독립 스킬](skills/docgen-m5-robustness/SKILL.md), 계산기 미구현 |

[공식 지표 명세](docs/metrics.md) · [평가 스킬](skills/docgen-eval/SKILL.md) · [현재 인수인계](history/HANDOFF.md).

이 번호는 구 7개 체계와 다르다. **명세 개편 완료, 새 통합 계산기 미완료.** 기존 score7.py와 결과 파일은 과거 번호의 역사적 실행기로 보존한다. 단순 이름 치환으로 새 점수를 산출하지 않는다. [구 명세 및 명령](docs/metrics7_legacy.md). 계산기 파일명 m4/m6는 구 번호이며 의존 코드 안정성을 위해 유지한다.

## 구조
| 경로 | 역할 |
|---|---|
| skills/docgen-m1-semantic/ | M1 독립 스킬 (판독·명세·계산기) |
| skills/docgen-m2-local/ | M2 독립 스킬 (GriTS Topology/Geometry, reader, license) |
| skills/docgen-m3-global/ | M3 독립 스킬 (Layout IoU, reader) |
| skills/docgen-m4-diversity/ | M4 스킬 (M1·M2·M3 의존, 설계 단계) |
| skills/docgen-m5-robustness/ | M5 스킬 (M1 의존, 설계 단계) |
| skills/docgen-eval/ | 상위 라우팅 및 구 실행기·호환 경로 |
| skills/docgen-eval/references/ | 판독 프롬프트·라이선스·구 실행 절차 |
| tests/ | 기존 계산기 회귀 테스트 |
| datasets/ | 완전한 100개 후보 및 별도 보존 자료 |
| docs/ | 공식 지표 및 실험 명세 |
| experiments/ | 판독 JSON·실험 코드·결과 |
| reports/ | 비교 보고서 목록 |
| history/ | 의사결정·인수인계·과거 코드·패키지 |

## 현재 실행 가능한 새 체계의 구조 지표
Python 3.10 이상, 저장소 루트에서 실행. 판독은 독립적으로 수행한다.

```bash
# 신규 M2 Local (구 m4 엔진)
python skills/docgen-m2-local/scripts/m4_geometry.py --reference work/original_grid.json --candidate work/generated_grid.json --output work/local.json
# 신규 M3 Global (구 m6 엔진)
python skills/docgen-m3-global/scripts/m6_layout.py --reference work/original_layout.json --candidate work/generated_layout.json --output work/global.json
python -m unittest discover -s tests -p 'test_*.py'
```
실제 훼손 감사가 있을 때만 Local에 --damage-evidence를 제공한다. 내부 engine metric ID는 기존 버전 그대로다. M1 독립 실행은 아래 명령을 따른다. M4/M5는 신규 연결 전까지 design_pending이다. 구 score7 재현은 [구 명세](docs/metrics7_legacy.md)와 [구 스킬 절차](skills/docgen-eval/references/legacy_score7_workflow.md)를 따른다.

## 자료
[데이터셋](datasets/README.md) · [보고서](reports/README.md) · [연구 이력](history/README.md).
과거 Local/Global 실험: [Local](experiments/m4_grid_v9/index.html), [Global](experiments/m6_layout_v9/index.html). 과거 Diversity 실험: [physical](experiments/m5_controlled_20261202/summary.json), [component](experiments/m5_component_20261202/README.md). 과거 결과는 다시 번호를 붙이지 않는다.

## M1 Semantic 독립 실행

[M1 전용 SKILL.md](skills/docgen-m1-semantic/SKILL.md) · [상세 명세 및 JSON](skills/docgen-m1-semantic/references/spec.md)

M1만 평가할 때는 전용 스킬을 사용한다. 전체 평가에서는 상위 docgen-eval 스킬이 필요한 지표를 선택한다.
```bash
python skills/docgen-m1-semantic/scripts/semantic_calculator.py --expected expected.json --catalog-only --output catalog.json
python skills/docgen-m1-semantic/scripts/semantic_calculator.py --expected expected.json --observed observed.json --output m1.json
```
학습 라벨이 있으면 --annotation을 추가한다. 위치 주석 검증은 --annotation-mode box와 --box-reads를 제공한다. 실제 Reader 검증 및 통합 실행은 아직 미완료다.

다섯 지표의 SKILL.md 분리 완료. M1/M2/M3의 독립 엔진 실행 가능; M4/M5는 워크플로우와 명세만 준비되었으며 공식 계산기는 design_pending. 구 실행 경로는 호환용. 상위 docgen-eval은 라우팅과 보고를 담당한다. 분리 검증 7개 통과; 전체 회귀 테스트와 호스트 자동 호출 미검증.

스킬 측정 타당성 독립 검증(실제 이미지 판독, 수정 없음): [보고서](experiments/skill_validation_20261202/validation_report.md) · [반례](experiments/skill_validation_20261202/failure_cases.json) · [비교 HTML](experiments/skill_validation_20261202/comparison.html) · 새 자료 [datasets/validation_20261202](datasets/validation_20261202/README.md).

지표 검증용 데이터 준비 설계(다음 검증): [docs/metric_validation_data_design.md](docs/metric_validation_data_design.md).
