# Marketplace AI

Marketplace AI is a project for checking the quality of online marketplace listings before sellers publish them.

**Available checks: sharpness and experimental exposure.** The local demo analyzes both from one photo. The command-line tool checks sharpness.

**What we plan to explore next:** other photo quality checks, such as compression, and whether the photos match the listing text. See the [roadmap](docs/ROADMAP.md).

**[Try the local demo](#try-the-local-demo)** · [Read the benchmark](docs/BLUR_COMPARISON.md)

## Try the local demo

![Marketplace AI demo showing a synthetic control and its sharpness result](docs/figures/blur-demo-preview.png)

*Preview of the earlier sharpness-only demo with a synthetic control.*

Run from the project root and open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). Choose one JPEG, PNG or WebP file. The results panel shows the preview and the result of each available check. Sharpness and experimental exposure are scored independently. The summary passes only if neither check raises a warning, and does not guarantee marketplace acceptance. Compression and photo-text consistency are marked unavailable. Close the server with Ctrl+C. Use `--port 8001` and the corresponding URL if port 8000 is busy.

```bash
uv sync --locked
uv run --locked python -m marketplace_ai.demo
```

The browser sends the photo only over loopback to the Python process, which decodes and scores it in memory. The demo keeps no photo files and uses no external API or telemetry. Files up to 12 MiB and 16 megapixels are supported.

The score is native-resolution variance of Laplacian, in squared grayscale intensity units. The Python backend uses the benchmark's EXIF orientation, white background for transparency and 8-bit grayscale conversion. It flags `score <= 34.78266840648346`, the frozen validation cutoff from the [step 2 comparison](docs/BLUR_COMPARISON.md). The decision uses the full-precision score and the display rounds it. The result describes a possible warning calibrated on simulated Gaussian blur. Accuracy on natural blur awaits human validation. The [exposure pilot](docs/EXPOSURE_PILOT.md) used simulated brightness changes. Its global histogram can be influenced by the background, and its score does not determine acceptance by a marketplace.

Use the language selector at the top right to switch between Spanish and English. The expected outcomes below are shown in English. Generate three synthetic controls locally with the command below. Select `sharp.png` and expect **No blur detected**. Select `blurred.png` and expect **Possible blur**. Then select `invalid.jpg` and check that the page shows an error and clears the preceding preview and score. Try the same sequence at a narrow browser width.

```bash
uv run --locked python -m scripts.demo_controls
uv run --locked python -m unittest discover -s tests -v
```

The generator writes its drawn control, a 4 px Gaussian blur variant and an invalid file to the ignored directory `.cache/demo-controls`.

## Score a photo

With Python 3.12 and [uv](https://docs.astral.sh/uv/) installed, clone the repository and replace the example path with your own photo.

```bash
git clone https://github.com/MoisesCarvajal/marketplace-ai.git
cd marketplace-ai
uv sync --locked
uv run --locked python -m marketplace_ai "path/to/product.jpg"
```

The default score is Variance of Laplacian. Add `--all` to also see Tenengrad and Brenner gradient, or use `--method brenner` to run Brenner alone.

In the published pilot, a held-out personal care photo (`71lR9kq8MmL`, 1500 × 1500 px) scored **403.9828**. Its 6 px Gaussian blur variant scored **0.8011** and returned `possible blur` against the same cutoff of **8.4162**.

![Matching detail crops from the original ABO photo and its synthetic Gaussian blur variant](docs/figures/gaussian-blur-example.webp)

Photo by Amazon.com / [Amazon Berkeley Objects](https://amazon-berkeley-objects.s3.amazonaws.com/index.html), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Source image](https://amazon-berkeley-objects.s3.us-east-1.amazonaws.com/images/original/cb/cbffcc36.jpg). Both panels use the same 760 × 490 px crop, resized to 380 × 245 px. The right panel applies synthetic Gaussian blur at a 6 px radius before cropping.

To rerun this example after preparing the pilot, use the original and variant paths below.

```bash
uv run --locked python -m marketplace_ai data/raw/AmazonBerkeleyObjects/images/original/cb/cbffcc36.jpg
uv run --locked python -m marketplace_ai data/processed/abo_controlled_defects/images/71lR9kq8MmL_gaussian_l03.png
```

## Results and reproducibility

### v0.1.0 · Published classical blur pilot

The pilot has **10 ABO originals and 50 Gaussian blur variants**. The default method led grouped development validation and flagged 14 of 15 blurred test files. The test files came from three source photos. These cutoffs describe performance on synthetic Gaussian blur in a small pilot. Natural blur, texture and resolution can change how a photo scores. [Published release](https://github.com/MoisesCarvajal/marketplace-ai/releases/tag/v0.1.0) · [Evaluation, plots and reproduction commands](docs/BLUR_EVALUATION.md)

### v0.2.0 · Local dataset engineering candidate

The verified local build contains **120 ABO originals across 12 product types** and **1,560 synthetic variants**. The 84/18/18 original split keeps each product and its variants together, including connected exact duplicates. Human review of natural defects is pending for all 36 sampled originals. [Dataset guide and build commands](docs/DATASET_V020.md) · [Annotation guide](docs/IMAGE_ANNOTATION_GUIDE.md)

### Notebook walkthrough

| Step | Notebook | What to look for |
| --- | --- | --- |
| 1 | [ABO metadata](notebooks/01_abo_data_exploration.ipynb) | Repeated product IDs, shared images and how the index supports selective downloads |
| 2 | [Pilot acquisition](notebooks/02_abo_image_acquisition.ipynb) | The ten selected sources and their original object paths |
| 3 | [Pilot originals](notebooks/03_abo_pilot_dataset.ipynb) | Contact sheet, dimensions and AI-assisted observations |
| 4 | [Gaussian blur pilot](notebooks/04_generate_controlled_defects.ipynb) | The same regions across five radii and the grouped split |
| 5 | [Dataset engineering](notebooks/05_abo_dataset_engineering.ipynb) | Actual split counts, an example product group and human-review status |

The notebooks read local outputs. Use the linked guides to prepare the relevant inputs first, then open the notebooks with the project's `.venv` kernel. The CLI works with an independent local photo.

```bash
uv run --locked python -m unittest discover -s tests -v
```

## Project and credits

Marketplace AI is independent. The [Mercado Libre photo guidelines](docs/guidelines/MERCADO_LIBRE.md) provide seller context. See the [roadmap](docs/ROADMAP.md) for the next portfolio milestone.

Code is licensed under the [MIT License](LICENSE). Amazon Berkeley Objects source photos are credited to Amazon.com under CC BY 4.0. [ABO dataset and credits](https://amazon-berkeley-objects.s3.amazonaws.com/index.html)
