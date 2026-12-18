# Astra 코드 지도

두 이미지의 관측 결과만 공유한다. M1·M2·M3는 각자 근거를 만들고 점수를 계산한다. 실험 정답과 보고서는 평가 엔진으로 들어가지 않는다.

~~~text
astra.py                            단일 쌍
pipelines/combined.py               여러 문서, 개별 지표, 이어서 실행
    └─ astra_eval/engine.py         공통 이미지 관측, 지표 선택, 판독 실패 처리
         ├─ core/                   OCR, 좌표, 라벨, 블록 대응, 점수 형식
         ├─ m1/                     업무 필드 및 관계
         │   └─ records/            반복 레코드 소속
         ├─ m2.py                   지역 구조
         └─ m3.py                   전체 배치
pipelines/                          JSON 저장과 HTML 보고서
experiments/                        실험 재생, 정답 대조, 통제 이미지, 연구 보고서
tests/                              단위 테스트와 의존 관계 검사
results/                            실험 결과물 전부 (통제 이미지, 판독 스냅숏, 검증 결과, 실행 출력). 코드는 읽지 않는다
~~~

## 변경하려는 기능에서 코드 찾기

|기능|시작할 파일|수정 범위|
|---|---|---|
|이미지 한 쌍을 관측하고 평가|[engine.py](astra_eval/engine.py)|observe_pair, evaluate, public|
|OCR와 표 검출|[vision.py](astra_eval/core/vision.py) · [ocr.ps1](astra_eval/core/ocr.ps1)|원본 픽셀의 xyxy 좌표, 페이지별 words와 blocks|
|라벨 정규화·영상 확인|[labels.py](astra_eval/core/labels.py)|M1과 M2가 함께 사용|
|블록 대응·공통 점수|[matching.py](astra_eval/core/matching.py) · [scoring.py](astra_eval/core/scoring.py)|대응 최적화, 사건 형식, 축별 점수, 문자 유사도(similarity, sequence_ratio)|
|잉크 양·글자 모양 비교|[pixels.py](astra_eval/core/pixels.py)|ink_mask, ink_count(문턱값은 호출부가 지정), stamp, stamp_similarity. M1 여러 모듈이 함께 사용|
|M1 기본 판정|[semantic.py](astra_eval/m1/semantic.py)|필드 추출 → field_graph → transport → instance_evidence|
|M1 보강 순서|[refinement.py](astra_eval/m1/refinement.py)|직접 근거 → 하위 셀 → 역할 → 반복 레코드 → 검토 질문|
|M1 중복 감점·후보 선별|[proposals.py](astra_eval/m1/proposals.py)|adjudicate, shortlist|
|내부 모델|[verification.py](astra_eval/m1/verification.py) · [deepseek.py](astra_eval/m1/deepseek.py)|로컬 근거 적용과 답변 검증, 사설 서버 요청과 응답 해석|
|지역·전역 구조|[m2.py](astra_eval/m2.py) · [m3.py](astra_eval/m3.py)|공통 영역 구성은 [regions.py](astra_eval/core/regions.py)에 둔다|
|통합 결과 화면|[dashboard.py](pipelines/dashboard.py) · [overview.py](pipelines/overview.py) · [details.py](pipelines/details.py)|combined.html, 근거 표시와 개별 페이지|

### 반복 레코드

[comparison.py](astra_eval/m1/records/comparison.py)의 compare에서 시작한다. [nodes.py](astra_eval/m1/records/nodes.py)는 좌표와 토큰을 정리한다. [people.py](astra_eval/m1/records/people.py)는 사람과 필드 및 값 슬롯을 찾고 페이지를 넘긴 조각을 연결한다. [roles.py](astra_eval/m1/records/roles.py)는 동일인 안에서 역할이 바뀌었는지, 전후 값의 소속이 바뀌었는지 검사한다. [tables.py](astra_eval/m1/records/tables.py)는 분리된 후속 행의 열 제목을 확인한다. 판정별 예시는 [23쌍 분석](results/hybrid/owners/index.html)에 있다.

### 의존 방향

- 각 지표는 자기 모듈과 core만 참조한다. engine이 지표를 선택한다. 운영 코드에서 experiments와 tests를 가져오지 않는다.
- 실험에서 기존 M1을 비교할 때는 evaluate의 semantic_fn 인자로 전달한다. 다른 평가 실행의 함수를 교체하지 않는다.
- 새로운 사례의 정답 주석과 검토 메모는 experiments에 둔다. [경계 테스트](tests/test_architecture.py)가 운영 코드의 역방향 의존을 검사한다.
- 두 지표 이상이 쓰는 보조 함수는 core에 둔다. 이름이 같고 동작이 다른 함수를 모듈마다 따로 만들지 않는다. 문턱값처럼 규칙마다 다르게 보정된 값은 함수 안에 숨기지 말고 호출부에서 넘긴다.
- 문자 유사도는 두 가지다. similarity는 같은 문자열에 정수 1을, sequence_ratio는 항상 실수를 돌려준다. 결과 JSON에 그대로 기록되는 값이므로 기존 호출부의 선택을 바꾸지 않는다([test_pixels.py](tests/test_pixels.py)).

## 실행과 이전 명령

프로젝트 루트에서 실행한다. 단일 쌍과 통합 실행 모두 기본으로 M1 로컬 보강을 적용하므로 같은 쌍의 M1 결과가 같다. 보강 전 기본 판정만 보려면 단일 쌍에 --m1-base를 준다(--m1-plan은 이전 이름으로 기본 동작과 같다). 두 경로 모두 명시적인 사설 서버 설정이 있어야 모델을 호출한다.

~~~powershell
python astra.py results/controlled/base.png results/controlled/combined.png --out results/work/single
python astra.py results/controlled/base.png results/controlled/combined.png --out results/work/single_base --m1-base
python -m pipelines.combined run --backend local --src-dir ../html_docgen_eval/dataset_v3/src --gen-dir ../html_docgen_eval/dataset_v3/gen --ids P0089,P0090 --out results/work/batch
python -m pipelines.combined report --out results/work/batch
python -m unittest -q
~~~

단독 연구 스크립트와 내부 모듈의 경로가 바뀌었다. 기존 결과 디렉터리, 보고서 링크와 통합 명령은 유지했다. 알고리즘을 변경한 뒤 비교할 때에는 이전 완료 결과가 재사용되지 않도록 다른 --out을 쓴다.

|이전|현재|
|---|---|
|python owner_bench.py|python -m experiments.owners.owner_bench|
|python owner_controls.py|python -m experiments.owners.owner_controls|
|python check_hybrid.py|python -m experiments.hybrid.check_hybrid|
|python deepseek.py --probe $cfg|python -m astra_eval.m1.deepseek --probe $cfg|
|from astra import evaluate, public|동일하게 사용 가능. 새 코드는 astra_eval.engine에서 가져온다|
|from m1_proposals import prepare|from astra_eval.m1.refinement import prepare|
|from ownership import compare|from astra_eval.m1.records.comparison import compare|

## 구조 변경 검증

[400쌍 비교 결과](results/work/refactor/summary.json) · [재실행한 통합 보고서](results/work/refactor/batch/combined.html) · [단일 쌍](results/work/refactor/single/report.html)

기존 v3 100쌍과 추가 300쌍의 저장된 OCR 관측과 원본 래스터를 사용했다. 변경 전후 모두 M1 기본 결과, 로컬 보강 M1, M2, M3, 판독 이슈와 모델 사용량을 공개 JSON으로 직렬화하고 키 순서를 고정하여 SHA-256을 비교했다. 400쌍 전부 일치했다. 기존 판정과의 동등성 검증이며 정확도 개선 실험은 아니다. P0089와 P0090은 OCR부터 재실행해 기존 통합 보고서의 지표별 JSON과 실행 비용을 제외하고 일치함을 확인했다.

~~~powershell
$env:PYTHONHASHSEED='0'
python -m experiments.regression
~~~

2026-12-18 보조 함수 정리(core/pixels.py 신설, relation_graph·binding_roles·proposals·field_graph·records/people의 중복 ink·stamp·유사도 함수 통합) 뒤에도 400쌍 전부 일치했다. 별도로 리팩토링 전 10:16 소스 사본과 현재 코드를 통제 9쌍과 dataset_v3 19쌍에 OCR부터 각각 실행해 관측, M1, 로컬 보강 M1, M2, M3의 공개 JSON 해시가 모두 같음을 확인했다.

재생에는 results/work/refactor/before.jsonl과 기존 실험 관측·원본 이미지가 필요하다. 이전 소스는 results/work/refactor/before.zip에 보관했다. 새 실행은 after.jsonl과 summary.json에 기록된다. 실험 결과물은 2026-12-18에 results/ 아래로 옮겼고, 문서·보고서 링크와 실험 스크립트 경로를 함께 고쳤다.

