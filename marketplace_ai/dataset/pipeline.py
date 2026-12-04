"""Plan, build and verify the v0.2 dataset and its separate review sample."""

import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from PIL import Image, __version__ as pillow_version

from .annotations import review_counts, template_bytes, write_template
from .config import SPLITS, TRANSFORMS, Config
from .files import json_bytes, write_atomic
from .images import ImageInfo, inspect_image, oriented_rgb, variants
from .partition import assign_partitions, review_sample
from .sources import ABO_CREDIT, ABO_LICENSE, ABO_LICENSE_URL, Source, acquire_original, select_sources


SCHEMA_VERSION = 1
DATASET_VERSION = "0.2.0"
WORKERS = 4


def plan_dataset(abo_root: Path, output: Path, config: Config):
    if output.is_relative_to(abo_root) or abo_root.is_relative_to(output):
        raise ValueError("Use a dataset output directory separate from the ABO input directory.")
    path = output / "selection.json"
    if not path.exists() and output.exists() and any(output.iterdir()):
        raise ValueError(f"Choose a new or empty dataset output directory: {output}")
    sources, fingerprints = select_sources(abo_root, config)
    selection = {
        "dataset_version": DATASET_VERSION,
        "pillow_version": pillow_version,
        "configuration": asdict(config),
        "input_sha256": fingerprints,
        "planned_by_category": dict(Counter(source.product_type for source in sources)),
        "sources": [asdict(source) for source in sources],
    }
    content = json_bytes(selection)
    if path.exists() and path.read_bytes() != content:
        raise ValueError(f"Selection, configuration or input versions changed. Choose another output directory: {output}")
    if not path.exists():
        write_atomic(path, content)
    return sources, selection


def _record(source: Source, info: ImageInfo, parent: str, name: str, severity: int, params: dict):
    original = name == "original"
    asset_id = source.image_id if original else f"{source.image_id}--{name}-{severity}"
    suffix = "jpg" if info.format == "JPEG" else "png"
    return {
        "schema_version": SCHEMA_VERSION,
        "asset_id": asset_id,
        "source_image_id": source.image_id,
        "product_id": source.product_id,
        "product_type": source.product_type,
        "source_url": source.url,
        "source_sha256": parent,
        "attribution": ABO_CREDIT,
        "license": ABO_LICENSE,
        "license_url": ABO_LICENSE_URL,
        "path": source.relative_path if original else f"variants/{asset_id}.{suffix}",
        "transform": name,
        "severity": severity,
        "parameters": params,
        "label_origin": "unlabeled_original" if original else "synthetic",
        **asdict(info),
    }


def _summary(rows, selection, manifest):
    originals = [row for row in rows if row["transform"] == "original"]
    return {
        "dataset_version": DATASET_VERSION,
        "schema_version": SCHEMA_VERSION,
        "selection_sha256": sha256(json_bytes(selection)).hexdigest(),
        "manifest_sha256": sha256(manifest).hexdigest(),
        "originals": len(originals),
        "variants": len(rows) - len(originals),
        "by_category": dict(Counter(row["product_type"] for row in originals)),
        "by_split": {
            split: {
                "originals": sum(row["split"] == split for row in originals),
                "variants": sum(row["split"] == split and row["transform"] != "original" for row in rows),
                "groups": len({row["group_id"] for row in originals if row["split"] == split}),
            }
            for split in SPLITS
        },
    }


def _generate_source(source: Source, info: ImageInfo, output: Path, config: Config) -> list[dict]:
    original_bytes = (output / source.relative_path).read_bytes()
    if sha256(original_bytes).hexdigest() != info.sha256:
        raise ValueError(f"Original bytes changed during this run: {source.image_id}.")
    rows = [_record(source, info, info.sha256, "original", 0, {})]
    with Image.open(BytesIO(original_bytes)) as image:
        original = oriented_rgb(image)
    for name, severity, params, content in variants(original, config.transforms):
        variant = _record(source, inspect_image(content), info.sha256, name, severity, params)
        write_atomic(output / variant["path"], content)
        rows.append(variant)
    return rows


def build_dataset(abo_root: Path, output: Path, config: Config, offline: bool, timeout: float):
    sources, selection = plan_dataset(abo_root, output, config)
    print(f"Planned {len(sources)} ABO originals in {len(selection['planned_by_category'])} categories.", flush=True)
    originals, acquired, failures = {}, Counter(), []
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        jobs = {pool.submit(acquire_original, source, abo_root, output, offline, timeout): source for source in sources}
        for future in as_completed(jobs):
            source = jobs[future]
            try:
                info, status = future.result()
            except OSError as exc:
                failures.append(str(exc))
                continue
            originals[source.image_id] = info
            acquired[status] += 1
            if len(originals) % 20 == 0 or len(originals) == len(sources):
                print(f"Validated {len(originals)}/{len(sources)} originals.", flush=True)
    if failures:
        details = "\n".join(sorted(failures)[:3])
        raise OSError(f"Acquired {len(originals)}/{len(sources)} originals. {len(failures)} missing.\n{details}")

    rows = []
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        jobs = [pool.submit(_generate_source, source, originals[source.image_id], output, config) for source in sources]
        # Read results in selection order independently of worker completion order.
        for index, future in enumerate(jobs, start=1):
            rows.extend(future.result())
            if index % 20 == 0 or index == len(sources):
                print(f"Generated variants for {index}/{len(sources)} originals.", flush=True)

    partitions = assign_partitions(rows, config)
    for row in rows:
        row["group_id"], row["split"] = partitions[row["source_image_id"]]
    sample = review_sample(rows, config.annotation_size, config.seed)
    annotations = review_counts(output, sample)
    manifest = b"".join(map(json_bytes, rows))
    summary = _summary(rows, selection, manifest)
    write_template(output, sample)
    write_atomic(output / "manifest.jsonl", manifest)
    write_atomic(output / "dataset.json", json_bytes(summary))
    return summary | {"acquisition": dict(acquired), "annotations": annotations}


def _validate_asset(output, source, row, source_hash, config):
    path = (output / row["path"]).resolve()
    if not path.is_relative_to(output) or Path(row["path"]).is_absolute():
        raise ValueError(f"Asset path is outside the dataset: {row['path']}.")
    info = inspect_image(path.read_bytes())
    name, severity, params = row["transform"], row["severity"], row["parameters"]
    if name == "original":
        if (severity, params, info.width, info.height, info.sha256) != (0, {}, source.width, source.height, source_hash):
            raise ValueError(f"Inconsistent original: {row['asset_id']}.")
    else:
        if name not in TRANSFORMS or type(severity) is not int or not 1 <= severity <= len(config.transforms[name]):
            raise ValueError(f"Unexpected transformation or severity: {row['asset_id']}.")
        expected = {TRANSFORMS[name]: config.transforms[name][severity - 1]}
        if name == "resolution_reduction":
            expected["resampling"] = "lanczos"
        if name == "jpeg_compression":
            expected["subsampling"] = "4:2:0"
        if params != expected or info.format != ("JPEG" if name == "jpeg_compression" else "PNG"):
            raise ValueError(f"Unexpected transformation parameters or format: {row['asset_id']}.")
    checked = _record(source, info, source_hash, name, severity, params)
    if row != checked | {"group_id": row["group_id"], "split": row["split"]}:
        raise ValueError(f"Asset bytes or provenance do not match the manifest: {row['asset_id']}.")


def validate_dataset(output: Path):
    selection = json.loads((output / "selection.json").read_bytes())
    config = Config(**selection["configuration"])
    sources = {row["image_id"]: Source(**row) for row in selection["sources"]}
    manifest = (output / "manifest.jsonl").read_bytes()
    summary = json.loads((output / "dataset.json").read_bytes())
    if summary["manifest_sha256"] != sha256(manifest).hexdigest():
        raise ValueError("Manifest checksum differs from dataset.json.")
    rows = [json.loads(line) for line in manifest.splitlines()]
    originals = {row["source_image_id"]: row["sha256"] for row in rows if row["transform"] == "original"}
    expected = {("original", 0)} | {
        (name, level) for name, levels in config.transforms.items() for level in range(1, len(levels) + 1)
    }
    coverage = Counter((row["source_image_id"], row["transform"], row["severity"]) for row in rows)
    if coverage != Counter((source, name, level) for source in sources for name, level in expected):
        raise ValueError("The manifest is missing or repeating originals or variants.")
    if summary != _summary(rows, selection, manifest):
        raise ValueError("The dataset summary differs from the manifest or selection.")
    assignments = assign_partitions(rows, config)
    for row in rows:
        source_id = row["source_image_id"]
        if (row["group_id"], row["split"]) != assignments[source_id]:
            raise ValueError(f"Incorrect group or split assignment: {row['asset_id']}.")
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        checks = []
        for row in rows:
            source_id = row["source_image_id"]
            checks.append(pool.submit(_validate_asset, output, sources[source_id], row, originals[source_id], config))
        for check in checks:
            check.result()
    sample = review_sample(rows, config.annotation_size, config.seed)
    if (output / "annotation_template.csv").read_bytes() != template_bytes(sample):
        raise ValueError("Annotation template differs from the deterministic review sample.")
    return summary | {"annotations": review_counts(output, sample)}
