"""Command-line interface for single-image blur analysis."""

import argparse
import json
from pathlib import Path

from PIL import Image

from .sharpness import METHODS, load_grayscale


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Measure the sharpness of a product image.")
    parser.add_argument("image", type=Path, help="Path to an image")
    methods = parser.add_mutually_exclusive_group()
    methods.add_argument("--method", choices=METHODS, help="Select a sharpness measure")
    methods.add_argument("--all", action="store_true", help="Show all three measures")
    args = parser.parse_args(argv)

    calibration = json.loads(Path(__file__).with_name("pilot_calibration.json").read_text(encoding="utf-8"))
    selected = list(METHODS) if args.all else [args.method or calibration["default_method"]]
    try:
        pixels = load_grayscale(args.image)
        scores = {name: METHODS[name](pixels) for name in selected}
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        parser.error(str(error))

    height, width = pixels.shape
    print(f"{args.image} ({width} x {height} px)")
    for name, score in scores.items():
        threshold = calibration["thresholds"][name]
        decision = "possible blur" if score < threshold else "above pilot blur threshold"
        print(f"{name}: {score:.4f} (cutoff {threshold:.4f}) - {decision}")
    print("Cutoffs were calibrated on synthetic Gaussian blur in the ABO pilot.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
