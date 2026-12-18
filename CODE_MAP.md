# Astra 코드 지도

원본 서식 이미지와 생성 서식 이미지를 비교해 **M1 업무 의미 · M2 표 안쪽 · M3 전체 배치**를 각각 점수로 내는 평가기다. 이 문서 하나로 파일 구성, 실행 흐름, 모듈 사이의 관계를 볼 수 있다. 판정 규칙의 세부(숫자 기준, 결함 이름)는 [docs/guide.html](docs/guide.html)에, 설계 메모와 실험 기록은 [docs/history/](docs/history/README.md)에 있다.

- 모델 호출 없이 동작한다(OCR + 이미지 처리 + 규칙). OCR은 Windows 내장 또는 사내 OCR 서버 중 설정으로 고른다. 내부 모델 확인은 선택이다.
- 지표마다 결함 수 n을 세고 점수는 `7 / (7 + 3n)`이다. 세 지표 점수를 합치지 않는다.
- 애매하면 감점하지 않고 "검토 항목(review)"으로 남긴다.

---

## 1. 폴더 트리

```text
(저장소 루트)
├─ astra.py                    한 쌍 실행 CLI (--config 설정 파일, --m1-base)
├─ astra_eval/                 평가 엔진 (운영 코드는 여기만)
│  ├─ engine.py                observe_pair(두 이미지 읽기) · evaluate(지표 실행) · judge(스키마 → 지표 → M1 보강 → 모델 검토) · public · paths
│  ├─ schema.py                원본만 보고 서식별 필드·역할 목록 받기, 원본 OCR에 있는 이름만 채택
│  ├─ core/                    세 지표 공통
│  │  ├─ vision.py             이미지 읽기: 표 선·칸·글 덩어리·라벨 찾기
│  │  ├─ ocr.py                OCR 백엔드 고르기(settings·make): windows | internal(사내 OCR HTTP)
│  │  ├─ ocr.ps1               Windows 한국어 OCR (PowerShell, 프로세스 재사용)
│  │  ├─ config.py             설정 파일 하나 읽기(load): ocr · backend · openai_compatible · review · schema
│  │  ├─ model.py              모델 호출(ask): local | openai_compatible | relay, 요청·답 캐시
│  │  ├─ questions.py          검토 문항 만들기(collect) · 원본/생성본 잘라 붙인 그림(sheet) · 답 검사(answers)
│  │  ├─ matching.py           annotate · assign(일대일 짝짓기) · affinity(블록 닮음) · 글자 유사도
│  │  ├─ scoring.py            event(결함 기록) · part(축 점수) · metric(지표 점수·하한·상태) · settle(모델 답 반영)
│  │  ├─ labels.py             업무 항목 사전(FIELD·ROLE, is_field·is_role, 문서별 추가 vocabulary, 적용 기록 recording), 라벨 정리(canonical), 그림 찾기
│  │  ├─ regions.py            M2·M3 비교 단위(표·키-값 묶음), 겹침, 빈 자리 판정
│  │  └─ pixels.py             글자 픽셀 세기(ink), 글자 모양 비교(stamp)
│  ├─ m2.py                    M2 표 안쪽: 라벨 위치(A) · 칸 나눔(B)
│  ├─ m3.py                    M3 전체 배치: 블록 위치(A) · 블록 순서(B)
│  └─ m1/                      M1 업무 의미: 항목(A) · 연결(B)
│     ├─ semantic.py           기본 판정 진입점 · ① 필드 이름 비교(lexical)
│     ├─ field_graph.py        ② 칸 연결 그래프 비교(refine)
│     ├─ transport.py          ③ 칸 모양 짝짓기, 소속 변화(compare)
│     ├─ instance_evidence.py  ④ 라벨 맞교환·그룹 소실·쪽 끝 잘림
│     ├─ refinement.py         로컬 보강 단계 순서(prepare)
│     ├─ proposals.py          후보 만들기 · 결함 인정 · adjudicate(중복 정리) · shortlist(질문 고르기)
│     ├─ relation_graph.py     바뀐 글자 덩어리(엇갈림·지워짐)
│     ├─ binding_roles.py      라벨에 딸린 칸이 그대로인지
│     ├─ records/              사람·식별번호 묶음 비교
│     │  ├─ comparison.py      시작점(compare)
│     │  ├─ people.py          사람·식별값 찾기, 깨진 이름 복구, 쪽 넘김 연결
│     │  ├─ roles.py           레코드 안 역할 바뀜, 전/후 값 바뀜
│     │  ├─ tables.py          제목 없이 끊긴 표
│     │  └─ nodes.py           단어 정렬·합치기 보조
│     └─ verification.py       local(로컬 보강 실행, 후보 문항) · guard(B 결함 답 조건) · resolve(후보 답 반영)
├─ report/                     폴더 단위 실행과 보고서 (평가 엔진은 이 폴더를 모른다)
│  ├─ combined.py              폴더 단위 실행 CLI (이어서 실행, 지표별 폴더, combined.html)
│  ├─ m1_semantic.py · m2_local.py · m3_global.py   지표 하나만 실행 (지표별 하위 폴더 없이)
│  ├─ pair.py                  쌍별 report.html
│  ├─ dashboard.py             결과 JSON 저장, combined.html·지표별 report.html 다시 만들기
│  ├─ overview.py · details.py · htmlkit.py   통합 보고서 화면
│  └─ combined_template.html   통합 보고서 틀 (html_docgen_eval 평가기의 화면 틀을 가져온 것)
├─ tests/                      단위 테스트 · 의존 방향 검사(test_architecture.py)
├─ results/                    테스트가 읽는 예제 (controlled/, example/, m1_study/examples/)
├─ docs/
│  ├─ guide.html               처리 흐름 안내서 (그림 포함)
│  ├─ matching.html            짝짓기(assign)·닮음 점수(affinity) 계산 설명과 계산기
│  └─ history/                 설계 기록(DESIGN), 최초 실험(RESULTS), 실험 링크·구조 변경 이력
├─ README.md · CODE_MAP.md
└─ requirements.txt · config.example.json
```

---

## 2. 한 쌍을 평가하는 흐름

```mermaid
flowchart TD
    A["원본 이미지 · 생성 이미지<br/>(파일 또는 페이지 폴더)"] --> B["engine.observe_pair<br/>쪽마다 core/vision.observe"]
    B --> B1["이미지 정리 → 표 선·칸(lines·grids)<br/>→ 글 덩어리(blocks) → OCR 단어 → 라벨(group)"]
    B1 --> SC["서식 스키마 (모델 설정·schema.enabled일 때)<br/>schema.extract: 원본만 보고 필드·역할 → labels.vocabulary"]
    SC --> C["engine.evaluate<br/>core/matching.annotate"]
    C --> M1["M1 기본 판정<br/>m1/semantic.semantic"]
    C --> M2["M2<br/>m2.local_metric"]
    C --> M3["M3<br/>m3.global_metric"]
    M1 --> R["M1 로컬 보강<br/>m1/verification.local → refinement.prepare"]
    R --> S["core/scoring.metric<br/>결함 n → 7/(7+3n), 검토 포함 하한 score_low"]
    M2 --> S
    M3 --> S
    S -->|"모델 설정이 있을 때만"| D["모델 검토 engine._review<br/>questions.collect → model.ask → scoring.settle · M1은 guard·resolve"]
    D --> O
    S --> O["result.json · report.html<br/>(폴더 단위면 combined.html)"]
```

- 이미지 읽기는 쪽마다 한 번이고, 세 지표가 같은 결과를 함께 쓴다.
- 읽기에 실패하면(OCR 오류, 글자·블록 없음) `issues`에 기록하고 세 지표를 review로 둔다. M1은 점수 None.
- `--m1-base`로 실행하면 "M1 로컬 보강"과 모델을 건너뛴다(12-18 이전 기본 동작).
- 모델은 Astra가 짚은 자리(M1 후보, 위치가 있는 검토 항목)만 판정한다. loss → 결함, keep → 해소, unknown → 검토로 남김.

---

## 3. 지표별 흐름

### M2 표 안쪽 (`m2.py`)

```mermaid
flowchart LR
    a["core/regions.regions<br/>표 + 키-값 묶음"] --> b["assign (기준 0.37)<br/>표 짝짓기"]
    b --> c["compare_grid<br/>선 번호로 칸 나눔 비교 → B"]
    b --> d["labels → assign (0.69)<br/>라벨 짝짓기"]
    d --> e["위치 차 > 0.15 → A<br/>사라진·새 라벨 이미지 확인"]
    b --> f["짝 없는 표<br/>빈 자리면 A·B, 아니면 review"]
```

### M3 전체 배치 (`m3.py`)

```mermaid
flowchart LR
    a["core/regions.regions<br/>모든 블록"] --> b["assign (기준 0.39)"]
    b --> c["원래 자리와 겹치나 → A<br/>(disjoint, duplicate, absent)"]
    b --> d["블록 쌍마다 가로·세로 순서 비교<br/>relation"]
    d --> e["충돌을 없애는 최소 블록 수<br/>cover → B"]
```

### M1 업무 의미 (`m1/`)

```mermaid
flowchart TD
    subgraph base["기본 판정 — m1/semantic.semantic (모든 실행 방법)"]
        L["① lexical<br/>필드 고르기·짝짓기, 소유자 비교, 사라진 필드"] --> G["② field_graph.refine<br/>칸 연결 그래프 비교, ①과 합치기"]
        G --> T["③ transport.compare<br/>칸 모양 짝짓기, 소속 변화"]
        T --> I["④ instance_evidence<br/>맞교환·그룹 소실·잘림"]
    end
    subgraph plus["로컬 보강 — m1/refinement.prepare (astra.py 기본, combined)"]
        P1["_direct_evidence<br/>proposals.design·certain·fixed_bindings"] --> P2["_subcell_evidence<br/>relation_graph.evidence"]
        P2 --> P3["_role_checks<br/>binding_roles"]
        P3 --> P4["proposals.adjudicate<br/>같은 자리엔 결함 하나"]
        P4 --> P5["_record_checks<br/>records/comparison.compare"]
        P5 --> P6["_questions<br/>proposals.shortlist (review.m1_candidates개, 모델 없으면 3개)"]
    end
    I --> P1
    P6 -.->|"모델 설정이 있을 때만"| V["engine._review<br/>검토 항목과 함께 묻기 → guard → resolve(adjudicate)"]
```

- ③ ④와 로컬 보강의 각 단계는 **그 축(A 또는 B)에 결함이 아직 없을 때만** 새 결함을 더한다. 그래서 M1은 "결함이 있나"에는 강하고 "몇 개인가"는 적게 나올 수 있다.
- 모델은 확정된 결함을 지우지 못한다. 검토 항목을 결함으로 바꾸거나(loss) 해소(keep)할 뿐이다. M1 B축 결함은 관계 종류와 서로 다른 전후 역할이 분명해야 인정된다.

---

## 4. 모듈 의존 관계

```mermaid
flowchart BT
    core["astra_eval/core"]
    m1["astra_eval/m1"] --> core
    m2["astra_eval/m2"] --> core
    m3["astra_eval/m3"] --> core
    other["astra_eval/schema"] --> core
    engine["astra_eval/engine"] --> m1 & m2 & m3 & other & core
    cli["astra.py"] --> engine
    pipe["report"] --> engine
    cli --> pipe
    tests["tests"] --> engine & m1 & m2 & m3 & core & pipe & cli
```

- 지표끼리는 서로 가져오지 않는다. 공통으로 쓰는 것은 `core`에 둔다. `engine`만 지표를 고른다.
- 평가 엔진(`astra_eval`)은 `report`와 `astra.py`를 가져오지 않는다. 실험 정답과 보고서는 엔진으로 들어가지 않는다.
- 운영 코드(`astra.py`, `astra_eval`, `report`)는 `tests`를 가져오지 않는다.
- 이 세 규칙은 `tests/test_architecture.py`가 검사한다.
- 두 지표 이상이 쓰는 보조 함수는 `core`에 둔다. 이름이 같고 동작이 다른 함수를 모듈마다 따로 만들지 않는다. 문턱값처럼 규칙마다 다르게 맞춘 값은 함수 안에 숨기지 말고 호출부에서 넘긴다(예: `ink_count(im, 40)`).
- 글자 유사도는 두 가지다. `similarity`는 같은 문자열에 정수 1을, `sequence_ratio`는 항상 실수를 돌려준다. 결과 JSON에 그대로 기록되는 값이므로 기존 호출부의 선택을 바꾸지 않는다(`tests/test_pixels.py`).

---

## 5. 주고받는 데이터

| 이름 | 만드는 곳 | 모양 |
|---|---|---|
| page | `core/vision.observe` | `{page, shape:[H,W], blocks, words, error, digest, _gray}` |
| block | `core/vision.blocks` | `{id:"쪽.순번", page, box:[x0,y0,x1,y1], cells:[칸 상자], labels:[{text, box, cell}], digest}` |
| event (결함) | `core/scoring.event` | `{reason, src:{page,box,id}, gen:{…}, key, count, …}` |
| part (축 결과) | `core/scoring.part` | `{defects, score, open, score_low, observed, events, review, status}` (모델 답 반영 뒤 `cleared`) |
| metric (지표 결과) | `core/scoring.metric` | `{score, score_low, open, status, defects, A, B, matches, verification, …}` |
| 설정 | `core/config.load` | `{path, ocr, model, review, schema}` |
| 모델 요청·답 | `core/model.ask` | `<출력>/model/<해시>/request.md · image*.png · response.txt · meta.json` |
| 결과 파일 | `engine.public` | `{metrics:{M1,M2,M3}, issues, observations, usage, model}` (밑줄로 시작하는 내부 값 제외) |

상태: `measured`(그대로 읽음) · `review`(검토 항목 있음, 점수는 인정된 결함만) · `partial`(한 축만 근거) · `unobserved`(점수 None, 측정 실패).

점수 구간: `score`는 확정 결함만 센 최선값, `score_low`는 위치가 있는 검토 항목(`open`개)까지 모두 결함으로 센 최악값이다. 위치가 없거나 검사를 건너뛰었다는 알림(`verification budget` 등)은 측정 공백이라 `open`에 넣지 않는다.

---

## 6. 무엇을 바꾸려면 어디를 보나

| 바꾸고 싶은 것 | 먼저 볼 파일 |
|---|---|
| OCR 백엔드·설정 | `astra_eval/core/ocr.py` (Windows는 `core/ocr.ps1`) |
| 표 선·칸 찾기 | `astra_eval/core/vision.py` |
| 업무 항목 사전, 같은 뜻 단어 | `astra_eval/core/labels.py` |
| 점수식, 상태 규칙, 읽기 실패 처리 | `astra_eval/core/scoring.py`, `engine.py` |
| M2·M3 판정 | `astra_eval/m2.py`, `m3.py`, `core/regions.py` |
| M1 기본 판정 단계 | `astra_eval/m1/semantic.py`(순서), 각 단계 파일 |
| M1 보강 단계 추가·순서 변경 | `astra_eval/m1/refinement.py` |
| 설정 항목 | `astra_eval/core/config.py` |
| 모델 서버·relay·캐시 | `astra_eval/core/model.py` |
| 모델에 묻는 문장·그림·답 형식 | `astra_eval/core/questions.py`(check, RULES, sheet) |
| 모델 답을 점수에 반영 | `astra_eval/core/scoring.py`(settle), M1은 `m1/verification.py`(guard, resolve) |
| M1 후보 문항 수·우선순위 | `astra_eval/m1/proposals.py`(shortlist), 설정 `review.m1_candidates` |
| 서식 스키마 | `astra_eval/schema.py` |
| 실행 옵션 | `astra.py`, `report/combined.py` |
| 쌍별 보고서 화면 | `report/pair.py` |
| combined.html 화면 | `report/dashboard.py`, `overview.py`, `details.py`, `combined_template.html` |

---

## 7. 실행 명령

```powershell
# 한 쌍 (결과: output/result.json, output/report.html)
python astra.py 원본.png 생성.png --out output
python astra.py 원본.png 생성.png --out output_base --m1-base          # 보강 없이
python astra.py 원본.png 생성.png --out output --config astra.local.json   # OCR·모델 설정 (combined도 같은 옵션)

# 폴더 단위 (이름이 같은 파일·폴더끼리 쌍, 중간에 끊겨도 이어서)
python -m report.combined run --src-dir 원본폴더 --gen-dir 생성폴더 --out results/work/run1
python -m report.combined report --out results/work/run1      # 결과로 보고서만 다시 만들기
python -m report.m1_semantic run --src-dir 원본폴더 --gen-dir 생성폴더 --out results/work/m1only   # 지표 하나만

# 테스트
python -m unittest -q
```

필요 환경: Python 3.12, `requirements.txt`(numpy, opencv-python, pillow, scipy), 그리고 OCR 하나. Windows OCR은 Windows·PowerShell 5.1·한국어 언어 팩, 사내 OCR은 서버 주소만 있으면 된다(Linux 가능).
