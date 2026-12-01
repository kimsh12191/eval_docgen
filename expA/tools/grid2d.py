"""Ĝ: 그림에서 뽑은 2차원 칸 격자로 GriTS_Top 을 계산한다 (설계서 10.1).

    python grid2d.py a_p1.png b_p1.png [--explain out.png]

- 괘선 검출은 structure.segments 와 같다.
- 틀 너비 90% 이상 가로선으로 구역을 나누고, 구역마다 격자(가로선 y · 세로선 x)를 만든다.
  이웃 격자칸 경계를 50% 이상 덮는 괘선이 없으면 같은 칸(병합)으로 본다.
- 격자칸 (i, j) 의 상대 박스 [θ−j, ρ−i, θ−j+β, ρ−i+α] IoU 를 f 로 하는 factored 2D-MSS (Smock et al., GriTS).
- 구역 열은 DP 로 맞춘다. Ĝ = 2·Σf / (|A| + |B|).
"""
from __future__ import annotations

import sys

import numpy as np

from structure import cluster, segments

XTOL = 0.015       # 세로선 묶음 (틀 너비 비율)
YTOL = 4           # 가로선 묶음 (px)
MIN_GAP = 6        # 이보다 좁은 행·열은 겹선으로 보고 버림
COVER = 0.5        # 경계를 이 비율 이상 덮어야 괘선으로 인정
FULL = 0.9         # 구역 나눔 가로선의 최소 길이 (틀 너비 비율)
MIN_CELLS = 15     # 보류 규칙 (설계서 10.1-6)


def frame(H, V):
    fx0 = min(min(s[0] for s in H), min(s[2] for s in V))
    fx1 = max(max(s[1] for s in H), max(s[2] for s in V))
    return fx0, max(1.0, fx1 - fx0)


def overlap(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def section_grid(H, V, ya, yb, fx0, fw):
    """구역 [ya, yb] 의 격자: (ys, xs, boxes[R,C,4] 상대 박스)."""
    ys = [y for y in cluster([s[2] for s in H if ya - YTOL <= s[2] <= yb + YTOL], YTOL)]
    vin = [s for s in V if overlap(s[0], s[1], ya, yb) >= MIN_GAP]
    xs = cluster([s[2] for s in vin], XTOL * fw)
    ys = [y for i, y in enumerate(ys) if i == 0 or y - ys[i - 1] >= MIN_GAP]
    xs = [x for i, x in enumerate(xs) if i == 0 or x - xs[i - 1] >= MIN_GAP]
    R, C = len(ys) - 1, len(xs) - 1
    if R < 1 or C < 1:
        return None
    parent = list(range(R * C))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        parent[find(a)] = find(b)

    for r in range(R):
        for c in range(C):
            if c + 1 < C:   # 오른쪽 경계: 세로선 xs[c+1] 이 이 행을 덮나
                x = xs[c + 1]; y0, y1 = ys[r], ys[r + 1]
                cov = sum(overlap(s[0], s[1], y0, y1) for s in vin if abs(s[2] - x) <= XTOL * fw)
                if cov < COVER * (y1 - y0):
                    union(r * C + c, r * C + c + 1)
            if r + 1 < R:   # 아래 경계: 가로선 ys[r+1] 이 이 열을 덮나
                y = ys[r + 1]; x0, x1 = xs[c], xs[c + 1]
                cov = sum(overlap(s[0], s[1], x0, x1) for s in H if abs(s[2] - y) <= YTOL)
                if cov < COVER * (x1 - x0):
                    union(r * C + c, (r + 1) * C + c)
    comp = {}
    for r in range(R):
        for c in range(C):
            k = find(r * C + c)
            r0, c0, r1, c1 = comp.get(k, (r, c, r, c))
            comp[k] = (min(r0, r), min(c0, c), max(r1, r), max(c1, c))
    boxes = np.zeros((R, C, 4))
    for r in range(R):
        for c in range(C):
            r0, c0, r1, c1 = comp[find(r * C + c)]
            boxes[r, c] = (c0 - c, r0 - r, c1 + 1 - c, r1 + 1 - r)
    return ys, xs, boxes


def grids(path, sections=True, *, table_rules=False):
    H, V, w, h = segments(path)
    if table_rules and V:
        # Exterior horizontal rules (e.g. a page footer) must not set the table frame.
        top = min(line[0] for line in V) - YTOL
        bottom = max(line[1] for line in V) + YTOL
        H = [line for line in H if top <= line[2] <= bottom]
    if not H or not V:
        return []
    fx0, fw = frame(H, V)
    allys = sorted(s[2] for s in H)
    if sections:
        cuts = cluster([s[2] for s in H if s[1] - s[0] >= FULL * fw], YTOL)
        bounds = sorted(set([allys[0]] + cuts + [allys[-1]]))
    else:
        bounds = [allys[0], allys[-1]]
    out = []
    for ya, yb in zip(bounds, bounds[1:]):
        if yb - ya < MIN_GAP:
            continue
        g = section_grid(H, V, ya, yb, fx0, fw)
        if g:
            out.append(g)
    return out


def iou4(A, B):
    """A[Ra,Ca,4], B[Rb,Cb,4] → F[Ra,Ca,Rb,Cb]."""
    a = A[:, :, None, None, :]; b = B[None, None, :, :, :]
    ix = np.clip(np.minimum(a[..., 2], b[..., 2]) - np.maximum(a[..., 0], b[..., 0]), 0, None)
    iy = np.clip(np.minimum(a[..., 3], b[..., 3]) - np.maximum(a[..., 1], b[..., 1]), 0, None)
    inter = ix * iy
    area = lambda z: (z[..., 2] - z[..., 0]) * (z[..., 3] - z[..., 1])
    return inter / (area(a) + area(b) - inter)


def mss1d_all(F):
    """F[P,Q,m,n] → 각 (P,Q) 마다 길이 m·n 서열 맞춤의 최대 Σ (LCS 꼴 DP), 벡터화."""
    P, Q, m, n = F.shape
    M = np.zeros((P, Q, m + 1, n + 1))
    for j in range(m):
        for l in range(n):
            M[:, :, j + 1, l + 1] = np.maximum(M[:, :, j, l] + F[:, :, j, l], np.maximum(M[:, :, j, l + 1], M[:, :, j + 1, l]))
    return M[:, :, m, n]


def align(S):
    """S[m,n] 쌍 점수로 순서 보존 맞춤 → 짝 목록."""
    m, n = S.shape
    D = np.zeros((m + 1, n + 1))
    for i in range(m):
        for k in range(n):
            D[i + 1, k + 1] = max(D[i, k] + S[i, k], D[i, k + 1], D[i + 1, k])
    pairs, i, k = [], m, n
    while i > 0 and k > 0:
        if np.isclose(D[i, k], D[i - 1, k - 1] + S[i - 1, k - 1]) and S[i - 1, k - 1] > 0:
            pairs.append((i - 1, k - 1)); i -= 1; k -= 1
        elif D[i, k] == D[i - 1, k]:
            i -= 1
        else:
            k -= 1
    return pairs[::-1]


def grits_top(A, B):
    """factored 2D-MSS. (Σf, 정렬된 행 짝, 열 짝, F)."""
    F = iou4(A, B)                                    # [Ra,Ca,Rb,Cb]
    rows = align(mss1d_all(F.transpose(0, 2, 1, 3)))   # 행 짝: 각 행 쌍에서 열 맞춤
    cols = align(mss1d_all(F.transpose(1, 3, 0, 2)))   # 열 짝: 각 열 쌍에서 행 맞춤
    s = sum(F[i, j, k, l] for i, k in rows for j, l in cols)
    return s, rows, cols, F


def score(pages_a, pages_b, sections=True, *, table_rules=False):
    """Ĝ. 반환: (Ĝ 또는 None(보류), A 격자칸 수, B 격자칸 수, 설명용 정보)."""
    ga = [g for p in pages_a for g in grids(p, sections, table_rules=table_rules)]
    gb = [g for p in pages_b for g in grids(p, sections, table_rules=table_rules)]
    na = sum(g[2].shape[0] * g[2].shape[1] for g in ga)
    nb = sum(g[2].shape[0] * g[2].shape[1] for g in gb)
    if na < MIN_CELLS:
        return None, na, nb, None
    S = np.zeros((len(ga), len(gb)))
    cache = {}
    for p, a in enumerate(ga):
        for q, b in enumerate(gb):
            cache[p, q] = grits_top(a[2], b[2])
            S[p, q] = cache[p, q][0]
    sec = align(S) if len(ga) and len(gb) else []
    total = sum(S[p, q] for p, q in sec)
    return 2 * total / (na + nb) if na + nb else None, na, nb, (ga, gb, sec, cache)


def explain(page_a, page_b, out_png):
    """한 쪽짜리 두 그림: A 위에 f < 1 인 격자칸을 빨갛게 (맞춰지지 않은 칸은 진하게)."""
    from PIL import Image, ImageDraw
    g, na, nb, info = score([page_a], [page_b])
    im = Image.open(page_a).convert("RGB")
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); dr = ImageDraw.Draw(ov)
    ga, gb, sec, cache = info
    matched = {p: q for p, q in sec}
    for p, (ys, xs, boxes) in enumerate(ga):
        R, C = boxes.shape[:2]
        f = np.zeros((R, C))
        if p in matched:
            _, rows, cols, F = cache[p, matched[p]]
            rk, cl = dict(rows), dict(cols)
            for i in range(R):
                for j in range(C):
                    if i in rk and j in cl:
                        f[i, j] = F[i, j, rk[i], cl[j]]
        for i in range(R):
            for j in range(C):
                if f[i, j] < 0.999:
                    a = int(200 * (1 - f[i, j])) + 40
                    dr.rectangle([xs[j], ys[i], xs[j + 1], ys[i + 1]], fill=(255, 0, 0, min(a, 170)))
    Image.alpha_composite(im.convert("RGBA"), ov).convert("RGB").save(out_png)
    return g


if __name__ == "__main__":
    a, b = sys.argv[1], sys.argv[2]
    g, na, nb, _ = score([a], [b])
    gp = score([a], [b], sections=False)[0]
    print(f"Ĝ {g if g is None else round(g, 3)}  Ĝ_page {gp if gp is None else round(gp, 3)}  격자칸 {na} vs {nb}")
    if "--explain" in sys.argv:
        explain(a, b, sys.argv[sys.argv.index("--explain") + 1])
