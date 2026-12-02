# eval_docgen

원본 이미지에서 생성한 HTML 문서가 KIE 학습데이터 생성에 쓸 만한지 평가한다. 에이전트/VLM이 이미지를 읽고 Python이 점수를 계산한다. 평가기는 HTML을 실행하지 않는다.

## 평가 코드 위치

**평가 절차와 실행 코드는 [skills/docgen-eval](skills/docgen-eval/SKILL.md)에 모았다.** 기존 루트 `unified_eval/`는 제거했다.

| 경로 | 역할 |
|---|---|
| `skills/docgen-eval/SKILL.md` | 이미지 판독 → 계산 → 보고 절차 |
| `skills/docgen-eval/scripts/` | 현행 계산기·판독·이미지 crop 코드 |
| `skills/docgen-eval/references/` | 판독 프롬프트 4개와 M4 라이선스 |
| `tests/` | 현행 계산기 및 이동 후 실행 검증 |
| `datasets/` | 완전한 100개 샘플(`paired/`), 별도 보존 자료(`unpaired/`), 대응표·통계 |
| `docs/` | 지표 명세와 실험 설계 |
| `experiments/` | 판독 JSON·실험 실행 코드·결과 |
| `reports/` | 비교 보고서 목록 |
| `history/` | 설계 결정·인수인계·과거 코드·반입 패키지 |

## 실행

저장소 루트, Python 3.10 이상에서 실행한다. 계산기는 표준 라이브러리만 사용한다. 이미지 crop에는 Pillow, 과거 분석과 선택적 Vendi 계산에는 numpy / beautifulsoup4 / opencv-python-headless가 필요하다.

```bash
pip install pillow numpy beautifulsoup4 opencv-python-headless
python -m unittest discover -s tests -p 'test_*.py'
```

```bash
python skills/docgen-eval/scripts/score7.py \
  --reference work/reference.json --candidate work/candidate.json \
  --m4-reference work/original_grid.json --m4-candidate work/generated_grid.json \
  --m6-reference work/original_layout.json --m6-candidate work/generated_layout.json \
  --output work/scores.json
```

M3/M7에는 manifest와 픽셀 상자 판독, M3에는 추가 스트레스 렌더, M5에는 같은 입력의 복수 생성본이 필요하다. 전체 옵션과 판독 순서는 [평가 절차](skills/docgen-eval/SKILL.md)와 [지표 명세](docs/metrics.md)를 따른다.

## 현재 구현

| 지표 | 계산 코드 | 현재 상태 |
|---|---|---|
| M1 필드 보존 | `scripts/metrics7.py` | U2 구현 유지 |
| M2 필드–값 관계 | `scripts/metrics7.py` | U2 구현 유지; 값 비교·누락 등 반례 실패 |
| M3 렌더 내구성 | `scripts/metrics7.py` | U2 구현 유지; 스트레스 누락 반례 실패 |
| M4 표 내부 Local 구조 | `scripts/m4_grid.py`, `m4_geometry.py`, `m4_effective.py` | 최신 Topology/Geometry/훼손 감점; 통합 실행 연결 |
| M5 배치 다양성 | `scripts/m5_component_diversity.py` | 신규 v2 독립 계산기·통제 실험 완료; `score7.py --peer`는 기존 U2 |
| M6 문서 전체 Global 구조 | `scripts/m6_layout.py` | 최신 Typed Layout IoU; 통합 실행 연결 |
| M7 주석–화면 일치 | `scripts/metrics7.py` | U2 구현 유지; 미판독·의미 판정 반례 실패 |

표의 `scripts/`는 `skills/docgen-eval/scripts/`를 뜻한다. `score7.py`는 최신 M4/M6를 사용한다. M4/M6 독립 판독 입력이 없으면 `not_run`이며 과거 구조 점수로 대체하지 않는다. M1/M2/M3/M5/M7 계산식은 유지했다. [통합 명세](docs/metrics.md).

독립 구조 계산:

```bash
python skills/docgen-eval/scripts/m4_geometry.py \
  --reference work/original_grid.json --candidate work/generated_grid.json \
  --damage-evidence work/damage.json --output work/m4.json
python skills/docgen-eval/scripts/m6_layout.py \
  --reference work/original_layout.json --candidate work/generated_layout.json \
  --output work/m6.json
```

이미지 근거가 없는 훼손 사유를 만들지 않는다. 일곱 지표를 평균하지 않는다. 구현 재현과 실제 KIE 학습 효과 검증은 별개이며, 현재 자동 승인에 사용하지 않는다.

## 자료

- [현재 인수인계](history/HANDOFF.md), [연구 이력](history/README.md)
- [전체 데이터셋](datasets/README.md), [보고서 목록](reports/README.md)
- [M4 최신 보고서](experiments/m4_grid_v9/index.html), [M6 최신 보고서](experiments/m6_layout_v9/index.html)
- [1차 폴더 정리 기록](history/2026-12-02-evaluator-relocation.md)

과거 unified-v1 계산기 `metrics.py`와 해당 테스트는 [history/legacy_unified_eval](history/legacy_unified_eval/README.md)에 격리했다. 현행 `schema.py`에는 JSON 입출력과 판독 검증만 남겼다. 과거 실험의 원본 결과는 수정하지 않았다.

과거 U2 M4/M6 및 당시 CLI는 [history/legacy_u2](history/legacy_u2/README.md)에 격리했다. [최신 통합 검증](experiments/structure_integration_20261202/README.md).

### M5 신규 실험 경로

[Semantic Component Diversity v2](docs/m5_component_diversity.md): 의미 기반 내부 배열, 블록 배치, 블록 관계, 승인된 반복 개수 변화. `python skills/docgen-eval/scripts/m5_component_diversity.py --input candidates.json --output m5.json`. [실험](experiments/m5_component_20261202/README.md). 과거 M5와 구분하며 자동 승인에는 쓰지 않는다. 기존 통합 CLI의 `--peer`는 아직 U2 방식이다.
