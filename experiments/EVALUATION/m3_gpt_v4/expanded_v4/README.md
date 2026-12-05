# M3 v4 expanded validation (2026-12-05)

[Actual-generation casebook](natural_comparison.html) · [observations](natural_observations.json) · [results](natural_results.json) · [summary](natural_summary.json)

M2에서 사용한 실제 9서식군 원본 9장과 생성본 24장, 33개의 기존 PNG blob을 복사하고 직접 확인했다. 실제 생성쌍 24개를 동일한 사전 정의된 주요 의미 영역 scope로 비교했다. 판독은 같은 컨텍스트의 근사 좌표 및 수동 역할 대응이며 독립 VLM 평가가 아니다. 기존 2개 자연쌍과 중복된다. 전체 페이지 및 모든 장식 영역을 평가한 것은 아니다. 잘림/경계 모호 사례는 null로 처리했다. 원본에 없는 영역이 실제 생성 이미지에서 존재하는 경우까지 완전한 inventory가 아니다.

| case | A | B | worst A | matched/expected | status |
|---|---:|---:|---:|---|---|
| gov_building/gen_opus | 0.909 | 0.996 | 0.524 | 7/7 | compared_scope |
| gov_building/gen_haiku | 0.896 | 0.997 | 0.641 | 7/7 | compared_scope |
| gov_building/gen_sonnet | 0.898 | 0.990 | 0.548 | 7/7 | compared_scope |
| gov_withholding/gen_opus | — | — | 0.000 | 7/8 | partial |
| gov_withholding/gen_haiku | 0.517 | 0.974 | 0.025 | 8/8 | compared_scope |
| gov_withholding/gen_sonnet | — | — | 0.000 | 7/8 | partial |
| hana_remittance/gen_opus | 0.753 | 0.983 | 0.111 | 11/11 | compared_scope |
| hana_remittance/gen_haiku | 0.795 | 0.983 | 0.407 | 11/11 | compared_scope |
| hana_remittance/gen_sonnet | — | — | 0.356 | 9/11 | partial |
| hana_pension/gen_opus | 0.861 | 0.987 | 0.664 | 7/7 | compared_scope |
| hana_pension/gen_haiku | — | — | 0.000 | 5/7 | partial |
| hana_pension/gen_sonnet | 0.846 | 0.982 | 0.742 | 7/7 | compared_scope |
| gov_tax_cert/gen_opus | 0.932 | 0.998 | 0.776 | 10/10 | compared_scope |
| gov_tax_cert/gen_haiku | — | — | 0.691 | 9/10 | partial |
| gov_tax_cert/gen_sonnet | 0.880 | 0.990 | 0.663 | 10/10 | compared_scope |
| hana_safebox/gen_opus | — | — | 0.930 | 3/7 | partial |
| hana_safebox/gen_haiku | — | — | 0.555 | 6/7 | partial |
| hana_safebox/gen_sonnet | — | — | 0.182 | 6/7 | partial |
| emp/gen_opus | 0.442 | 0.990 | 0.000 | 8/8 | compared_scope |
| emp/gen_sonnet | 0.370 | 0.962 | 0.000 | 8/8 | compared_scope |
| ovs/gen_opus | 0.625 | 0.986 | 0.119 | 9/9 | compared_scope |
| ovs/gen_sonnet | 0.512 | 0.830 | 0.000 | 9/9 | compared_scope |
| pay/gen_opus | 0.837 | 0.997 | 0.639 | 8/8 | compared_scope |
| pay/gen_sonnet | 0.335 | 0.969 | 0.000 | 8/8 | compared_scope |

수치 결과 16/24, partial 8/24. 부분 판독은 별도 conditional 수치만 남긴다. score threshold 미설정. 실제 생성의 높은 B가 전체 정상 렌더링을 의미하지 않는다. 외화송금 겹침, 금고 오른쪽 잘림, 원천징수 하단 잘림, 퇴직연금 기본정보 과대화/잘림, 해외송금 Sonnet의 결재 영역 이동 및 페이지 aspect ratio 변화가 실제 반례다. 특히 center-only B는 크기 변경을 직접 검출하지 않아 A와 edge alignment를 같이 읽어야 한다.

실행: `cd experiments/EVALUATION/m3_gpt_v4/expanded_v4 && node replay_natural.cjs`. 동일 산식을 도구 실행환경에서 계산했으며 별도 checkout에서 replay CLI 실행은 아직 미확인. M3 계산기 및 스킬은 변경하지 않았다.


## 2. 원천 픽셀 통제 검증 — 60개 신규 PNG

[60개 이미지 사례집](controlled_comparison.html) · [통제 이미지 폴더](images/controlled/) · [계산 및 편집 기록](controlled/) · [종합 결과](expanded_summary.json).

건강보험, 집합건축물대장, 가족관계증명서, 납세증명서, 일반건축물대장 5종의 원천 PNG에서 실제 픽셀을 복사·이동·교환·축소하고 값 glyph/내부 선을 편집했다. 총 60개 신규 PNG를 생성하고 원본 5개와 함께 저장했다. 기존 원본을 읽어 RGB PNG decoder/encoder의 무손실 roundtrip을 확인했고 각 결과의 픽셀 변경 및 encode/decode 일치를 검사했다. 편집 좌표의 role identity는 통제 생성 과정에서 이미 알려진 oracle; 신규 독립 VLM 판독을 실행한 것이 아니다. 표 교환은 대상 사각형에 맞춰 resize하는 방식이고, 값/선 편집은 인공 glyph/stroke이다. HTML/SVG 원천 서식을 새로 수정해서 브라우저로 재렌더한 실험이 아니다. bbox 반올림/인접 테두리 및 원본 비선택 영역과의 충돌은 독립적인 full-page quality 검증 대상이다.

| 구분 | 조건 | 결과 |
|---|---:|---|
| 영역 이동 | 20 (5×4) | 5/5 ladder A/B 엄격 감소 |
| 역할 위치 교환 | 15 (5×3) | 15/15 occupancy=1, A/B 감소, 순서 반전 검출 |
| 중심 고정 크기 축소 | 15 (5×3) | 5/5 A 감소, B>.998, 상대 경계 정렬 감소 |
| 내부 값/선 편집 | 10 (5×2) | 10/10 A/B=1 |
| pixel mutation / roundtrip, geometry and invariance checks | 190 | 190/190 통과 |

| 원본 | 이동 A (4단계) | 이동 B (4단계) | 교환 A (3조건) | 축소 A (3단계) | 축소 B |
|---|---|---|---|---|---|
| health | 0.988 → 0.976 → 0.965 → 0.955 | 0.990 → 0.980 → 0.970 → 0.960 | 0.333 / 0.333 / 0.333 | 0.936 → 0.854 → 0.750 | 1.000 / 1.000 / 1.000 |
| building | 0.995 → 0.990 → 0.985 → 0.980 | 0.998 → 0.995 → 0.993 → 0.990 | 0.600 / 0.600 / 0.600 | 0.962 → 0.913 → 0.850 | 1.000 / 1.000 / 1.000 |
| family | 0.990 → 0.981 → 0.972 → 0.963 | 0.992 → 0.983 → 0.975 → 0.966 | 0.333 / 0.333 / 0.333 | 0.937 → 0.853 → 0.749 | 1.000 / 1.000 / 1.000 |
| tax | 0.985 → 0.972 → 0.961 → 0.952 | 0.995 → 0.990 → 0.985 → 0.980 | 0.800 / 0.800 / 0.800 | 0.981 → 0.956 → 0.925 | 1.000 / 1.000 / 1.000 |
| gov | 0.971 → 0.948 → 0.929 → 0.912 | 0.986 → 0.971 → 0.957 → 0.942 | 0.714 / 0.714 / 0.714 | 0.972 → 0.937 → 0.892 | 1.000 / 1.000 / 1.000 |

B가 중심 좌표만 사용한다는 설계상 한계가 확인됐다. 중심 고정 50% 축소에도 B≈1이다. 따라서 M3-B의 해석은 상대 중심 벡터로 제한하고 상대 경계 정렬·worst·반전 수를 별도 보고해야 한다. 사용자가 확정하지 않은 새 가중합/임계값은 도입하지 않는다. 작은 이동과 큰 블록은 IoU 및 관계 평균에서 희석될 수 있다.

## 3. 다중 페이지 10조건 및 과거 독립 이미지 판독 근거
[다중 페이지 사례집](multipage_comparison.html) · [다중 페이지 계산 기록](multipage_results.json) · [과거 실제 HTML 재렌더 17쌍](historical_comparison.html) · [기존 31장 blind PNG](historical/blind/) · [동결 판독](historical/reads/) 및 [재판독](historical/reads_replacement/).

기존 두 2페이지 은행 문서를 각각 identity/reverse/drop/replace-with-duplicate/append-duplicate 순서로 조작했다. 실제 페이지 파일을 재배열한 10개 이미지 시퀀스이며 신규 페이지 이미지는 만들지 않았다. 통제 oracle positional accuracy는 동일 1, 뒤집기 0, 2페이지 삭제 .5, 두 번째를 첫 페이지로 교체 .5, 세 번째 중복 추가 2/3이다. 기존 독립 판독의 exact literal role을 사용한 페이지별 A/B도 기록했지만 unknown/missing 및 페이지 변경이 있으면 수치가 유보된다. 공식 다중 페이지 M3-A/B는 여전히 미정이며 oracle을 실제 시각 지표로 사용하지 않는다. cross-page role relocation 및 내용 reflow는 별도 실험이 필요하다.

과거 실제 HTML 수정 렌더링 17쌍(23문서·31페이지)과 판독·재판독 및 결과를 그대로 복사했다. 기존 v2의 결과이며 4/17 수치, 13/17 partial. 이는 새 실험 94조건에 추가 합산하지 않는다. 일부 원본·변형은 기존 8쌍 파일럿과 중복.

## 4. 재현 및 결론
- 새 확장: 실제 생성 24쌍 + 새 raster 변형 60쌍 + 실제 페이지 시퀀스 10조건 = 94조건. 자연 24쌍 중 2쌍은 최초 파일럿과 중복. 10조건은 신규 페이지 렌더링이 아니다.
- 확장 폴더에 PNG 경로 129개(33 natural + 65 controlled + 31 historical) 보존. 파일 경로 수이며 서로 다른 원본의 수와 다르다. 60장만 신규 변형 PNG이다.
- 저장된 원본 M3 계산 코드로 자연 24쌍 및 통제 60쌍 전체의 JSON 결과 일치를 실제 재검증했다.
- 재현: `cd experiments/EVALUATION/m3_gpt_v4/expanded_v4 && node replay_natural.cjs && node replay_controlled.cjs`. 로컬 checkout CLI 실행은 미검증, 동일 함수 실행 환경에서 검증했다.
- M3의 조건부 산식 타당성은 이전 8쌍보다 훨씬 강하다. 실제 생성 결과에서 A/B 분리는 유용하나 8/24 부분 판독과 작은 블록 IoU 민감도, B 평균 희석, full-page/다중 페이지 대응, fresh independent VLM 판독 신뢰성은 해결하지 못했다. 기존 기본 연구 스킬 산식은 이번 확장에서 변경하지 않았다. 이전 통합 여부는 상위 README의 후속 통합 기록 참조.

## 5. 확장 실험 이후 활성 스킬 동기화
후속 변경에서 활성 M3의 reader 및 필수 진단/coverage 규칙을 반영했다. 산식과 raw metric ID는 그대로이며 활성 계산기 84/84 exact replay. [활성 스킬 검증](active_skill_replay.json). 로컬 CLI나 신규 독립 VLM 실행은 미확인.
