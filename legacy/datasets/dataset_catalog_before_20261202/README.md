> 데이터 정리 전 목록 스냅샷이다. 현재 경로와 통계는 [datasets/README.md](../../datasets/README.md)를 따른다. 아래 경로·수치는 보존 당시 기준이다.

# 공통 평가 데이터 전체 목록

이전에는 v9만 모았다. 이제 eval_docgen의 현행·과거 브랜치에 남은 데이터 자산을 이 폴더에 모았다. **원본/생성 HTML/렌더 이미지의 대응과 이미지 누락을 구분한다.** 과거 조작본 및 중복 해상도를 새 독립 문서로 세지 않는다.

| 데이터 | HTML 파일 | 이미지 파일 | 설명 |
|---|---:|---:|---|
| [v1_v7](v1_v7/) | 142 | 0 | 원본 HTML 5종, v7 원본 복사 4개, Opus/Sonnet 30개 생성, 조작본 103개. 과거 PNG 미커밋 |
| [v8](v8/) | 42 | 0 | 가변 행/열·페이지 대조군, manifest/render JSON. PNG 미커밋 |
| [v9](v9/) | 39 | 96 | 실물 원본 6종(2해상도 12장), 생성 HTML 18개, 변형 HTML 21개(렌더 총 78장), 비교 시트 6장 |
| [u2](u2/) | 78 | 224 | 4개 합성 기준 + 6개 모델 생성 재준비본 + 55개 조작/스트레스(65 HTML-렌더 쌍), 원재료 HTML 10개, scratch 3쌍, blind 이미지 156장 |
| [visual_evidence](visual_evidence/) | 0 | 38 | 이전 28개 비교 카드에서 재사용하는 WebP, 일부 crop/blur; 완전한 생성 쌍으로 세지 않음 |
| [public_model_outputs](public_model_outputs/) | 16 | 0 | Qwen2/SmolVLM raw HTML 텍스트 16개 추출 (14개 length 종료); 실제 원본/렌더 이미지 미커밋 |
| 합계 | 317 | 358 | 파일 경로 수; 중복·파생 포함 |

## 대응 목록

- [pairs.csv](pairs.csv): HTML 1개당 소스 HTML/이미지, 생성/변형 구분, 렌더 경로, 누락 사유.
- [inventory.csv](inventory.csv): 복원된 기존 HTML/이미지의 Git blob SHA, 파일 크기(추출 raw HTML은 pairs.csv와 원본 JSON으로 추적).
- [statistics.json](statistics.json): 파일 수와 독립 사례 수 구분.

## v9 고정 개발 평가셋

6종 ID: gov_building, gov_tax_cert, gov_withholding, hana_pension, hana_remittance, hana_safebox. 각각 example_x1/x2.png, gen_{opus,sonnet,haiku}.html, 대응 x1/x2 PNG 및 변형. 동일 Git tree 33ef812b63986c8ba60969e97c7145e7e9c60471. M4/M6 공통 데이터셋. 독립 held-out이 아니다.

## 이미지가 없는 과거 실험

v1_v7 및 v8의 원래 .gitignore는 *.png를 제외한다. 지금 Git에 없는 실제 과거 소스/렌더를 되살렸다고 주장하지 않는다. HTML/manifest/판독은 보존했으며, 필요한 경우 승인된 환경에서 다시 렌더하여 별도 버전으로 저장한다. 원래 이미지와 동일하다고 간주하지 않는다. U2 sources HTML 10개는 v1_v7의 기존 HTML과 blob SHA가 일치한다. U2의 재준비 렌더는 과거 원본 PNG를 대체하지 않는다.

이전 FUNSD 및 document_gen 외부 입력의 정확한 출처: [보관 실험 README](https://github.com/kimsh12191/eval_docgen/blob/b5d6314da5629cc3541b989d7cb1b24a2e965a28/experiments/README.md). 외부 전체 데이터셋 및 로컬 미커밋 파일은 이 복원 범위가 아니다. public_model_outputs의 source는 document_gen 고정 커밋 441ac5ea333ed19129725127b69ef767fba493e6의 정부 PDF 또는 hf043/hf244 원본 PDF로 기록되어 있다. [원본 모델 결과 JSON](public_model_outputs/results.json).

과거 HTML은 데이터로만 취급한다. 평가 시 실행하지 않는다. 원본 파일을 변경하지 않는다. 새 평가 데이터는 별도 버전으로 관리한다.

- [기존 이미지/HTML 보고서](../reports/README.md)
- [Claude v9 판독/판정/결과](../experiments/claude_v9/README.md)
- [M4](../experiments/m4_grid_v9/index.html) / [M6](../experiments/m6_layout_v9/index.html)
