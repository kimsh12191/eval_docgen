# 공통 실물 서식 평가셋 — v9

M1–M7 및 후속 실험의 공통 고정 개발/회귀 평가셋이다. 독립 held-out 검증셋이 아니다.

- 원본: `archive/pre-cleanup-2026-12-01` @ `b5d6314da5629cc3541b989d7cb1b24a2e965a28`, `expA/data_v9/`.
- 원본 Git tree `33ef812b63986c8ba60969e97c7145e7e9c60471` 전체를 `v9/`에 byte-identical하게 복원했다. 153개 파일(96 PNG, 39 HTML, 기타 18개), 약 27.2 MB.
- 핵심 42개: 6개 `example_x1.png`, 18개 `gen_{opus,sonnet,haiku}_x1.png`, 대응하는 18개 생성 HTML. 나머지 x2, 변형본, 비교 시트 및 부속 파일도 보존.

| ID | 문서 |
|---|---|
| gov_building | 건축물대장 |
| gov_tax_cert | 납세증명서 |
| gov_withholding | 원천징수영수증 |
| hana_pension | 퇴직연금 상품등록 신청서 |
| hana_remittance | 외화송금신청서 |
| hana_safebox | 대여금고 신청서 |

각 폴더에서 원본과 세 모델의 결과를 비교한다. 같은 데이터셋을 M4, M6에서 이미 사용했다. M5는 동일 입력 조건을 별도 확인해야 하며 이 세 생성기가 다양한 값/형식을 의도적으로 생성했다는 증거는 아니다. 원본 파일을 수정하지 말고 파생 데이터는 별도 버전으로 저장한다. 생성 HTML은 평가 중 실행하지 않는다.

- [M4 보고서](../experiments/m4_grid_v9/index.html)
- [M6 보고서](../experiments/m6_layout_v9/index.html)
- [Claude v9 기존 판독/판정/결과](../experiments/claude_v9/README.md)
- [기존 이미지/HTML 보고서 모음](../reports/README.md)
