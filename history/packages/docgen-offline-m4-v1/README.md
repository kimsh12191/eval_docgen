# DocGen Offline M4 — Git snapshot v1 (2026-12-02)

Windows ReLab CLI 0.3.46 / Cline에서 원본 이미지 → HTML → 로컬 Chromium 렌더 → M4 Topology/Geometry/구조 훼손 평가 → 독립 실행 HTML 보고서. Python 3.10+, 설치된 Chromium/Chrome/Edge 및 이미지 입력이 가능한 내부망 VLM 필요. 추가 pip 패키지 없음. 모델, Python, 브라우저, ReLab 설치 파일은 포함하지 않는다.

이 Git 배포본은 대화에서 제공한 docgen_offline_m4_windows.zip을 직접 업로드한 것이 아니라 동일 기능을 재구성한 버전이다. 원본 ZIP의 바이너리 전송 경로가 없어 Git의 기존 계산기 및 U2 합성 원본 이미지를 재사용했다. 아래 입력은 기존 U2 scratch 렌더 3장, smoke controls는 별도 합성 표이다. 실제 내부망 모델의 결과가 아니다.

## 1. PowerShell
압축을 푼 docgen_offline 폴더에서:
```powershell
python scripts/preflight.py
python scripts/smoke_test.py --run output/smoke_001
# 경로 자동 탐색 실패 시 실제 경로 지정
$env:CHROMIUM_BIN = 'C:\Program Files\Google\Chrome\Application\chrome.exe'
python scripts/smoke_test.py --run output/smoke_render_001 --render
relab chat
```
--render 없이 합성 PNG/known grid를 만들어 계산 및 보고서를 검증한다. --render는 실제 브라우저 사용. 기존 run을 덮어쓰지 않는다. 현장 Chromium과 모델 연동은 별도 검증 필요. ReLab 매뉴얼에서 /image <경로>, @경로 첨부가 지원되지만 실제 원격 모델의 비전 처리는 확인해야 한다. 네이티브 skill 탐색에 의존하지 않는다.

## 2. 스킬
RUN_PIPELINE.txt의 프롬프트를 ReLab에 입력한다. 생성만: .cline/skills/docgen-generate/SKILL.md. 평가만: .cline/skills/docgen-evaluate/SKILL.md. 전체: .cline/skills/docgen-pipeline/SKILL.md. 각 실제 이미지를 첨부하고, 원본/생성 판독은 별개 컨텍스트에서 수행한다. 단순히 Python 명령을 실행한다고 VLM이 자동 호출되는 것은 아니다.

## 3. 명령
```powershell
python scripts/init_run.py --input input --run output/run_001
python scripts/render.py output/run_001/doc_001/generated.html output/run_001/doc_001/generated.png --width 794 --height 1123 --log output/run_001/doc_001/render.json
python scripts/score_m4.py --reference output/run_001/doc_001/original_grid.json --candidate output/run_001/doc_001/generated_grid.json --damage output/run_001/doc_001/damage.json --output output/run_001/doc_001/scores.json
python scripts/build_report.py --run output/run_001
```
실제 원본 PNG 크기에 맞춰 width/height 조정. 입력 1장당 문서 1페이지 MVP. 생성 HTML과 JSON은 스킬을 실행하는 에이전트가 작성한다. report.html에 원본/생성 이미지와 생성 HTML 다운로드를 내장한다. 인터넷 불필요. 내부 문서 및 모델은 승인된 내부망에서만 사용한다. 신뢰 가능한 정적 HTML만 격리 환경에서 렌더한다. --no-sandbox는 기본적으로 사용하지 않는다. M4는 실험용, 자동 승인 불가.

## 4. 출처 및 검증
docs/M4.md 및 history/BUILD.md 참고. Git 배포본은 이전 로컬 ZIP과 바이트 동일하지 않다. 이전 로컬 ZIP은 91개 항목 무결성 확인, 18개 단위 테스트 + 4개 대조군 통과 보고. 이 Git 재구성본은 별도 버전이며 현장 smoke_test로 확인할 것.
