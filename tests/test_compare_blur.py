from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts.compare_blur import METHOD_NAMES, fit_validation, metrics, run


def sample(split, transform, score):
    return {"split": split, "transform": transform}, {"laplacian": score}, {}


class BlurComparisonTests(unittest.TestCase):
    def test_cutoff_cannot_use_test_rows(self):
        rows = [sample("validation", "original", -4), sample("test", "gaussian_blur", -1)]
        with self.assertRaisesRegex(ValueError, "validation rows only"):
            fit_validation(rows, "laplacian")

    def test_balanced_accuracy_tie_prefers_fewer_false_alarms(self):
        rows = [
            sample("validation", "original", -4),
            sample("validation", "gaussian_blur", -3),
            sample("validation", "original", -2),
            sample("validation", "gaussian_blur", -1),
        ]
        cutoff, result = fit_validation(rows, "laplacian")
        self.assertEqual(cutoff, -1)
        self.assertEqual((result["tp"], result["tn"], result["fp"], result["fn"]), (1, 2, 0, 1))

    def test_no_balanced_accuracy_when_review_has_only_one_label(self):
        result = metrics([True, True], [0.4, 0.9], 0.5)
        self.assertEqual((result["tp"], result["fn"]), (1, 1))
        self.assertIsNone(result["specificity"])
        self.assertIsNone(result["balanced_accuracy"])

    def test_human_labels_produce_separate_metrics(self):
        def row(asset, split, transform, score):
            data = {
                "asset_id": asset,
                "source_image_id": asset,
                "product_id": asset,
                "split": split,
                "path": f"{asset}.png",
                "transform": transform,
                "parameters": {"radius_px": 6} if transform == "gaussian_blur" else {},
            }
            return data, dict.fromkeys(METHOD_NAMES, score), dict.fromkeys(METHOD_NAMES, 1.0)

        validation = [
            row("val-sharp", "validation", "original", -4),
            row("val-blur", "validation", "gaussian_blur", -1),
        ]
        test = [
            row("reviewed", "test", "original", -3),
            row("pending", "test", "original", 0),
            row("synthetic", "test", "gaussian_blur", 0),
        ]
        study = ({"validation": validation, "test": test}, {"reviewed": True}, {}, "fixture")
        with (
            TemporaryDirectory() as directory,
            patch("scripts.compare_blur.load_study", return_value=study),
            patch("scripts.compare_blur.load_cnn", return_value=(None, {})),
            patch("scripts.compare_blur.score_split", side_effect=[validation, test]),
            redirect_stdout(StringIO()),
        ):
            root = Path(directory)
            out = root / "out"
            run(root / "dataset", root / "model.onnx", out)
            summary = json.loads((out / "summary.json").read_bytes())

        result = summary["methods"]["laplacian"]
        self.assertEqual(result["threshold"], -1)
        self.assertEqual((result["synthetic_test"]["fp"], result["synthetic_test"]["fn"]), (1, 0))
        self.assertEqual((result["natural_test"]["fp"], result["natural_test"]["fn"]), (0, 1))
