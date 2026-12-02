import contextlib
import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageFilter

from marketplace_ai.__main__ import main
from marketplace_ai.sharpness import METHODS, load_grayscale
from scripts.evaluate_blur import assign_partitions, calibrate, classification_stats, fit_threshold


class SharpnessTests(unittest.TestCase):
    def test_known_vertical_edge(self):
        pixels = np.tile([0, 0, 10, 10], (3, 1)).astype(np.uint8)
        expected = {"laplacian": 100, "tenengrad": 1600, "brenner": 50}
        for method, measure in METHODS.items():
            with self.subTest(method=method):
                self.assertEqual(measure(pixels), expected[method])
                self.assertEqual(measure(pixels.T), expected[method])

    def test_uniform_pixels_and_minimum_dimensions(self):
        for method, measure in METHODS.items():
            with self.subTest(method=method):
                self.assertEqual(measure(np.full((3, 4), 255, dtype=np.uint8)), 0)
                with self.assertRaisesRegex(ValueError, "at least 3 x 3"):
                    measure(np.zeros((2, 5)))
                with self.assertRaises(ValueError):
                    measure(np.zeros((4, 4, 3)))

    def test_blur_reduces_all_scores_on_a_stripe_pattern(self):
        original = np.tile(np.tile(np.repeat([0, 255], 8), 8), (64, 1)).astype(np.uint8)
        blurred = np.asarray(Image.fromarray(original).filter(ImageFilter.GaussianBlur(3)))
        for method, measure in METHODS.items():
            with self.subTest(method=method):
                self.assertLess(measure(blurred), measure(original))

    def test_transparent_pixels_use_a_white_background(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "transparent.png"
            Image.new("RGBA", (4, 5), (0, 0, 0, 0)).save(path)
            pixels = load_grayscale(path)
        np.testing.assert_array_equal(pixels, np.full((5, 4), 255, dtype=np.uint8))


class EvaluationTests(unittest.TestCase):
    def test_partition_groups_related_sources_transitively(self):
        records = [
            ("a", "p1", "h1"), ("a", "p1", "shared"), ("b", "p1", "h2"),
            ("c", "p3", "shared"), ("d", "p4", "h4"), ("e", "p5", "h5"), ("f", "p6", "h6"),
        ]
        samples = [
            {"source_image_id": image, "source_product_id": product, "sha256": digest}
            for image, product, digest in records
        ]
        splits = assign_partitions(samples)
        self.assertEqual(splits, assign_partitions(reversed(samples)))
        self.assertEqual(splits["a"], splits["b"])
        self.assertEqual(splits["b"], splits["c"])
        self.assertEqual({partition for _, partition in splits.values()}, {"development", "test"})

    def test_strict_threshold_and_confusion_counts(self):
        rows = [{"severity": 0, "laplacian": 5}, {"severity": 1, "laplacian": 1}]
        self.assertEqual(fit_threshold(rows, "laplacian"), 3)
        stats = classification_stats([*rows, {"severity": 2, "laplacian": 3}], "laplacian", 3)
        self.assertEqual(tuple(stats[key] for key in ("tp", "fp", "tn", "fn")), (1, 0, 1, 1))
        self.assertEqual(stats["balanced_accuracy"], 0.75)

    def test_baseline_selected_by_grouped_development_validation(self):
        rows = []
        for group in ("a", "b", "c"):
            rows.extend([
                {"group_id": group, "severity": 0, "laplacian": 0, "tenengrad": 5, "brenner": 1},
                {"group_id": group, "severity": 1, "laplacian": 1, "tenengrad": 1, "brenner": 1},
            ])
        calibration, validation = calibrate(rows)
        self.assertEqual(calibration["default_method"], "tenengrad")
        self.assertEqual(calibration["thresholds"]["tenengrad"], 3)
        self.assertEqual(validation["tenengrad"]["balanced_accuracy"], 1)


class CLITests(unittest.TestCase):
    def test_default_and_all_methods(self):
        profile = Path(__file__).resolve().parents[1] / "marketplace_ai" / "pilot_calibration.json"
        default = json.loads(profile.read_text(encoding="utf-8"))["default_method"]
        with TemporaryDirectory() as directory:
            path = Path(directory) / "test image.png"
            Image.new("L", (4, 6)).save(path)
            for arguments, methods in (([], [default]), (["--all"], METHODS)):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    self.assertEqual(main([str(path), *arguments]), 0)
                self.assertIn("4 x 6 px", output.getvalue())
                self.assertIn("synthetic Gaussian blur", output.getvalue())
                for method in methods:
                    self.assertIn(f"{method}: 0.0000", output.getvalue())

    def test_missing_and_invalid_images_report_cli_errors(self):
        with TemporaryDirectory() as directory:
            invalid = Path(directory) / "invalid.png"
            invalid.write_text("not an image", encoding="utf-8")
            tiny = Path(directory) / "tiny.png"
            Image.new("L", (2, 2)).save(tiny)
            for path in (invalid, tiny, Path(directory) / "missing.png"):
                with self.subTest(path=path.name), contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as error:
                        main([str(path)])
                    self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
