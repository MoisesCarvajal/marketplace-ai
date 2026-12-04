"""Compare three classical scores with one frozen CNN on the ABO split."""

import argparse
import csv
from collections import Counter
from hashlib import sha256
from io import BytesIO, StringIO
import json
from math import isfinite, nextafter
from pathlib import Path
import platform
from statistics import median
from time import perf_counter_ns

import numpy as np
from PIL import Image, __version__ as pillow_version

from marketplace_ai.dataset.annotations import review_counts, template_bytes
from marketplace_ai.dataset.config import Config
from marketplace_ai.dataset.files import json_bytes, write_atomic
from marketplace_ai.dataset.images import oriented_rgb
from marketplace_ai.dataset.partition import assign_partitions, review_sample
from marketplace_ai.sharpness import METHODS


MODEL_REVISION = "4d79bb8c8c1cca85f3af08cecc8b568d0d20fc63"
MODEL_SHA256 = "50791e3e73756eac5b454ae304709782e88a58cbf5bd64da8bad95a1b3850baf"
MODEL_PATH = Path(".cache/marketplace-models/collex-blur-detector.onnx")
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)
METHOD_NAMES = (*METHODS, "mobilenetv3")


def load_study(root):
    summary = json.loads((root / "dataset.json").read_bytes())
    manifest = (root / "manifest.jsonl").read_bytes()
    selection = (root / "selection.json").read_bytes()
    if (sha256(manifest).hexdigest(), sha256(selection).hexdigest()) != (
        summary["manifest_sha256"], summary["selection_sha256"]
    ):
        raise ValueError("Dataset manifest or selection does not match dataset.json.")
    rows = [json.loads(line) for line in manifest.splitlines()]
    if len({row["asset_id"] for row in rows}) != len(rows):
        raise ValueError("The manifest contains duplicate asset IDs.")

    conf = Config(**json.loads(selection)["configuration"])
    assignments = assign_partitions(rows, conf)
    for row in rows:
        if (row["group_id"], row["split"]) != assignments[row["source_image_id"]]:
            raise ValueError(f"Inconsistent group or split for {row['asset_id']}.")

    splits = {}
    for split in ("validation", "test"):
        cohort = [row for row in rows if row["split"] == split and row["transform"] in {"original", "gaussian_blur"}]
        originals = {row["source_image_id"] for row in cohort if row["transform"] == "original"}
        expected = Counter(
            (source, severity)
            for source in originals
            for severity in range(len(conf.transforms["gaussian_blur"]) + 1)
        )
        if not originals or Counter((row["source_image_id"], row["severity"]) for row in cohort) != expected:
            raise ValueError(f"Expected a full original and Gaussian series for each {split} source.")
        splits[split] = cohort

    sample = review_sample(rows, conf.annotation_size, conf.seed)
    if (root / "annotation_template.csv").read_bytes() != template_bytes(sample):
        raise ValueError("The annotation template differs from the dataset review sample.")
    annotation_counts = review_counts(root, sample)
    reviewed_test = {}
    uncertain_test = 0
    reviews_path = root / "human_annotations.csv"
    if reviews_path.is_file():
        with reviews_path.open(encoding="utf-8-sig", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["split"] == "test" and row["status"] == "human_reviewed":
                    if row["blur"] == "uncertain":
                        uncertain_test += 1
                    else:
                        reviewed_test[row["asset_id"]] = row["blur"] == "present"
    return splits, reviewed_test, annotation_counts | {
        "uncertain_test": uncertain_test,
        "decisive_test": len(reviewed_test),
    }, summary["manifest_sha256"]


def load_cnn(path):
    import onnxruntime as ort

    model = path.read_bytes()
    if sha256(model).hexdigest() != MODEL_SHA256:
        raise ValueError("ONNX weights do not match the pinned CollexHub model.")
    ort.disable_telemetry_events()
    options = ort.SessionOptions()
    options.intra_op_num_threads = options.inter_op_num_threads = 1
    session = ort.InferenceSession(model, sess_options=options, providers=["CPUExecutionProvider"])
    model_input, = session.get_inputs()
    model_output, = session.get_outputs()
    if (model_input.type, model_input.shape[1:], model_output.shape[1:]) != ("tensor(float)", [3, 224, 224], [4]):
        raise ValueError("Unexpected MobileNetV3 input or output.")

    def score(image):
        pixels = np.asarray(image.resize((224, 224), Image.Resampling.BILINEAR), dtype=np.float32)
        tensor = np.ascontiguousarray(((pixels / 255 - MEAN) / STD).transpose(2, 0, 1)[None])
        logits = session.run([model_output.name], {model_input.name: tensor})[0][0].astype(np.float64)
        probabilities = np.exp(logits - logits.max())
        return float(probabilities[:3].sum() / probabilities.sum())

    return score, {"onnxruntime": ort.__version__, "provider": session.get_providers()[0], "threads": 1}


def score_classical(method, image):
    # Negate sharpness so a larger value consistently means more blur.
    return -method(np.asarray(image.convert("L")))


def score_split(root, rows, cnn, repeats=0):
    results = []
    for index, row in enumerate(rows):
        path = (root / row["path"]).resolve()
        if not path.is_relative_to(root):
            raise ValueError(f"Asset path escapes the dataset: {row['asset_id']}.")
        content = path.read_bytes()
        if sha256(content).hexdigest() != row["sha256"]:
            raise ValueError(f"Asset checksum mismatch for {row['asset_id']}.")
        with Image.open(BytesIO(content)) as source:
            image = oriented_rgb(source)

        scores, latency = {}, {}
        offset = index % len(METHOD_NAMES)
        for name in METHOD_NAMES[offset:] + METHOD_NAMES[:offset]:
            def compute():
                return cnn(image) if name == "mobilenetv3" else score_classical(METHODS[name], image)

            score = compute()
            if not isfinite(score):
                raise ValueError(f"Invalid {name} score for {row['asset_id']}.")
            scores[name] = score
            # An untimed call immediately precedes the single-image samples.
            times = []
            for _ in range(repeats):
                start = perf_counter_ns()
                compute()
                times.append((perf_counter_ns() - start) / 1e6)
            if times:
                latency[name] = median(times)
        results.append((row, scores, latency))
    return results


def metrics(labels, scores, threshold):
    matrix = Counter((label, score >= threshold) for label, score in zip(labels, scores, strict=True))
    tp, tn = matrix[True, True], matrix[False, False]
    fn, fp = matrix[True, False], matrix[False, True]
    recall = tp / (tp + fn) if tp + fn else None
    specificity = tn / (tn + fp) if tn + fp else None
    balanced = (recall + specificity) / 2 if recall is not None and specificity is not None else None
    return dict(tp=tp, tn=tn, fp=fp, fn=fn, recall=recall, specificity=specificity, balanced_accuracy=balanced)


def fit_validation(validation, method):
    if any(row["split"] != "validation" for row, _, _ in validation):
        raise ValueError("Threshold fitting requires validation rows only.")
    labels = [row["transform"] == "gaussian_blur" for row, _, _ in validation]
    if not any(labels) or all(labels):
        raise ValueError("Threshold fitting requires both conditions.")
    scores = [scores[method] for _, scores, _ in validation]
    candidates = sorted(set(scores)) + [nextafter(max(scores), float("inf"))]

    def rank(threshold):
        result = metrics(labels, scores, threshold)
        return result["balanced_accuracy"], result["specificity"], threshold

    cutoff = max(candidates, key=rank)
    return cutoff, metrics(labels, scores, cutoff)


def write_rows(path, fields, rows):
    stream = StringIO()
    writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    write_atomic(path, stream.getvalue().encode("utf-8"))


def run(root, model, out):
    if out.is_relative_to(root) or root.is_relative_to(out):
        raise ValueError("Choose an output directory separate from the ABO dataset.")
    splits, reviewed_test, annotation_counts, manifest_hash = load_study(root)
    cnn, runtime = load_cnn(model)
    print(f"Validation: {len(splits['validation'])} images", flush=True)
    validation = score_split(root, splits["validation"], cnn)
    fits = {method: fit_validation(validation, method) for method in METHOD_NAMES}
    print(f"Held-out test: {len(splits['test'])} images with frozen validation thresholds", flush=True)
    test = score_split(root, splits["test"], cnn, repeats=3)

    methods, errors, scores_output = {}, [], []
    for method, (cutoff, val_metrics) in fits.items():
        labels = [row["transform"] == "gaussian_blur" for row, _, _ in test]
        scores = [scores[method] for _, scores, _ in test]
        test_stats = metrics(labels, scores, cutoff)
        times = [timings[method] for _, _, timings in test]
        natural = [
            (reviewed_test[row["asset_id"]], scores[method])
            for row, scores, _ in test if row["asset_id"] in reviewed_test
        ]
        methods[method] = {
            "threshold": cutoff,
            "validation": val_metrics,
            "synthetic_test": test_stats,
            "natural_test": metrics(*zip(*natural), cutoff) if natural else None,
            "test_median_ms": median(times),
            "test_p95_ms": float(np.percentile(times, 95)),
            "synthetic_misses_by_radius": dict(sorted(Counter(
                row["parameters"]["radius_px"]
                for (row, _, _), label, score in zip(test, labels, scores, strict=True)
                if label and score < cutoff
            ).items())),
        }
        for row, values, timings in validation + test:
            score = values[method]
            flagged = score >= cutoff
            target = row["transform"] == "gaussian_blur"
            base = {key: row[key] for key in ("asset_id", "source_image_id", "product_id", "split", "path", "transform")}
            base |= {
                "radius_px": row["parameters"].get("radius_px", 0),
                "method": method, "score": score, "threshold": cutoff,
                "flagged": flagged, "median_ms": timings.get(method, ""),
            }
            scores_output.append(base)
            if row["split"] == "test":
                if flagged != target:
                    errors.append(base | {"cohort": "synthetic", "error": "false_alarm" if flagged else "miss"})
                actual = reviewed_test.get(row["asset_id"])
                if actual is not None and flagged != actual:
                    errors.append(base | {"cohort": "natural", "error": "false_alarm" if flagged else "miss"})
        print(f"{method:13} FN {test_stats['fn']:2}  FP {test_stats['fp']:2}  "
              f"balanced accuracy {test_stats['balanced_accuracy']:.3f}  median {median(times):.2f} ms", flush=True)

    fields = list(scores_output[0])
    write_rows(out / "scores.csv", fields, scores_output)
    write_rows(out / "errors.csv", fields + ["cohort", "error"], errors)
    write_atomic(out / "summary.json", json_bytes({
        "manifest_sha256": manifest_hash,
        "model_revision": MODEL_REVISION, "model_sha256": MODEL_SHA256,
        "environment": runtime | {"python": platform.python_version(), "numpy": np.__version__, "pillow": pillow_version},
        "validation_images": len(validation), "test_images": len(test),
        "annotation_counts": annotation_counts, "methods": methods,
    }))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=Path("data/processed/abo_v020"))
    parser.add_argument("--model", type=Path, default=MODEL_PATH)
    parser.add_argument("--output", type=Path, default=Path("data/processed/blur_comparison"))
    args = parser.parse_args()
    try:
        run(args.dataset.resolve(), args.model, args.output.resolve())
    except (ImportError, OSError, ValueError) as exc:
        parser.exit(1, f"Blur comparison failed: {exc}\n")


if __name__ == "__main__":
    main()
