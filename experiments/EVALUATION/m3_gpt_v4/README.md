# M3 — Global Spatial Structure Preservation (v4 research candidate)

**2026-12-05 KST.** 원본 서식과 생성 문서의 동일 의미 정보 영역이 페이지 전체에서 어떻게 배치되는가를 평가한다. M1 의미 그래프를 역할 대응의 근거로 재사용하고 M2 영역 내부 구조와 구분한다. 이번 실험은 **선택된 의미 영역**에 대한 계산기 타당성 파일럿이며 전체 페이지 독립 판독 검증을 완료하지 않았다. 실험 당시 기존 M3 기본 엔진, M1/M2/M4/M5는 변경하지 않았다. **후속 통합(2026-12-05): 동일 v4 계산기를 [기본 연구 스킬](../../../skills/docgen-m3-global/SKILL.md)로 반영했다.** 산식 및 실험 결과는 그대로이며 독립 검증과 M4 연결은 미완료다.

[사례집](report.html) · [선행연구](related_work.md) · [판독 프롬프트](prompts.md) · [관찰/이미지 팩](validation_pack/) · [계산기](m3_global_ab.cjs) · [결과](results/results.json) · [회귀 테스트](results/tests.json) · [기존 17사례 재검토](results/previous_v2_audit.json)

## 1. 평가 목적과 계층
| Metric | Node / scope | 평가하는 내용 |
|---|---|---|
| M1 | field / relation | 업무 정보와 의미 관계 |
| M2-A/B | field within region / physical cells | local 배치와 물리 구획 |
| M3-A | semantic region / page | 절대 위치, 크기 |
| M3-B | pair of semantic regions / page | 상대 배치, 방향, 정렬 |
| M4 | collection | 다양성 |
| M5 | rendered image | 겹침, 잘림, 가독성 |

M3는 복제·재현 목적의 유사도이지 절대 품질이나 학습효용이 아니다. 다른 레이아웃 생성이 의도라면 M1은 높고 M3는 낮아도 유용하다. 필드가 없어졌으면 M1과 coverage에 기록하고 동일 영역의 geometry와 혼동하지 않는다. 영역 경계는 의미 역할 단위로 먼저 고정한다. 예를 들어 기본정보 내부 행 변경은 M2, 서로 다른 표 교환은 M3. 그러나 어떤 영역을 하나로 묶을지에 따라 결과가 달라지므로 스키마 정의가 핵심이다.

## 2. 기존 문제
[기존 보고서](../m2_3_validation_v2/REPORT.md) 및 [동결 결과](../m2_3_validation_v2/real_html_v3/metric_revision_v4/results/main_cases.json)를 확인했다. typed occupancy는 같은 유형의 영역 간 교환에 둔감하다. 기존 role-anchored v2는 17개 통제 사례에서 4개 수치, 13개 partial이었다. 문자 그대로 identity를 맞추는 방식은 본문 인용 길이, 독립 판독의 block grouping 및 unanchored graphic에 영향을 받았다. 기존 값은 역사적 근거로 유지. [17개 감사 파일](results/previous_v2_audit.json)은 기존 결과의 재집계이며 신규 독립 판독이 아니다.

## 3. 배경 및 설계
LayoutGMN의 Node/Edge 상대 공간 표현, Maximum IoU의 box 비교, PRImA의 영역 대응 후 순서 평가를 참고한다. 자세한 출처와 차이는 [related_work.md](related_work.md). 핵심은 semantic correspondence를 위치로 결정하지 않는 것이다. 예를 들어 source의 전유부분은 candidate 전유부분과 대응해야지 가장 가까운 공용부분으로 대응되면 안 된다. 이번에는 시각 근거로 수동 role ID를 고정했다. M1 graph 자동 연결 및 fuzzy identity resolution은 아직 구현하지 않았다.

### 3.1 M3-A Global Geometry
각 이미지의 전체 페이지 크기 W,H로 xyxy bbox를 정규화한다. 고정 대응 role i의 IoU_i = area(intersection) / area(union). A = mean(IoU_i). Worst IoU 및 정규화된 4-edge MAE도 보고한다. 면적 가중을 하지 않아 작은 의미 영역도 동일 비중이다. 작은 bbox는 근사 판독 오차에 더 민감하므로 edge MAE 및 반복 판독 결과를 반드시 함께 검토한다. 해상도 변화만으로는 값이 바뀌지 않는다. 실제 페이지 aspect ratio 차이는 별도 기록한다.

### 3.2 M3-B Global Spatial Relation
각 role bbox 중심을 c_i라 두고 모든 고정 대응 i,j의 d_ij=c_j-c_i (페이지 정규화 x,y)로 표현한다. edge score = 1 - min(1, max(abs(d_ref-d_cand))); B = mean(edge scores). 같은 크기의 영역 전체를 동일 이동하면 A 감소, B 유지. 영역 순서 교환/간격 변경은 B 감소. B는 연속 벡터 점수로 엄격한 순서 F1과 다르다. 별도 진단: 상대 bbox edge 차이 (정렬·폭/높이 영향), worst edge, 축별 center sign agreement / reversal / margin transition. ±.02 (페이지 축 길이 2%) 이내는 tie로 두고 양쪽 명확한 순서만 agreement에 포함한다. 역전 건수 및 margin transition은 반드시 별도 확인한다. 이 margin과 거리 scale은 임시값이며 운영 임계값이 아니다. 단일 영역이면 B=N/A. 모든 쌍 평균은 일부 중요 오류를 희석할 수 있어 worst/count를 보존한다.

A와 B를 합산하지 않는다. 단일 페이지 동일 scope에서만 구현한다. 누락·추가 role, 중복/unknown role, incomplete inventory는 main A/B null 및 known conditional score + coverage를 반환한다. 잘못된 bbox/scope는 오류. 블록이 없으면 N/A. 실제로 확인된 missing도 coverage에 기록; M1과 중복 감점하는 정책은 아직 확정하지 않는다. untyped occupancy는 선택 영역 union IoU 비교 진단으로 기존 full-page typed engine 점수와 동일하지 않다.

## 4. 작동 과정
1. 평가 scope 선언: 페이지 프레임 및 의미 영역의 granularity 정의. 제목·본문·표·서명·직인·그래픽 등 전체 inventory와 업무 영역 subset을 혼용하지 않는다.
2. 독립 이미지 판독: 각 영역의 literal caption/field labels, visible bbox, uncertainty, parent role을 저장. HTML 및 예상 변형을 판독기에 제공하지 않는다.
3. M1 role correspondence 고정: 역할과 근거만 이용, position/IoU 최적화 금지. 동일 제목/반복 영역은 parent 및 실제 의미 증거로 구분. 불명확하면 unknown. 이번 관찰은 동일 컨텍스트 paired manual visual reading이며 독립성 미검증.
4. A/B 계산: page-normalized box, all-pair vectors, order diagnostics. 구조와 내부 셀은 각각 M1/M2에 위임. overlap/clipping은 M5 판단과 분리.
5. Coverage 및 실패 audit: null/부분/빈 상태, missing/extra, worst block/edge, 순서 반전, 근거와 이미지 hash 저장. 측정 결과에 맞춰 ID를 재지정하지 않는다.

## 5. 실제 렌더 이미지 및 생성본 검증
6개 과거 실제 서식 HTML 조작 렌더 쌍과 2개 실제 v9 생성 쌍(총 13장)을 시각 확인하고 선택 정보 영역을 같은 컨텍스트에서 approximate bbox로 고정했다. 기존 이미지 blob을 그대로 복사했다. 새 렌더나 새 독립 VLM 판독이 아니고, 동일 좌표가 보이는 통제쌍은 동일 좌표를 공유했다. 역할 ID와 scope가 알려진 조건의 타당성을 검증한다. 전체 문서 점수 또는 모델 간 순위로 해석 금지.

| 사례 | 선택 영역 occupancy | A IoU | B vector | 순서 반전 수 | 최저 A |
|---|---:|---:|---:|---:|---:|
| values_only | 1.000 | 1.000 | 1.000 | 0 | 1.000 |
| local_merge | 1.000 | 1.000 | 1.000 | 0 | 1.000 |
| table_move | 0.114 | 0.667 | 0.627 | 1 | 0.000 |
| major_swap | 1.000 | 0.642 | 0.865 | 2 | 0.000 |
| within_region_reorder | 1.000 | 1.000 | 1.000 | 0 | 1.000 |
| family_swap | 0.655 | 0.365 | 0.863 | 1 | 0.000 |
| natural_gov_opus | 0.966 | 0.952 | 0.990 | 0 | 0.869 |
| natural_remit_haiku | 0.884 | 0.783 | 0.988 | 0 | 0.407 |

- 건강보험: 값 교체·내부 셀 병합은 M3 불변. 실제 KIE 오류나 M1/M2 오류 없음이라는 뜻은 아니다. 자격내역 표를 페이지 하단으로 이동시키면 A/B 감소.
- 건축물대장: 전유/공용 순서 교환은 선택 영역 union IoU가 1인데도 role IoU 및 상대 그래프가 감소한다. 기본정보 행만 교환하면 동일 grouping에서 M3 유지. 이 grouping을 사용자가 최종 승인한 것은 아니다.
- 가족관계: 본인/가족사항 표 교환 검출. role 근거는 화면에 표시된 고정 라벨·가족사항 caption.
- 일반건축물대장 Opus: 선택 영역 배치 대체로 유사. 발급기관 글자 너비 변경은 A에 영향.
- 외화송금 Haiku: 주요 업무 영역의 전역 배치 유사성은 높은 편일 수 있으나 하단 텍스트 겹침과 barcode 누락 등은 이 scope에서 제외. M3만으로 좋은 생성이라고 해석하면 안 된다. 실제 이미지에서 M5 결함과 scope 제한을 동시에 확인.

## 6. 계산기 및 테스트
Node.js 18+ (dependency free).
```bash
cd experiments/EVALUATION/m3_gpt_v4
node m3_global_ab.cjs validation_pack/observations.json recomputed.json
node test.cjs
```
동일 함수 및 테스트를 JS 실행 환경에서 실제 실행: 24/24 통과. 별도 checkout에서 CLI를 실행한 것은 아니다. 합성 bbox 테스트와 실제 이미지 기반 관찰을 구분한다. 전체 이동 B 불변, 해상도 불변, 역할 교환 검출, missing/unknown/duplicate null, 좌표 순서 배열 불변, 역방향 대칭성, 작은 jitter order reversal 방지 등을 검증. 실제 이미지 scope 8개는 held-out이 아니고 paired manual annotations이다.

## 7. 한계와 다음 실험
| 우선순위 | 남은 일 |
|---|---|
| P0 | M1 role graph → block schema/parent mapping, 복수 판독의 split/merge·중복·unknown 처리 및 coverage |
| P0 | 이전 23문서 31페이지 독립 판독 데이터 + 미사용 서식에서 fresh blind reads; reader repeatability, gold role/bbox 및 order 정확도 |
| P0 | M2와 M3 경계에 대한 동일 grouping 기준 (표 안의 행 vs 별도 captioned section), multi-page/reflow 및 page correspondence |
| P1 | 기존 24개 생성본 전체 이미지·전체 영역 확장; 작은 블록 IoU noise, margin/거리 scale, worst 및 중요 영역 희석 보정 |
| P1 | 전문가 비교와 LayoutGMN/MaxIoU/LTSim baseline 실측, 동일 의미 역할 고정의 이점 정량화 |
| P2 | downstream KIE 학습 효용과 M4 pair distance 연동 검증; M3 하나로 학습 승인 금지 |

현재는 A/B 정의와 조건부 계산 타당성만 확인했다. 운영 기본 지표나 자동 합격선을 확정하지 않았으며, 17개 독립 판독의 13개 partial 문제를 해결했다고 주장하지 않는다.

## 8. 확장 실험 (2026-12-05)
[확장 기술보고서 및 실험](expanded_v4/README.md) · [실제 생성 24쌍 사례집](expanded_v4/natural_comparison.html) · [실제 PNG 33장](expanded_v4/images/natural/). 위 8쌍 파일럿과 구분한다. 2개 실제 생성쌍이 중복되므로 합산하지 않는다.

## 9. 확장 실험 이후 스킬 반영
활성 [M3 스킬](../../../skills/docgen-m3-global/SKILL.md)의 산식은 기존과 동일하며 필수 진단 및 판독·보고 계약을 갱신했다. 활성 엔진으로 자연 24 + 통제 60쌍 84/84 전체 JSON 일치 확인. [검증](expanded_v4/active_skill_replay.json). 독립 판독/다중 페이지 문서 점수는 미완료.
