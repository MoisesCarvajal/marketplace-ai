"""Configuration shared by the acquisition and dataset stages."""

import re
import tomllib
from dataclasses import dataclass
from math import isfinite
from pathlib import Path


SPLITS = ("train", "validation", "test")
TRANSFORMS = {
    "gaussian_blur": "radius_px",
    "underexposure": "brightness_factor",
    "overexposure": "brightness_factor",
    "resolution_reduction": "scale",
    "jpeg_compression": "quality",
}


@dataclass(frozen=True)
class Config:
    seed: int
    sample_size: int
    annotation_size: int
    categories: list[str]
    splits: dict[str, int]
    transforms: dict[str, list[float | int]]
    pilot: list[dict[str, str]]


def load_config(path: Path, sample_size: int | None = None) -> Config:
    with path.open("rb") as source:
        config = tomllib.load(source)
    if sample_size is not None:
        config["sample_size"] = sample_size
    try:
        result = Config(**config)
    except TypeError as exc:
        raise ValueError(f"Invalid configuration fields: {exc}") from exc
    if any(type(value) is not int for value in (result.seed, result.sample_size, result.annotation_size)):
        raise ValueError("Seed and sample sizes must be integers.")
    if result.sample_size < 3 or result.annotation_size < 1:
        raise ValueError("Select at least three sources and a positive annotation sample size.")
    categories = result.categories
    if not categories or len(set(categories)) != len(categories):
        raise ValueError("Provide a non-empty list of unique ABO categories.")
    if set(result.splits) != set(SPLITS) or any(
        type(weight) is not int or weight <= 0 for weight in result.splits.values()
    ) or sum(result.splits.values()) != 100:
        raise ValueError("Train, validation and test weights must be positive integers totalling 100.")
    if set(result.transforms) != set(TRANSFORMS):
        raise ValueError("Configure severity levels for all five supported transformations.")
    for name, levels in result.transforms.items():
        if not levels or any(type(value) not in (int, float) or not isfinite(value) for value in levels):
            raise ValueError(f"Invalid severity values for {name}.")
        if name in {"gaussian_blur", "overexposure"}:
            boundary = 0 if name == "gaussian_blur" else 1
            valid = levels[0] > boundary and all(a < b for a, b in zip(levels, levels[1:]))
        else:
            boundary = 100 if name == "jpeg_compression" else 1
            valid = 0 < levels[-1] <= levels[0] < boundary and all(a > b for a, b in zip(levels, levels[1:]))
        if name == "jpeg_compression":
            valid = valid and all(type(value) is int for value in levels)
        if not valid:
            raise ValueError(f"Configure valid {name} levels in increasing order of severity.")
    for item in result.pilot:
        if set(item) != {"image_id", "product_id", "object_path", "sha256", "pixel_sha256"} or any(
            not re.fullmatch(r"[a-f0-9]{64}", item[key]) for key in ("sha256", "pixel_sha256")
        ):
            raise ValueError("A pilot exclusion record has invalid fields or checksums.")
    return result
