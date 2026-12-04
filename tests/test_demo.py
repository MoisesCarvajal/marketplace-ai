from io import BytesIO
import unittest

import numpy as np
from PIL import Image, ImageFilter

from marketplace_ai.dataset.images import oriented_rgb
from marketplace_ai.demo import LAPLACIAN_THRESHOLD, analyze_photo
from marketplace_ai.sharpness import variance_of_laplacian
from scripts.compare_blur import score_classical
from scripts.demo_controls import sharp_control


def png(image, **options):
    stream = BytesIO()
    image.save(stream, format="PNG", **options)
    return stream.getvalue()


class DemoScoringTests(unittest.TestCase):
    def test_decisions_on_both_sides_of_the_frozen_cutoff(self):
        self.assertEqual(LAPLACIAN_THRESHOLD, 34.78266840648346)
        for seed, possible_blur in ((6214, True), (268, False)):
            with self.subTest(seed=seed):
                pixels = np.random.default_rng(seed).integers(125, 130, size=(17, 19), dtype=np.uint8)
                image = Image.fromarray(pixels)
                result = analyze_photo(png(image))
                benchmark = score_classical(variance_of_laplacian, oriented_rgb(image))
                self.assertEqual(result["score"], -benchmark)
                self.assertLess(abs(result["score"] - LAPLACIAN_THRESHOLD), 0.01)
                self.assertEqual(result["possible_blur"], possible_blur)

    def test_reference_preprocessing_for_exif_and_transparency(self):
        image = Image.new("RGBA", (24, 40), (0, 0, 0, 0))
        image.paste((16, 110, 38, 190), (4, 9, 21, 35))
        exif = image.getexif()
        exif[274] = 6
        content = png(image, exif=exif)
        with Image.open(BytesIO(content)) as original:
            expected = -score_classical(variance_of_laplacian, oriented_rgb(original))
        self.assertEqual(analyze_photo(content)["score"], expected)

    def test_synthetic_controls_and_invalid_file(self):
        with sharp_control() as image:
            self.assertFalse(analyze_photo(png(image))["possible_blur"])
            with image.filter(ImageFilter.GaussianBlur(4)) as blurred:
                self.assertTrue(analyze_photo(png(blurred))["possible_blur"])
        with self.assertRaises(OSError):
            analyze_photo(b"Not a JPEG.")
