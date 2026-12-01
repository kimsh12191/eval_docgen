# 한국어 논문과 재현 자료

원고는 manuscript.md, 최종 PDF는 manuscript.pdf다. 실험은 채점기 269a26b에서 수행했다. 프로토콜은 f94bd56이다. 원본 단위 JSON에서 조건별 점수와 보류 사례를 조회할 수 있다.

## 자료

- FUNSD 공식 배포본 https://guillaumejaume.github.io/FUNSD/dataset.zip 의 SHA-256은 c31735649e4f441bcbb4fd0f379574f7520b42286e80b01d80b445649d54761f 이다. 해제한 dataset 디렉터리를 FUNSD_DIR로 지정한다.
- https://github.com/kimsh12191/document_gen 의 441ac5ea333ed19129725127b69ef767fba493e6 체크아웃을 FORMS_DIR로 지정한다. domestic.py의 --list 옵션으로 대상 PDF 목록을 출력할 수 있다.
- 국내 PDF와 공개 스캔 원본, 모델 가중치는 이 묶음에 포함하지 않는다. 사람 평가 결과는 미수집이다.
- 자료 단위가 서로 다르므로 JSON의 문서 수를 합산해 독립 표본 수로 보고하지 않는다. 외부 표·은행 블록 시험은 같은 은행 문서군을 공유한다.

## 실행

Linux, Python 3.12, Chromium 156, Tesseract 5.5, Poppler, DejaVu Sans Mono 및 Noto CJK 글꼴에서 실행했다. Python 패키지 버전은 requirements.txt에 기록했다. 선택한 로컬 Chromium 경로는 /usr/bin/chromium이다. 스크립트는 저장소 루트에서 실행한다.

```sh
export PYTHONPATH="$PWD/expA/tools"
export OMP_THREAD_LIMIT=1 OPENBLAS_NUM_THREADS=1
python paper/domestic.py "$FORMS_DIR" > paper/domestic.json
python paper/external.py "$FUNSD_DIR/testing_data" > paper/external.json
python paper/korean_blocks.py "$FORMS_DIR" > paper/korean_blocks.json
python paper/fields.py "$FUNSD_DIR/testing_data" > paper/fields.json
python paper/official_html.py "$FORMS_DIR" > paper/official_html.json
python paper/image_html.py "$FUNSD_DIR/testing_data" > paper/image_html.json
python paper/pagination.py > paper/pagination.json
python paper/learning.py "$FUNSD_DIR" > paper/learning.json
python paper/summary.py > paper/summary.json
python paper/figure.py
```

추가 VLM 시험에는 model_sources.json의 llama.cpp와 GGUF 파일들을 한 디렉터리에 두고 CPU에서 실행한다. GGUF 파일과 같은 디렉터리에 llama-b12898/llama-server가 있어야 한다. KOR_TESSDATA에는 tessdata_fast의 kor.traineddata와 eng.traineddata를 둔다. 생성 스크립트는 모델별로 로컬 추론 서버를 시작하고 출력 8개를 얻은 뒤 종료한다. 생성 로그와 원본 이미지는 WORK_DIR에 남는다.

```sh
python paper/public_models.py "$FORMS_DIR" "$MODELS_DIR" "$WORK_DIR"
python paper/score_public_models.py "$FORMS_DIR" "$WORK_DIR" "$KOR_TESSDATA" paper/public_model_outputs
python paper/model_sheet.py "$WORK_DIR" vlm-render-comparison.png
```

원고 PDF와 Word를 다시 만들 때는 Pandoc, python-docx와 Chromium을 사용한다.

```sh
python paper/export_manuscript.py /path/to/output
```
