# validation_20261202: 스킬 측정 타당성 검증용 새 자료

스킬(M1~M5) 독립 검증 실험 `experiments/skill_validation_20261202/` 의 입력이다. 기존 100개 샘플(`../paired/`)과 별도이며, 그 통계(`../statistics.json`, `../samples.csv`)에 넣지 않았다.

## 구성

| 파일·폴더 | 내용 |
|---|---|
| `sources/<서식>/` | 원천 8종. `source.png`(렌더 이미지), `source.html`, `labels.json`(docgen 생성 입력 = 값 정답), `expected.json`(M1 기대 사실), `catalog.json`(값 없는 ID·의미 목록) |
| `candidates/<서식>/` | 후보 HTML과 렌더 PNG. `F` 충실 재현, `R` 재설계, `Q` 빠른 초안 = 모델이 원천 이미지만 보고 만든 **자연 생성** 24개. `P_swap`, `P_drop`, `P_row` = `F.html`을 직접 고친 **설계 프로브** 6개 |
| `sources.csv`, `samples.csv` | 원천·샘플 대응표(기존 `samples.csv`와 같은 열 이름에 열을 더함) |
| `probes.json` | 프로브가 건드린 필드 목록(생성 시점에 기록) |
| `checksums.sha256` | 모든 파일의 SHA-256 |

## 출처와 한계

- 원천 8종은 `document_gen` 저장소의 합성기(`python -m docgen generate --types <서식> --n 1 --seed 7`)가 만든 HTML을 Chromium으로 렌더한 그림이다. **실제 문서가 아니라 합성 문서**다: 재직증명서, 급여명세서, 거래내역확인서, 상업송장, 대출신청서, 집합건축물대장, 이사회의사록, 주민등록표 등본. 값은 가상 고객이다.
- 값 정답은 합성기의 생성 입력이다. 인장·서명은 글자 칸이 아니어서 기대 사실에서 뺐다(`expected.json`의 `skipped_out_of_scope`).
- 통화 접두(`JPY 13,944,000`), 영문 월 날짜(`November 06, 2025`), 한글·숫자 혼합 금액은 M1 계산기의 `decimal`/`date` 종류가 받지 못해 `text`로 내렸다(`kind_fallback_to_text`). 계산기는 수정하지 않았다.
- 후보 `F/R/Q`는 생성 모델에게 `source.png` 한 장만 보여 주고 만들게 했다. 라벨과 원천 HTML은 주지 않았다. `F`·`R`은 sonnet 별칭, `Q`는 haiku 별칭이다.
- `P_*` 프로브는 계산기가 결함에 반응하는지 보기 위한 보조 자료다. 지표의 타당성을 주장하는 근거로 쓰지 않는다.
- 판독 에이전트에게는 `experiments/.../blind/` 의 무작위 ID 사본만 보였다. 대응은 `../../experiments/skill_validation_20261202/blind_key.json`.
- 새 서식이 아니라 8종뿐이다. 실제 문서, 스캔본, 다중 쪽 문서는 없다.

## 재현

```bash
python experiments/skill_validation_20261202/scripts/build_expected.py     # expected.json, catalog.json
python experiments/skill_validation_20261202/scripts/render_candidates.py  # 후보 PNG
python experiments/skill_validation_20261202/scripts/make_probes.py        # 프로브
python experiments/skill_validation_20261202/scripts/build_dataset_records.py
```
원천 렌더는 docgen 출력 HTML을 `scripts/shot.js`(Playwright)로 찍은 것이다(폭 794px, 건축물대장만 1123px).
