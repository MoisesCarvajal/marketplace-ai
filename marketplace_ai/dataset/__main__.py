"""Command-line tools for ABO selection, dataset construction and validation."""

import argparse
import json
from collections import Counter
from math import isfinite
from pathlib import Path

from PIL import Image

from .config import load_config
from .pipeline import build_dataset, plan_dataset, validate_dataset


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="Select ABO originals from local metadata without downloading")
    build = commands.add_parser("build", help="Acquire originals, generate variants and assign partitions")
    validate = commands.add_parser("validate", help="Verify files, manifest, splits and human annotations")
    for command in (plan, build, validate):
        command.add_argument("--output", type=Path, default=Path("data/processed/abo_v020"))
    for command in (plan, build):
        command.add_argument("--config", type=Path, default=Path("configs/abo-v0.2.toml"))
        command.add_argument("--abo-root", type=Path, default=Path("data/raw/AmazonBerkeleyObjects"))
        command.add_argument("--sample-size", type=int, help="Override the configured source count")
    build.add_argument("--offline", action="store_true", help="Use only validated local original files")
    build.add_argument("--timeout", type=float, default=15, help="Download timeout in seconds")
    args = parser.parse_args(argv)
    output = args.output.resolve()
    try:
        if args.command == "validate":
            report = validate_dataset(output)
        else:
            config = load_config(args.config, args.sample_size)
            abo_root = args.abo_root.resolve()
            if args.command == "plan":
                sources, selection = plan_dataset(abo_root, output, config)
                present = Counter(source.product_type for source in sources if (
                    (output / source.relative_path).is_file()
                    or (abo_root / "images/original" / source.object_path).is_file()
                ))
                report = {"planned": len(sources), "by_category": selection["planned_by_category"], "local_candidates": dict(present)}
            else:
                if not isfinite(args.timeout) or args.timeout <= 0:
                    raise ValueError("Download timeout must be positive and finite.")
                report = build_dataset(abo_root, output, config, args.offline, args.timeout)
    except (OSError, KeyError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        parser.exit(1, f"Dataset command failed: {exc}\n")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
