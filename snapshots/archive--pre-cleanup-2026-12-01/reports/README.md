# 6개 지표 재평가 — Unified VLM evaluator v1

기존 보고서의 목적은 일반 문서 생성 점수의 산출이 아니라 **각 지표가 의도한 변형에는 반응하고, 무관한 변형에는 안정적인지 확인하는 것**이다. 기존 28개 카드와 이미지를 그대로 사용해 해당 목적을 재검증했다. 원본 보고서는 [보존본](legacy-six-metric-report.md), 이전 HTML 보고서는 [index.html](index.html), 새 이미지 대조 보고서는 [unified_v1/index.html](unified_v1/index.html)이다.

## 실험 방법 및 범위

- Reader: GPT가 저장소의 실제 WebP 이미지 쌍을 확인. 이미지 판독 후 공통 schema_version=1 형식으로 대상 필드, 셀, 구역을 주석하고 Python으로 계산했다. 개인정보 값은 동일성 비교용 불투명 토큰으로 대체했다. 좌표는 육안 추정값이다.
- Calculator: `unified_eval/metrics.py`의 Git blob `c7146f1f07ef2f0f349e3e6224f57cf14dc49346`를 로컬에 동일하게 복원(해시 일치 확인)해 실행했다. 산식은 변경하지 않았다. [재현 코드](unified_v1/retest.py), [결과 요약 JSON](unified_v1/summary.json).
- **28개 카드 모두 시각 검토. 25개는 국소/주요구역/단일 스트레스/oracle 수치, 3개는 보류.** 25개 중 하나는 동일 조작 확대 카드. 전체 원본 문서 기준 6개 점수를 재계산한 실험은 아니다. 기존 카드에는 crop, 블러, 수동 조작, 부분 이미지가 있으며 HTML 대응 및 생성 provenance를 독립 확인하지 못했다. 기존 판독과 새로운 판독의 분모가 다르므로 국소 수치를 이전 문서 전체 점수와 직접 성능 개선율로 계산하지 않는다.
- 이 작업은 스킬의 Reader→공통 JSON→Python 점수 계산 경로를 대상으로 한 회귀 실험이다. `run_eval.py`를 모든 문서에 완전 실행한 것은 아니다. 독립 맹검·사람 정답·내부망 VLM 테스트 없음. 원본과 변경의 의도를 알고 읽었으므로 판독기 성능 측정으로 해석 금지.

## 지표별 의도와 결과

| 지표 | 의도 | 새 결과 | 판단 |
|---|---|---|---|
| 필드 보존 | 빈칸은 유지, 라벨/필드 삭제는 감소 | 4/4 vs 3/4; TO·DATE 국소 0/1 | 대상 수준 통과. 전체 필드 누락 검증 필요 |
| 필드–값 관계 | 재배치에는 불변, 값 교환은 감점 | 2/2 vs 0/2; FUNSD 두 쌍 모두 0/2 | 대상 수준 통과 |
| 렌더 내구성 | 정상 wrap과 잘림/겹침 구분 | 정상 1, 잘림·겹침·self-clip 각각 0 (단일 슬롯) | 국소 품질 검출; 템플릿 내구성 미측정 |
| 표 세부 구조 | 괘선 색에는 불변, 병합·분할은 감점 | 1.000 vs 0.762; span F1 0.571 | 국소 구조 반응 개선. 전체 정답과 의미상 경계 검증 필요 |
| 배치 다양성 | 평행 이동은 0, 구조 재구성은 상승 | 0.000 vs 0.139; 실제 생성본·블러 스캔 보류 | **변별력 및 입력 요구 개선 필요** |
| 문서 전체 구조 | 구역/순서/공간 관계의 변화 구분 | 순서 교환 0.600, 2단 0.933, 잘림 보류, 공백 1.000 | 순서 민감도 개선; geometry 분리 유지 |

## 28개 사례

기존 수치는 당시 실험 조건의 값이며 새 점수는 표에 명시한 범위에서만 유효하다. 이미지 링크를 눌러 실제 근거를 확인한다.

| 사례 | 기존 | 새 점수 | 범위 / 근거 |
|---|---|---:|---|
| f-blank · [기준](assets/f-blank-before.webp) / [변경](assets/f-blank-after.webp) | 4/4 → 4/4 | 1.000 | 기본정보 4개; 성명 라벨·빈 입력 칸 유지. 값 보존과 별개. (국소) |
| f-remove · [기준](assets/f-blank-before.webp) / [변경](assets/f-remove-after.webp) | 4/4 → 3/4 | 0.750 | 기본정보 4개; 성명 라벨 삭제. 격자는 남았지만 의미 있는 필드가 사라짐. (국소) |
| f-archive · [기준](assets/f-archive-before.webp) / [변경](assets/f-archive-after.webp) | 53/67 또는 60/68 | 1.000 | 상단 24개 명확한 필드; 하단 반복 행·복합 슬롯 제외. 전체 분모 확정 아님. (국소) |
| f-83772145 · [기준](assets/f-83772145-before.webp) / [변경](assets/f-83772145-after.webp) | 3/6 → 3/6 | 0.000 | TO 대상 crop 1개; 라벨과 값 모두 삭제됨. (국소) |
| f-87137840 · [기준](assets/f-87137840-before.webp) / [변경](assets/f-87137840-after.webp) | 6/15 → 6/15 | 0.000 | DATE 대상 crop 1개; 라벨과 값 모두 삭제됨. (국소) |
| r-move · [기준](assets/r-move-before.webp) / [변경](assets/r-move-after.webp) | 2/2 일치 | 1.000 | 기업부담금 매수비율 2개; 재배치 이후 상품별 85/15 유지. (국소) |
| r-swap · [기준](assets/r-move-after.webp) / [변경](assets/r-swap-after.webp) | 0/2 일치 · 오류 2건 | 0.000 | 기업부담금 매수비율 2개; 두 값이 15/85로 바뀜. (국소) |
| r-archive · [기준](assets/f-archive-before.webp) / [변경](assets/f-archive-after.webp) | 53/53 · 원본 확인은 53/67 | 1.000 | 상단 24개 빈 슬롯; 빈칸 일치. 채워진 값 관계 검증 아님. (국소) |
| r-83573282 · [기준](assets/r-83573282-before.webp) / [변경](assets/r-83573282-after.webp) | 교환 후 읽은 값 0/2만 정답 | 0.000 | Date/From 2개 crop; 날짜와 이름이 서로 바뀜. (국소) |
| r-83594639 · [기준](assets/r-83594639-before.webp) / [변경](assets/r-83594639-after.webp) | 교환 후 읽은 값 1/2만 정답 | 0.000 | Date/To 2개 crop; 날짜와 이름이 서로 바뀜. (국소) |
| s-wrap · [기준](assets/s-wrap-before.webp) | 잘림 없음 · 마지막 9 표시 | 1.000 | 대상 슬롯 1조건; 두 줄에서 마지막 9까지 보임. (국소 스트레스) |
| s-clip · [기준](assets/s-wrap-before.webp) / [변경](assets/s-clip-after.webp) | clip · 문서 잘림 4 → 5건 | 0.000 | 대상 슬롯 1조건; 마지막 9가 보이지 않음. (국소 스트레스) |
| s-overlap · [기준](assets/s-overlap-before.webp) / [변경](assets/s-overlap-after.webp) | wrap에도 overlap | 0.000 | 대상 슬롯 1조건; 기준과 변경 모두 글자 겹침. 정상 대조군 부적절. (국소 스트레스) |
| s-self · [기준](assets/s-wrap-before.webp) / [변경](assets/s-self-after.webp) | 대상 칸 통과로 오판 | 0.000 | 대상 슬롯 1조건; 마지막 9가 사라짐. CSS 원인은 이미지 단독으로 판별 불가. (국소 스트레스) |
| t-light · [기준](assets/f-archive-after.webp) / [변경](assets/t-light-after.webp) | G 1.000 · 국소 변경 0 | 1.000 | 대지위치/지번/도로명주소 1행; 연한 괘선에서도 대상 셀·병합 유지. (국소) |
| t-split · [기준](assets/t-split-before.webp) / [변경](assets/t-split-after.webp) | G 0.991 · 목표 위치 검출 | 0.762 | 대지위치/지번/도로명주소 1행; 병합 해제, 새 빈 셀. span F1=0.5714. (국소) |
| t-original · [기준](assets/t-original-before.webp) / [변경](assets/t-original-after.webp) | G 0.234 | 1.000 | 근무처별 소득명세 헤더+첫 2행, 18셀; 선택 범위 6열 유지. 전체 표 재현 점수 아님; 하단 잘림. (국소) |
| t-tax · [기준](assets/t-tax-before.webp) / [변경](assets/t-tax-after.webp) | G 1.000 · 변경 없음 | 0.762 | 성명/등록번호/주소 2행; 세로선 연장으로 주소 셀 분리. span F1=0.5714. (국소) |
| t-tax-close · [기준](assets/t-tax-close-before.webp) | 목표 위치 미검출 | 0.762 | t-tax 확대; 같은 조작의 확대 증거, 독립 사례 아님. (중복) |
| d-reflow · [기준](assets/r-move-before.webp) / [변경](assets/r-move-after.webp) | 배치 거리 0.493 | 0.139 | 6구역, 3개 비율 앵커; 상하→좌우 배치. field=0.007, block=0.343, document=0.0667. 전체 품질 관문 미확정. (국소 진단) |
| d-shift · [기준](assets/d-shift-before.webp) / [변경](assets/d-shift-after.webp) | 기존 0.500 → 현재 0.000 | 0.000 | 2구역, 3앵커, 99px 공통 이동; 시각 관찰에 맞춘 공통 좌표 변환(oracle); 독립 좌표 판독 아님. (oracle) |
| d-anchor · [기준](assets/d-anchor-before.webp) / [변경](assets/d-anchor-after.webp) | 보류 · 23/30 | 보류 | 실제 생성본 2개; 필드 전체 대응·동일 입력 확인 미흡. 제목과 결재란 겹침 관찰. (보류) |
| d-block · [기준](assets/d-block-before.webp) / [변경](assets/d-block-after.webp) | 0.122 · 기대 기준 미달 | 보류 | 축소·블러된 FUNSD 페이지; 구역 교환은 보이나 텍스트·앵커 판독 불가. (보류) |
| m-building_actual · [기준](assets/f-archive-before.webp) / [변경](assets/f-archive-after.webp) | 구역 4/4 · 관계 24/24 | 1.000 | 주요 4구역; 제목·기본정보·현황·발급 확인 유지. bbox delta=0.00975. (주요 구역) |
| m-pension_swapped · [기준](assets/d-anchor-before.webp) / [변경](assets/m-pension_swapped-after.webp) | 구역 6/6 · 관계 58/60 | 0.600 | 주요 6구역; 인접 F1=0.4, 공간 F1=0.4, 유형 F1=1.0. 구역 보존 6/6. (주요 구역) |
| m-pension_reflow · [기준](assets/d-anchor-before.webp) / [변경](assets/r-move-after.webp) | 구역 6/6 · 관계 58/60 | 0.933 | 주요 6구역; 인접 F1=1, 공간 F1=0.8. 읽기 순서 유지, 좌우 배치 변화. (주요 구역) |
| m-pension_cropped · [기준](assets/d-anchor-before.webp) / [변경](assets/m-pension_cropped-after.webp) | 구역 5/6 · 관계 40/40 | 보류 | 주요 6구역 중 5개 관측; 하단 확인 구역 불완전·오른쪽 잘림. 보존 하한 5/6, 상한 6/6. (부분) |
| m-pension_gap · [기준](assets/d-anchor-before.webp) / [변경](assets/m-pension_gap-after.webp) | 구역 6/6 · 관계 60/60 | 1.000 | 주요 6구역; 논리 순서 유지. bbox delta=0.022375; 공백 자체는 별도 진단. (주요 구역) |

## 남은 문제 및 다음 개선

> 계산식 자체를 탐침 14개로 점검한 검토와 개선안: [../docs/unified_v1_review.md](../docs/unified_v1_review.md)

1. **배치 다양성:** 1단→2단에서 field 0.007, block 0.343, document 0.0667 → 동일가중 평균 0.139. 구역 이동을 각 구역 내부에서 다시 평행이동 보정하는 것은 맞지만, 그 내부 점수가 전체 평균을 낮추고 macro layout 차이가 희석된다. 구역 구조 거리/필드 내부 거리 별도 출력 유지, block/document 가중치 및 주요 변화 max/quantile을 독립 순위와 검증. 특히 현재 함수는 양쪽 region ID 집합 동일을 요구하여 정상적인 구역 분할·병합도 보류할 수 있다. 유효 변형에서의 many-to-many region 대응이 필요하다.
2. **표:** 주소 한 행에서 새 F1이 반응했으나 0.762는 국소 분모에 의존한다. 전체 문서의 의미상 중요한 셀 병합 하나를 놓치지 않게 exact_match 및 실패 관계 목록을 필수로 보고한다. 시각적인 선 추가와 논리적 셀 분할이 동일하지 않을 수 있으므로 불확실하면 unknown. 전체 머리글 연결을 독립 주석하고 재평가.
3. **내구성:** 스킬 입력이 원본 이미지·생성 HTML·생성 이미지로 제한된 경우 현재 이미지의 잘림/겹침은 판단할 수 있으나 템플릿의 미관측 입력에 대한 내구성은 계산할 수 없다. 이번 4개는 특정 슬롯의 대조 관찰. 실제 문서 단위 스트레스 통과율은 외부에서 여러 입력을 렌더링해 제공해야 한다.
4. **문서 전체 구조:** 순서 교환에서 0.600(인접/공간 0.4씩)으로 변별되었다. 큰 공백의 경우 논리 구조가 유지되는 것이 정답이며, 공백/크기/위치 재현도를 별도 geometry 지표로 해석해야 한다. 2단 0.933은 순서 유지와 구조 변형이 다른 개념임을 보여준다. 구역 보존율과 관계 점수 분리, 부분 판독 보류 유지.
5. **필드/관계:** 작은 crop에서는 실패를 잡았지만 이는 전체 문서 Reader 정확도 증거가 아니다. 건축물대장 24개만 확정했으므로 기존 67/68 분모 문제를 해결한 것으로 보지 않는다. 원본 고정 gold와 독립 판독으로 반복 행·날짜·체크 상태 포함 전체 검증 필요.
6. **스킬 검증:** 28개 카드를 독립 테스트로 재구성하여, 실제 HTML–이미지 매핑과 전체 페이지를 제공하고 모든 지표를 한 번에 출력한다. Reader 불확실성, calculator 오류, 생성 오류를 분리한다. KIE 학습 효용과 상관 검증은 그 이후다.

## 재현

저장소 루트에서:

```sh
PYTHONPATH=unified_eval python reports/unified_v1/retest.py
```

`reports/unified_v1/results.json`에 주석 및 상세 계산 결과를 생성한다. 스킬의 기본 사용자 진입점은 [SKILL.md](../skills/docgen-eval/SKILL.md)이고, 여기서는 기존 카드의 조작 범위가 서로 달라 회귀 전용 실행기를 사용했다.
