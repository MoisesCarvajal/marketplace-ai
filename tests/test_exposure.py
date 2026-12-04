import io
import unittest

from PIL import Image

from marketplace_ai.demo import analyze_photo


class ExposureDemoTests(unittest.TestCase):
    def test_dark_mid_and_bright_uniform_images(self):
        examples = [(0, "underexposed", -1), (128, "underexposed", 0),
                    (255, "overexposed", 1)]
        for value, verdict, score in examples:
            with self.subTest(value=value):
                file = io.BytesIO()
                Image.new("L", (12, 12), value).save(file, "PNG")
                result = analyze_photo(file.getvalue())
                self.assertEqual(result["exposure"], {"score": score, "verdict": verdict})
                self.assertTrue(result["possible_blur"])

    def test_exposure_and_sharpness_are_independent(self):
        file = io.BytesIO()
        image = Image.new("L", (12, 12))
        image.putdata([0 if (x + y) % 2 else 90 for y in range(12) for x in range(12)])
        image.save(file, "PNG")
        result = analyze_photo(file.getvalue())
        self.assertFalse(result["possible_blur"])
        self.assertEqual(result["exposure"]["verdict"], "underexposed")
