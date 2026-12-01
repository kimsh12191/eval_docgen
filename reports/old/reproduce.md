# 문서 생성 평가의 여섯 지표 대조 보고서

[index.html](index.html)을 브라우저에서 연다. 확대할 이미지를 누르면 상세 화면을 볼 수 있다. cases.json은 기대 반응, 실측, 증거 이미지 경로를 담는다. structure-results.json은 문서 전체 구조의 독립 구역 주석 및 세부 점수를 담는다.

## 여섯 번째 지표

문서 전체 구조는 별도 읽기에서 얻은 같은 역할의 구역을 대응시키고, 주요 구역 보존율과 관계 일치율을 각각 출력한다. 관계 항목은 읽기 순서, 같은 페이지에서의 좌우·상하, 페이지 순서, 상위 구역, 이어지는 이전 페이지 구역이다. 구역 ID는 각 이미지 내부 참조값이다. 반복 구역은 명시된 역할 상세 또는 계층으로 구별한다. 대응되지 않거나 페이지 판독이 불완전하면 부분 결과와 후보·원본 분모를 출력한다. 세부 관계가 전부 일치해도 관측 범위가 작으면 전체 구조를 확정할 수 없다. 절대 여백 및 구역 간 거리에는 별도 점수가 없다.

기존 명령에 아래 두 JSON을 함께 전달한다. 둘을 생략하면 다른 지표는 기존과 같이 계산하며 전체 구조 지표는 판독 대기로 표시한다. 독립 판독 지침은 expA/prompts/reader_document_structure.md에 있다.

```sh
python expA/tools/score_template.py \
  --template generated.html --source-png source.png \
  --source-structure source-regions.json --template-structure generated-regions.json \
  --chromium /usr/bin/chromium
```

## 보고서 재현

Git v9와 이전 실험의 결과를 사용한다. data_v9의 보관 렌더는 기존 원본·생성 이미지다. 새 대조군은 기존 생성 HTML이나 공개 스캔의 일부만 변형해 만들었다. FUNSD 배치 카드는 내용 노출을 줄이기 위해 축소해 전시하며 점수는 변형 원본의 정답 앵커에서 나왔다. 독립 사람 정답은 새로 수집하지 않았다.

대조 이미지 폴더 metric-retest와 diverse-controls를 DOWNLOADS 아래에 둔다. 이미지는 [계산 재검증](../../experiments/metric_retest_report.md)과 [다양한 양식 대조](../../experiments/diverse_controls_report.md)의 명령으로 만든다. diverse-controls 아래에는 고정한 `stress`와 `merges` 출력 폴더가 필요하다. 필요하면 해당 명령으로 다시 만든다. 렌더 도구, FUNSD 테스트 자료와 OCR 설정도 두 문서에 설명돼 있다. 다음 명령은 저장소 루트에서 실행한다.

```sh
export PYTHONPATH=expA/tools
python experiments/six_controls.py "$WORK/stress" --tessdata "$TESSDATA"
python experiments/document_structure_cases.py "$WORK/macro"
python experiments/diverse_scan_controls.py "$FUNSD/testing_data" --only 83772145 87137840 83573282 83594639 83823750 --images "$WORK/scans" > "$WORK/scan-cases.json"
python experiments/build_six_metric_gallery.py "$WORK" "$DOWNLOADS" "$FUNSD/testing_data" reports/old
```

마지막으로 `"$WORK/macro/structure-results.json"`을 `reports/old/`에 복사한다. `--standalone`에 출력 파일 경로를 주면 이미지를 포함한 단일 HTML도 생성된다.
