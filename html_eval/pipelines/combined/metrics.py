"""The metrics `pipelines.combined` runs: the same functions each metric's __main__ hands to cli.main,
plus what the combined report reads (collect, overall_of, page_items, sub-score names)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from ..m1_semantic import driver as m1_driver, report as m1_report
from ..m2_local import driver as m2_driver, report as m2_report
from ..m3_global import driver as m3_driver, report as m3_report


@dataclass(frozen=True)
class Metric:
    key: str                 # folder name under <out> and the result's key in collect() rows
    title: str
    measure: Callable        # measure(run_dir, cfg) -> dict
    result_file: str
    render: Callable         # render(out) -> report.html path
    collect: Callable        # collect(out) -> rows
    overall_of: Callable     # overall_of(result) -> {"score", "defects", "parts"} | None
    page_items: Callable     # page_items(row) -> htmlkit.page_overview items
    names: dict              # part key -> label, in display order


METRICS = {
    "m1": Metric("m1", "M1 추출 스키마", m1_driver.run, "m1.json", m1_report.render, m1_report.collect,
                 m1_report.overall_of, m1_report.page_items, m1_report.NAMES),
    "m2": Metric("m2", "M2 국소", m2_driver.run, "m2.json", m2_report.render, m2_report.collect,
                 m2_report.overall_of, m2_report.page_items, m2_report.NAMES),
    "m3": Metric("m3", "M3 전역", m3_driver.run, "m3.json", m3_report.render, m3_report.collect,
                 m3_report.overall_of, m3_report.page_items, m3_report.NAMES),
}


def parse(text: str | None) -> list[str]:
    """'m1,m3' -> ['m1', 'm3'] in the order given; empty -> all."""
    keys = [k.strip().lower() for k in (text or "").split(",") if k.strip()] or list(METRICS)
    bad = [k for k in keys if k not in METRICS]
    if bad:
        raise ValueError(f"unknown metric(s) {', '.join(bad)}; choose from {', '.join(METRICS)}")
    return list(dict.fromkeys(keys))
