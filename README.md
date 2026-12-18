# 문서 생성 평가기: Astra + html 평가기

원본 서식 이미지와 생성 서식 이미지를 비교해 M1(업무 의미)·M2(표 안쪽)·M3(전체 배치)를 재는 두 가지 평가기를 함께 둔 브랜치다.

| 폴더 | 평가기 | 방식 |
|---|---|---|
| [astra_docgen_eval/](astra_docgen_eval/) | Astra | Windows OCR + 이미지 처리 + 규칙. 모델 호출 없음(내부 모델 확인은 선택) |
| [html_docgen_eval/](html_docgen_eval/) | html 평가기 (pipelines) | VLM이 이미지를 읽고 Python이 점수 계산. OpenAI 호환 서버(vLLM 등) 필요 |
| [astra_guide/index.html](astra_guide/index.html) | Astra 처리 흐름 안내서 | 내려받아 브라우저로 열기 |

## Astra

- 코드 구조와 흐름: [astra_docgen_eval/CODE_MAP.md](astra_docgen_eval/CODE_MAP.md)
- 실행·설계: [README](astra_docgen_eval/README.md) · [ARCHITECTURE](astra_docgen_eval/ARCHITECTURE.md) · [DESIGN](astra_docgen_eval/DESIGN.md)

```powershell
cd astra_docgen_eval
python -m pip install -r requirements.txt
python astra.py results/controlled/base.png results/controlled/combined.png --out output
python -m pipelines.combined run --src-dir 원본폴더 --gen-dir 생성폴더 --out run1   # combined.html 생성
python -m unittest -q
```

필요 환경: Windows, Python 3.12, PowerShell 5.1, Windows 한국어 OCR 언어 팩. 평가 실행에는 `astra.py`, `astra_eval/`, `pipelines/`, `requirements.txt`만 있으면 된다.

## html 평가기

- 사용법과 설정: [html_docgen_eval/pipelines/README.md](html_docgen_eval/pipelines/README.md)
- 평가 가이드: [html_docgen_eval/docs/index.html](html_docgen_eval/docs/index.html)
- 서버 주소는 `pipelines/config.local.example.json`을 복사한 `config.local.json`에 적는다(이 파일은 올리지 않는다).

```bash
cd html_docgen_eval
python -m pipelines.combined run --config pipelines/config.local.json --src-dir src/ --gen-dir gen/ --out work/run1
```

## 이 브랜치에 없는 것

- **데이터셋과 대부분의 실험 결과물.** Astra의 `results/`는 테스트에 필요한 예제(`controlled/`, `example/`, `m1_study/examples/`)만 넣었다. 그래서 Astra 문서의 다른 `results/…` 링크와, `experiments/`의 실험 재현 명령은 원래 작업 폴더에서만 동작한다.
- **html 평가기의 데이터셋·실험·논문 자료.** html 평가기는 `pipelines/`와 `docs/`만 넣었다(`exp-a/u2-gpt-followup` 브랜치의 커밋 c931814b 기준).
- **서버 주소가 든 로컬 설정 파일.**

## 테스트 상태 (이 브랜치 기준)

- Astra: `python -m unittest -q` 53개 통과.
- html 평가기: `python -m pytest pipelines --ignore=pipelines/m2_local/tests/test_calc.py` 139개 통과, 5개 실패. 이 중 4개와 `test_calc.py`의 수집 오류는 원래 작업 폴더에서도 실패한다. 나머지 1개(`test_controlled_dataset_runs_from_its_two_folders`)는 이 브랜치에 없는 `datasets/`가 필요하다.
