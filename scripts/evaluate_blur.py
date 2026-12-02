"""Reproduce the grouped ABO blur experiment from the repository root."""

import argparse
import csv
import json
from hashlib import sha256
from math import nextafter
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter_ns

from PIL import Image

from marketplace_ai.sharpness import METHODS, load_grayscale


ROOT = Path(__file__).resolve().parents[1]
ACQUISITION = ROOT / "data/raw/AmazonBerkeleyObjects/images"
VARIANTS = ROOT / "data/processed/abo_controlled_defects"
ANNOTATIONS = ROOT / "data/processed/abo_pilot/quality_annotations.csv"
DEFAULT_OUTPUT = ROOT / "data/processed/blur_evaluation"
RADII = (1.5, 3, 6, 12, 24)
SEED = 42
REPEATS = 3


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path, rows, fields=None):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields or list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def image_path(relative_path, directory):
    path = (ROOT / relative_path).resolve()
    if Path(relative_path).is_absolute() or not path.is_relative_to(directory.resolve()):
        raise ValueError(f"Image path is outside {directory}: {relative_path}")
    return path


def load_pilot():
    originals = {}
    for row in read_csv(ACQUISITION / "sample_manifest.csv"):
        image_id = row["image_id"]
        if not image_id or image_id in originals or not row["product_id"]:
            raise ValueError(f"Invalid or repeated source ID: {image_id}")
        path = image_path(row["local_path"], ACQUISITION / "original")
        originals[image_id] = {
            "source_image_id": image_id,
            "source_product_id": row["product_id"],
            "source_product_type": row["product_type"],
            "image_path": row["local_path"],
            "sha256": sha256(path.read_bytes()).hexdigest(),
            "width": int(row["width"]),
            "height": int(row["height"]),
            "severity": 0,
            "radius_px": 0,
            "synthetic_label": "unmodified",
        }
    if len(originals) != 10:
        raise ValueError("The evaluation requires the 10 pilot originals.")

    variants = []
    seen = set()
    for row in read_csv(VARIANTS / "manifest.csv"):
        image_id = row["source_image_id"]
        original = originals[image_id]
        level, radius = int(row["severity_level"]), float(row["blur_radius_px"])
        if (image_id, level) in seen or not 1 <= level <= len(RADII) or radius != RADII[level - 1]:
            raise ValueError(f"Invalid or repeated severity level for {image_id}: {level}")
        if any(row[field] != str(original[field]) for field in (
            "source_product_id", "source_product_type", "width", "height",
        )) or (row["source_path"], row["source_sha256"], row["transformation"]) != (
            original["image_path"], original["sha256"], "gaussian_blur",
        ):
            raise ValueError(f"Variant metadata differs from the original for {image_id}.")
        path = image_path(row["generated_path"], VARIANTS / "images")
        if sha256(path.read_bytes()).hexdigest() != row["generated_sha256"]:
            raise ValueError(f"Variant checksum differs from the manifest: {path}")
        seen.add((image_id, level))
        variants.append({
            **original,
            "image_path": row["generated_path"],
            "sha256": row["generated_sha256"],
            "severity": level,
            "radius_px": radius,
            "synthetic_label": "gaussian_blur_added",
        })
    samples = sorted([*originals.values(), *variants], key=lambda row: (row["source_image_id"], row["severity"]))
    if len(variants) != len(originals) * len(RADII) or len({row["image_path"] for row in samples}) != len(samples):
        raise ValueError("Expected five distinct variants of each pilot original.")
    return samples


def assign_partitions(samples, seed=SEED):
    """Keep source families, products and byte-identical files together."""
    samples = list(samples)
    groups = {row["source_image_id"]: {row["source_image_id"]} for row in samples}
    for key in ("source_product_id", "sha256"):
        first_source = {}
        for row in samples:
            image_id = row["source_image_id"]
            other = first_source.setdefault(row[key], image_id)
            if groups[image_id] is not groups[other]:
                merged = groups[image_id] | groups[other]
                for member in merged:
                    groups[member] = merged

    group_by_source = {image_id: min(members) for image_id, members in groups.items()}
    group_ids = sorted(set(group_by_source.values()))
    if len(group_ids) < 3:
        raise ValueError("At least three independent groups are needed for development and test.")
    Random(seed).shuffle(group_ids)
    test_groups = set(group_ids[:max(1, round(0.3 * len(group_ids)))])
    return {
        image_id: (group_id, "test" if group_id in test_groups else "development")
        for image_id, group_id in group_by_source.items()
    }


def score_images(samples):
    scored, timing = [], []
    for row in samples:
        pixels = load_grayscale(ROOT / row["image_path"])
        if pixels.shape != (row["height"], row["width"]):
            raise ValueError(f"Decoded dimensions differ from the manifest: {row['image_path']}")
        scores = {}
        for method, measure in METHODS.items():
            scores[method] = measure(pixels)
            elapsed = []
            for _ in range(REPEATS):
                start = perf_counter_ns()
                measure(pixels)
                elapsed.append((perf_counter_ns() - start) / 1_000_000)
            timing.append({"image_path": row["image_path"], "method": method, "median_ms": median(elapsed)})
        scored.append({**row, **scores})
    return scored, timing


def classification_stats(rows, method, threshold):
    tp = fp = tn = fn = 0
    for row in rows:
        blur_added = row["severity"] > 0
        flagged = row[method] < threshold
        tp += blur_added and flagged
        fn += blur_added and not flagged
        fp += not blur_added and flagged
        tn += not blur_added and not flagged
    recall = tp / (tp + fn)
    specificity = tn / (tn + fp)
    precision = tp / (tp + fp) if tp + fp else 0.0
    return {
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "precision": precision, "recall": recall, "specificity": specificity,
        "f1": 2 * tp / (2 * tp + fp + fn),
        "balanced_accuracy": (recall + specificity) / 2,
    }


def fit_threshold(development, method):
    """Maximize balanced accuracy, then specificity, then use the lower cutoff."""
    scores = sorted({row[method] for row in development})
    midpoints = [low + (high - low) / 2 for low, high in zip(scores, scores[1:])]
    candidates = [scores[0], *midpoints, nextafter(scores[-1], float("inf"))]

    def rank(cutoff):
        stats = classification_stats(development, method, cutoff)
        return stats["balanced_accuracy"], stats["specificity"], -cutoff

    return max(candidates, key=rank)


def calibrate(development):
    """Select the baseline with leave-one-group-out validation on development data."""
    group_ids = sorted({row["group_id"] for row in development})
    validation = {}
    for method in METHODS:
        folds = []
        for group in group_ids:
            fit_rows = [row for row in development if row["group_id"] != group]
            fold_rows = [row for row in development if row["group_id"] == group]
            cutoff = fit_threshold(fit_rows, method)
            folds.append(classification_stats(fold_rows, method, cutoff))
        validation[method] = {
            metric: sum(fold[metric] for fold in folds) / len(folds)
            for metric in ("balanced_accuracy", "specificity")
        }
    chosen = max(METHODS, key=lambda method: (
        validation[method]["balanced_accuracy"], validation[method]["specificity"],
    ))
    return {
        "default_method": chosen,
        "thresholds": {method: fit_threshold(development, method) for method in METHODS},
    }, validation


def severity_results(test, thresholds):
    originals = {row["source_image_id"]: row for row in test if row["severity"] == 0}
    table = []
    for method, cutoff in thresholds.items():
        for level, radius in enumerate((0, *RADII)):
            subset = [row for row in test if row["severity"] == level]
            ratios = [
                row[method] / originals[row["source_image_id"]][method]
                for row in subset if originals[row["source_image_id"]][method] > 0
            ]
            table.append({
                "method": method, "severity": level, "radius_px": radius,
                "flagged": sum(row[method] < cutoff for row in subset), "images": len(subset),
                "median_relative_score": median(ratios) if ratios else "",
            })
    return table


def original_context(scored, thresholds):
    labels = {row["image_id"]: row for row in read_csv(ANNOTATIONS)}
    return [
        {
            "source_image_id": row["source_image_id"], "partition": row["partition"],
            "source_product_type": row["source_product_type"],
            "ai_assisted_sharpness": labels[row["source_image_id"]]["sharpness"],
            **{f"{method}_flagged": row[method] < cutoff for method, cutoff in thresholds.items()},
        }
        for row in scored if row["severity"] == 0
    ]


def resize_sensitivity(test, thresholds):
    """Probe the test originals at half size in memory, outside the benchmark."""
    results = []
    for row in test:
        if row["severity"] != 0:
            continue
        pixels = load_grayscale(ROOT / row["image_path"])
        half_size = (row["width"] // 2, row["height"] // 2)
        resized = Image.fromarray(pixels).resize(half_size, Image.Resampling.LANCZOS)
        for method, cutoff in thresholds.items():
            half_score = METHODS[method](resized)
            results.append({
                "source_image_id": row["source_image_id"], "method": method,
                "original_width": row["width"], "original_height": row["height"],
                "resized_width": half_size[0], "resized_height": half_size[1],
                "native_score": row[method], "resized_score": half_score,
                "decision_changed": (row[method] < cutoff) != (half_score < cutoff),
            })
    return results


def plot_results(output, scored, test, thresholds):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    names = ("Variance of Laplacian", "Tenengrad", "Brenner gradient")
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.5), sharey=True, layout="constrained")
    source_ids = sorted({row["source_image_id"] for row in test})
    for ax, method, title in zip(axes, METHODS, names):
        for source in source_ids:
            series = [row for row in test if row["source_image_id"] == source]
            baseline = series[0][method]
            if baseline > 0:
                label = series[0]["source_product_type"].replace("_", " ").title()
                ax.plot((0, *RADII), [row[method] / baseline for row in series], "o-", label=label)
        ax.set(title=title, xlabel="Gaussian radius (px)")
        ax.set_xticks((0, *RADII), labels=[f"{radius:g}" for radius in (0, *RADII)])
        ax.grid(alpha=0.25)
    axes[0].set_yscale("symlog", linthresh=0.001)
    axes[0].set_ylim(0, 1.3)
    axes[0].set_ylabel("Score / original score")
    axes[-1].legend(fontsize=8)
    fig.savefig(output / "severity_response.png", dpi=145)
    plt.close(fig)

    fig, axes = plt.subplots(1, 3, figsize=(11, 3.5), layout="constrained")
    originals = [row for row in scored if row["severity"] == 0]
    for ax, method, title in zip(axes, METHODS, names):
        for partition, marker in (("development", "o"), ("test", "s")):
            rows = [row for row in originals if row["partition"] == partition]
            ax.scatter(
                [row["width"] * row["height"] / 1_000_000 for row in rows],
                [row[method] for row in rows], marker=marker, label=partition,
            )
        ax.axhline(thresholds[method], color="0.35", linestyle="--", label="pilot cutoff")
        ax.set(title=title, xlabel="Original size (MP)", ylabel="Sharpness score")
        ax.set_yscale("symlog", linthresh=1)
        ax.set_ylim(bottom=0)
        ax.grid(alpha=0.25)
    axes[-1].legend(fontsize=8)
    fig.savefig(output / "original_scores.png", dpi=145)
    plt.close(fig)


def evaluate(output):
    samples = load_pilot()
    partitions = assign_partitions(samples)
    for row in samples:
        row["group_id"], row["partition"] = partitions[row["source_image_id"]]

    development, dev_times = score_images([row for row in samples if row["partition"] == "development"])
    calibration, cv = calibrate(development)
    thresholds = calibration["thresholds"]
    test, test_times = score_images([row for row in samples if row["partition"] == "test"])
    scored = development + test
    timing = dev_times + test_times
    errors = []
    stats = {}
    for method, cutoff in thresholds.items():
        stats[method] = {
            "development_cv": cv[method],
            "development_fit": classification_stats(development, method, cutoff),
            "test": classification_stats(test, method, cutoff),
        }
        for row in test:
            flagged = row[method] < cutoff
            if flagged != (row["severity"] > 0):
                errors.append({
                    "method": method,
                    "error": "false_positive" if flagged else "false_negative",
                    **{key: row[key] for key in ("source_image_id", "source_product_type", "severity", "radius_px", "image_path")},
                    "score": row[method], "cutoff": cutoff,
                })

    output.mkdir(parents=True, exist_ok=True)
    write_csv(output / "partitions.csv", [
        {key: row[key] for key in ("source_image_id", "source_product_id", "source_product_type", "group_id", "partition")}
        for row in samples if row["severity"] == 0
    ])
    write_csv(output / "scores.csv", scored)
    write_csv(output / "timing.csv", timing)
    write_csv(output / "test_severity.csv", severity_results(test, thresholds))
    write_csv(output / "test_errors.csv", errors, [
        "method", "error", "source_image_id", "source_product_type", "severity", "radius_px", "image_path", "score", "cutoff",
    ])
    write_csv(output / "original_annotation_context.csv", original_context(scored, thresholds))
    write_csv(output / "resize_sensitivity.csv", resize_sensitivity(test, thresholds))
    plot_results(output, scored, test, thresholds)

    summary = {"seed": SEED, "development_images": len(development), "test_images": len(test), "methods": stats}
    for name, data in (("pilot_calibration", calibration), ("summary", summary)):
        (output / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Evaluated {len(development)} development and {len(test)} test images.")
    print(f"Development-selected baseline: {calibration['default_method']}")
    for method in METHODS:
        ms = median(row["median_ms"] for row in timing if row["method"] == method)
        print(f"{method}: test balanced accuracy {stats[method]['test']['balanced_accuracy']:.3f}, median {ms:.2f} ms")
    print(f"Outputs: {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Directory for evaluation results")
    args = parser.parse_args()
    output = args.output.resolve()
    if output.is_relative_to((ROOT / "data/raw").resolve()):
        parser.error("Write evaluation results outside data/raw/.")
    evaluate(output)


if __name__ == "__main__":
    main()
