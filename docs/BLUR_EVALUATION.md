# Gaussian blur evaluation

## Method

The ABO pilot contains 10 unmodified source images and five Gaussian blur variants per source at radii of 1.5, 3, 6, 12 and 24 px. The positive label means Gaussian blur was applied. The negative label identifies the unmodified original, whose natural sharpness may vary.

All metrics use native-resolution 8-bit grayscale pixels. The CLI applies EXIF orientation and composites transparency on white. Larger scores indicate stronger local intensity variation.

| Method | Score |
| --- | --- |
| Variance of Laplacian | Population variance of the four-neighbour Laplacian on interior pixels |
| Tenengrad | Mean squared Sobel magnitude on interior pixels, using both axes |
| Brenner gradient | Average of the horizontal and vertical mean squared differences across two pixels |

The split groups images by source ID, product ID and exact file hash. Sorted group IDs are shuffled with seed 42. Seven source groups (42 images) are used for development and three (18 images) for testing. The test sources are a boot (`61oE2Ce-mUL`), a home storage product (`61x0J-DdZBL`) and a personal care product (`71lR9kq8MmL`).

A score below the cutoff is flagged. Cutoffs maximize balanced accuracy, the mean of positive recall and negative specificity. Candidate cutoffs include midpoints between distinct scores and the two all-or-none endpoints. Ties favour higher specificity, then the lower cutoff. Each method is scored in leave-one-group-out development validation, tuning the cutoff on the remaining development groups in each fold. Method selection uses mean fold balanced accuracy, then mean specificity, then the listed method order. Each final cutoff is refit on all seven development groups before the test set is scored.

## Results

| Method | Cutoff | Development validation balanced accuracy | Test balanced accuracy | TP / TN / FP / FN | Median scoring time |
| --- | ---: | ---: | ---: | --- | ---: |
| Variance of Laplacian | 8.4162 | 88.6% | 96.7% | 14 / 3 / 0 / 1 | 30.32 ms |
| Tenengrad | 1,582.7599 | 81.4% | 96.7% | 14 / 3 / 0 / 1 | 50.24 ms |
| Brenner gradient | 54.1981 | 81.4% | 100% | 15 / 3 / 0 / 0 | 17.09 ms |

Variance of Laplacian is the CLI default because it led grouped development validation. Brenner was fastest and classified all 18 held-out files correctly in this run. Those files came from three sources. Times are medians across 60 images, using the median of three timed calls per image after one untimed call. They measure the sharpness function, including array conversion, on predecoded images. The run used an AMD Ryzen 5 5600H, Windows, Python 3.12.10, NumPy 2.5.5 and Pillow 13.0.0.

| Test images flagged | 0 px | 1.5 px | 3 px | 6 px | 12 px | 24 px |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Variance of Laplacian | 0/3 | 2/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| Tenengrad | 0/3 | 2/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| Brenner gradient | 0/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |

Laplacian missed the 1.5 px personal care variant (8.6006 against 8.4162). Tenengrad missed the 1.5 px boot variant (1,606.6082 against 1,582.7599). Both scores were close to their cutoffs. The Laplacian response flattened at larger radii, with a small rise in median relative score from 6 px to 12 px. Every method flagged all test variants at 3 px and above.

![Sharpness relative to each held-out original as Gaussian radius increases](figures/blur_severity_response.png)

## Content, dimensions and annotation context

The unmodified light bulb scored 11.68 on Laplacian at 3.79 MP, while the textured herb image scored 2,049.53 at 4.51 MP. This comparison reflects differences in content as well as size. A separate in-memory probe used Lanczos resampling to halve both dimensions of the three test originals. Laplacian scores ranged from 0.33 to 3.74 times the native-resolution scores, and none of the nine method decisions changed. The probe shows sensitivity to the combination of sampling scale and resampling. It was separate from fitting and held-out performance.

![Native-resolution sharpness scores and pilot cutoffs by original image size](figures/blur_original_scores.png)

The AI-assisted sharpness annotations cover the 10 originals. Nine were rated Good and one, the light bulb, was rated Uncertain. The two gradient methods flagged the bulb, while Laplacian did not. The bulb belongs to the development set. This comparison gives image-level context, and the annotation labels do not enter threshold fitting or the reported confusion counts.

The pilot has 10 independent sources and one example per product type. The test set is too small to estimate generalization reliably. Synthetic Gaussian blur covers one degradation process, and an absolute cutoff can respond to original texture, contrast, framing and resolution. Interpret the cutoffs as prototype indicators of possible blur.

## Reproduce the benchmark

Run from the repository root. With the original pilot manifests and images in place, run the evaluator directly. In a fresh checkout, [fetch the ABO metadata](DATASET_V020.md#fetch-abo-metadata) before preparing the pilot. The preparation command replays the seed-42 selection and downloads only the ten selected source objects. Add `--offline` when those originals are already available locally.

```bash
uv sync --locked
uv run --locked python -m scripts.prepare_blur_pilot
uv run --locked python -m scripts.evaluate_blur
uv run --locked python -m unittest discover -s tests -v
```

The evaluator writes group assignments, scores, error rows, severity summaries, the resize probe, evaluation plots and the recalculated calibration to `data/processed/blur_evaluation/`. Use `--output` to write a separate run. Scoring timings vary across runs. The CLI uses the checked-in pilot calibration and can analyse an independent local image without the dataset. [Acquisition walkthrough](../notebooks/02_abo_image_acquisition.ipynb) · [Originals and AI-assisted observations](../notebooks/03_abo_pilot_dataset.ipynb) · [Blur comparisons](../notebooks/04_generate_controlled_defects.ipynb)

The original images are credited to Amazon.com under CC BY 4.0. [ABO dataset and credits](https://amazon-berkeley-objects.s3.amazonaws.com/index.html)
