"""Conservative field aliases and field-aware value normalization."""
from __future__ import annotations

import re
import unicodedata
from fidelity import key, score

# Explicit aliases checked against the labels in the source form. No values
# are used to decide whether two fields match.
LABEL_ALIASES = {
    "overseas_remittance_application": {
        "성명 Name": "성명",
        "영문명 English Name": "영문명",
        "실명번호 ID No.": "실명번호",
        "전화번호 Tel No.": "전화번호",
        "주소 Address": "주소",
        "상호(사업자번호) Company": "상호(사업자번호)",
        "성명(상호) Name": "성명(상호)",
        "국가 Country": "국가",
        "신청인과의 관계 Relationship": "신청인과의 관계",
        "은행명 Bank Name": "은행명",
        "지점 및 주소 Branch & Address": "지점 및 주소",
        "수취인 계좌번호 Account No. / IBAN": "수취인 계좌번호",
        "송금통화 Currency": "송금통화",
        "송금금액 Amount": "송금금액",
        "송금메시지 Message to Beneficiary": "송금메시지",
        "지급증빙서류 Documents": "지급증빙서류",
    },
}


def canonical(section):
    section = unicodedata.normalize("NFKC", section or "")
    return re.sub(r"^\s*\d{1,2}[.)]?\s+(?=[가-힣])", "", section).strip()


def prepare(doc, form):
    aliases = {key(k): v for k, v in LABEL_ALIASES.get(form, {}).items()}
    out = []
    for item in doc["fields"]:
        row = dict(item)
        row["section"] = canonical(row.get("section"))
        # A sole header and an explicit field label can describe the same
        # slot in a KV-to-table transformation. Keep multi-header context.
        headers = list(row.get("headers", []))
        if not key(row.get("label")) and len(headers) == 1:
            row["label"] = headers.pop()
        row["headers"] = [aliases.get(key(h), h) for h in headers]
        row["label"] = aliases.get(key(row.get("label")), row.get("label", ""))
        out.append(row)
    return {**doc, "fields": out}


def read_archive(path):
    # Legacy records still do not prove that unmatched slots are absent.
    from fidelity import load
    records = []
    for row in load(path):
        if not isinstance(row, dict) or row.get("printed") is not False:
            continue
        val = row.get("value")
        if not isinstance(val, str) or not val.strip():
            continue
        label = row.get("label") or ""
        headers = [row[k] for k in ("row_header", "col_header") if row.get(k)]
        if not label and len(headers) != 1:
            continue
        records.append(dict(label=label, section=row.get("section") or "",
                            headers=headers, state="filled", value=val))
    return {"complete": False, "fields": records}


def unit(row):
    label = key(row.get("label"))
    if "%" in label:
        return "%"
    if label in {"귀속연도", "귀속년도", "연도(년)", "귀속연도(년)"}:
        return "년"
    return ""


def canonical_value(value, suffix):
    val = value.strip()
    if suffix and val.endswith(suffix):
        base = val[:-len(suffix)].rstrip()
        if re.fullmatch(r"[+-]?(?:\d+(?:\.\d+)?|Q\d{3})", base):
            return base
    return val


def fidelity(reference, candidate, form=""):
    a, b = prepare(reference, form), prepare(candidate, form)
    result = score(a, b)  # Matching is independent of all value handling.
    accepted = []
    for d in result["details"]:
        if d["relation"] != "wrong_value":
            continue
        ra, rb = a["fields"][d["ref"]], b["fields"][d["candidate"]]
        suffix = unit(ra)
        if suffix and suffix == unit(rb) and canonical_value(ra["value"], suffix) == canonical_value(rb["value"], suffix):
            d["relation"] = "correct"
            d["comparison"] = "unit_notation"
            accepted.append(d["ref"])
    for name in ("relation_preservation_on_judged_matches", "joint_confirmed_fraction"):
        r = result[name]
        r["n"] += len(accepted)
        r["score"] = r["n"] / r["d"] if r["d"] else None
    if accepted:
        cnt = result["relation_counts"]
        cnt["correct"] = cnt.get("correct", 0) + len(accepted)
        cnt["wrong_value"] -= len(accepted)
        if cnt["wrong_value"] == 0:
            del cnt["wrong_value"]
    result["unit_notation_accepted"] = accepted
    return result
