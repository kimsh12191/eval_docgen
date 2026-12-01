"""필드 보존·관계 보존 짝짓기 v8 (docs/expA_v8_design.md A1).

- 구역 이름은 쓰지 않는다.
- 라벨이 같은 것끼리 묶어 순서를 지키는 정렬(DP)로 짝짓는다. 점수 = 1 + 머리글 낱말 Jaccard.
- 관계: 원본 묶음 안에서 머리글 조합이 유일한 칸은 짝끼리 비교, 머리글 조합까지 같은 칸들은 값 묶음(중복 허용 집합)으로 비교.
값은 짝짓기에 쓰지 않는다.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict

from fidelity import key, norm, ratio
from fidelity_v5 import canonical_value, prepare, unit


def tokens(headers):
    out = set()
    for h in headers:
        out |= {t for t in re.split(r"[\s,/·()]+", key(h)) if t}
    return out


def sim(a, b):
    ta, tb = tokens(a.get("headers", [])), tokens(b.get("headers", []))
    j = len(ta & tb) / len(ta | tb) if ta | tb else 1.0
    return 1.0 + j


def align(ref_idx, cand_idx, ref, cand):
    """순서 보존 최대 점수 정렬 → [(i, j)]."""
    m, n = len(ref_idx), len(cand_idx)
    D = [[0.0] * (n + 1) for _ in range(m + 1)]
    for p in range(m):
        for q in range(n):
            D[p + 1][q + 1] = max(D[p][q] + sim(ref[ref_idx[p]], cand[cand_idx[q]]), D[p][q + 1], D[p + 1][q])
    pairs, p, q = [], m, n
    while p and q:
        if abs(D[p][q] - (D[p - 1][q - 1] + sim(ref[ref_idx[p - 1]], cand[cand_idx[q - 1]]))) < 1e-9:
            pairs.append((ref_idx[p - 1], cand_idx[q - 1])); p -= 1; q -= 1
        elif D[p][q] == D[p - 1][q]:
            p -= 1
        else:
            q -= 1
    return pairs[::-1]


def same_value(a, b):
    if a["state"] != b["state"]:
        return False
    if a["state"] != "filled":
        return True
    va, vb = norm(a.get("value", "")), norm(b.get("value", ""))
    if va == vb:
        return True
    s = unit(a)
    return bool(s) and s == unit(b) and canonical_value(va, s) == canonical_value(vb, s)


def score(reference, candidate, form="", *, pool_repeated=True):
    ref = prepare(reference, form)["fields"]
    cand = prepare(candidate, form)["fields"]
    gr, gc = defaultdict(list), defaultdict(list)
    for i, r in enumerate(ref):
        gr[key(r["label"])].append(i)
    for j, c in enumerate(cand):
        gc[key(c["label"])].append(j)
    pairs = {}
    for lab, idx in gr.items():
        candidates = gc.get(lab, [])
        if not pool_repeated and len(idx) > 1 and candidates:
            ref_roles, cand_roles = defaultdict(list), defaultdict(list)
            for i in idx:
                ref_roles[key(ref[i]["section"])].append(i)
            for j in candidates:
                cand_roles[key(cand[j]["section"])].append(j)
            if "" not in ref_roles and ref_roles.keys() == cand_roles.keys():
                for role, members in ref_roles.items():
                    pairs.update(align(members, cand_roles[role], ref, cand))
                continue
        pairs.update(align(idx, candidates, ref, cand))
    # 구별 불가 묶음: 라벨 + 머리글 낱말 집합이 같은 원본 칸들. 짝 수는 그대로 두고, 값이 후보 묶음에 남아 있는 원본 칸부터
    # 짝으로 다시 배정한다 (값은 '어느 칸이 남았나'를 고르는 데만 쓰고, 필드 보존 개수에는 영향 없음).
    sig = lambda r: (key(r["label"]), frozenset(tokens(r.get("headers", []))))
    groups = defaultdict(list)
    for i, r in enumerate(ref):
        groups[sig(r) if pool_repeated else i].append(i)
    rel = {}
    for s_, members in groups.items():
        if len(members) == 1:
            i = members[0]
            if i in pairs:
                a, b = ref[i], cand[pairs[i]]
                rel[i] = "unreadable" if "unreadable" in (a["state"], b["state"]) else (
                    "correct" if same_value(a, b) else _kind(a, b))
            continue
        cands = [pairs[i] for i in members if i in pairs]
        for i in members:
            pairs.pop(i, None)
        pool = list(cands)
        order = sorted(members, key=lambda i: not any(same_value(ref[i], cand[j]) for j in pool))
        for i in order:
            if not pool:
                break
            j = next((j for j in pool if same_value(ref[i], cand[j])), pool[0])
            pool.remove(j)
            pairs[i] = j
            a, b = ref[i], cand[j]
            rel[i] = "unreadable" if "unreadable" in (a["state"], b["state"]) else (
                "correct" if same_value(a, b) else _kind(a, b))
    judged = [v for v in rel.values() if v != "unreadable"]
    fp = ratio(len(pairs), len(ref))
    final = reference["complete"] and candidate["complete"]
    return {"field_preservation": {**fp, "score": fp["score"] if final else None},
            "confirmed_field_fraction": fp,
            "relation_preservation_on_judged_matches": ratio(sum(v == "correct" for v in judged), len(judged)),
            "relation_counts": dict(Counter(rel.values())),
            "missing": [ref[i]["label"] for i in range(len(ref)) if i not in pairs],
            "details": [{"ref": i, "candidate": pairs.get(i), "relation": rel.get(i, "not_matched")} for i in range(len(ref))]}


def _kind(a, b):
    if a["state"] == "empty":
        return "unexpected_value"
    if b["state"] == "empty":
        return "missing_value"
    return "wrong_value"
