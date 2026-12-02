"""Rebuild the complete-triple sample catalog and statistics; never render HTML."""
import argparse
import collections
import csv
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE_ROLES = {"reference_html", "synthetic_reference", "archived_input_html"}


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def paths(value):
    return [item for item in value.split(";") if item]


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def classify(row):
    """Missing source evidence cannot be supplied by the candidate's own render."""
    if row["role"] in SOURCE_ROLES:
        return "reference_material"
    source = paths(row["source_image"])
    renders = paths(row["render_images"])
    if not source:
        return "missing_source_and_render" if not renders else "source_unconfirmed"
    if not renders:
        return "missing_render"
    for path in source + [row["html_path"]] + renders:
        if not path or not (ROOT / path).is_file():
            return "missing_file"
    if not row["html_path"].startswith("paired/"):
        return "outside_paired_collection"
    return "complete"


def build():
    rows = read_csv(ROOT / "pairs.csv")
    samples = []
    exclusions = []
    for row in rows:
        status = classify(row)
        if status != "complete":
            if row["role"] == "synthetic_reference":
                continue  # A source render is not its own generated sample.
            if status == "reference_material":
                status = "source_html_without_original_image"
            if row["status"] == "missing_historical_png":
                status = "missing_historical_source_and_render"
            exclusions.append({"dataset": row["dataset"], "document_id": row["doc"],
                               "role": row["role"], "html_path": row["html_path"],
                               "reason": status, "note": row["note"]})
            continue
        html = Path(row["html_path"])
        source = paths(row["source_image"])
        render = paths(row["render_images"])
        alternate = [str(Path(p).with_name("example_x2.png")) for p in source
                     if Path(p).name == "example_x1.png"]
        alternate = [p for p in alternate if (ROOT / p).is_file()]
        render_primary = [p for p in render if not Path(p).stem.endswith("_x2")]
        render_alternate = [p for p in render if p not in render_primary]
        model = "model_generation" in row["role"]
        samples.append({
            "sample_id": f"{row['dataset']}/{row['doc']}/{html.stem}",
            "dataset": row["dataset"], "document_id": row["doc"],
            "source_kind": "real_document_image" if row["dataset"] == "v9" else "synthetic_reference_render",
            "candidate_kind": "model_generation" if model else "controlled_variant",
            "original_role": row["role"],
            "generator": html.stem.removeprefix("gen_") if model else "",
            "variant": html.stem,
            "source_primary_images": ";".join(source),
            "source_alternate_images": ";".join(alternate),
            "source_html": row["source_html"],
            "generated_html": row["html_path"],
            "render_primary_images": ";".join(render_primary),
            "render_alternate_images": ";".join(render_alternate),
            "status": "complete", "note": row["note"],
        })
    ids = [row["sample_id"] for row in samples]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate sample ID")
    write_csv(ROOT / "samples.csv", samples)
    write_csv(ROOT / "unpaired" / "excluded_html.csv", exclusions)
    return samples, exclusions


def write_csv(path, rows):
    if not rows:
        raise ValueError("Cannot write an empty catalog without a declared schema")
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def describe(samples):
    originals = {(r["dataset"], r["document_id"]) for r in samples}
    source_primary = {p for r in samples for p in paths(r["source_primary_images"])}
    source_alternate = {p for r in samples for p in paths(r["source_alternate_images"])}
    primary = {p for r in samples for p in paths(r["render_primary_images"])}
    alternate = {p for r in samples for p in paths(r["render_alternate_images"])}
    html = {r["generated_html"] for r in samples}
    signatures = {(tuple(digest(p) for p in paths(r["source_primary_images"])),
                   digest(r["generated_html"]),
                   tuple(digest(p) for p in paths(r["render_primary_images"]))) for r in samples}
    dimensions = collections.Counter()
    for p in sorted(source_primary | source_alternate | primary | alternate):
        data = (ROOT / p).read_bytes()
        if data[:8] != b"\x89PNG\r\n\x1a\n":
            raise ValueError("Expected a PNG image: " + p)
        width, height = struct.unpack(">II", data[16:24])
        dimensions[f"{width}x{height}"] += 1
    return {
        "source_documents": len(originals), "logical_samples": len(samples),
        "model_generations": sum(r["candidate_kind"] == "model_generation" for r in samples),
        "controlled_variants": sum(r["candidate_kind"] == "controlled_variant" for r in samples),
        "generated_html_files": len(html),
        "unique_generated_html_sha256": len({digest(p) for p in html}),
        "unique_primary_triple_signatures": len(signatures),
        "source_primary_images": len(source_primary), "source_alternate_images": len(source_alternate),
        "generated_primary_images": len(primary), "generated_alternate_images": len(alternate),
        "image_dimensions": dict(sorted(dimensions.items())),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    samples, exclusions = build()
    document_rows = []
    for dataset, document in sorted({(r['dataset'], r['document_id']) for r in samples}):
        subset = [r for r in samples if r['dataset'] == dataset and r['document_id'] == document]
        summary = describe(subset)
        document_rows.append({'dataset': dataset, 'document_id': document,
                              'source_kind': subset[0]['source_kind'],
                              **{key: value for key, value in summary.items() if key != 'image_dimensions'}})
    write_csv(ROOT / 'document_statistics.csv', document_rows)
    inventory = read_csv(ROOT / "inventory.csv")
    for row in inventory:
        path = ROOT / row["path"]
        if not path.is_file() or digest(row["path"]) != row["sha256"]:
            raise ValueError("Missing or changed original asset: " + row["path"])
    other_groups = {}
    for row in inventory:
        if row['collection'] != 'unpaired':
            continue
        group = '/'.join(Path(row['path']).parts[1:3])
        counts = other_groups.setdefault(group, {'files': 0, 'html': 0, 'images': 0})
        counts['files'] += 1
        counts['html'] += row['kind'] == 'html'
        counts['images'] += row['kind'] in {'png', 'jpg', 'jpeg', 'webp'}
    statistics = {
        "scope": "Current repository assets; resolution variants and controls are not independent source documents",
        "rule": "A candidate requires a separately identified source image, generated HTML, and generated render(s)",
        "complete": describe(samples),
        "by_dataset": {key: describe([r for r in samples if r["dataset"] == key])
                       for key in sorted({r["dataset"] for r in samples})},
        "generators": dict(collections.Counter(r["generator"] for r in samples if r["generator"])),
        "unpaired_groups": dict(sorted(other_groups.items())),
        "excluded_html_rows": len(exclusions),
        "exclusion_reasons": dict(collections.Counter(r["reason"] for r in exclusions)),
        "preserved_assets": len(inventory),
        "preserved_assets_by_collection": dict(collections.Counter(r["collection"] for r in inventory)),
        "all_original_asset_hashes_match": True,
    }
    (ROOT / "statistics.json").write_text(json.dumps(statistics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(statistics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
