# 평가 코드 이동 검증

기준 커밋: `d75ac3c6f9042641aacb04ae1fc8ad349402ba2a`.

- [verification.json](verification.json): 67개 판독의 이동 전후 전체 출력 SHA-256, 계산 AST 비교 결과, 구조 점수 재현 결과.
- [현행 테스트](current_tests.log): 기존 현행 55개 + 이동 후 명령/프롬프트 검증 2개 = 57개 통과.
- [과거 테스트](legacy_tests.log): 보존된 unified-v1 7개 통과.
- [기존 반례](known_probes.log): 14개 테스트, 실패 항목 15건. 기존 결함이며 미수정.
- `m4_grid_v9_*.log`, `m6_layout_v9_*.log`: 원본 실험 폴더를 임시 폴더로 복사한 뒤 새 계산기 경로로 재계산한 stdout. 원본 결과를 덮어쓰지 않았다.

재실행:

```bash
python -m unittest discover -s tests -p 'test_*.py'
python -m unittest discover -s history/legacy_unified_eval -p 'test_*.py'
python experiments/gpt_u2_followup/probes.py
```

마지막 명령은 알려진 실패가 나오는 반례 모음이다. 통과 테스트와 구분한다.
