"""Ŝ: 칸 구조 재현도 (2차, 설계서 9절). 예시 그림과 서식 렌더를 같은 선 검출로 재서 비교한다.

가로선 위치로 그림을 가로 띠(행)로 나누고, 띠마다
  - 그 띠를 위아래로 관통하는 세로선의 가로 위치 (행마다 칸이 어떻게 나뉘는지),
  - 띠 윗변에 그어진 가로선 구간 (어느 칸이 위 칸과 합쳐졌는지)
을 틀 너비 기준 비율로 적어 띠 서명으로 삼는다. 두 그림의 띠 서명 열을 LCS 로 맞대
Ŝ = 2·일치 띠 수 / (띠 수 합). 행 높이·쪽 길이 차이에는 둔하고, 행마다 다른 칸 나뉨(불규칙 격자)·합친 칸에는 민감하다.

    python structure.py a_p1.png b_p1.png        # 두 그림의 Ŝ 와 띠 수
"""
from __future__ import annotations

import sys

import cv2
import numpy as np

TOL = 0.025          # 위치 일치 허용 (틀 너비 비율)
INK = 160            # 이보다 어두운 화소를 선 후보로 봄 (v7: 연회색 괘선은 놓침, expA_v7_results.md)


LINES = "v8"          # "v7": 고정 기준 INK. "v8": 배경 대비 기준 + 두께 제한 (docs/expA_v8_design.md A2)
BG_DELTA = 40        # v8: 배경(90 백분위)보다 이만큼 어두우면 선 후보
MAX_THICK = 4        # v8: 선으로 인정하는 최대 두께(px)


def segments(path):
    g = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    h, w = g.shape
    thr = INK if LINES == "v7" else float(np.percentile(g, 90)) - BG_DELTA
    ink = (g < thr).astype(np.uint8) * 255
    hk = cv2.getStructuringElement(cv2.MORPH_RECT, (max(40, w // 40), 1))
    vk = cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(30, h // 70)))
    hm = cv2.morphologyEx(ink, cv2.MORPH_OPEN, hk)
    vm = cv2.morphologyEx(ink, cv2.MORPH_OPEN, vk)
    H, V = [], []
    for m, out, horiz in ((hm, H, True), (vm, V, False)):
        n, _, st, _ = cv2.connectedComponentsWithStats(m, 8)
        for i in range(1, n):
            x, y, ww, hh, _ = st[i]
            if LINES != "v7" and (hh if horiz else ww) > MAX_THICK:
                continue
            out.append((x, x + ww, y + hh / 2) if horiz else (y, y + hh, x + ww / 2))
    return H, V, w, h


def cluster(vals, gap):
    vals = sorted(vals)
    out = []
    for v in vals:
        if out and v - out[-1][-1] <= gap:
            out[-1].append(v)
        else:
            out.append([v])
    return [sum(c) / len(c) for c in out]


def bands(path):
    H, V, w, h = segments(path)
    if not H or not V:
        return []
    fx0 = min(min(s[0] for s in H), min(s[2] for s in V))
    fx1 = max(max(s[1] for s in H), max(s[2] for s in V))
    fw = max(1.0, fx1 - fx0)
    ys = cluster([s[2] for s in H], 4)
    out = []
    for ya, yb in zip(ys, ys[1:]):
        if yb - ya < 6:
            continue
        cuts = sorted((x - fx0) / fw for y0, y1, x in V if y0 <= ya + 4 and y1 >= yb - 4)
        top = sorted(((x0 - fx0) / fw, (x1 - fx0) / fw) for x0, x1, y in H if abs(y - ya) <= 4)
        merged = []
        for a, b in top:
            if merged and a - merged[-1][1] <= TOL:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        out.append((tuple(round(c, 3) for c in cluster(cuts, TOL / 2)), tuple((round(a, 3), round(b, 3)) for a, b in merged)))
    return out


def same_position(a, b):
    """(1차 탐색용) 세로선 위치까지 비교. 생성기가 열 너비를 그대로 재현하지 않아 충실 서식도 낮게 나옴 → 쓰지 않음."""
    (ca, ta), (cb, tb) = a, b
    if len(ca) != len(cb) or len(ta) != len(tb):
        return False
    return all(abs(x - y) <= TOL for x, y in zip(ca, cb)) and all(abs(x[0] - y[0]) <= TOL and abs(x[1] - y[1]) <= TOL for x, y in zip(ta, tb))


def same(a, b):
    """사전 등록 정의 (설계서 9.2): 띠의 칸 수와 윗변 가로선 구간 수가 같으면 같은 띠."""
    return len(a[0]) == len(b[0]) and len(a[1]) == len(b[1])


def lcs(a, b):
    m = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a)):
        for j in range(len(b)):
            m[i + 1][j + 1] = m[i][j] + 1 if same(a[i], b[j]) else max(m[i][j + 1], m[i + 1][j])
    return m[-1][-1]


def score(pages_a, pages_b):
    """쪽 목록끼리 Ŝ. 쪽 순서대로 짝짓고, 짝 없는 쪽의 띠는 불일치로 센다."""
    ba = [bands(p) for p in pages_a]
    bb = [bands(p) for p in pages_b]
    match = sum(lcs(x, y) for x, y in zip(ba, bb))
    tot = sum(map(len, ba)) + sum(map(len, bb))
    return (2 * match / tot if tot else None), sum(map(len, ba)), sum(map(len, bb))


if __name__ == "__main__":
    s, na, nb = score([sys.argv[1]], [sys.argv[2]])
    print(f"Ŝ {s:.3f}  띠 {na} vs {nb}")
