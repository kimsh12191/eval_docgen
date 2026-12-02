# 평가 데이터셋 정리 — 2026-12-02

기준 커밋: `b7f374ee464e9e08fc954831dd6a4329739489ee`.

## 결정

원천 이미지·생성 HTML·생성 렌더 이미지의 식별 가능한 대응이 있는 후보만 `datasets/paired/`에 둔다. 실제 원천 v9와 합성 기준 U2를 구분한다. 자료가 부족하거나 비교/판독용으로 파생된 자료는 `datasets/unpaired/`에 이유별로 보존한다.

## 결과

- 완전한 후보 100개: v9 39 + U2 61. 모델 생성 24 + 조작·스트레스 76.
- 실제 원천 서식 6종, 합성 기준 4종. 생성 이미지 139장은 기본 100 + 대체 해상도 39다.
- U2 원천 HTML 4개는 후보에서 제외한다. 별도 보존 HTML 213개, 보조/원천 미확정 이미지 203개.
- 기존 데이터 파일 1,132개를 이동하고 전부 SHA-256 동일함을 검증했다. 원천/생성 HTML·이미지·manifest 내용은 수정하지 않았다.
- 데이터셋 밖의 이미지/HTML도 Git blob으로 대조했다. 추가로 고유한 13개는 보고서/도식이었다. 별도의 완전한 생성 샘플은 없었다.

## 재사용 가능한 목록

- `samples.csv`: 완전한 후보 한 개당 한 행, 입력과 대체 해상도 구분.
- `document_statistics.csv`: 원천 서식별 후보/모델/조작 통계.
- `pairs.csv`: 기존 HTML 317개의 출처와 현재 대응.
- `inventory.csv`: 전체 자산의 이전·현재 경로, 크기, SHA-256.
- `unpaired/excluded_html.csv`: 제외 사유.
- `statistics.json`: 기계가 읽는 통계.
- `datasets/catalog.py`: 파일 존재·해시 검증 및 재집계.

## 검증

`python datasets/catalog.py`: 모든 샘플 경로와 기존 1,132개 자산 내용 일치 확인.
`python -m unittest discover -s tests -p 'test_*.py'`: 57개 통과.
완전한 평가 입력의 PNG 155개를 Pillow로 열어 검증했다.
현재 보고서/문서 HTML이 참조하는 datasets 링크 198개 모두 존재했다. 보고서 점수는 바꾸지 않고 자원 경로만 고쳤다.

정리 전 목록은 `history/dataset_catalog_before_20261202/`에 보존한다. 논리 샘플 수, 파일 수, 독립 원천 종류 수를 혼용하지 않는다.
