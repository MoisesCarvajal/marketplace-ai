# ABO image-quality dataset v0.2.0

**Status** · Verified local release candidate.

## Composition and status

The default sample targets 120 ABO main product images across 12 product types. Ten images per type keep the largest catalog categories from dominating the pilot while keeping the download and review workloads manageable. Selection uses a seeded shuffle of sorted candidates and cycles through the configured categories. Each product, image ID and object path is selected once.

The verified build contains 120 originals and 1,560 variants. An offline rebuild with the same configuration reproduced the selection, manifest, summary and review template byte for byte. The validator checked all 1,680 images, their hashes and the split assignments. The human-review sample covers all 12 categories. It contains 36 originals, with 0 reviewed and 36 pending.

| ABO category | Train originals | Validation originals | Test originals | Total |
| --- | ---: | ---: | ---: | ---: |
| BACKPACK | 5 | 2 | 3 | 10 |
| BOOT | 7 | 0 | 3 | 10 |
| CELLULAR_PHONE_CASE | 8 | 1 | 1 | 10 |
| CHAIR | 7 | 2 | 1 | 10 |
| DRINKING_CUP | 7 | 2 | 1 | 10 |
| GROCERY | 8 | 0 | 2 | 10 |
| HEALTH_PERSONAL_CARE | 7 | 2 | 1 | 10 |
| KITCHEN | 8 | 2 | 0 | 10 |
| LAMP | 5 | 3 | 2 | 10 |
| PET_SUPPLIES | 8 | 1 | 1 | 10 |
| SHOES | 9 | 1 | 0 | 10 |
| SPORTING_GOODS | 5 | 2 | 3 | 10 |
| **Originals** | **84** | **18** | **18** | **120** |
| **Variants** | **1,092** | **234** | **234** | **1,560** |

## Reproduce the build

### Fetch ABO metadata

From the repository root, install the locked environment and download the listings archive and image index if they are missing. These files are shared with the v0.1.0 pilot.

```bash
uv sync --locked
abo=data/raw/AmazonBerkeleyObjects
mkdir -p "$abo/images/metadata"
curl -fL https://amazon-berkeley-objects.s3.amazonaws.com/archives/abo-listings.tar -o "$abo/abo-listings.tar"
tar -xf "$abo/abo-listings.tar" -C "$abo"
curl -fL https://amazon-berkeley-objects.s3.us-east-1.amazonaws.com/images/metadata/images.csv.gz -o "$abo/images/metadata/images.csv.gz"
```

### Build and validate

```bash
uv run --locked python -m marketplace_ai.dataset plan
uv run --locked python -m marketplace_ai.dataset build
uv run --locked python -m marketplace_ai.dataset validate
```

The default configuration is `configs/abo-v0.2.toml`, with seed `42` and output `data/processed/abo_v020/`. Use `--sample-size` to override the count and `--output` for a separate run. Keep outputs outside Git. Use `--abo-root` to point at another extracted ABO metadata tree, with any predownloaded source images in its `images/original/` hierarchy. Add `--offline` to `build` when the selected originals are available locally.

Repeat `build` with the same configuration and output directory to resume an interrupted acquisition. Transient download errors are retried and the successful downloads are kept. Each original is decoded, checked against the image index and recorded with a SHA-256 receipt. A changed selection, metadata snapshot or configuration requires a different output directory. The build publishes the complete manifest after acquiring every planned source and generating the variants.

## Transformations

Each variant starts from the original's EXIF-oriented RGB pixels, with transparency composited against white. Levels are ordered from mild to strong. PNG stores the non-JPEG variants without additional lossy compression.

| Transformation | Default parameters in increasing severity | Output |
| --- | --- | --- |
| Gaussian blur | Radius 1.5, 3, 6, 12 and 24 px | PNG |
| Underexposure | Brightness factors 0.75 and 0.45 | PNG |
| Overexposure | Brightness factors 1.25 and 1.7 | PNG |
| Resolution reduction | Scales 0.75 and 0.4, Lanczos resampling | PNG |
| JPEG compression | Quality 45 and 15, 4:2:0 subsampling | JPEG |

The complete default build produces 13 variants per original. Synthetic labels record the applied operation and its parameter. They describe controlled changes, whose visible impact varies with the source image. Brightness scaling approximates exposure changes and JPEG re-encoding can compound existing compression.

## Partition integrity

The default targets are 70% train, 15% validation and 15% test by original count. The pipeline groups all variants with their source, along with any connected matches by product ID, source URL, file SHA-256 or exact decoded RGB pixels. All rows in a group share one `group_id` and `split`. The split uses seeded group ordering and fills the global target counts where group sizes permit. Individual categories can be absent from a partition, as shown above. `dataset.json` records actual counts once a build succeeds. [Inspect an example group in the notebook](../notebooks/05_abo_dataset_engineering.ipynb)

The v0.1.0 pilot's image IDs, product IDs and object paths are excluded by configuration. Any exact file or decoded-pixel match to a pilot image discovered later ties its group to train. Keep test separate from transformation calibration and model selection. The duplicate check covers exact matches. Crops and visually similar images can require additional review.

## Output files

| Path under the output directory | Contents |
| --- | --- |
| `selection.json` | Seeded source list, configuration, metadata checksums and planned category counts |
| `originals/` and `receipts/` | Original bytes and download verification records |
| `variants/` | Transformed images |
| `manifest.jsonl` | Versioned records for originals and variants, including their source links, group assignments and checksums |
| `dataset.json` | Dataset version, selection and manifest checksums, and actual counts |
| `annotation_template.csv` | Seeded sample of up to 36 originals for human review, stratified by product type and split |
| `human_annotations.csv` | Reviewer-entered labels, when supplied |

Each JSONL line follows [manifest schema 1](schemas/abo-manifest-v1.json). The `validate` command checks expected assets, dimensions, byte and pixel checksums, source links and reproducible group assignments. Human reviews follow the [annotation guide](IMAGE_ANNOTATION_GUIDE.md).

## Source and limits

The originals are Amazon Berkeley Objects images by Amazon.com under CC BY 4.0. This project applies the transformations listed above to those images. [ABO dataset](https://amazon-berkeley-objects.s3.amazonaws.com/index.html) · [Complete dataset and benchmark credits](https://www.amazon.science/code-and-datasets/amazon-berkeley-objects-abo-dataset) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

This small, deliberately balanced sample does not estimate the frequency of defects in production listings. An unmodified original can already have a defect. The v0.1.0 AI-assisted pilot observations have separate provenance, and all 36 v0.2.0 human reviews are pending.
