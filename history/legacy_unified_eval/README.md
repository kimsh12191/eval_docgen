# 과거 unified-v1 계산기

`metrics.py`는 U2 이전의 여섯 지표 계산기다. 현행 평가에 사용하지 않는다. 이전 실험의 재현을 위해 원문과 `test_metrics.py`를 보존한다.

현행 계산 코드는 [skills/docgen-eval/scripts](../../skills/docgen-eval/scripts/)에 있다. 공용 JSON 입출력/검증 함수는 현행 `schema.py`로 분리하여, 과거 계산기를 import하지 않는다.

과거 테스트 실행:

```bash
python -m unittest discover -s history/legacy_unified_eval -p 'test_*.py'
```

과거 unified-v1 탐침:

```bash
python experiments/unified_v1_review/probes.py
```

두 번째 명령은 당시 `probe_results.json`을 다시 쓰므로, 재현 시 별도 checkout에서 실행한다. 기존 결과를 최신 지표 결과로 해석하지 않는다.
