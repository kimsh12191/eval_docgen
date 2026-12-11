"""Generate the offline comparison and count only visually accepted image revisions."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from html import escape
from forms import DATA, ROOT, FORMS, M1, M2, origin

KEYS = "M1_A M1_B_schema M1_B_instance M2_A M2_B M3_A M3_B".split()
LABELS = {"value_only":"입력값 변경","synonymous_label":"동의어 라벨","style_only":"스타일",
          "existing_invalid_record":"기존 레코드 오류","new_invalid_record":"신규 레코드 오류",
          "region_move_overlap":"영역 이동·겹침","region_move_disjoint":"영역 이동·분리",
          "region_swap":"두 영역 교환","region_missing":"영역 누락","region_added":"영역 추가",
          "identity":"동일 이미지","field_missing":"필드 누락","field_added":"필드 추가",
          "field_wrong_parent":"필드 소속 오류","table_to_cards":"표 → 카드",
          "label_position_swap":"라벨 위치 교환","cell_split":"셀 분할","cell_merge":"셀 병합",
          "natural_code_loss":"자연 생성·코드칸 누락","natural_table_overlap":"자연 생성·인접 표 겹침","grid_to_list":"격자 → 무테 목록",
          "new_record_before_birth":"신규 레코드·출생 전 자격취득","valid_record_added":"정상 레코드 추가","mixed_split_merge":"셀 분할·병합","mixed_cell_edit":"셀 이동·분할·병합"}

def write(name, text):
    (ROOT/name).write_text(text,encoding="utf-8")

def pretty(obj):
    return json.dumps(obj,ensure_ascii=False,indent=2)

def ids(name,rows):
    write("subsets/"+name+".txt","".join(r["pair_id"]+"\n" for r in rows))

def fingerprint(pid,hashes):
    entries=sorted((path,value) for path,value in hashes.items() if path.split("/")[1]==pid)
    return hashlib.sha256(json.dumps(entries).encode()).hexdigest()

def publish(rows,hashes):
    review=ROOT/"review/visual_review.json"
    marks=json.loads(review.read_text(encoding="utf-8")) if review.exists() else {}
    groups=defaultdict(list)
    forms={}
    prior={f["id"]:f for f in json.loads((M1/"ground_truth/forms.json").read_text(encoding="utf-8"))}
    for row in rows:
        pid,f=row["pair_id"],row["form_id"]
        row["verified_visual"]=marks.get(pid)==fingerprint(pid,hashes)
        groups[row["mutation"]].append(row)
        if f in FORMS:
            title,kind=FORMS[f][:2]
        elif f=="G01":
            title,kind="근로소득 원천징수영수증","실제 생성·다단 코드 표"
        else:
            title,kind=prior[f]["title"],prior[f]["coverage"]
        forms[f]={"title":title,"structure":kind}
        if f in FORMS:
            forms[f]["template"]=origin(f).relative_to(DATA).as_posix()
    write("ground_truth/expected.jsonl","".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows))
    write("ground_truth/forms.json",pretty(forms))
    write("sha256.json",pretty(hashes))
    with (ROOT/"ground_truth/coverage_matrix.csv").open("w",encoding="utf-8-sig",newline="") as out:
        writer=csv.DictWriter(out,fieldnames=["pair_id","form_id","mutation","verified_visual",*KEYS,*["code_"+k for k in KEYS]])
        writer.writeheader()
        for r in rows:
            writer.writerow({**{k:r[k] for k in ("pair_id","form_id","mutation","verified_visual")},**r["expected"],
                             **{"code_"+k:v for k,v in r["current_code_expected"].items()}})
    ids("smoke",[g[0] for g in groups.values()])
    ids("cross_metric_validation",rows)
    for n in range(1,4):
        # Keep invariance controls and definite positive examples for each family.
        ids(f"m{n}_validation",[r for r in rows if any(r["expected"][k] in ("down","stable") for k in KEYS if k.startswith(f"M{n}_"))])
    reused=sum(r["reused_images"] for r in rows)
    selected=sum(bool(r.get("type_id")) for r in rows)
    formcounts=Counter(r["form_id"] for r in rows)
    stats="\n".join(f"| {LABELS[k]} | {len(groups[k])} | {len(set(r['form_id'] for r in groups[k]))} | {sum(r['reused_images'] for r in groups[k])} |" for k in LABELS)
    fst="\n".join(f"| {k} | {v['title']} | {v['structure']} | {formcounts[k]} |" for k,v in sorted(forms.items()))
    metrics=[]
    for k in KEYS:
        counts=Counter(r["expected"][k] for r in rows)
        metrics.append("| "+" | ".join([k,*[str(counts[v]) for v in ("stable","down","conditional","not_applicable")]])+" |")
    write("README.md",f"""# M1·M2·M3 통합 통제 평가셋

전체 {len(rows)}쌍. 요청한 10개 조작에 {selected}쌍을 배정했고 각 조작은 서로 다른 5개 서식을 포함한다. 전체에서 {reused}쌍은 기존 PNG 그대로, {len(rows)-reused}쌍은 기존 합성 서식 HTML에서 렌더했다. [쌍별 비교](comparison.html) · [전체 정답](ground_truth/expected.jsonl) · [기대 반응 CSV](ground_truth/coverage_matrix.csv)

## 평가 입력

모델에는 `src/Pxxxx/pNN.png`와 `gen/Pxxxx/pNN.png`만 제공한다. 모든 목록은 익명 ID 한 줄씩이다. 저장소 루트에서 각 모듈의 run 명령에 다음 경로를 지정한다.

```text
--src-dir datasets/general_data/src --gen-dir datasets/general_data/gen --ids-file datasets/general_data/subsets/smoke.txt
```

smoke는 조작별 한 쌍, cross_metric_validation은 전체, m1/m2/m3_validation은 해당 지표군에 유지 또는 하락 기댓값이 있는 쌍이다. 같은 서식의 원본을 여러 조작이 공유하므로 무작위 쌍 단위 분할로 일반화 성능을 추정하기 어렵다.

## 조작별 구성

| 조작 | 쌍 | 서로 다른 서식 | 기존 PNG 쌍 |
|---|---:|---:|---:|
{stats}

## 서식별 구성

| ID | 서식 | 구조 | 쌍 |
|---|---|---|---:|
{fst}

## 기대 반응과 적용 범위

요청 매트릭스의 18개 행을 모두 포함한다. 아래 수치는 문서 수준 설계 기대값을 기준으로 집계했다. 조건부 판정은 하락 검출 표본 수에서 제외했다.

| 지표 | 유지 | 하락 | 조건부 | 적용 대상 없음 |
|---|---:|---:|---:|---:|
{chr(10).join(metrics)}

- 신규 조작은 재직증명서·외화송금신청서·급여명세서·근저당권설정계약서·집합건축물대장의 합성 HTML에 기반한다. 값·동의어·스타일은 원 서식 전체 조판에서 비교한다. 업무 블록을 추출한 공간 조작용 통제판에서 두 쪽, 좌우 배치, 반복 라벨, 다단 머리글과 병합셀을 보존하고 이동할 여백을 확보했다. 원 서식과 통제판의 조판은 다르다. 오류 행은 판정 가능한 기간·금액·자격·가족 행이 있는 서식으로 대체했다.
- 신규 오류는 실제 빈 물리 셀에 한 레코드를 기입했다. 빈 행이 없던 통제판에는 두 버전에 같은 빈 행을 마련했다. 계산표 오류는 금액 열의 문자열 유형으로 식별한다. 정상 추가는 기존 M1 자료의 별도 대조군으로, 일부는 행 추가에 따라 뒤쪽 내용도 밀린다. 건강보험 P0050은 원천의 정상 추가 라벨을 보존하되 출생 전 취득일이 보여 별도의 오류 반례로 분류했다.
- 설계 기댓값은 `expected`, 정확한 판독·대응을 전제한 현행 구현의 방향은 `current_code_expected`다. 신규 레코드는 M1이 원본 레코드를 기준으로 검사하므로 기존 행과 대응되지 않으면 오류 집계에서 빠진다. 추가 영역은 M2 문서 평균의 원본 라벨·셀 가중치에 들어가지 않는다. 누락 영역은 원본 가중치가 있으면 해당 영역 점수가 0이다. 비격자 재직증명서의 M2-B는 적용 대상이 없다.
- 업무 영역 좌표가 제공되는 쌍은 전체 페이지 픽셀 xyxy 및 쪽 번호를 기록했다. `m3_given_annotated_regions`는 표시한 업무 영역이 그대로 추출될 때의 A·B 점수와 관계 변화다. OCR, 영역 분할, 라벨 대응까지 포함한 실행 결과는 미측정이다.
- `expected_coverage=full`은 판독 가능한 적용 대상의 목표다. 조건부는 영역 대응·레코드 채택 등 쌍별 불확실성을 의미한다. 원본에서 실제 평가 레코드가 추출되지 않으면 instance는 적용 대상 없음으로 처리한다. 업무 블록 단위의 정확한 필드·관계 총수는 확인 가능한 경우에만 제공했다.
- M2의 다중 변경에는 셀의 총수가 보존되는 분할·병합, 한 행에서 다른 열로 값까지 이동하는 사례가 있다. M1 재사용 쌍의 조판 변화와 조건부 지표는 각 정답의 `compound`, `uncertainty`, `upstream_expected`에서 확인할 수 있다. 카드 배경만으로 내부 격자가 유지되는 건축물대장과 공통 경계가 사라지는 급여명세서 카드를 구분한다. 필드 소속 오류는 단일 서식이어서 후속 검증에서 실패율을 일반화하기 어렵다.
- 부분 가림·판독 불가, 스캔 왜곡, 페이지 간 영역 이동, 양의 교집합이 한 픽셀만 남는 경계값은 이번 통제 설계의 범위 밖이다.

## 기존 자료 선정

| 검토 자료 | 선정 근거 |
|---|---|
| m1_controlled_v41 (336쌍) | 필드 누락·추가·소속 오류, 카드 재배치, 정상 레코드 추가를 원본 정답과 함께 재사용 |
| m2_controlled (40쌍) | 라벨 교환, 단일·복합 셀 편집과 다중 페이지 자료 재사용 |
| paired/u2 (61쌍) | 선 색 또는 제목 색이 실제로 바뀐 스타일 후보 3쌍. emp/lightlines는 픽셀 동일 |
| paired/v9 (39쌍) | 납세증명서는 다중 조판 차이로 제외. 근로소득 원천징수영수증의 실제 생성 2쌍은 m2_controlled에 보존된 전면 이미지·원출처·확대 좌표를 사용 |

기존 PNG의 정확한 원천과 ID는 `origin_paths`, `original_pair_id`에 있다. 신규 쌍은 `origin_html`과 review/html의 두 HTML에서 변경을 추적할 수 있다. 전체 페이지 비교와 확대는 오프라인에서 동작한다.

## 재생성 및 검토

Python, beautifulsoup4, Pillow, Playwright, Chromium, 맑은 고딕을 사용한다. 저장소 루트에서 `python datasets/general_data/build.py --chromium "브라우저 실행 파일 경로"`를 실행한다. 생략하면 Playwright 설치 브라우저를 쓴다. 같은 실행에서 원본·변경본을 모두 렌더한다. 브라우저·글꼴이 바뀌면 출력 픽셀이 달라질 수 있다.

빌더는 대상 쪽의 픽셀 변화, 다른 쪽의 동일성, 좌표가 있는 신규 쌍의 대상 영역 밖 동일성, 이동의 교집합과 상대 관계를 검사한다. `sha256.json`은 전체 입력 해시이며, 검토 당시 양쪽 모든 페이지 해시와 일치할 때만 `verified_visual`이 참이다. 현재 일치 {sum(r["verified_visual"] for r in rows)}/{len(rows)}쌍.
""")
    report(rows,forms)

def report(rows,forms):
    options="".join(f'<option value="{r["pair_id"]}">{r["pair_id"]} · {escape(forms[r["form_id"]]["title"])} · {LABELS[r["mutation"]]}</option>' for r in rows)
    cards=[]
    for r in rows:
        p=r["pair_id"]
        full="".join(f'<h3>전체 {i}쪽</h3><div class="pair">'+images([f"{side}/{p}/p{i:02}.png" for side in ("src","gen")])+'</div>' for i in range(1,r["page_count"]+1))
        table="".join(f'<tr><th>{k}</th><td>{r["expected"][k]}</td><td>{r["current_code_expected"][k]}</td></tr>' for k in KEYS)
        prov=" · ".join(r.get("origin_paths",{}).values()) if r["reused_images"] else r["origin_html"]
        cards.append(f'<section id="{p}" hidden><h2>{p} · {LABELS[r["mutation"]]}</h2><p>{escape(forms[r["form_id"]]["title"])} · {r["target_page"]}쪽 · {escape(r["target_region"])}</p><p>{escape(" / ".join(r["changed_elements"]))}</p><p>{"기존 PNG · "+r["original_pair_id"] if r["reused_images"] else "신규 렌더"} · {escape(prov)}</p><h3>변경 영역 확대</h3><div class="pair">'+images([f"review/crops/{p}_{s}.png" for s in ("src","gen")])+f'</div><table><tr><th>지표</th><th>설계</th><th>현행 구현</th></tr>{table}</table><p>{escape(r.get("uncertainty",""))}</p>{full}</section>')
    write("comparison.html",'''<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>통합 지표 비교</title><style>
body{max-width:1450px;margin:auto;padding:20px;font:16px system-ui,sans-serif;background:#f6f7f7;color:#152c39}nav{position:sticky;top:0;background:#f6f7f7;padding:10px 0;z-index:1}select,button{padding:8px;max-width:100%}.pair{display:grid;grid-template-columns:1fr 1fr;gap:14px}figure{min-width:0;margin:0}img{width:100%;height:auto;border:1px solid #b7bfc3}table{border-collapse:collapse;margin:18px 0}td,th{padding:4px 14px;border:1px solid #bdc9cc}figcaption{font-weight:600;margin-bottom:4px}
</style><h1>통합 지표 비교</h1><nav><label>비교할 쌍 <select>'''+options+'''</select></label> <button id="prev">이전</button> <button id="next">다음</button></nav>'''+ "".join(cards)+'''<script>
const list=document.querySelector("select");function show(){let id=location.hash.slice(1);if(!Array.from(list.options).some(o=>o.value===id))id=list.options[0].value;list.value=id;for(const s of document.querySelectorAll("section"))s.hidden=s.id!==id;window.scrollTo(0,0)}list.onchange=()=>location.hash=list.value;prev.onclick=()=>step(-1);next.onclick=()=>step(1);function step(n){list.selectedIndex=(list.selectedIndex+n+list.length)%list.length;list.onchange()}window.onhashchange=show;show()</script></html>''')

def images(paths):
    return "".join(f'<figure><figcaption>{label}</figcaption><a href="{p}"><img loading="lazy" alt="{label}" src="{p}"></a></figure>' for p,label in zip(paths,("원본","변경본")))

