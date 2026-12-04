> **최신 결과 — 수정 지표 v2 재실험:** [이미지·점수 HTML 보고서](report.html), [수행 기록](real_html_v3/metric_revision_v4/EXECUTION_LOG.md). M2 계산 개선과 M3 역할 대응의 남은 실패를 구분했습니다. 아래 이전 실험 안내는 이력입니다.

> **현재 검증:** 실제 서식 HTML을 수정한 [사례별 보고서](report.html), [수행 기록](real_html_v3/EXECUTION_LOG.md). 아래의 270 인공 사례·80 PNG 변환 자료는 이전 실험 이력이며 현재 결론의 근거로 사용하지 않습니다.

# M2 Local · M3 Global 사용 가능성 검증

사용자 요청: M1과 같은 방식으로 지표의 기준선·불변성·민감도·판독 안정성을 검증한다.
산출물은 이 폴더 안에 보존한다. 원본 서식과 계산기를 변경하지 않는다.

## 먼저 볼 파일

- `report.html`: 기대대로 반응 / 기대와 다름 / 판단 유보를 점수·이미지·판독 영역으로 설명한 최종 보고서
- `preview/index.html`: 선정 서식 16종, 모든 원본 페이지 링크
- `selection/SELECTION.md`: 기존 10종 + 추가 6종의 선정 이유
- `PREREGISTRATION.md`: 첫 채점 전 기대 반응과 한계
- `DEVIATIONS.md`: 첫 채점 후 추가한 독립 판독 파일럿 등 변경 기록
- `REPORT.md`: 실제 결과·현재 사용 가능 범위
- `comparison.html`: 기준선과 변형을 나란히 보는 데이터/결과 브라우저

## 데이터와 상태

1. `form_snapshots/`: 원본 서식 사본. 입력 해시/출처는 `selection/snapshot_manifest.json`.
2. `sources/`: 16종, 총 50쪽. 기존 M1 seed 0 재사용 + 추가 6종의 로컬 합성값 생성본.
3. `controlled/`: 인공 장면 10종 × 27조건 = 270쌍. 정답 격자/좌표/영역 포함.
4. `natural/`: 실제 서식 16종 × 5조건 = 80쌍. 원본 픽셀을 보존하는 HTML 변환.
5. `blind/`: 원본과 동일 해시의 무작위 ID 이미지. 의미를 노출하는 별도 키는 판독자에게 주지 않음.
6. `reader_jobs/`: 원시 판독 지시문·작업·선정/해시 기록. 독립 파일럿은 전체 350쌍의 일부.
7. `reads/independent/`: 에이전트별 독립 맹검 raw JSON. 다른 에이전트 출력은 판독 중 열지 않음.
8. `reads/opencv/`: 통제 표를 읽는 이미지 전용 OpenCV 보조 기준선. VLM 결과가 아님.
9. `reads/visual_nonblind/`: 주 에이전트의 비맹검 탐색 판독. 독립 결과와 섞지 않음.
10. `results/`: 계산기 A, 독립 판독 B, 반례, 반복 잡음, 보조 기준선 및 형식/출처 검증.

## 재현

저장소 루트에서 Python 3 + playwright + Pillow + OpenCV + docgen 의존성 사용.
브라우저: 로컬 Playwright chromium_headless_shell-1248.
`select_sources.py`는 사용자 허가로 로컬 docgen API를 호출한다. Studio에 쓰지 않는다.

```powershell
python -X utf8 experiments/EVALUATION/m2_3_validation_v2/scripts/select_sources.py
python -X utf8 experiments/EVALUATION/m2_3_validation_v2/scripts/gallery.py
python -X utf8 experiments/EVALUATION/m2_3_validation_v2/scripts/controlled.py
python -X utf8 experiments/EVALUATION/m2_3_validation_v2/scripts/natural.py
# 첫 채점 전 한 번만: 이미 freeze되어 있으면 덮어쓰기하지 않고 중단함
python -X utf8 experiments/EVALUATION/m2_3_validation_v2/scripts/freeze.py
python -X utf8 experiments/EVALUATION/m2_3_validation_v2/scripts/score_controlled.py
python -X utf8 experiments/EVALUATION/m2_3_validation_v2/scripts/image_grid_baseline.py
python -X utf8 experiments/EVALUATION/m2_3_validation_v2/scripts/image_grid_baseline.py --evaluate
python -X utf8 experiments/EVALUATION/m2_3_validation_v2/scripts/score_visual.py
python -X utf8 experiments/EVALUATION/m2_3_validation_v2/scripts/verify_artifacts.py
python -X utf8 experiments/EVALUATION/m2_3_validation_v2/scripts/final_html.py
python -X utf8 experiments/EVALUATION/m2_3_validation_v2/scripts/check_final_html.py
```

독립 판독: `reader_jobs/jobs/`의 작업을 정답을 보지 않은 새 문맥에 하나씩 준다.
raw JSON을 고정한 뒤 `alignment/` 대응 기록을 만들어 채점한다.
결과가 잘 나오도록 표를 재대응하거나 raw 격자를 수정하지 않는다.

## 해석

M2 Topology/Geometry와 M3를 평균하지 않는다. 구 엔진 ID(M4/M6)는 raw 결과에 보존한다.
높은 구조 재현도는 의미 정확성·가독성·학습 효용 또는 자동 적격 판정을 보장하지 않는다.
