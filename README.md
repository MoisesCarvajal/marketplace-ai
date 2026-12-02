# Marketplace AI

**v0.1.0 — Image Quality Analyzer**

Marketplace AI measures sharpness in product images. The first prototype analyses one local image with Variance of Laplacian, Tenengrad or Brenner gradient. The project roadmap covers additional image and listing quality checks.

## Install

Use Python 3.12, Git and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/MoisesCarvajal/marketplace-ai.git
cd marketplace-ai
uv sync --locked
```

## Analyse an image

Run these commands from the repository root. Use an existing image path.

```bash
uv run --locked python -m marketplace_ai "path/to/product.jpg"
uv run --locked python -m marketplace_ai "path/to/product.jpg" --all
uv run --locked python -m marketplace_ai "path/to/product.jpg" --method brenner
```

The CLI reports image dimensions, a sharpness score, and whether the score falls below the pilot cutoff. Variance of Laplacian is the default. Here is the output for an unmodified ABO pilot image.

```text
data/raw/AmazonBerkeleyObjects/images/original/cb/cbffcc36.jpg (1500 x 1500 px)
laplacian: 403.9828 (cutoff 8.4162) - above pilot blur threshold
Cutoffs were calibrated on synthetic Gaussian blur in the ABO pilot.
```

## Pilot results

The experiment used 10 [Amazon Berkeley Objects](https://amazon-berkeley-objects.s3.amazonaws.com/index.html) originals and 50 Gaussian blur variants. Seven source groups were used for development and three for testing. The default was selected by grouped development validation before testing.

| Method | Development validation balanced accuracy | Held-out balanced accuracy | Held-out blur variants flagged |
| --- | ---: | ---: | ---: |
| Variance of Laplacian | 88.6% | 96.7% | 14/15 |
| Tenengrad | 81.4% | 96.7% | 14/15 |
| Brenner gradient | 81.4% | 100% | 15/15 |

All three methods left the three unmodified test originals unflagged. The 18 test files represent only three independent sources. Scores depend on image content and resolution, and the cutoffs were calibrated for synthetic Gaussian blur. They do not establish production performance or marketplace compliance.

## Reproduce and test

Run notebooks 02–04 with the project kernel to create the pilot inputs, then run the benchmark and the unit tests from the repository root. The CLI can analyse your own images without the ABO files.

```bash
uv run --locked python -m scripts.evaluate_blur
uv run --locked python -m unittest discover -s tests -v
```

- [Acquisition notebook](notebooks/02_abo_image_acquisition.ipynb), [pilot notebook](notebooks/03_abo_pilot_dataset.ipynb) and [Gaussian blur generation notebook](notebooks/04_generate_controlled_defects.ipynb)
- [Evaluation details, plots and limitations](docs/BLUR_EVALUATION.md)
- [Project specification](docs/PROJECT_SPEC.md) and [development roadmap](docs/ROADMAP.md)

## Licence

The code is licensed under the [MIT License](LICENSE). ABO source images are credited to Amazon.com under CC BY 4.0. Marketplace AI is an independent project. [ABO dataset and credits](https://amazon-berkeley-objects.s3.amazonaws.com/index.html)
