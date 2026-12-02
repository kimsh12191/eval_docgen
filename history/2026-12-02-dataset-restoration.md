# 2026-12-02 — 평가 자료 복원

사용자 요청: M4/M6에 사용한 원본 6종 및 생성본 18개, 과거 Claude 이미지/HTML 자료를 최신 작업 브랜치에서 접근 가능하게 보존.

- 시작: exp-a/u2-gpt-followup @ `7fbc884fb422451242d26ee41b435663d563264d`.
- 공통 데이터셋: `datasets/paired/v9/`에 보관 커밋 b5d6314da5629cc3541b989d7cb1b24a2e965a28의 data_v9 tree 전체(153파일) 복원.
- 과거 보고서: `reports/legacy_unified_v1/`에 37014ea2d10b8dd4aef794a3f8d8d2284980ccf3 reports tree 전체(88파일) 복원. 원래 Git tree를 그대로 참조하므로 원본 byte 보존.
- 기존 v9 reads, judges, results 복원. 현재 M4/M6 index와 M6 report builder의 이미지/HTML 링크를 공통 로컬 경로로 변경.
- 산식/점수/판독/평가 조건 변경 없음. 새 모델 생성 또는 평가 없음. 브랜치 삭제 없음. 과거 보고서 링크 및 실행 전체 재검증은 미수행.
