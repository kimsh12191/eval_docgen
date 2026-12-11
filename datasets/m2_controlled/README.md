# M2 국소 구조 통제 평가셋

실제 서식 5종에서 얻은 40쌍으로, M2가 영역 안 라벨의 위치(A)와 물리 셀의 구획(B)을 구별하는지 확인한다. [원본·후보 비교 화면](comparison.html)은 모든 쪽을 원래 순서대로 나란히 보여준다. ‘기대 영역 확대’를 선택하면 대상 표를 확대한다.

| 자료 | 쌍 | 구성 |
|---|---:|---|
| 실제 모델 출력 | 3 | 근로소득 원천징수영수증 제1쪽 전체. 기존 생성 작업에 쓰인 원본 페이지와 Opus·Sonnet·Haiku 출력 페이지를 각각 그대로 사용한다. 상단 표가 판정 대상이다. |
| 국소 변경 | 28 | 부가가치세 과세표준증명, 상속예금 의뢰서, 건축물대장, 퇴직소득 원천징수영수증의 페이지를 사용한다. 원본 서식에서 셀 경계·라벨·조판을 수정하고 양쪽을 같은 브라우저에서 렌더했다. |
| 보존 대조 | 9 | 위 네 서식마다 동일 페이지와 인쇄 영역 전체 평행이동 각 한 쌍과 6개 기간을 기입한 과세표준증명의 동일 문서 한 쌍. |

## 무엇을 확인하는가

| 비교할 사례 | 판정 질문 |
|---|---|
| [실제 열 정렬](comparison.html#P0030) · [코드칸 누락](comparison.html#P0031) · [인접 표 겹침](comparison.html#P0032) | 긴 라벨 행에서만 꺾이던 경계가 공통 열로 정리되었나? 코드 전용 기입칸이 남았나? 다음 표의 선이 겹쳐도 구획을 읽을 수 있나? |
| [코드칸 하나 병합](comparison.html#P0013) · [네 칸을 두 칸으로 병합](comparison.html#P0026) | 같은 거주지국 행에서 한 칸 병합과 두 칸 병합을 구별하나? |
| [머리글 범위 변경](comparison.html#P0009) · [라벨 위치 교환](comparison.html#P0012) | 면세분이 어느 상위 제목에 속하는가? 구조가 같은 채 두 라벨만 이동했을 때는 A만 반응하나? |
| [공유 서명란](comparison.html#P0010) · [소유자 주소 행 분할](comparison.html#P0002) | 계좌별로 서명할 수 있는가? 건축물 목록의 행이 오른쪽 소유자 주소까지 나누는가? |
| [무테 키·값 목록](comparison.html#P0029) | 같은 역할로 영역을 대응시킨 뒤 격자 표현이 사라진 것을 구별하나? |
| [전체 평행이동](comparison.html#P0001) | 페이지에서의 위치가 변해도 영역 내부의 상대 위치와 구획 점수를 유지하나? |

## 변경 개수별 비교

각 줄에서 같은 원본을 사용한다. 1곳, 2곳, 3곳은 원본과 독립적으로 비교할 수 있는 누적 후보이며 계좌 2곳 사례는 비연속인 1·3행을 선택했다. 비교 화면에서 ‘기대 영역 확대’를 선택하면 차이를 크게 볼 수 있다.

| 유형 | 1곳 | 2곳 | 3곳 | 확인할 차이 |
|---|---|---|---|---|
| 셀 분할 | [P0033](comparison.html#P0033) | [P0034](comparison.html#P0034) | [P0035](comparison.html#P0035) | 계좌별 상속인 확인란의 자필기재와 인·서명이 별도의 물리 셀이 된다. |
| 셀 병합 | [P0036](comparison.html#P0036) | [P0037](comparison.html#P0037) | [P0038](comparison.html#P0038) | 해당 행의 상품명과 계좌번호 사이 경계가 사라진다. 두 값은 남는다. |
| 칸 이동 | [P0039](comparison.html#P0039) | [P0040](comparison.html#P0040) | [P0041](comparison.html#P0041) | 해당 행에서 넓은 계좌번호 칸을 상품명 칸 앞으로 옮긴다. 두 셀의 원래 폭과 값이 함께 이동하며 공통 머리글은 원위치에 있다. 한 곳은 한 행 안의 두 칸 교환이다. |

행·열 치수 비교에는 [매출 합계 열이 75pt에서 129pt로 넓어진 사례](comparison.html#P0052)와 [첫 명세 행이 두 배 높이가 된 사례](comparison.html#P0053)가 있다. 둘 다 [같은 6개 과세기간 서식](comparison.html#P0048)을 사용한다. 정답의 `edits`에는 각 행·열의 전후 치수를 기록했다. 표의 셀 수와 구획은 같으므로 B의 기하 진단에서 경계 변위를 확인한다.

복합 후보에서는 [분할 2곳과 병합 2곳을 적용해 총 셀 수가 같은 문서](comparison.html#P0049)와 [칸 이동·병합·분할이 다른 행에 겹치는 문서](comparison.html#P0050)를 비교한다. [셀·행·열 비교 14쌍](subsets/cell_size_series.txt)을 따로 실행할 수 있다.

## 입력과 기대값

- 모델 입력은 익명 ID의 `src/Pxxxx/p01.png`와 `gen/Pxxxx/p01.png`다. 여러 쪽이면 p02.png, p03.png가 이어진다. 상속예금 의뢰서는 2쪽, 건축물대장은 3쪽, 퇴직소득 원천징수영수증은 2쪽이다.
- [expected.jsonl](ground_truth/expected.jsonl)은 총 쪽수(page_count), 대상 쪽(target_page), 대상 영역과 확대 좌표, 기대 변화, A·B 방향, 기대 사건과 coverage를 담는다. `identity_pair`는 같은 서식의 동일 이미지 대조군이다. 자연 생성 사례의 출처와 검토용 확대 좌표는 `origins`에 있다.
- `stable`은 올바른 대응에서 유지, `down`은 대상 영역에서 하락, `diagnostic`은 경계 변위·접합 변화 확인, `inspect`는 방향 미지정이다. `representation_changed`는 대응된 영역 중 한쪽만 격자일 때의 B 상태다. `expected_event`는 서식에서 확인할 변화 유형이다. 복합 사건은 공통 격자 구성에 따라 여러 분할·병합으로 보고될 수 있다.
- 각 값은 **서식과 변경 내역에서 정한 기대값**이다. 절대 점수, 허용 오차, 측정된 모델 성능은 제공하지 않는다. 전체 문서 평균보다 먼저 대상 영역의 짝, 판독 상태, A·B와 사건을 확인한다. `coverage=full` 기대 영역에서 null이 나오면 판독 실패나 검증 보류로 기록한다.
- [forms.json](ground_truth/forms.json)에 원천과 쪽 번호가 있다. F14·F17·F19·F20은 M1 패키지의 서식 재현 HTML을 사용한다. 기준본과 후보에 같은 견본 내용을 적용했다. F14는 날짜·금액을 해당 열 안에 배치했고, F17은 서식의 미지급사유 코드를 적용했으며 F19는 층별 내역과 공유자 주소·지분을 채웠다. G01은 공식 서식 9쪽 중 기존 생성 작업에 입력·출력으로 제공된 제1쪽 전체를 담는다.
- `review/html/`에는 통제 사례의 렌더 원본이 있다. `sha256.json`은 제공된 입력 PNG의 해시다. 같은 원본을 공유하는 후보들은 독립 서식 수에 중복해서 세지 않는다.

## 실행

저장소 루트에서 [M2 설정](../../pipelines/m2_local/README.md)을 준비한 뒤 실행한다.

```bash
python -m pipelines.m2_local run --config pipelines/config.local.json --src-dir datasets/m2_controlled/src --gen-dir datasets/m2_controlled/gen --ids-file datasets/m2_controlled/subsets/smoke.txt --out work/m2_controlled_smoke
```

`smoke.txt`는 21개 유형에서 한 쌍씩 뽑은 목록이다. 전체 40쌍은 `--ids-file` 인수를 빼고 새 출력 폴더를 지정한다. 40쌍 모두 전체 입력에서 평가 영역을 찾아 대응시키는 과정까지 포함한다.

재생성은 Python의 beautifulsoup4·Pillow·Playwright와 Chromium이 있는 환경에서 `python datasets/m2_controlled/review/build.py`로 한다. 설치된 Chromium 실행 파일은 `--chromium <경로>`로 지정할 수 있다. 기본 인쇄 글꼴은 Windows 맑은 고딕을 사용한다. 브라우저·글꼴에 따라 재렌더 픽셀은 달라질 수 있다.
