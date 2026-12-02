# 2026-12-02 — 전체 평가 데이터 자산 통합

요청: v9 6종만이 아니라 모든 브랜치의 소스/생성 HTML/이미지 자료를 한 곳에 정리. 시작 0cd291d37e4d639d250219d2f799e5f261b4e8ea. 보관 커밋 b5d6314da5629cc3541b989d7cb1b24a2e965a28 및 현행 브랜치의 자산을 대조했다. 8개 브랜치 tip의 HTML/이미지/PDF blob을 확인했다. 현행+archive에서 다른 브랜치의 별도 미포함 blob은 없었다. 커밋 전체 이력/미커밋 로컬 파일은 검사하지 않았다.

- v1_v7, v8 전체 원본 Git tree 복원. 당시 PNG ignore로 역사적 렌더 누락.
- v9 153개 기존 유지. U2 forms/sources/scratch와 과거 전체 blind tree 복원, 기존 experiments/u2 경로 유지.
- 이전 보고서 38 WebP를 데이터 디렉터리에서도 참조 가능하게 보존. archive 보고서 원본과 U2 보고서 원본도 별도 보존.
- 모델 raw JSON 16개를 그대로 보존하고 text 값을 HTML로 분리(14개 length 종료). 새 생성·렌더 없음.
- pairs.csv, inventory.csv, statistics.json 및 README로 명시적 경로 매핑. 수량은 경로 수이며 중복 포함. 평가기/점수/브랜치 구조 변경 없음.
