# M1 Semantic 통제 결함 주입 검증 (2026-12-03)

| 파일 | 내용 |
|---|---|
| [REPORT.md](REPORT.md) | 결과 보고서 (먼저 읽기) |
| [comparison.html](comparison.html) | 서식별 원천·후보 이미지와 층 A/B 결과 나란히 보기 (브라우저로 열기) |
| [PREREGISTRATION.md](PREREGISTRATION.md), [prereg_hashes.txt](prereg_hashes.txt) | 판독 전 고정한 설계·기대값과 해시 |
| `scripts/` | spec(설계), build(생성·결함 주입·렌더), layer_a, layer_b, analyze, build_comparison, validate_inputs |
| `sources/`, `candidates/` | 원천(seed 0)·후보(seed 1 + 변형) HTML·PNG·학습 라벨·변형 기록 |
| `blind/`, `blind_key.json`, `jobs.json` | 맹검 이미지 사본과 대응표 |
| `reads/` | 맹검 판독 원본 (수정하지 않음) |
| `align/<form>/` | 정렬 에이전트 산출물: html_analysis, contract, contract_derivation, alignment/observed, preparation |
| `results/layer_a/`, `results/layer_b/`, `results/analysis.json` | 계산기 출력과 집계 |
| `prompts/` | 판독·정렬 작업 지시문 |

렌더러: 기존 설치된 Playwright headless chromium-1248 을 `CHROMIUM_PATH` 로 지정 (scripts/dg.py).
