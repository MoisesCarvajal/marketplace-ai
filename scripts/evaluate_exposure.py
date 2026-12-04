"""Evaluate histogram baselines on the original ten ABO pilot photos."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
import tomllib
from urllib.request import urlopen

import numpy as np
from PIL import Image, ImageEnhance

from marketplace_ai.exposure import exposure_features
from marketplace_ai.dataset.files import write_atomic
from marketplace_ai.dataset.images import oriented_rgb
from marketplace_ai.dataset.sources import ABO_ORIGINALS
from scripts.evaluate_blur import ROOT, assign_partitions, write_csv

FACTORS = (0.35, 0.45, 0.60, 0.75, 0.85, 1.0, 1.15, 1.25, 1.45, 1.70, 2.0)
LABELS = ("darkened", "unmodified", "brightened")
METRICS = ("mean_luma", "median_luma", "bright_minus_dark_fraction")


def histogram_metrics(image):
    """Score global 8-bit luminance; no access to an original is needed."""
    histogram = np.asarray(image.convert("L").histogram(), dtype=np.int64)
    total = histogram.sum()
    dark, bright, difference = exposure_features(histogram.tolist())
    return {
        "dark_fraction": dark,
        "bright_fraction": bright,
        "mean_luma": float(histogram @ np.arange(256) / total),
        "median_luma": int(np.searchsorted(histogram.cumsum(), (total + 1) // 2)),
        "bright_minus_dark_fraction": difference,
    }


def label(factor):
    return LABELS[0] if factor < 1 else LABELS[2] if factor > 1 else LABELS[1]


def predict(value, lower, upper):
    return LABELS[0] if value < lower else LABELS[2] if value > upper else LABELS[1]


def confusion(rows, metric, lower, upper):
    return Counter((r["label"], predict(r[metric], lower, upper)) for r in rows)


def balanced_accuracy(matrix):
    return sum(matrix[a, a] / sum(matrix[a, b] for b in LABELS) for a in LABELS) / len(LABELS)


def fit(rows, metric):
    values = sorted({r[metric] for r in rows})
    cuts = [values[0] - 1, *((a + b) / 2 for a, b in pairwise(values)), values[-1] + 1]
    return max(
        ((a, b) for i, a in enumerate(cuts) for b in cuts[i:]),
        key=lambda ab: balanced_accuracy(confusion(rows, metric, *ab)),
    )


def compare_linear_model(dev, test):
    """Fit a fixed, class-balanced ridge classifier on development cases only."""
    features = ("mean_luma", "median_luma", "dark_fraction", "bright_fraction")

    def extract(rows):
        return np.asarray([[r[k] for k in features] for r in rows], dtype=float)

    x_dev = extract(dev)
    center, scale = x_dev.mean(axis=0), x_dev.std(axis=0)
    scale = np.where(scale > 0, scale, 1)

    def design(values):
        return np.column_stack(((values - center) / scale, np.ones(len(values))))

    x = design(x_dev)
    counts = Counter(r["label"] for r in dev)
    weights = np.asarray([len(dev) / (len(LABELS) * counts[r["label"]]) for r in dev])
    y = np.eye(len(LABELS))[[LABELS.index(r["label"]) for r in dev]]
    penalty = np.diag([1.] * len(features) + [0.])
    coefficients = np.linalg.solve(x.T @ (weights[:, None] * x) + penalty,
                                   x.T @ (weights[:, None] * y))

    def result(rows):
        predictions = (design(extract(rows)) @ coefficients).argmax(axis=1)
        matrix = Counter((r["label"], LABELS[i]) for r, i in zip(rows, predictions))
        return matrix

    dev_matrix, test_matrix = result(dev), result(test)
    return dict(development_balanced_accuracy=balanced_accuracy(dev_matrix),
                test_balanced_accuracy=balanced_accuracy(test_matrix),
                test_confusion=[[test_matrix[a, b] for b in LABELS] for a in LABELS])


def evaluate(originals, output, download=False):
    pilot = tomllib.loads((ROOT / "configs/abo-v0.2.toml").read_text(encoding="utf-8"))["pilot"]
    groups = assign_partitions([dict(source_image_id=r["image_id"],
        source_product_id=r["product_id"], sha256=r["sha256"]) for r in pilot])
    rows = []
    for source in pilot:
        image_id = source["image_id"]
        path = originals / f"{image_id}.jpg"
        if download and not path.exists():
            with urlopen(ABO_ORIGINALS + source["object_path"], timeout=30) as response:
                content = response.read()
            if sha256(content).hexdigest() != source["sha256"]:
                raise ValueError(f"Downloaded file does not match the published pilot: {image_id}")
            path.parent.mkdir(parents=True, exist_ok=True)
            write_atomic(path, content)
        if sha256(path.read_bytes()).hexdigest() != source["sha256"]:
            raise ValueError(f"File does not match the published pilot: {image_id}")
        with Image.open(path) as raw:
            rgb = oriented_rgb(raw)
        for factor in FACTORS:
            photo = rgb if factor == 1 else ImageEnhance.Brightness(rgb).enhance(factor)
            rows.append(dict(image_id=image_id, partition=groups[image_id][1], factor=factor,
                label=label(factor), **histogram_metrics(photo)))
    dev = [r for r in rows if r["partition"] == "development"]
    test = [r for r in rows if r["partition"] == "test"]
    summary = {}
    for metric in METRICS:
        lower, upper = fit(dev, metric)
        train_matrix = confusion(dev, metric, lower, upper)
        test_matrix = confusion(test, metric, lower, upper)
        summary[metric] = dict(lower=lower, upper=upper,
            development_balanced_accuracy=balanced_accuracy(train_matrix),
            test_balanced_accuracy=balanced_accuracy(test_matrix),
            test_confusion=[[test_matrix[a, b] for b in LABELS] for a in LABELS])
    summary["linear_ml_exploratory"] = compare_linear_model(dev, test)
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "scores.csv", rows)
    (output / "summary.json").write_text(json.dumps(dict(
        labels=LABELS, sources=dict(Counter(partition for _, partition in groups.values())),
        samples=len(rows), methods=summary), indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--originals", type=Path, required=True, help="Verified pilot originals, named IMAGE_ID.jpg")
    parser.add_argument("--output", type=Path, default=ROOT / ".cache/exposure-pilot")
    parser.add_argument("--download", action="store_true", help="Fetch missing pilot originals from the public ABO dataset")
    args = parser.parse_args()
    evaluate(args.originals, args.output, args.download)
