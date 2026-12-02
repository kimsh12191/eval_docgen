"""Build the Korean gallery from archived Git results and reproduced image controls."""

import argparse
import html
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
V9 = ROOT / "expA/data_v9"
EXPERIMENTS = Path(__file__).resolve().parent

LABELS = {
    "high": ("높음 · 기대대로", "good"),
    "low": ("낮음 · 기대대로", "good"),
    "uncertain": ("애매함 · 해석 제한", "review"),
    "miss": ("실패 · 기대와 다름", "failure"),
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def region_format(result):
    return f"구역 {result['region_preservation']['correct']}/{result['region_preservation']['total']} · 관계 {result['relation_agreement']['correct']}/{result['relation_agreement']['total']}"


def rows(work, downloads):
    controls = downloads / "metric-retest"
    merges = downloads / "diverse-controls/merges"
    stress = work / "stress"
    macro = work / "macro"
    scans = work / "scans"
    known = load(EXPERIMENTS / "validation_v2_replay.json")["archive_replay"]
    archived = {
        row["id"]: row for row in load(EXPERIMENTS / "diverse_controls_results.json")["scans"]
    }
    layout = load(EXPERIMENTS / "metric_retest_results.json")["layout"]
    macro_scores = load(macro / "structure-results.json")
    shot = lambda doc, name: V9 / doc / (name + "_x1.png")
    results = []

    def add(
        metric,
        key,
        state,
        title,
        expected,
        observed,
        note,
        before,
        after,
        *,
        kind="대조 실험",
        crop=None,
    ):
        results.append(
            dict(
                metric=metric,
                key=key,
                state=state,
                title=title,
                expected=expected,
                observed=observed,
                note=note,
                before=before,
                after=after,
                kind=kind,
                crop=crop,
            )
        )

    add(
        1,
        "f-blank",
        "high",
        "값만 비운 성명 칸",
        "필드 보존 유지",
        "4/4 → 4/4",
        "전체 페이지 OCR이 성명 라벨을 계속 찾았다. 퇴직연금의 사전 용어를 사용했다.",
        controls / "field-intact.png",
        controls / "field-blank.png",
    )
    add(
        1,
        "f-remove",
        "low",
        "성명 라벨과 입력 칸 제거",
        "필드 1개 감소",
        "4/4 → 3/4",
        "같은 전체 페이지 판독에서 성명을 누락으로 기록했다.",
        controls / "field-intact.png",
        controls / "field-removed.png",
    )
    add(
        1,
        "f-archive",
        "uncertain",
        "건축물대장 실제 생성본",
        "보존 여부를 일관되게 판독",
        "53/67 또는 60/68",
        "같은 Opus 렌더에서 원본 판독 A·B에 따라 필드 수와 대응 수가 달랐다.",
        shot("gov_building", "example"),
        shot("gov_building", "gen_opus"),
        kind="실제 원본 → 생성",
    )
    for sid in ("83772145", "87137840"):
        item = archived[sid]
        a, b = (item["cases"][k]["fp"] for k in ("base", "drop"))
        add(
            1,
            "f-" + sid,
            "miss",
            f"라벨 삭제 · {item['target']}",
            "필드 점수 하락",
            f"{a['n']}/{a['d']} → {b['n']}/{b['d']}",
            "전체 페이지 판독이 삭제 후에도 해당 라벨이 있다고 보았다. 표시는 원본 주석의 삭제 영역 주변이다.",
            scans / sid / "base.png",
            scans / sid / "drop.png",
            kind="FUNSD 대조",
            crop=(sid, "drop"),
        )

    add(
        2,
        "r-move",
        "high",
        "재배치와 값 보존",
        "오류 0건",
        "2/2 일치",
        "두 상품의 매수비율 85와 15가 유지됐다. 전체 페이지 OCR 전처리와 상품 행 어휘를 썼다.",
        controls / "original.png",
        controls / "moved.png",
    )
    add(
        2,
        "r-swap",
        "low",
        "모양을 유지하고 두 값 교환",
        "값 연결 오류 2건",
        "0/2 일치 · 오류 2건",
        "같은 두 단 배치에서 매수비율만 85·15에서 15·85로 바뀌었다.",
        controls / "moved.png",
        controls / "moved_and_swap.png",
    )
    add(
        2,
        "r-archive",
        "uncertain",
        "읽힌 값만 전부 일치한 건축물대장",
        "원본 전체의 값 관계 확인",
        "53/53 · 원본 확인은 53/67",
        "빈 서식에서 관측된 매칭만 모두 일치했다. 미대응 필드까지 포함한 관계 보존은 알 수 없다.",
        shot("gov_building", "example"),
        shot("gov_building", "gen_opus"),
        kind="실제 원본 → 생성",
    )
    for sid in ("83573282", "83594639"):
        checks = archived[sid]["cases"]["swap"]["read_values_target_checks"]
        add(
            2,
            "r-" + sid,
            "miss",
            "교환된 두 슬롯의 값 해석 실패",
            "교환된 두 값을 각 슬롯에서 확인",
            f"교환 후 읽은 값 {sum(x is True for x in checks)}/2만 정답",
            "기본본의 두 값은 맞았다. 교환 후 전체 페이지 OCR과 오른쪽 연결 규칙이 두 교환을 온전히 읽지 못했다.",
            scans / sid / "base.png",
            scans / sid / "swap.png",
            kind="FUNSD 대조",
            crop=(sid, "swap"),
        )

    add(
        3,
        "s-wrap",
        "high",
        "정상 줄바꿈으로 마지막 글자 표시",
        "대상 칸 통과",
        "잘림 없음 · 마지막 9 표시",
        "동일한 긴 입력을 두 줄에 그렸다. 이 카드는 검사할 한 칸을 확대했다.",
        stress / "long-wrap-target.png",
        None,
    )
    add(
        3,
        "s-clip",
        "low",
        "마지막 글자만 잘린 칸",
        "잘림 검출",
        "clip · 문서 잘림 4 → 5건",
        "줄바꿈을 막아 마지막 숫자 9가 사라졌다.",
        stress / "long-wrap-target.png",
        stress / "long-clip-target.png",
    )
    add(
        3,
        "s-overlap",
        "uncertain",
        "줄바꿈은 됐지만 다른 글자가 겹침",
        "정상 기준본이면 통과",
        "wrap에도 overlap",
        "소득금액증명 HTML에서는 이웃 글자가 실제 겹친다. 잘림 하나만의 효과로 전체 결함을 설명할 수 없다.",
        downloads / "diverse-controls/stress/gov_income-wrap.png",
        downloads / "diverse-controls/stress/gov_income-clip.png",
    )
    add(
        3,
        "s-self",
        "miss",
        "값 요소 자체에서 마지막 글자 잘림",
        "대상 칸 실패",
        "대상 칸 통과로 오판",
        "마지막 9가 사라졌지만 잘림 검사에서 값 요소의 부모부터 확인해 요소 자체의 overflow를 놓쳤다.",
        stress / "long-wrap-target.png",
        stress / "long-self-clip-target.png",
    )

    add(
        4,
        "t-light",
        "high",
        "건축물대장 괘선 색만 밝힘",
        "구조 유지",
        "G 1.000 · 국소 변경 0",
        "원본 생성 HTML과 연회색 테두리 조작본을 비교했다.",
        shot("gov_building", "gen_opus"),
        shot("gov_building", "var_lightlines"),
    )
    add(
        4,
        "t-split",
        "low",
        "건축물대장 대지위치 셀 분리",
        "국소 구조 변경 표시",
        "G 0.991 · 목표 위치 검출",
        "문서 평균에 변화가 작게 남았지만 후보 격자에서 변경 위치를 확인했다.",
        merges / "gov_building-intact.png",
        merges / "gov_building-split.png",
    )
    add(
        4,
        "t-original",
        "uncertain",
        "원천징수영수증 실제 생성본",
        "표 전체와 구조 중요도를 함께 확인",
        f"G {known['gov_withholding']['saved_images']['gen_opus']['grid']:.3f}",
        "전체 유사도 값이다. 원본·생성본의 머리글 병합 정답이 없어 어떤 경계가 핵심 오류인지 확정하기 어렵다.",
        shot("gov_withholding", "example"),
        shot("gov_withholding", "gen_opus"),
        kind="실제 원본 → 생성",
    )
    add(
        4,
        "t-tax",
        "miss",
        "납세증명서 주소 칸 안에 세로선 추가",
        "셀 구조 변경 표시",
        "G 1.000 · 변경 없음",
        "세로선은 픽셀과 선 검출에서 관찰됐다. 격자 변환 단계에서 셀 구조 차이로 반영되지 않았다.",
        merges / "gov_tax_cert-intact.png",
        merges / "gov_tax_cert-split.png",
    )
    add(
        4,
        "t-tax-close",
        "miss",
        "주소 칸 경계 확대",
        "같은 누락을 확대해서 확인",
        "목표 위치 미검출",
        "위는 기준, 아래는 분리 후다. 추가된 선과 비교 점수의 불일치를 한눈에 볼 수 있다.",
        merges / "gov_tax_cert-crop-pair.png",
        None,
    )

    add(
        5,
        "d-reflow",
        "high",
        "퇴직연금 한 단을 두 단으로 변경",
        "생성본 간 거리 상승",
        f"배치 거리 {layout['moved']['score']:.3f}",
        "공통 앵커 30개. 같은 입력과 같은 값에서 블록이 재배치됐다.",
        controls / "original.png",
        controls / "moved.png",
    )
    add(
        5,
        "d-shift",
        "low",
        "두 생성 렌더 중 하나만 평행 이동",
        "배치 거리는 낮게 유지",
        "기존 0.500 → 현재 0.000",
        "같은 양식 전체를 100픽셀 옮겼다. 상대 배치는 유지됐다.",
        controls / "translation-0.png",
        controls / "translation-100.png",
    )
    add(
        5,
        "d-anchor",
        "uncertain",
        "퇴직연금 Opus·Sonnet 생성본",
        "공통 필드가 충분할 때 비교",
        "보류 · 23/30",
        "고유 필드 ID 대응이 80% 미만이어서 배치 거리를 산출하지 않았다.",
        shot("hana_pension", "gen_opus"),
        shot("hana_pension", "gen_sonnet"),
        kind="실제 생성본 ↔ 생성본",
    )
    add(
        5,
        "d-block",
        "miss",
        "스캔 상하 블록 교환",
        "배치 거리 0.15 이상",
        "0.122 · 기대 기준 미달",
        "문서에서 상대 관계가 바뀐 쌍이 16.3%라 전체 평균의 변화가 작았다. 정답 앵커로 시험했다.",
        scans / "83823750/layout-base.png",
        scans / "83823750/layout-blocks.png",
        kind="FUNSD 대조",
        crop=("83823750", "layout"),
    )

    def macro_card(
        code, state, title, expect, note, before, after, kind="수동 구역 주석 · 대조"
    ):
        add(
            6,
            "m-" + code,
            state,
            title,
            expect,
            region_format(macro_scores[code]["scores"]),
            note,
            before,
            after,
            kind=kind,
        )

    macro_card(
        "building_actual",
        "high",
        "건축물대장 원본과 Opus 렌더",
        "제목·기본정보·현황·발급 확인 관계 유지",
        "양쪽 이미지에서 주요 구역 네 개를 직접 표시했다.",
        shot("gov_building", "example"),
        shot("gov_building", "gen_opus"),
        "수동 구역 주석 · 실제 생성본",
    )
    macro_card(
        "pension_swapped",
        "low",
        "운용지시 두 구역의 순서 교환",
        "구역 유지·순서 점수 하락",
        "읽기 순서 14/15. 변경 두 관계를 기록했지만 전체 관계 평균은 0.967로 높다.",
        shot("hana_pension", "gen_opus"),
        macro / "section-swap.png",
    )
    macro_card(
        "pension_reflow",
        "low",
        "운용지시를 나란히 배치",
        "읽는 순서 유지·상하와 좌우 관계 변화",
        "읽기 순서 15/15. 두 단이 된 구역 쌍의 좌우·상하 관계가 달라졌다.",
        shot("hana_pension", "gen_opus"),
        controls / "moved.png",
    )
    macro_card(
        "pension_cropped",
        "uncertain",
        "아래쪽이 잘린 퇴직연금 생성본",
        "전체 구조의 판정은 보류",
        "이미지에서 금융소비자 확인 구역 전체를 확정할 수 없다. 관측된 다섯 구역의 관계는 40/40이지만 비교 가능한 원본 구역 쌍은 10/15다.",
        shot("hana_pension", "gen_opus"),
        shot("hana_pension", "gen_haiku"),
        "수동 구역 주석 · 실제 생성본",
    )
    macro_card(
        "pension_gap",
        "miss",
        "일회성 운용지시 앞 대형 공백",
        "시각적 재현도로 보면 하락",
        "구역 간 거리 자체를 측정하지 않아 310픽셀 공백에도 관계 점수는 그대로다. 주요 구역의 순서·좌우·상하 관계는 실제로 유지됐다.",
        shot("hana_pension", "gen_opus"),
        macro / "section-gap.png",
    )
    return results


def prepare_image(source, dest, crop, data, report_work):
    im = Image.open(source).convert("RGB")
    if crop:
        sid, kind = crop
        if kind == "layout":
            # Preserve the page extent but render exposed scan text at a low resolution.
            im = im.resize((100, 130)).resize(im.size, Image.Resampling.BILINEAR)
        else:
            entry = next(
                row for row in load(report_work / "scan-cases.json") if row["id"] == sid
            )
            labels = [entry["target"]] if kind == "drop" else entry["swaps"]
            doc = load(data / "annotations" / f"{sid}.json")["form"]
            picked = {
                row["id"]
                for row in doc
                if row["label"] == "question" and row["text"] in labels
            }
            connected = picked | {
                b if a in picked else a
                for row in doc
                for a, b in row["linking"]
                if a in picked or b in picked
            }
            boxes = [row["box"] for row in doc if row["id"] in connected]
            # Export only the evidence window from the public scan.
            rect = (
                max(0, min(b[0] for b in boxes) - 22),
                max(0, min(b[1] for b in boxes) - 16),
                min(im.width, max(b[2] for b in boxes) + 22),
                min(im.height, max(b[3] for b in boxes) + 16),
            )
            im = im.crop(rect)
    im.thumbnail((980, 1250), Image.Resampling.LANCZOS)
    im.save(dest, "WEBP", quality=88, method=4)


NAMES = [
    "필드 보존",
    "필드–값 관계",
    "렌더 내구성",
    "표 세부 구조",
    "배치 다양성",
    "문서 전체 구조",
]
INTRO = [
    "원본에 있던 입력 칸과 역할이 생성본에 남았는지 확인합니다.",
    "각 값과 체크 상태가 올바른 역할과 행에 연결됐는지 확인합니다.",
    "동일한 시험값을 넣었을 때 잘림과 겹침이 생기는지 확인합니다.",
    "표의 행·열·병합을 비교합니다. 문서 평균 G와 국소 변경을 함께 표시합니다.",
    "같은 입력에서 나온 생성본끼리 비교합니다. 거리가 높을수록 배치 차이가 큽니다.",
    "원본과 생성본에서 같은 역할의 주요 구역을 대응시킵니다. 읽는 순서, 상하·좌우, 페이지, 계층과 연속 관계를 봅니다.",
]

CSS = """
:root{color-scheme:light;--ink:#13282c;--muted:#50666a;--border:#d5e1df;--base:#f3f7f6;--accent:#176455}
*{box-sizing:border-box}
body{margin:0;background:var(--base);color:var(--ink);font:15px/1.62 'Noto Sans CJK KR','Malgun Gothic',sans-serif;word-break:keep-all}
a{color:#116358;text-underline-offset:3px}
.wrap{width:min(1420px,100%);margin:auto;padding:0 clamp(16px,4vw,64px)}
header{background:#0b3538;color:#f4fbfa;padding:clamp(34px,7vw,86px) 0 32px}
h1{font-size:clamp(28px,5vw,56px);line-height:1.16;letter-spacing:-.05em;margin:0 0 16px}
header p{max-width:62ch;color:#d1e6e2;margin:0;font-size:16px}
nav{background:#e8f2ef;border-bottom:1px solid var(--border)}
nav ul{margin:0;padding:15px 0;display:flex;flex-wrap:wrap;gap:6px 22px;list-style:none}
nav a{font-weight:650;text-decoration:none}
section{margin:36px 0 65px;scroll-margin:15px}
h2{margin:0;font-size:26px;letter-spacing:-.03em}
section>p{margin:4px 0 17px;color:var(--muted)}
.matrix{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:15px}
article{min-width:0;background:white;border:1px solid var(--border);border-radius:13px;overflow:hidden}
.card-body{padding:16px 18px 18px}
.meta{display:flex;gap:7px;align-items:center;flex-wrap:wrap;color:var(--muted);font-size:12px}
.state{border-radius:22px;padding:2px 9px;font-weight:700}
.good{background:#e2f3ea;color:#14563c}.review{background:#fff2d7;color:#784a11}.failure{background:#fbe8e6;color:#893932}
h3{margin:7px 0 9px;font-size:19px;letter-spacing:-.03em}
dl{margin:0;display:grid;grid-template-columns:53px minmax(0,1fr);gap:2px 9px;font-size:14px}
dt{font-weight:700;color:#31565a}dd{margin:0}.observed{font-weight:700;font-variant-numeric:tabular-nums}
article p{color:var(--muted);font-size:13px;margin:10px 0 0}
.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px;background:#eff4f2;padding:12px;margin:0;border-top:1px solid var(--border)}
.pair.single{grid-template-columns:minmax(0,1fr)}figure{margin:0;min-width:0}
figure button{padding:0;width:100%;cursor:zoom-in;display:flex;align-items:flex-start;justify-content:center;background:#fff;border:1px solid #e0e8e6;border-radius:7px;min-height:54px}
img{display:block;max-width:100%;max-height:535px;height:auto}
figcaption{font-size:12px;margin-top:4px;color:#425a5c}
aside{background:#e5f0ed;border-radius:12px;padding:16px 20px;margin:22px 0;color:#234649}
dialog{border:1px solid var(--border);border-radius:12px;padding:12px;background:white;max-width:96vw;max-height:95vh}dialog::backdrop{background:#001b20bd}dialog form{text-align:right}dialog button{cursor:pointer;border:1px solid var(--border);background:#eef5f4;padding:4px 10px;border-radius:6px;margin-bottom:6px}dialog img{max-width:90vw;max-height:82vh;margin:auto}
footer{margin:0 0 38px;color:var(--muted);font-size:13px}
@media(max-width:780px){.matrix{grid-template-columns:1fr}section{margin-bottom:36px}}
@media print{header{background:white;color:#13282c;padding:12px 0}header p{color:#50666a}nav{display:none}article{break-inside:avoid}section{margin-top:20px}.matrix{display:block}article{margin-bottom:12px}.wrap{padding:0}}
"""


ZOOM = """
<dialog id="zoom"><form method="dialog"><button>닫기</button></form><img alt=""></dialog>
<script>
const zoom = document.getElementById('zoom');
const full = zoom.querySelector('img');
document.querySelectorAll('figure button').forEach(button => {
  button.addEventListener('click', () => {
    const image = button.querySelector('img');
    full.src = image.currentSrc || image.src;
    full.alt = image.alt;
    zoom.showModal();
  });
});
</script>
"""


def gallery(cards, image_link):
    def esc(s):
        return html.escape(str(s), quote=True)

    def panel(r):
        label, css = LABELS[r["state"]]
        parts = []
        for side, title in (("before", "기준 이미지"), ("after", "비교 이미지")):
            if not r[side]:
                continue
            url = esc(image_link(r[side]))
            parts.append(
                f'<figure><button type="button"><img loading="lazy" src="{url}" alt="{esc(r["title"])} {title} 확대"></button><figcaption>{title} · 확대</figcaption></figure>'
            )
        return (
            f'<article id="{esc(r["key"])}"><div class="card-body"><div class="meta"><span class="state {css}">'
            f"{esc(label)}</span><span>{esc(r['kind'])}</span></div><h3>{esc(r['title'])}</h3>"
            f"<dl><dt>기대</dt><dd>{esc(r['expected'])}</dd><dt>실측</dt>"
            f'<dd class="observed">{esc(r["observed"])}</dd></dl><p>{esc(r["note"])}</p></div>'
            f'<div class="pair{" single" if len(parts) == 1 else ""}">{"".join(parts)}</div></article>'
        )

    nav = "".join(
        f'<li><a href="#metric-{i}">{esc(name)}</a></li>'
        for i, name in enumerate(NAMES, 1)
    )
    sections = []
    for i, (name, intro) in enumerate(zip(NAMES, INTRO), 1):
        subset = [r for r in cards if r["metric"] == i]
        sections.append(
            f'<section id="metric-{i}"><h2>{esc(name)}</h2><p>{esc(intro)}</p>'
            f'<div class="matrix">{"".join(panel(r) for r in subset)}</div></section>'
        )
    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>문서 생성 평가 · 여섯 지표의 이미지 대조</title><style>{CSS}</style></head><body>
<header><div class="wrap"><h1>문서 생성 평가<br>여섯 지표의 이미지 대조</h1><p>금융·정부 실제 원본과 기존 생성본, 한 가지씩 바꾼 대조군에서 점수가 어떻게 반응했는지 확인합니다.</p></div></header>
<nav aria-label="지표 선택"><div class="wrap"><ul>{nav}</ul></div></nav>
<main class="wrap"><aside><strong>읽는 방법</strong>　높음과 낮음은 사례별로 기대한 방향입니다. 배치 다양성은 높을수록 차이가 큽니다. 보류에는 관측 범위를 적었습니다. 이미지의 동작은 실물 대조 또는 조작 근거로 판정했고, 이 사례 모음에는 독립 사람 평정이 포함되지 않습니다. 문서 전체 구조 카드는 수동으로 읽은 구역들로 계산을 검증했습니다.</aside>
{"".join(sections)}
<footer>자료 출처 · 저장소 Git v9 렌더 및 조작본 · FUNSD 공개 테스트 스캔의 근거 부분 · 재실행한 Chromium 대조군. 구조 결과 JSON에는 사용한 구역 주석과 비교 항목이 들어 있습니다.</footer></main>{ZOOM}</body></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("downloads", type=Path)
    parser.add_argument("test_dir", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--standalone", type=Path)
    args = parser.parse_args()
    assets = args.output / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    cards = rows(args.work, args.downloads)
    converted = {}
    for r in cards:
        for side in ("before", "after"):
            source = r[side]
            if not source:
                continue
            conversion = (source, r["crop"])
            if conversion not in converted:
                dest = assets / f"{r['key']}-{side}.webp"
                prepare_image(source, dest, r["crop"], args.test_dir, args.work)
                converted[conversion] = dest.relative_to(args.output).as_posix()
            r[side] = converted[conversion]
        r.pop("crop")
    (args.output / "index.html").write_text(
        gallery(cards, lambda path: path), encoding="utf-8"
    )
    (args.output / "cases.json").write_text(
        json.dumps(cards, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    if args.standalone:
        import base64

        def embedded(path):
            data = (args.output / path).read_bytes()
            return "data:image/webp;base64," + base64.b64encode(data).decode("ascii")

        (args.standalone).write_text(gallery(cards, embedded), encoding="utf-8")


if __name__ == "__main__":
    main()
