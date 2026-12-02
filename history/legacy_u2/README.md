# U2 구조 지표 교체 전 구현

기준 커밋: `357daf191a80a0af8cb96ddb86873fea8d246d03`.

- `legacy_u2_metrics.py`: 교체 전 metrics7.py 원문. 과거 M4 셀/이웃 F1과 M6 순서/공간 관계 계산을 포함한다.
- `score7.py`: 교체 전 CLI. import 이름/경로만 보존 위치에 맞췄다.
- `schema.py`: 당시 공용 JSON 검증 원문.
- `test_structure.py`: 교체된 M4/M6의 기존 테스트 2개.
- 명세·인수인계 스냅샷은 과거 상태 기록이며, 그 안의 링크/경로는 당시 파일 위치를 기준으로 한다.

과거 기본 결과 재현:

```bash
python history/legacy_u2/score7.py --reference work/reference.json --candidate work/candidate.json --output work/u2-scores.json
python -m unittest discover -s history/legacy_u2 -p 'test_*.py'
```

현행 실행은 `skills/docgen-eval/scripts/score7.py`다. 현행 코드가 이 폴더를 import하지 않는다. 과거 U2 실험의 구조 계산만 이 보존 모듈을 명시적으로 사용한다.
