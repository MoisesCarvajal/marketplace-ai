"""A separate review table for human observations of unmodified images."""

import csv
from io import StringIO
from pathlib import Path

from .files import write_atomic


IDENTITY = ("asset_id", "source_image_id", "product_id", "product_type", "split", "path")
DEFECTS = ("blur", "underexposure", "overexposure", "low_resolution", "compression_artifacts")
FIELDS = (*IDENTITY, "status", "reviewer", *DEFECTS, "notes")
DECISIONS = {"present", "absent", "uncertain"}


def template_bytes(sample: list[dict]) -> bytes:
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
    writer.writeheader()
    for row in sample:
        writer.writerow({key: row[key] for key in IDENTITY} | {"status": "pending"})
    return stream.getvalue().encode("utf-8")


def write_template(output: Path, sample: list[dict]) -> None:
    write_atomic(output / "annotation_template.csv", template_bytes(sample))


def review_counts(output: Path, sample: list[dict]) -> dict[str, int]:
    expected = {row["asset_id"]: row for row in sample}
    reviews = output / "human_annotations.csv"
    seen, reviewed = set(), 0
    if reviews.is_file():
        with reviews.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if tuple(reader.fieldnames or []) != FIELDS:
                raise ValueError("Human annotation columns must match annotation_template.csv.")
            for row in reader:
                asset = row["asset_id"]
                if asset in seen or asset not in expected or any(row[key] != expected[asset][key] for key in IDENTITY):
                    raise ValueError(f"Unexpected, repeated or altered annotation asset: {asset}.")
                seen.add(asset)
                status = row["status"]
                if status == "human_reviewed" and (row["reviewer"] or "").strip() and all(
                    row[key] in DECISIONS for key in DEFECTS
                ):
                    reviewed += 1
                elif status != "pending":
                    raise ValueError(f"Invalid or incomplete human review for {asset}.")
    return {"sampled": len(sample), "human_reviewed": reviewed, "pending": len(sample) - reviewed}
