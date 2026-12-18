"""Turn the model's boundary pairs into the common-lattice alignment calc.compare expects.

The model only says which source boundary is the same separator as which
generated boundary: pairs [source edge index, generated edge index] per axis.
Python builds the ordered common lattice:
  - both outer boundaries must be paired (first-first, last-last);
  - pairs must keep order on both sides (no crossing, no reuse);
  - between two consecutive paired boundaries, the unpaired boundaries of both
    sides are new lattice lines, placed in order of their position normalized
    to each side's outer boundaries (source first on a tie).
Interleaving only orders lines that were left unpaired; it never decides
which boundaries correspond, so it does not choose a mapping by similarity.
"""
from __future__ import annotations


class LatticeError(ValueError):
    pass


def axis_map(pairs: list[list[int]], ref_edges: list[float], cand_edges: list[float]) -> dict:
    """{"ref": [common id per source edge], "cand": [common id per generated edge]}."""
    n, k = len(ref_edges), len(cand_edges)
    ps = sorted((int(i), int(j)) for i, j in pairs)
    if not ps or ps[0] != (0, 0) or ps[-1] != (n - 1, k - 1):
        raise LatticeError("outer boundaries must be paired first-first and last-last")
    for (i0, j0), (i1, j1) in zip(ps, ps[1:]):
        if i1 <= i0 or j1 <= j0:
            raise LatticeError(f"boundary pairs cross or repeat: {[i0, j0]} and {[i1, j1]}")

    def norm(edges, i):
        return (edges[i] - edges[0]) / (edges[-1] - edges[0])

    ref, cand = [None] * n, [None] * k
    next_id = 0
    for (i0, j0), (i1, j1) in zip(ps, ps[1:] + [(None, None)]):
        ref[i0] = cand[j0] = next_id
        next_id += 1
        if i1 is None:
            break
        lines = [(norm(ref_edges, i), 0, i) for i in range(i0 + 1, i1)] + \
                [(norm(cand_edges, j), 1, j) for j in range(j0 + 1, j1)]
        for _, side, idx in sorted(lines):
            if side == 0:
                ref[idx] = next_id
            else:
                cand[idx] = next_id
            next_id += 1
    return {"ref": ref, "cand": cand}


def alignment(axes: dict, src_grid: dict, gen_grid: dict) -> dict:
    """calc.compare's alignment argument from checked edge pairs and both grids."""
    return {"x": axis_map(axes["x"], src_grid["x_edges"], gen_grid["x_edges"]),
            "y": axis_map(axes["y"], src_grid["y_edges"], gen_grid["y_edges"]),
            "evidence": axes["evidence"]}
