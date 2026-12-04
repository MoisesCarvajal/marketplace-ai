"""Prepare the original v0.1.0 ABO pilot inputs for the blur evaluator."""

import argparse
import csv
import gzip
import json
import re
from io import BytesIO, StringIO
from random import Random
from urllib.request import urlopen

from PIL import Image, ImageFilter

from marketplace_ai.dataset.files import write_atomic
from marketplace_ai.dataset.images import inspect_image
from marketplace_ai.dataset.sources import ABO_ORIGINALS, OBJECT_PATH
from scripts.evaluate_blur import ACQUISITION, RADII, ROOT, SEED, VARIANTS


def select_pilot(abo_dir):
    """Replay the seed-42 selection from the pilot acquisition notebook."""
    shards = sorted((abo_dir / "listings/metadata").glob("listings_*.json.gz"))
    index_path = abo_dir / "images/metadata/images.csv.gz"
    if not shards or not index_path.is_file():
        raise FileNotFoundError("Missing ABO metadata. See docs/DATASET_V020.md.")

    candidates = set()
    for shard in shards:
        with gzip.open(shard, "rt", encoding="utf-8") as records:
            for line in records:
                row = json.loads(line)
                product_id, image_id = row.get("item_id"), row.get("main_image_id")
                attribute = row.get("product_type")
                if isinstance(attribute, str):
                    product_type = attribute.strip()
                else:
                    values = (item.get("value") for item in (attribute or []) if isinstance(item, dict))
                    product_type = next(
                        (value.strip() for value in values if isinstance(value, str) and value.strip()), ""
                    )
                if product_id and image_id and product_type:
                    candidates.add((product_id, image_id, product_type))

    wanted = {image_id for _, image_id, _ in candidates}
    with gzip.open(index_path, "rt", encoding="utf-8", newline="") as index_file:
        index = {row["image_id"]: row for row in csv.DictReader(index_file)
                 if row["image_id"] in wanted and row["path"]}

    matches = sorted(row for row in candidates if row[1] in index)
    Random(SEED).shuffle(matches)
    selected = []
    products, images, paths, types = set(), set(), set(), set()
    for prefer_new_type in (True, False):
        for product_id, image_id, product_type in matches:
            metadata = index[image_id]
            path = metadata["path"]
            if product_id in products or image_id.casefold() in images or path in paths:
                continue
            if prefer_new_type and product_type in types:
                continue
            if not OBJECT_PATH.fullmatch(path):
                raise ValueError(f"Unexpected ABO path: {path}")
            if not re.fullmatch(r"[A-Za-z0-9_+-]+", image_id):
                raise ValueError(f"Unexpected ABO image ID: {image_id!r}")
            selected.append((product_id, image_id, product_type, metadata))
            products.add(product_id)
            images.add(image_id.casefold())
            paths.add(path)
            types.add(product_type)
            if len(selected) == 10:
                return selected
    raise ValueError(f"Expected 10 pilot sources, found {len(selected)}.")


def preserve_or_write(path, content):
    if path.is_file():
        if path.read_bytes() != content:
            raise ValueError(f"Existing pilot artifact differs: {path}")
        return
    write_atomic(path, content)


def save_manifest(path, rows):
    output = StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    preserve_or_write(path, output.getvalue().encode("utf-8"))


def prepare_pilot(root, offline=False):
    acquisition = root / ACQUISITION.relative_to(ROOT)
    variants = root / VARIANTS.relative_to(ROOT)
    selected = select_pilot(acquisition.parent)
    originals, defects = [], []
    for product_id, image_id, product_type, metadata in selected:
        width, height = int(metadata["width"]), int(metadata["height"])
        source_url = ABO_ORIGINALS + metadata["path"]
        source = acquisition / "original" / metadata["path"]
        if source.is_file():
            content = source.read_bytes()
        elif offline:
            raise FileNotFoundError(f"Original required for offline preparation: {source}")
        else:
            with urlopen(source_url, timeout=30) as response:
                content = response.read()
                content_length = response.headers.get("Content-Length")
            if content_length is not None and len(content) != int(content_length):
                raise OSError(f"Incomplete download: {source_url}")
        info = inspect_image(content)
        if (info.width, info.height) != (width, height):
            raise ValueError(f"Original size differs from the ABO index: {image_id}")
        preserve_or_write(source, content)
        source_path = source.relative_to(root).as_posix()
        originals.append({
            "product_id": product_id,
            "image_id": image_id,
            "product_type": product_type,
            "width": width,
            "height": height,
            "source_url": source_url,
            "local_path": source_path,
        })

        with Image.open(BytesIO(content)) as original:
            for level, radius in enumerate(RADII, start=1):
                destination = variants / "images" / f"{image_id}_gaussian_l{level:02}.png"
                with BytesIO() as output, original.filter(ImageFilter.GaussianBlur(radius)) as blurred:
                    blurred.save(output, format="PNG", compress_level=6)
                    generated = output.getvalue()
                generated_info = inspect_image(generated)
                if (generated_info.width, generated_info.height, generated_info.format) != (width, height, "PNG"):
                    raise ValueError(f"Generated dimensions or format differ: {destination}")
                preserve_or_write(destination, generated)
                defects.append({
                    "source_image_id": image_id,
                    "source_product_id": product_id,
                    "source_product_type": product_type,
                    "source_path": source_path,
                    "source_url": source_url,
                    "source_sha256": info.sha256,
                    "generated_path": destination.relative_to(root).as_posix(),
                    "generated_sha256": generated_info.sha256,
                    "transformation": "gaussian_blur",
                    "severity_level": level,
                    "blur_radius_px": radius,
                    "file_format": "PNG",
                    "width": width,
                    "height": height,
                })

    save_manifest(acquisition / "sample_manifest.csv", originals)
    save_manifest(variants / "manifest.csv", defects)
    print(f"Prepared {len(originals)} originals and {len(defects)} Gaussian blur variants.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Require all selected originals in the local ABO tree.")
    args = parser.parse_args()
    prepare_pilot(ROOT, offline=args.offline)
