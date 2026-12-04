"""Plan a balanced ABO sample and resume acquisition of original bytes."""

import csv
import gzip
import json
import re
from collections import deque
from dataclasses import dataclass
from http.client import HTTPException
from pathlib import Path
from random import Random
from time import sleep
from urllib.error import HTTPError
from urllib.request import urlopen

from PIL import Image

from .config import Config
from .files import json_bytes, sha256_file, write_atomic
from .images import ImageInfo, inspect_image


ABO_ORIGINALS = "https://amazon-berkeley-objects.s3.us-east-1.amazonaws.com/images/original/"
ABO_CREDIT = "Amazon.com"
ABO_LICENSE = "CC-BY-4.0"
ABO_LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
OBJECT_PATH = re.compile(r"[a-f0-9]{2}/[a-f0-9]+\.(?:jpg|png)")
IMAGE_ERRORS = (OSError, SyntaxError, ValueError, Image.DecompressionBombError)
DOWNLOAD_ERRORS = (*IMAGE_ERRORS, HTTPException)


@dataclass(frozen=True, order=True)
class Source:
    image_id: str
    product_id: str
    product_type: str
    object_path: str
    width: int
    height: int

    @property
    def url(self) -> str:
        return ABO_ORIGINALS + self.object_path

    @property
    def relative_path(self) -> str:
        return f"originals/{self.object_path}"


def _product_type(attribute):
    if isinstance(attribute, str):
        return attribute.strip()
    for entry in attribute or []:
        value = entry.get("value") if isinstance(entry, dict) else None
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def select_sources(abo_root: Path, config: Config) -> tuple[list[Source], dict[str, str]]:
    listings = sorted((abo_root / "listings/metadata").glob("listings_*.json.gz"))
    index = abo_root / "images/metadata/images.csv.gz"
    if not listings or not index.is_file():
        raise FileNotFoundError(f"Missing ABO listings or images.csv.gz under {abo_root}. See docs/DATASET_V020.md.")

    pilot = {key: {item[key] for item in config.pilot} for key in ("image_id", "product_id", "object_path")}
    categories = set(config.categories)
    candidates = set()
    for path in listings:
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            for line in stream:
                row = json.loads(line)
                category = _product_type(row.get("product_type"))
                image, product = row.get("main_image_id"), row.get("item_id")
                if category in categories and isinstance(image, str) and isinstance(product, str) and product and (
                    re.fullmatch(r"[A-Za-z0-9_+-]+", image)
                    and image not in pilot["image_id"] and product not in pilot["product_id"]
                ):
                    candidates.add((image, product, category))

    wanted = {candidate[0] for candidate in candidates}
    indexed = {}
    with gzip.open(index, "rt", encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            image, path = row["image_id"], row["path"]
            if image in wanted and OBJECT_PATH.fullmatch(path) and path not in pilot["object_path"]:
                width, height = int(row["width"]), int(row["height"])
                if min(width, height) > 0:
                    value = (path, width, height)
                    if indexed.setdefault(image, value) != value:
                        raise ValueError(f"Conflicting ABO index entries for {image}.")

    matches = sorted(Source(*item, *indexed[item[0]]) for item in candidates if item[0] in indexed)
    rng = Random(config.seed)
    rng.shuffle(matches)
    order = sorted(categories)
    rng.shuffle(order)
    queues = {category: deque() for category in order}
    for match in matches:
        queues[match.product_type].append(match)
    if missing := [category for category in order if not queues[category]]:
        raise ValueError(f"No eligible ABO sources for: {', '.join(missing)}.")

    selected = []
    seen_images, seen_products, seen_paths = set(), set(), set()
    while len(selected) < config.sample_size:
        previous = len(selected)
        for queue in queues.values():
            while queue:
                source = queue.popleft()
                image = source.image_id.casefold()  # Original IDs also name variant files on Windows.
                if image in seen_images or source.product_id in seen_products or source.object_path in seen_paths:
                    continue
                selected.append(source)
                seen_images.add(image)
                seen_products.add(source.product_id)
                seen_paths.add(source.object_path)
                break
            if len(selected) == config.sample_size:
                break
        if len(selected) == previous:
            raise ValueError(f"Selected only {previous} distinct sources out of {config.sample_size} requested.")
    fingerprints = {path.relative_to(abo_root).as_posix(): sha256_file(path) for path in [*listings, index]}
    return selected, fingerprints


def _validate_source(source: Source, content: bytes) -> ImageInfo:
    info = inspect_image(content)
    expected_format = "JPEG" if source.object_path.endswith(".jpg") else "PNG"
    if (info.width, info.height, info.format) != (source.width, source.height, expected_format):
        raise ValueError(f"Original dimensions or format differ from the ABO index for {source.image_id}.")
    return info


def _download(url: str, timeout: float) -> bytes:
    for attempt in range(3):
        try:
            with urlopen(url, timeout=timeout) as response:
                content = response.read()
                length = response.headers.get("Content-Length")
            break
        except (OSError, HTTPException) as exc:
            permanent = isinstance(exc, HTTPError) and exc.code not in (408, 429) and exc.code < 500
            if permanent or attempt == 2:
                raise
            sleep(0.5 * 2**attempt)
    if length is not None and len(content) != int(length):
        raise OSError("Download size differs from Content-Length.")
    return content


def acquire_original(source: Source, abo_root: Path, output: Path, offline: bool, timeout: float):
    """Reuse validated cache entries. Publish originals only after byte and image checks."""
    destination = output / source.relative_path
    receipt = output / "receipts" / f"{source.image_id}.json"
    saved = json.loads(receipt.read_bytes()) if receipt.is_file() else None
    local_source = abo_root / "images/original" / source.object_path

    for path, status in ((destination, "reused"), (local_source, "copied")):
        if not path.is_file():
            continue
        try:
            content = path.read_bytes()
            info = _validate_source(source, content)
        except IMAGE_ERRORS:
            continue
        expected = {"source_url": source.url, "sha256": info.sha256}
        if saved is not None and expected != saved:
            continue
        if path != destination:
            write_atomic(destination, content)
        if saved is None:
            write_atomic(receipt, json_bytes(expected))
        return info, status

    if offline:
        raise OSError(f"Offline cache is missing or invalid for {source.image_id}: {source.object_path}")
    try:
        content = _download(source.url, timeout)
        info = _validate_source(source, content)
        if saved is not None and info.sha256 != saved["sha256"]:
            raise ValueError("Downloaded bytes differ from the existing receipt.")
    except DOWNLOAD_ERRORS as exc:
        raise OSError(f"Cannot acquire {source.image_id} from {source.url}: {exc}") from exc
    write_atomic(destination, content)
    write_atomic(receipt, json_bytes({"source_url": source.url, "sha256": info.sha256}))
    return info, "downloaded"
