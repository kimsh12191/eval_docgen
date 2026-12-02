"""예시 I* (추적값) 와 합성 조작본, 정답을 만든다 (설계서 3·5절).

    python prepare.py --src <docgen generate 출력 폴더> --forms a,b,c --out expA/data

<out>/<form>/
  I.html            T* 를 추적값으로 바꾼 것 (= 예시 I* 의 원본 html, 이것이 "정답을 아는 서식")
  truth.json        {"keys": {key: {"tracer", "label", "type"}}, "order": [...]}
  syn_drop10.html … 값 칸 p% 의 글자를 지움 (라벨은 남김)
  syn_swap.html     칸 2쌍의 값을 맞바꿈
  syn_copy.html     그대로
  syn_jitter.html   글자 간격·줄 간격만 조금 바꿈
  syn.json          조작별 정답: F_true, 지운 키, 바꾼 키
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
from pathlib import Path

MARKS = {"checkbox", "checkbox_multi", "seal", "signature"}
HIDDEN = re.compile(r'<div class="(?:ov hid|opt)"[^>]*>\s*<span class="fv" data-field="([^"]+)"')
SPAN = re.compile(r'(<span class="fv" data-field="([^"]+)"[^>]*>)(.*?)(</span>)', re.S)
JITTER = "<style>/*jitter*/ *{letter-spacing:0.3px !important;} body{line-height:1.12;}</style>"


def text_keys(html: str, label: dict) -> list[str]:
    hidden = set(HIDDEN.findall(html))
    shown = []
    for m in SPAN.finditer(html):
        k = m.group(2)
        if k not in hidden and k not in shown:
            shown.append(k)
    info = {f["key"]: f for f in label.get("fields", [])}
    keep = []
    for k in shown:
        f = info.get(k)
        if f is None or f.get("type") in MARKS or f.get("value") in (None, ""):
            continue
        keep.append(k)
    return keep


TEXT = re.compile(r">([^<>]+)<")


def scrub(html: str, label: dict) -> tuple[str, list[str]]:
    """필드 값을 필드(span.fv) 밖에서 다시 찍은 글자를 지운다 (합계 열, 서명란 회사명 등).
    판독기가 이것까지 값으로 읽으면 F̂ 와 F_true 의 대상이 달라지므로 (설계서 8절 수정)."""
    vals = {str(f["value"]).strip() for f in label.get("fields", [])
            if f.get("type") not in MARKS and isinstance(f.get("value"), (str, int, float)) and len(str(f["value"]).strip()) >= 2}
    body_at = html.find("<body")
    head, body = html[:max(body_at, 0)], html[max(body_at, 0):]
    removed = []
    out, last = [], 0
    for m in TEXT.finditer(body):
        before = body[max(0, m.start() - 300):m.start()]
        inside_fv = before.rfind('<span class="fv"') > before.rfind("</span>")
        in_style = before.rfind("<style") > before.rfind("</style>")
        t = m.group(1)
        if not inside_fv and not in_style and t.replace("&nbsp;", " ").strip() in vals:   # 글자 조각 전체가 값과 같을 때만
            removed.append(t.strip())
            t = ""
        out.append(body[last:m.start() + 1] + t)
        last = m.end() - 1
    out.append(body[last:])
    return head + "".join(out), removed


def put(html: str, values: dict[str, str]) -> str:
    """values 에 있는 키의 값 칸 글자를 바꾼다 (같은 키의 칸 모두)."""
    return SPAN.sub(lambda m: m.group(1) + values[m.group(2)] + m.group(4) if m.group(2) in values else m.group(0), html)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--forms", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    src, out = Path(a.src), Path(a.out)
    for form in a.forms.split(","):
        stem = f"{form}_{a.seed:06d}"
        html = (src / "html" / f"{stem}.html").read_text(encoding="utf-8")
        label = json.loads((src / "labels" / f"{stem}.json").read_text(encoding="utf-8"))
        keys = text_keys(html, label)
        info = {f["key"]: f for f in label["fields"]}
        tracer = {k: f"Q{i + 1:03d}" for i, k in enumerate(keys)}
        d = out / form
        d.mkdir(parents=True, exist_ok=True)
        base, removed = scrub(put(html, tracer), label)
        (d / "I.html").write_text(base, encoding="utf-8")
        (d / "scrubbed.json").write_text(json.dumps(removed, ensure_ascii=False), encoding="utf-8")
        (d / "truth.json").write_text(json.dumps({
            "form": form, "doc_name": label.get("doc_name"), "order": keys,
            "keys": {k: {"tracer": tracer[k], "label": info[k].get("label"), "type": info[k].get("type")} for k in keys},
        }, ensure_ascii=False, indent=1), encoding="utf-8")

        rng = random.Random(f"{form}:{a.seed}")
        syn = {}
        for p in (10, 30, 50):
            gone = sorted(rng.sample(keys, math.ceil(len(keys) * p / 100)), key=keys.index)
            (d / f"syn_drop{p}.html").write_text(put(base, {k: "" for k in gone}), encoding="utf-8")
            syn[f"drop{p}"] = {"F_true": 1 - len(gone) / len(keys), "dropped": gone}
        # 값 교환: 라벨이 서로 다른 칸 2쌍
        pool = keys[:]
        rng.shuffle(pool)
        pairs = []
        while len(pairs) < 2 and len(pool) >= 2:
            x = pool.pop()
            y = next((z for z in pool if (info[z].get("label") or "") != (info[x].get("label") or "")), None)
            if y is None:
                break
            pool.remove(y)
            pairs.append((x, y))
        sw = {}
        for x, y in pairs:
            sw[x], sw[y] = tracer[y], tracer[x]
        (d / "syn_swap.html").write_text(put(base, sw), encoding="utf-8")
        syn["swap"] = {"F_true": 1.0, "pairs": pairs, "swapped": sorted(sw)}
        (d / "syn_copy.html").write_text(base, encoding="utf-8")
        syn["copy"] = {"F_true": 1.0}
        jit = base.replace("</head>", JITTER + "</head>", 1) if "</head>" in base else JITTER + base
        (d / "syn_jitter.html").write_text(jit, encoding="utf-8")
        syn["jitter"] = {"F_true": 1.0}
        (d / "syn.json").write_text(json.dumps(syn, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{form}: 글자 값 칸 {len(keys)}개, 교환 {len(pairs)}쌍, 필드 밖 값 지움 {len(removed)}곳 {removed[:6]}")


if __name__ == "__main__":
    main()
