"""정답 대용: HTML 표 트리의 TEDS-S (설계서 10.2). 구조만 본다 (글자 무시).

트리: 문서 → table → tr → td/th (레이블에 rowspan·colspan), 중첩 표는 td 아래에.
삽입·삭제 1, 바꿈은 레이블이 다르면 1. TEDS-S = 1 − 거리 / 큰 트리 노드 수.
"""
from __future__ import annotations

import sys

from apted import APTED, Config
from bs4 import BeautifulSoup


class Node:
    def __init__(self, label, children=None):
        self.label, self.children = label, children or []


class Cfg(Config):
    def rename(self, a, b):
        return 0 if a.label == b.label else 1

    def children(self, n):
        return n.children


def cell_label(td):
    return f"{td.name}:{td.get('rowspan', '1')}x{td.get('colspan', '1')}"


def table_node(t):
    rows = []
    for tr in t.find_all("tr"):
        if tr.find_parent("table") is not t:
            continue
        cells = []
        for td in tr.find_all(["td", "th"], recursive=False):
            kids = [table_node(x) for x in td.find_all("table") if x.find_parent(["td", "th"]) is td]
            cells.append(Node(cell_label(td), kids))
        rows.append(Node("tr", cells))
    return Node("table", rows)


def tree(html):
    soup = BeautifulSoup(html, "html.parser")
    tops = [t for t in soup.find_all("table") if t.find_parent("table") is None]
    return Node("doc", [table_node(t) for t in tops]), sum(len(t.find_all(["td", "th"])) for t in tops)


def size(n):
    return 1 + sum(size(c) for c in n.children)


def teds_s(html_a, html_b):
    """(TEDS-S 또는 None(기준 없음), A 칸 수, B 칸 수)."""
    ta, ca = tree(html_a)
    tb, cb = tree(html_b)
    if ca < 10 or cb < 10:
        return None, ca, cb
    d = APTED(ta, tb, Cfg()).compute_edit_distance()
    return 1 - d / max(size(ta), size(tb)), ca, cb


if __name__ == "__main__":
    a, b = (open(p, encoding="utf-8").read() for p in sys.argv[1:3])
    print(teds_s(a, b))
