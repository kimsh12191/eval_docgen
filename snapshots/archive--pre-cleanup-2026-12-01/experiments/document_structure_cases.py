"""Create the independent region readings and image controls used by the six-metric gallery."""

import argparse
import json
from copy import deepcopy
from pathlib import Path

from PIL import Image

from document_structure import score_document_structure

REPO = Path(__file__).resolve().parents[1]

# The generated image and source image were reviewed separately. The wide
# bands describe major regions; these are visual annotations, not OCR output.
BUILDING_SOURCE = [
    ("문서 제목", (0.30, 0.10, 0.78, 0.17)),
    ("건축물 기본정보", (0.08, 0.19, 0.94, 0.46)),
    ("건축물·소유자 현황", (0.08, 0.46, 0.94, 0.70)),
    ("발급 확인", (0.08, 0.71, 0.94, 0.91)),
]
BUILDING_GENERATED = [
    ("문서 제목", (0.35, 0.11, 0.72, 0.18)),
    ("건축물 기본정보", (0.065, 0.19, 0.94, 0.46)),
    ("건축물·소유자 현황", (0.065, 0.46, 0.94, 0.70)),
    ("발급 확인", (0.065, 0.71, 0.94, 0.90)),
]
PENSION_BASE = [
    ("문서 제목·확인", (0.07, 0.01, 0.94, 0.082)),
    ("전산 인자란", (0.073, 0.084, 0.928, 0.200)),
    ("기본정보", (0.073, 0.200, 0.928, 0.280)),
    ("계속성 운용지시", (0.073, 0.289, 0.928, 0.646)),
    ("일회성 운용지시", (0.073, 0.646, 0.928, 0.770)),
    ("금융소비자 확인", (0.073, 0.771, 0.928, 0.950)),
]
PENSION_REFLOW = [
    ("문서 제목·확인", (0.07, 0.01, 0.94, 0.082)),
    ("전산 인자란", (0.073, 0.084, 0.928, 0.193)),
    ("기본정보", (0.073, 0.195, 0.928, 0.282)),
    ("계속성 운용지시", (0.073, 0.301, 0.630, 0.652)),
    ("일회성 운용지시", (0.647, 0.319, 0.928, 0.465)),
    ("금융소비자 확인", (0.073, 0.662, 0.928, 0.851)),
]
PENSION_CROPPED = [
    ("문서 제목·확인", (0.03, 0.01, 0.96, 0.09)),
    ("전산 인자란", (0.03, 0.11, 0.96, 0.225)),
    ("기본정보", (0.03, 0.229, 0.98, 0.484)),
    ("계속성 운용지시", (0.03, 0.495, 0.98, 0.810)),
    ("일회성 운용지시", (0.03, 0.816, 0.97, 0.929)),
]


def read(items, *, complete=True):
    return {
        "complete": complete,
        "regions": [
            {"id": f"r{i}", "role": role, "page": 1, "order": i, "box": list(box)}
            for i, (role, box) in enumerate(items, 1)
        ],
    }


def recompose(image, top, bottom, *, gap_before=None, gap=0):
    """Reorder unchanged image strips or add a large white gap."""
    w, h = image.size
    target = Image.new("RGB", (w, h + gap), "white")
    cut = round(top * h)
    end = round(bottom * h)
    if gap_before is not None:
        seam = round(gap_before * h)
        target.paste(image.crop((0, 0, w, seam)), (0, 0))
        target.paste(image.crop((0, seam, w, h)), (0, seam + gap))
        return target, lambda y: (y * h + (gap if y >= gap_before else 0)) / (h + gap)
    target.paste(image, (0, 0))
    seam = round(PENSION_BASE[4][1][1] * h)
    target.paste(image.crop((0, seam, w, end)), (0, cut))
    target.paste(image.crop((0, cut, w, seam)), (0, cut + end - seam))
    return target, None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    data = REPO / "expA/data_v9"
    original = Image.open(data / "hana_pension/gen_opus_x1.png").convert("RGB")
    swap, _ = recompose(original, 0.289, 0.770)
    swap.save(args.output / "section-swap.png")
    shifted, transform = recompose(original, 0, 0, gap_before=0.646, gap=310)
    shifted.save(args.output / "section-gap.png")
    swapped_regions = [
        *PENSION_BASE[:3],
        ("일회성 운용지시", (0.073, 0.289, 0.928, 0.413)),
        ("계속성 운용지시", (0.073, 0.413, 0.928, 0.770)),
        PENSION_BASE[5],
    ]
    gap_regions = [
        (
            role,
            (
                l,
                transform(t),
                r,
                transform(b) if b != 0.646 else b * original.height / shifted.height,
            ),
        )
        for role, (l, t, r, b) in PENSION_BASE
    ]
    cases = {
        "building_actual": (read(BUILDING_SOURCE), read(BUILDING_GENERATED)),
        "pension_swapped": (read(PENSION_BASE), read(swapped_regions)),
        "pension_reflow": (read(PENSION_BASE), read(PENSION_REFLOW)),
        "pension_cropped": (read(PENSION_BASE), read(PENSION_CROPPED, complete=False)),
        "pension_gap": (read(PENSION_BASE), read(gap_regions)),
    }
    (args.output / "structure-results.json").write_text(
        json.dumps(
            {
                name: {
                    "source": a,
                    "candidate": b,
                    "scores": score_document_structure(a, b),
                }
                for name, (a, b) in cases.items()
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
