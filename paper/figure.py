from pathlib import Path
import json
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties

root = Path(__file__).parent
font = FontProperties(fname="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc")
fig, axs = plt.subplots(1, 2, figsize=(8.1, 2.75), layout="constrained")
for ax, (name, title) in zip(
    axs,
    [("korean_blocks", "하나은행 · 합성 숫자"), ("external", "FUNSD · 실제 스캔 문자")],
):
    rows = [
        r for r in json.loads((root / (name + ".json")).read_text()) if r["eligible"]
    ]
    vals = np.array(
        [
            [
                r["conditions"][i]["ocr"]
                if name == "korean_blocks"
                else r["conditions"][i]["ocr"][2]
                for i in [0, 2]
            ]
            for r in rows
        ]
    )
    for v in vals:
        ax.plot(
            [0, 1], v, "o-", color="#95a6b2", alpha=0.42, linewidth=0.6, markersize=2
        )
    ax.plot([0, 1], vals.mean(0), "o-", color="#075968", linewidth=2.8)
    ax.set(ylim=(-0.05, 1.05), xlim=(-0.17, 1.17), yticks=[0, 0.25, 0.5, 0.75, 1])
    ax.set_xticks([0, 1], ["원래 값", "두 값 교환"], fontproperties=font)
    ax.set_title(f"{title} (n={len(rows)})", fontproperties=font)
    ax.grid(axis="y", alpha=0.2)
    ax.spines[["top", "right"]].set_visible(False)
axs[0].set_ylabel("원본 전체 대비 값 확인율", fontproperties=font)
fig.savefig(root / "paired.png", dpi=200)
