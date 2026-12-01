# 실험 A v6: 렌더 픽셀 검증

학습에 넣을 후보를 고르는 규칙과 대조 실험은 [학습용 합성 문서 선별 기준](training_data_selection.md)을 참조한다.

원본 5종, 생성본 30개, 값 교환 조작본 5개를 Chromium으로 다시 렌더했다. 이 검증은 직전 v5에서 육안으로 확인한 해외송금 Opus 3개 이외의 생성본 27개에 특히 집중했다.

- HTML의 `data-field`와 렌더 좌표는 **후보 필드의 의미와 위치**를 찾는 데만 썼다. 값은 전체 페이지 OCR과 확대된 필드 이미지 OCR에서 읽었다. 판독을 못 하거나 OCR 두 설정이 충돌한 부분은 확대 이미지에서 별도로 읽어 기록했다. HTML 값으로 OCR 실패를 메우지 않았다.
- 이 방식은 **위치 후보가 주어진 픽셀 검증**이다. 문서 이미지만 보고 새 필드를 모두 찾는 판독기의 성능은 아니다. 영어·한국어 Windows OCR은 같은 엔진의 서로 다른 언어 설정이다.

## 결과

| 검증 | 결과 |
|---|---|
| 나머지 생성본 27개의 원본 추적 필드 | 807건 중 자동 판독 **682건** 일치. 확대 이미지 대조를 포함하면 **795건 일치**, **4건 값 누락**, **2건 독립 칸 누락**, **6건 기준 라벨 오류로 보류**. 분모는 문서 수가 아니라 추적 필드 × 생성본이다. |
| 값 교환 20건 | 확대 이미지에서 원본과 조작본의 교환을 **20/20** 직접 확인했다. 픽셀 OCR이 원본과 교환 값을 모두 모호함 없이 읽은 것은 **18/20**이었다. 이전 12/20은 다른 판독 단계까지 포함한 결과이므로 직접 비교하지 않는다. |
| 조작하지 않은 값 130건 | OCR 일치 **117**, 모호 **5**, 미판독 **6**, 다른 값으로 오독 **2**. 다른 값으로 본 두 건은 확대 이미지에서 실제 변화가 없음을 확인했다. |
| 해외송금 Sonnet 3개, 38개 시각 체크리스트 | `t1`, `t2`는 필드 **38/38**, 관계 **35/38**. 담당자·결재권자 값이 비었고 원본에서 선택된 ‘수입대금’이 미선택이었다. `t3`는 필드 **35/38**, 관계 **34/35**. 실명확인·담당자·결재권자가 하나의 공용 칸에 합쳐져 독립 필드 셋으로 보지 않았다. |
| 급여명세서 빈 입력 행 | 채워진 값은 6개 생성본 모두 **60/60**. 원본의 빈 입력 행은 매월 지급 3, 격월/부정기 지급 2, 공제 1이다. Opus `t2`, `t3`는 **1·2·0**, Sonnet `t2`, `t3`는 **0·0·0**이었다. 이름 없는 여분 행은 필수 빈 필드로 가정하지 않고 입력 용량 변화로 따로 기록했다. |
| 범위를 명시한 다양성 | 추적값과 내구성을 모두 통과한 생성본 안에서 재직증명서 6개·15쌍 **평균 0.804**, 원천징수영수증 2개·1쌍 **0.410**. 해외송금과 급여명세서는 통과본 1개씩으로 점수 미산출. 필수 빈 필드 전체를 기준으로 한 최종 점수는 아니다. |

기준 라벨 오류: 공식 외화송금신청서의 `Q007`은 원본 렌더의 ‘지점명 및 주소’ 위치에 있으나 `truth.json`에는 ‘통화(CURRENCY):금액(AMOUNT)’으로 되어 있다. 이 키를 값이 같다는 이유로 연결하지 않고 6개 생성본에서 제외했다. 원본 정답을 수정하고 이 6건을 다시 평가해야 한다.

필수 빈 칸·옵션에는 위치와 기대 상태를 별도로 붙여 평가해야 한다. 추적 필드 점수만 보고 통과시키면 급여명세서처럼 입력 용량이 줄거나, 해외송금처럼 체크 상태가 사라진 경우를 놓친다. 일반 값과 빈칸을 전수 검증한 것은 아니다.

## 재현

```powershell
python expA/tools/render_audit_v5.py --chromium <chromium> --output render-v6.json --screens render-v6-screens --swaps
python expA/tools/validate_pixels_v6.py --renders render-v6.json --screens render-v6-screens --field-atlas --swap-sheet swap-pixel-review.png
powershell.exe -NoProfile -File expA/tools/ocr_windows_v6.ps1 -InputDirectory render-v6-screens -OutputJson ocr-v6-en.json -Language en-US
powershell.exe -NoProfile -File expA/tools/ocr_windows_v6.ps1 -InputDirectory render-v6-screens -OutputJson ocr-v6-ko.json -Language ko
python expA/tools/validate_pixels_v6.py --renders render-v6.json --ocr ocr-v6-en.json ocr-v6-ko.json --output expA/results_pixels_v6.json
```

[결과 JSON](../expA/results_pixels_v6.json) · [시각 재판독 기록](../expA/audits/raster_adjudication_v6.json)
