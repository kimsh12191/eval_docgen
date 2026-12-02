# 여섯 지표 이미지 대조 보고서

이전 평가 방식의 보관용 보고서다. 최신 결과는 [상위 보고서](../README.md)를 참조한다. 기존 금융·정부 원본과 생성 렌더, 의도적으로 변경한 대조군 **28개**를 담았다. 정상·오류 대조뿐 아니라 애매한 판정과 검출 실패를 포함한다.

- **전체 사례**는 [HTML 보고서](index.html)에서 기준·비교 이미지를 누르면 확대할 수 있다. 로컬에서 열 때 같은 폴더의 [이미지 디렉터리](assets/)를 함께 받는다.
- **파일 하나로 보기**는 [전체 SVG 보고서](six-metric-report.svg)를 내려받는다. 이미지가 SVG에 내장돼 있다.
- **기준과 실측값**은 [28개 사례 JSON](cases.json)과 [전체 구조 구역 주석·점수](structure-results.json)에 있다. [채점과 재현 방법](reproduce.md)
- **지표마다 무엇을 재고 어디까지 검증됐는지**는 [저장소 README](../../README.md)에 요약했다.

## 대표 이미지 대조

아래는 각 지표에서 잘 반응한 사례와 놓친 사례 한 쌍씩이다. 축소 이미지를 누르면 근거를 더 크게 볼 수 있다.

### 필드 보존

**기대대로 · 성명 라벨과 입력 칸 제거**

기대는 필드 1개 감소, 실측은 **4/4 → 3/4**였다. 같은 전체 페이지 판독에서 성명을 누락으로 기록했다.

| 기준 | 비교 |
|---|---|
| <a href="assets/f-blank-before.webp"><img src="assets/f-blank-before.webp" width="210" alt="성명 라벨과 입력 칸 제거 기준 이미지"></a> | <a href="assets/f-remove-after.webp"><img src="assets/f-remove-after.webp" width="210" alt="성명 라벨과 입력 칸 제거 비교 이미지"></a> |

**놓친 사례 · 라벨 삭제 · TO:**

기대는 필드 점수 하락, 실측은 **3/6 → 3/6**였다. 전체 페이지 판독이 삭제 후에도 해당 라벨이 있다고 보았다. 표시는 원본 주석의 삭제 영역 주변이다.

| 기준 | 비교 |
|---|---|
| <a href="assets/f-83772145-before.webp"><img src="assets/f-83772145-before.webp" width="210" alt="라벨 삭제 · TO: 기준 이미지"></a> | <a href="assets/f-83772145-after.webp"><img src="assets/f-83772145-after.webp" width="210" alt="라벨 삭제 · TO: 비교 이미지"></a> |

### 필드–값 관계

**기대대로 · 모양을 유지하고 두 값 교환**

기대는 값 연결 오류 2건, 실측은 **0/2 일치 · 오류 2건**였다. 같은 두 단 배치에서 매수비율만 85·15에서 15·85로 바뀌었다.

| 기준 | 비교 |
|---|---|
| <a href="assets/r-move-after.webp"><img src="assets/r-move-after.webp" width="210" alt="모양을 유지하고 두 값 교환 기준 이미지"></a> | <a href="assets/r-swap-after.webp"><img src="assets/r-swap-after.webp" width="210" alt="모양을 유지하고 두 값 교환 비교 이미지"></a> |

**놓친 사례 · 교환된 두 슬롯의 값 해석 실패**

기대는 교환된 두 값을 각 슬롯에서 확인, 실측은 **교환 후 읽은 값 0/2만 정답**였다. 기본본의 두 값은 맞았다. 교환 후 전체 페이지 OCR과 오른쪽 연결 규칙이 두 교환을 온전히 읽지 못했다.

| 기준 | 비교 |
|---|---|
| <a href="assets/r-83573282-before.webp"><img src="assets/r-83573282-before.webp" width="210" alt="교환된 두 슬롯의 값 해석 실패 기준 이미지"></a> | <a href="assets/r-83573282-after.webp"><img src="assets/r-83573282-after.webp" width="210" alt="교환된 두 슬롯의 값 해석 실패 비교 이미지"></a> |

### 렌더 내구성

**기대대로 · 마지막 글자만 잘린 칸**

기대는 잘림 검출, 실측은 **clip · 문서 잘림 4 → 5건**였다. 줄바꿈을 막아 마지막 숫자 9가 사라졌다.

| 기준 | 비교 |
|---|---|
| <a href="assets/s-wrap-before.webp"><img src="assets/s-wrap-before.webp" width="210" alt="마지막 글자만 잘린 칸 기준 이미지"></a> | <a href="assets/s-clip-after.webp"><img src="assets/s-clip-after.webp" width="210" alt="마지막 글자만 잘린 칸 비교 이미지"></a> |

**놓친 사례 · 값 요소 자체에서 마지막 글자 잘림**

기대는 대상 칸 실패, 실측은 **대상 칸 통과로 오판**였다. 마지막 9가 사라졌지만 잘림 검사에서 값 요소의 부모부터 확인해 요소 자체의 overflow를 놓쳤다.

| 기준 | 비교 |
|---|---|
| <a href="assets/s-wrap-before.webp"><img src="assets/s-wrap-before.webp" width="210" alt="값 요소 자체에서 마지막 글자 잘림 기준 이미지"></a> | <a href="assets/s-self-after.webp"><img src="assets/s-self-after.webp" width="210" alt="값 요소 자체에서 마지막 글자 잘림 비교 이미지"></a> |

### 표 세부 구조

**기대대로 · 건축물대장 대지위치 셀 분리**

기대는 국소 구조 변경 표시, 실측은 **G 0.991 · 목표 위치 검출**였다. 문서 평균에 변화가 작게 남았지만 후보 격자에서 변경 위치를 확인했다.

| 기준 | 비교 |
|---|---|
| <a href="assets/t-split-before.webp"><img src="assets/t-split-before.webp" width="210" alt="건축물대장 대지위치 셀 분리 기준 이미지"></a> | <a href="assets/t-split-after.webp"><img src="assets/t-split-after.webp" width="210" alt="건축물대장 대지위치 셀 분리 비교 이미지"></a> |

**놓친 사례 · 납세증명서 주소 칸 안에 세로선 추가**

기대는 셀 구조 변경 표시, 실측은 **G 1.000 · 변경 없음**였다. 세로선은 픽셀과 선 검출에서 관찰됐다. 격자 변환 단계에서 셀 구조 차이로 반영되지 않았다.

| 기준 | 비교 |
|---|---|
| <a href="assets/t-tax-before.webp"><img src="assets/t-tax-before.webp" width="210" alt="납세증명서 주소 칸 안에 세로선 추가 기준 이미지"></a> | <a href="assets/t-tax-after.webp"><img src="assets/t-tax-after.webp" width="210" alt="납세증명서 주소 칸 안에 세로선 추가 비교 이미지"></a> |

### 배치 다양성

**기대대로 · 퇴직연금 한 단을 두 단으로 변경**

기대는 생성본 간 거리 상승, 실측은 **배치 거리 0.493**였다. 공통 앵커 30개. 같은 입력과 같은 값에서 블록이 재배치됐다.

| 기준 | 비교 |
|---|---|
| <a href="assets/r-move-before.webp"><img src="assets/r-move-before.webp" width="210" alt="퇴직연금 한 단을 두 단으로 변경 기준 이미지"></a> | <a href="assets/r-move-after.webp"><img src="assets/r-move-after.webp" width="210" alt="퇴직연금 한 단을 두 단으로 변경 비교 이미지"></a> |

**놓친 사례 · 스캔 상하 블록 교환**

기대는 배치 거리 0.15 이상, 실측은 **0.122 · 기대 기준 미달**였다. 문서에서 상대 관계가 바뀐 쌍이 16.3%라 전체 평균의 변화가 작았다. 정답 앵커로 시험했다.

| 기준 | 비교 |
|---|---|
| <a href="assets/d-block-before.webp"><img src="assets/d-block-before.webp" width="210" alt="스캔 상하 블록 교환 기준 이미지"></a> | <a href="assets/d-block-after.webp"><img src="assets/d-block-after.webp" width="210" alt="스캔 상하 블록 교환 비교 이미지"></a> |

### 문서 전체 구조

**기대대로 · 운용지시 두 구역의 순서 교환**

기대는 구역 유지·순서 점수 하락, 실측은 **구역 6/6 · 관계 58/60**였다. 읽기 순서 14/15. 변경 두 관계를 기록했지만 전체 관계 평균은 0.967로 높다.

| 기준 | 비교 |
|---|---|
| <a href="assets/d-anchor-before.webp"><img src="assets/d-anchor-before.webp" width="210" alt="운용지시 두 구역의 순서 교환 기준 이미지"></a> | <a href="assets/m-pension_swapped-after.webp"><img src="assets/m-pension_swapped-after.webp" width="210" alt="운용지시 두 구역의 순서 교환 비교 이미지"></a> |

**놓친 사례 · 일회성 운용지시 앞 대형 공백**

기대는 시각적 재현도로 보면 하락, 실측은 **구역 6/6 · 관계 60/60**였다. 구역 간 거리 자체를 측정하지 않아 310픽셀 공백에도 관계 점수는 그대로다. 주요 구역의 순서·좌우·상하 관계는 실제로 유지됐다.

| 기준 | 비교 |
|---|---|
| <a href="assets/d-anchor-before.webp"><img src="assets/d-anchor-before.webp" width="210" alt="일회성 운용지시 앞 대형 공백 기준 이미지"></a> | <a href="assets/m-pension_gap-after.webp"><img src="assets/m-pension_gap-after.webp" width="210" alt="일회성 운용지시 앞 대형 공백 비교 이미지"></a> |
