# 문서 생성 평가 데이터셋

**원천 이미지 + 생성 HTML + 생성 렌더 이미지의 대응이 확인되는 100개 샘플을 `paired/`에 모았다.** 해당 조건을 충족하지 않는 자료와 보조 이미지는 `unpaired/`로 분리했다. 분류 기준은 파일·대응관계의 완전성이다. 생성 품질 점수와는 별개다.

## 지표 검증용 통제 데이터

| 폴더 | 내용 | 용도 |
|---|---|---|
| [m1_controlled_v41/](m1_controlled_v41/README.md) | 20개 서식, 원본·생성 336쌍. 필드 누락·추가·이동, 역할 교환, 재배치, 재렌더, 잘림 등 조작 내용과 기대 FP/FN 정답 포함 | M1 파이프라인 입력(`pairs.jsonl`)과 지표 검증([정답 대조 도구](../experiments/EVALUATION/m1_controlled_validation/README.md)) |
| [m2_controlled/](m2_controlled/README.md) | 실제 서식 5종, 40쌍. 실제 생성 페이지와 셀 분할·병합·이동, 행·열 치수 및 라벨 변경, 보존 대조군 | M2 국소 영역의 A·B, 경계 변위, 분할·병합·판독 상태 검증 |

## 완전한 평가 샘플

| 구분 | 원천 서식 | 생성 HTML / 샘플 | 모델 생성 | 조작·스트레스 변형 | 생성 이미지 |
|---|---:|---:|---:|---:|---:|
| [v9 실제 서식](paired/v9/) | 6종 | 39 | 18 | 21 | 78장: x1 39 + x2 39 |
| [U2 합성 기준](paired/u2/) | 4종 | 61 | 6 | 55 | 61장 |
| 합계 | 10종 | **100** | **24** | **76** | **139장** |

- 실제 원천 서식은 6종이다. 합성 기준 4종을 실제 문서로 합산하지 않는다.
- x1/x2는 동일 샘플의 해상도 변형이다. 샘플 수·페이지 수를 두 배로 세지 않는다.
- 원천 이미지는 기본 10장 + v9 고해상도 6장 = 16개 파일이다.
- U2의 `I.html` 4개와 원천 렌더는 평가 입력이며, 생성 샘플 수에 넣지 않는다.
- 생성 HTML 100개는 SHA-256 기준으로도 서로 다르다. 조작·스트레스 변형은 독립 원천 문서가 아니다.
- 모델 생성 24개: Opus 9, Sonnet 9, Haiku 6. U2 6개는 과거 모델 출력의 재준비본이다.

[샘플 대응표 samples.csv](samples.csv)는 생성 HTML 하나당 한 행이다. 원천 기본/대체 해상도 이미지, 생성 HTML, 생성 기본/대체 해상도 이미지, 생성기·변형 종류를 구분한다. 모든 경로는 `datasets/` 기준이다.

## 문서별 통계

| 데이터 | 원천 서식 | 샘플 | 모델 생성 | 조작·스트레스 |
|---|---|---:|---:|---:|
| u2 | 재직증명서 (`emp`) | 15 | 2 | 13 |
| u2 | 외화송금 합성 기준 (`ovs`) | 17 | 2 | 15 |
| u2 | 급여명세서 (`pay`) | 20 | 2 | 18 |
| u2 | 원천징수 합성 기준 (`wth`) | 9 | 0 | 9 |
| v9 | 건축물대장 (`gov_building`) | 6 | 3 | 3 |
| v9 | 납세증명서 (`gov_tax_cert`) | 6 | 3 | 3 |
| v9 | 원천징수영수증 (`gov_withholding`) | 6 | 3 | 3 |
| v9 | 퇴직연금 (`hana_pension`) | 7 | 3 | 4 |
| v9 | 외화송금 (`hana_remittance`) | 7 | 3 | 4 |
| v9 | 대여금고 (`hana_safebox`) | 7 | 3 | 4 |

상세 파일 통계: [document_statistics.csv](document_statistics.csv), [statistics.json](statistics.json). 후자는 이미지 해상도별 파일 수도 포함한다.

## 별도 보존 자료

| 위치 | HTML | 이미지 | 분리 이유 |
|---|---:|---:|---|
| [초기 v1–v7](unpaired/missing_images/v1_v7/) | 142 | 0 | 당시 PNG가 Git에 저장되지 않음 |
| [v8](unpaired/missing_images/v8/) | 42 | 0 | 원천/생성 PNG 누락 |
| [공개 모델 raw 출력](unpaired/missing_source_and_render/public_model_outputs/) | 16 | 0 | 원천/렌더 이미지 없음. 이 중 14개는 length 종료 |
| [U2 소스 HTML](unpaired/source_html/u2/) | 10 | 0 | 과거 소스 자료; 독립 원천 이미지 대응 없음 |
| [U2 임시 렌더](unpaired/source_unconfirmed/u2/) | 3 | 3 | HTML·렌더는 있으나 별도 원천 이미지 미확정 |
| [U2 익명 판독·crop 근거](unpaired/image_evidence/u2_blind/) | 0 | 156 | 파생·중복 판독 이미지; 별도 생성 샘플로 세지 않음 |
| [과거 WebP 근거](unpaired/image_evidence/visual_evidence/) | 0 | 38 | 비교 카드·crop·blur 등 보조 자료 |
| [v9 비교 시트](unpaired/comparison_sheets/v9/) | 0 | 6 | 여러 이미지를 합친 비교용 이미지 |
| 합계 | **213** | **203** | 샘플 100개 통계에서 제외 |

[제외 HTML 목록](unpaired/excluded_html.csv)에 각 HTML의 역할과 제외 이유를 기록했다. 자료를 삭제하지 않았다. 같은 이름의 다른 렌더를 누락된 원본 대신 끼워 넣지 않았다.

## 파일 목록과 보존 검증

- [pairs.csv](pairs.csv): 기존 HTML 317개 전체의 출처·역할·현재 경로. 생성 후보 100 + U2 원천 HTML 4 + 별도 보존 HTML 213이다.
- [inventory.csv](inventory.csv): 기존 자산 1,132개 모두의 이전 경로·현재 경로·크기·SHA-256. 이동 전후 내용 일치 확인.
- `paired/`: 346개 자산 파일. 원천·생성 HTML 104, 이미지 155, manifest/메타데이터 87.
- `unpaired/`: 기존 자산 786개. 새로 만든 목록 CSV는 기존 자산 수에서 제외한다.
- 현재 저장소에서 데이터셋 밖의 HTML/이미지도 Git blob으로 대조했다. 데이터셋에 없는 13개는 비교 보고서·도식이며 별도 원천/생성 샘플은 없었다.
- 정리 전 목록은 [history의 스냅샷](../legacy/datasets/dataset_catalog_before_20261202/README.md)에 보존했다. 그 안의 경로는 정리 전 기준이다.

## 재집계

```bash
python datasets/catalog.py
```

대응표의 실제 파일 존재와 보존 자산 SHA-256을 확인하고 `samples.csv`, `document_statistics.csv`, `unpaired/excluded_html.csv`, `statistics.json`을 다시 만든다. HTML 실행·이미지 재생성은 하지 않는다.

기존 생성물과 이미지는 원문 그대로 이동했다. 최신 M4/M6 보고서의 이미지 링크도 새 위치로 수정했다. [연구 이력](../history/2026-12-02-dataset-organization.md).

## 새 자료: validation_20261202

스킬 측정 타당성 검증용으로 새로 만든 자료(원천 8종, 자연 생성 24, 설계 프로브 6)는 위 100개 통계에 넣지 않고 [validation_20261202/](../legacy/datasets/validation_20261202/README.md)에 따로 기록했다. `catalog.py`는 이 폴더를 읽지 않는다.
