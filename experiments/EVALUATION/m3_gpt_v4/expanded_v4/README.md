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
