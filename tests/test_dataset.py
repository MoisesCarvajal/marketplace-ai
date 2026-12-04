import csv
import gzip
import json
import unittest
from contextlib import redirect_stdout
from dataclasses import asdict, replace
from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image, ImageDraw

from marketplace_ai.dataset.config import load_config
from marketplace_ai.dataset.images import inspect_image, variants
from marketplace_ai.dataset.partition import assign_partitions
from marketplace_ai.dataset.pipeline import build_dataset, plan_dataset, validate_dataset
from marketplace_ai.dataset.sources import Source, acquire_original, select_sources


CONFIG = Path(__file__).resolve().parents[1] / "configs/abo-v0.2.toml"
SCHEMA = CONFIG.parent.parent / "docs/schemas/abo-manifest-v1.json"


def fixture(root):
    listings = root / "listings/metadata/listings_0.json.gz"
    index = root / "images/metadata/images.csv.gz"
    listings.parent.mkdir(parents=True)
    index.parent.mkdir(parents=True)
    candidates = []
    for number in range(12):
        path = f"{number:02x}/{number:08x}.png"
        source = Source(f"image{number}", f"product{number}", "ABC"[number % 3], path, 40, 32)
        candidates.append(source)
        target = root / "images/original" / path
        target.parent.mkdir(parents=True)
        image = Image.new("RGB", (40, 32), (30 + 14 * number, 80, 100))
        draw = ImageDraw.Draw(image)
        draw.rectangle((number + 3, 5, 30, 20 + number % 5), fill=(140, 200 - number * 9, 20 + number * 11))
        image.save(target)

    with gzip.open(listings, "wt", encoding="utf-8") as stream:
        for source in reversed(candidates):
            stream.write(json.dumps({
                "item_id": source.product_id,
                "main_image_id": source.image_id,
                "product_type": [{"value": source.product_type}],
            }) + "\n")
    with gzip.open(index, "wt", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=("image_id", "width", "height", "path"))
        writer.writeheader()
        for source in candidates:
            writer.writerow({"image_id": source.image_id, "width": source.width,
                             "height": source.height, "path": source.object_path})
    legacy = candidates[0]
    content = (root / "images/original" / legacy.object_path).read_bytes()
    info = inspect_image(content)
    pilot = {key: asdict(legacy)[key] for key in ("image_id", "product_id", "object_path")}
    pilot.update(sha256=info.sha256, pixel_sha256=info.pixel_sha256)
    return replace(load_config(CONFIG), categories=list("ABC"), sample_size=9, annotation_size=6, pilot=[pilot])


class DatasetPipelineTests(unittest.TestCase):
    def test_balanced_plan_and_legacy_exclusion(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            config = fixture(root / "abo")
            sources, first = plan_dataset(root / "abo", root / "out", config)
            _, second = plan_dataset(root / "abo", root / "out", config)
            self.assertEqual(first, second)
            self.assertEqual(first["planned_by_category"], {"A": 3, "B": 3, "C": 3})
            self.assertEqual(len({source.product_id for source in sources}), 9)
            self.assertNotIn("image0", {source.image_id for source in sources})
            with self.assertRaisesRegex(ValueError, "Choose another output"):
                plan_dataset(root / "abo", root / "out", replace(config, seed=123))

    def test_offline_build_is_reproducible_and_preserves_human_reviews(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            abo = root / "abo"
            config = fixture(abo)
            originals = {path: sha256(path.read_bytes()).hexdigest() for path in (abo / "images/original").glob("*/*.png")}
            a, b = root / "first", root / "second"
            with redirect_stdout(StringIO()):
                first = build_dataset(abo, a, config, True, 1)
                second = build_dataset(abo, b, config, True, 1)
            self.assertEqual(first, second)
            self.assertEqual(first["originals"], 9)
            self.assertEqual(first["variants"], 117)
            self.assertEqual(first["annotations"], {"sampled": 6, "human_reviewed": 0, "pending": 6})
            self.assertEqual({key: value["originals"] for key, value in first["by_split"].items()},
                             {"train": 6, "validation": 2, "test": 1})
            for filename in ("selection.json", "manifest.jsonl", "dataset.json", "annotation_template.csv"):
                self.assertEqual((a / filename).read_bytes(), (b / filename).read_bytes(), filename)
            fields = set(json.loads(SCHEMA.read_bytes())["required"])
            for line in (a / "manifest.jsonl").read_bytes().splitlines():
                row = json.loads(line)
                self.assertEqual(set(row), fields)
                self.assertEqual(row["schema_version"], 1)
            self.assertEqual(validate_dataset(a)["variants"], 117)
            self.assertEqual(originals, {path: sha256(path.read_bytes()).hexdigest() for path in originals})

            with (a / "annotation_template.csv").open(newline="", encoding="utf-8") as stream:
                reader = csv.DictReader(stream)
                row = next(reader)
                fields = reader.fieldnames
            row.update(status="human_reviewed", reviewer="fixture reviewer", blur="uncertain",
                       underexposure="absent", overexposure="absent", low_resolution="absent", compression_artifacts="present")
            reviews = a / "human_annotations.csv"
            with reviews.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields)
                writer.writeheader()
                writer.writerow(row)
            saved = reviews.read_bytes()
            with redirect_stdout(StringIO()):
                repeat = build_dataset(abo, a, config, True, 1)
            self.assertEqual(reviews.read_bytes(), saved)
            self.assertEqual(repeat["acquisition"], {"reused": 9})
            self.assertEqual(validate_dataset(a)["annotations"], {"sampled": 6, "human_reviewed": 1, "pending": 5})

    def test_resume_after_original_unavailable(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            abo, output = root / "abo", root / "out"
            config = fixture(abo)
            sources, _ = select_sources(abo, config)
            missing = abo / "images/original" / sources[2].object_path
            saved = missing.read_bytes()
            missing.unlink()
            with redirect_stdout(StringIO()), self.assertRaisesRegex(OSError, "Acquired 8/9"):
                build_dataset(abo, output, config, True, 1)
            self.assertFalse((output / "manifest.jsonl").exists())
            self.assertEqual(len(list((output / "receipts").glob("*.json"))), 8)
            missing.write_bytes(saved)
            with redirect_stdout(StringIO()):
                result = build_dataset(abo, output, config, True, 1)
            self.assertEqual(result["acquisition"], {"reused": 8, "copied": 1})
            self.assertEqual(validate_dataset(output)["originals"], 9)
            path = output / sources[0].relative_path
            path.write_bytes(saved)
            with self.assertRaisesRegex(ValueError, "Inconsistent original"):
                validate_dataset(output)

    def test_reject_short_network_response_before_writing_original(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = Source("image", "product", "A", "00/00000000.png", 40, 32)
            response = BytesIO()
            Image.new("RGB", (40, 32)).save(response, format="PNG")
            response.headers = {"Content-Length": str(len(response.getvalue()) + 1)}
            response.seek(0)
            with patch("marketplace_ai.dataset.sources.urlopen", return_value=response) as fetch:
                with self.assertRaisesRegex(OSError, "Content-Length"):
                    acquire_original(source, root / "abo", root / "out", False, 1)
                fetch.assert_called_once_with(source.url, timeout=1)
            self.assertFalse((root / "out" / source.relative_path).exists())

    def test_retries_a_timeout_and_keeps_downloaded_bytes(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = Source("image", "product", "A", "00/00000000.png", 40, 32)
            response = BytesIO()
            Image.new("RGB", (40, 32)).save(response, format="PNG")
            content = response.getvalue()
            response.headers = {"Content-Length": str(len(content))}
            response.seek(0)
            with patch("marketplace_ai.dataset.sources.sleep"), patch(
                "marketplace_ai.dataset.sources.urlopen", side_effect=[TimeoutError("transient timeout"), response]
            ) as fetch:
                info, status = acquire_original(source, root / "abo", root / "out", False, 1)
            self.assertEqual(fetch.call_count, 2)
            self.assertEqual(status, "downloaded")
            self.assertEqual(info.sha256, sha256(content).hexdigest())
            self.assertEqual((root / "out" / source.relative_path).read_bytes(), content)


class DatasetSemanticsTests(unittest.TestCase):
    def test_transitive_duplicate_group_and_pilot_pin(self):
        pilot = load_config(CONFIG).pilot[0]
        rows = []
        for image, product, byte_hash, pixel_hash in (
            ("a", "same-product", pilot["sha256"], "a"),
            ("b", "same-product", "b", "b"),
            ("b", "same-product", "b-variant", "shared"),
            ("c", "other-product", "c", "shared"),
            ("d", "d", "d", "d"),
            ("e", "e", "e", "e"),
            ("f", "f", "f", "f"),
        ):
            rows.append({"source_image_id": image, "product_id": product, "source_url": image,
                         "sha256": byte_hash, "pixel_sha256": pixel_hash})
        config = load_config(CONFIG)
        assigned = assign_partitions(rows, config)
        self.assertEqual(assigned, assign_partitions(list(reversed(rows)), config))
        self.assertEqual({assigned[image] for image in "abc"}, {("a", "train")})
        self.assertEqual({split for _, split in assigned.values()}, {"train", "validation", "test"})

    def test_transformations_start_from_original_and_record_parameters(self):
        original = Image.new("RGB", (80, 60), (100, 100, 100))
        draw = ImageDraw.Draw(original)
        draw.line((0, 0, 79, 59), fill=(240, 240, 240), width=3)
        baseline = original.tobytes()
        results = {(name, severity): (params, content) for name, severity, params, content in (
            variants(original, load_config(CONFIG).transforms)
        )}
        self.assertEqual(len(results), 13)
        self.assertEqual(original.tobytes(), baseline)
        for name, value in [("underexposure", 45), ("overexposure", 170)]:
            with Image.open(BytesIO(results[name, 2][1])) as image:
                self.assertEqual(image.getpixel((79, 0)), (value,) * 3)
        reduced = inspect_image(results["resolution_reduction", 2][1])
        self.assertEqual((reduced.width, reduced.height), (32, 24))
        self.assertEqual(inspect_image(results["jpeg_compression", 2][1]).format, "JPEG")
        self.assertEqual(results["jpeg_compression", 2][0], {"quality": 15, "subsampling": "4:2:0"})
        self.assertEqual(results["gaussian_blur", 5][0], {"radius_px": 24.0})
