# u2 확인 세트 설계 (사전 등록, 판독 전)

1차 결과([u2_paper.md](u2_paper.md) §4)를 본 뒤 계산을 고쳤다(2차, `metrics7.reconcile`·M5 주석 관문). 같은 자료로 고치고 같은 자료로 평가한 것이라 이 수정은 **아직 통과로 치지 않는다.** 아래 새 자료로만 확인한다. 계산 코드는 이 문서 커밋 시점(2차) 그대로 쓰고, 판독 후에는 바꾸지 않는다.

## 자료 (새로 만든 것만)

- 새 서식 **wth**(근로소득 원천징수영수증, 30칸, 1차에 쓰지 않은 서식): I(기준), I 재판독, copy, format, swap, slotdrop, hide, mislabel, split, reorder, shiftscale.
- pay에 새 행 조작 3종(1차에 없던 조작):
  - rowinsert: 계산 방법 표 맨 위에 빈 행 1개를 넣는다.
  - rowswap: 계산 방법 행 1과 4를 통째로 바꾼다. 행 안의 짝은 그대로다.
  - cellswap: 계산 방법 행 1과 3의 금액만 서로 바꾼다.
- 판독은 1차와 같은 방식이다. sonnet을 쓰고, 무작위 파일명으로 맹검하며, 카탈로그를 주고, 그림마다 독립으로 한 번씩 읽는다. 상자 판독 대상은 wth의 I, copy, swap, format, hide, mislabel이다.

## 기준

| ID | 가설 | 기준 | 틀릴 때 |
|---|---|---|---|
| C1 | 행 정렬이 행 밀림 연쇄를 없앤다 | pay rowinsert, rowswap: 2차 M2 ≥ 0.95, binding 0. 1차 계산으로는 rowinsert M2 ≤ 0.9로 예측 | 행 정렬 규칙을 다시 설계한다 |
| C2 | 행 정렬이 진짜 오류를 가리지 않는다 | pay cellswap: 2차에서 binding ≥ 2(바꾼 두 칸) | 정렬이 값으로 오류를 덮는다는 뜻이다. 정렬을 행 라벨 열로만 하도록 바꾼다 |
| C3 | 복합 칸 분리가 잘못 합치지 않는다 | wth 전체 판독에서 composite 적용이 0건이거나, 적용된 것은 모두 실제로 한 칸에 두 값이 보이는 경우 | 조건에 "같은 줄·인접 bbox"를 추가한다 |
| C4 | 새 서식에서 방향 정확도 | wth에서 S2와 같은 판정 규칙(잡음 바닥 = I 재판독·copy·mislabel 중 M1–M6, M5는 mislabel 제외)으로 맞는 방향 비율 ≥ 85% | 실패 칸을 판독기 탓과 계산 탓으로 나눠 보고한다 |
| C5 | M7 검출 | wth mislabel·hide 재현율 ≥ 0.9, copy·swap·format 오탐 ≤ 3% | 상자 판독 해상도와 의미 검사 조건을 재검토한다 |
| C6 | M5 주석 관문 | wth mislabel의 M5(manifest 좌표)가 annotation_gate_failed | 관문 조건을 재검토한다 |
