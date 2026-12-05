# eval_docgen

원천 문서에서 생성한 HTML 템플릿이 KIE 학습데이터 생산에 적합한지 평가한다. 에이전트/VLM은 실제 렌더 이미지를 독립 판독하고 Python이 계산한다. 평가기는 HTML을 실행하지 않는다.

## 공식 5개 지표

| 번호 | 지표 | 평가 대상 | 현재 구현 |
|---|---|---|---|
| M1 | Semantic | 의미 필드 및 관계 보존 (M1-A/B) | [v4.1 기본 스킬](skills/docgen-m1-semantic/SKILL.md); 탐색적 검증 |
| M2 | Local | 표 내부 세부 구조 | [v4 A / v4.2 aligned B 기본 연구 스킬](skills/docgen-m2-local/SKILL.md); 독립 검증 미완료 |
| M3 | Global | 문서 전체 배치 | [v4 역할 대응 A/B 기본 연구 스킬](skills/docgen-m3-global/SKILL.md); 독립 검증 미완료 |
| M4 | Diversity | 동일 Semantic에서 Local/Global의 구조 다양성 | [기본 연구 스킬 v4.2](skills/docgen-m4-diversity/SKILL.md), 독립 검증/근접 임계값 미완료 |
| M5 | Robustness | 값·규모 확장 시 의미 및 렌더 유지 | [독립 스킬](skills/docgen-m5-robustness/SKILL.md), 계산기 미구현 |

[공식 지표 명세](docs/metrics.md) · [평가 스킬](skills/docgen-eval/SKILL.md) · [현재 인수인계](history/HANDOFF.md).

이 번호는 구 7개 체계와 다르다. **명세 개편 완료, 새 통합 계산기 미완료.** 기존 score7.py와 결과 파일은 과거 번호의 역사적 실행기로 보존한다. 단순 이름 치환으로 새 점수를 산출하지 않는다. [구 명세 및 명령](docs/metrics7_legacy.md). 계산기 파일명 m4/m6는 구 번호이며 의존 코드 안정성을 위해 유지한다.

## 구조
| 경로 | 역할 |
|---|---|
| skills/docgen-m1-semantic/ | M1 독립 스킬 (판독·명세·계산기) |
| skills/docgen-m2-local/ | M2 독립 스킬 (GriTS Topology/Geometry, reader, license) |
| skills/docgen-m3-global/ | M3 독립 스킬 (v4 역할 고정 A/B, reader, 필수 진단; 과거 IoU 별도) |
| skills/docgen-m4-diversity/ | M4 스킬 (M1·M2·M3 의존, v4.2 연구 계산기) |
| skills/docgen-m5-robustness/ | M5 스킬 (M1 의존, 설계 단계) |
| skills/docgen-eval/ | 상위 라우팅 및 구 실행기·호환 경로 |
| skills/docgen-eval/references/ | 판독 프롬프트·라이선스·구 실행 절차 |
| tests/ | 기존 계산기 회귀 테스트 |
| datasets/ | 완전한 100개 후보 및 별도 보존 자료 |
| docs/ | 공식 지표 및 실험 명세 |
| experiments/ | 판독 JSON·실험 코드·결과 |
| reports/ | 비교 보고서 목록 |
| history/ | 의사결정·인수인계·과거 코드·패키지 |

## 기본 구조 지표 실행 (2026-12-05)
M2는 [v4 A / v4.2 aligned B](skills/docgen-m2-local/SKILL.md), M3는 [v4 A/B](skills/docgen-m3-global/SKILL.md)를 기본으로 사용한다. Node 18+에서 각 스킬의 관찰 JSON과 실행 절차를 사용하며 A/B를 합산하지 않는다. 독립 판독/전체 문서 집계는 미완료다. 아래 Python 명령은 역사적 비교 전용이다.

## 기존 구조 엔진 재현 (명시적 비교 전용)
Python 3.10 이상, 저장소 루트에서 실행. 판독은 독립적으로 수행한다.

```bash
# 신규 M2 Local (구 m4 엔진)
python skills/docgen-m2-local/scripts/m4_geometry.py --reference work/original_grid.json --candidate work/generated_grid.json --output work/local.json
# 신규 M3 Global (구 m6 엔진)
python skills/docgen-m3-global/scripts/m6_layout.py --reference work/original_layout.json --candidate work/generated_layout.json --output work/global.json
python -m unittest discover -s tests -p 'test_*.py'
```
실제 훼손 감사가 있을 때만 Local에 --damage-evidence를 제공한다. 내부 engine metric ID는 기존 버전 그대로다. M1은 아래 v4 스킬 절차를 따른다. 최신 M2/M3 스킬의 raw ID와 기존 엔진 점수를 혼용하지 않는다. M4는 v4.2 기본 연구 계산기를 사용하되 운영 검증 design_pending, M5는 설계 단계다. 구 score7 재현은 [구 명세](docs/metrics7_legacy.md)와 [구 스킬 절차](skills/docgen-eval/references/legacy_score7_workflow.md)를 따른다.

## 자료
[데이터셋](datasets/README.md) · [보고서](reports/README.md) · [연구 이력](history/README.md).
과거 Local/Global 실험: [Local](experiments/m4_grid_v9/index.html), [Global](experiments/m6_layout_v9/index.html). 과거 Diversity 실험: [physical](experiments/m5_controlled_20261202/summary.json), [component](experiments/m5_component_20261202/README.md). 과거 결과는 다시 번호를 붙이지 않는다.

## M1 Semantic 독립 평가 — v4.1
원본과 생성 문서의 실제 이미지(HTML은 렌더 준비용)를 입력하여 [M1 SKILL.md](skills/docgen-m1-semantic/SKILL.md)를 따른다. VLM이 양쪽 이미지를 읽고 의미 요소와 관계를 비교한다. M1-A와 M1-B는 raw F1/validity와 편집 비용 cap 적용 score를 별도 보고한다(잠정 5%, metric_id=M1_semantic_v4_1). 관계 하위 점수·판정 불가·근거도 보고하며 M1-C 및 종합 라벨 F1은 제외한다. 기존 Python contract/annotation CLI는 역사적 재현 전용이다. [활성 명세](skills/docgen-m1-semantic/references/v4_spec.md) · [실험](experiments/EVALUATION/m1_gpt_v4/README.md) · [통합 사례집](experiments/EVALUATION/m1_gpt_v4/report_v4.html).
공식 스킬에 연동됐지만 독립 VLM 측정 타당성 검증은 미완료이며 자동 승인 없음. M4/M5는 고정 값과 레코드 수를 별도로 검사해야 한다.

스킬 측정 타당성 독립 검증(실제 이미지 판독, 수정 없음): [보고서](experiments/skill_validation_20261202/validation_report.md) · [반례](experiments/skill_validation_20261202/failure_cases.json) · [비교 HTML](experiments/skill_validation_20261202/comparison.html) · 새 자료 [datasets/validation_20261202](datasets/validation_20261202/README.md).

지표 검증용 데이터 준비 설계(다음 검증): [docs/metric_validation_data_design.md](docs/metric_validation_data_design.md).

## M3 확장 검증 및 스킬 정합
[94조건·129 PNG 경로](experiments/EVALUATION/m3_gpt_v4/expanded_v4/README.md) · [활성 스킬 재현 84/84](experiments/EVALUATION/m3_gpt_v4/expanded_v4/active_skill_replay.json). 산식 동일, 진단·불확실성·다중 페이지 보고 규칙 반영. 독립 VLM 검증 및 M5는 미완료; M4 v4.2 연구 계산기는 아래 참조.


## M4 v4.2 통합 연구 스킬 (2026-12-05)
[기술 보고서·사례집](experiments/EVALUATION/m4_gpt_v4/integration_v4_2/README.md) · [기본 스킬](skills/docgen-m4-diversity/SKILL.md). M2/M3 재사용, Grouping Jaccard/Rand, Representation/Orientation, page/content 및 집합 통계 통합. 29개 이미지/25쌍, 43+6 검증 체크. 근접 중복 자동 임계값은 반례로 보류. 독립 VLM/운영 검증 미완료. M5는 별도 설계.
