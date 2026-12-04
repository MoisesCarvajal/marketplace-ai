# Exposure pilot

The [Mercado Libre guidelines](guidelines/MERCADO_LIBRE.md) call for well-lit products. They do not prescribe a numerical cutoff. These tests evaluate global brightness baselines, not compliance with Mercado Libre requirements.

## Method

Reuse the 10 original Amazon Berkeley Objects pilot photos, verified by SHA-256. Apply five brightness factors below 1 and five above 1 with Pillow. Score each original and variant independently. Fit two cutoffs on seven original photos and their variants; evaluate on three other originals and their variants. This gives 110 image cases, with 33 in the held-out set. Labels describe the operation applied, not whether an actual seller photo needs correction.

## Held-out results

| Histogram baseline | Balanced accuracy | Darkened detected | Unmodified recognized | Brightened detected |
|---|---:|---:|---:|---:|
| Mean luma | 51.1% | 13/15 | 1/3 | 5/15 |
| Median luma | 42.2% | 13/15 | 0/3 | 6/15 |
| Fraction of bright pixels minus fraction of dark pixels | 73.3% | 15/15 | 2/3 | 8/15 |

A fixed class-balanced ridge classifier, fitted on the same development cases, was also explored. It used the mean and median luma and the fractions of near-black and near-white pixels. It achieved 66.7% balanced accuracy: 15/15 darkened, 2/3 unmodified and 5/15 brightened. This added comparison is exploratory, because the held-out outcomes of the histogram baselines had already been reviewed. A fresh independent test set is needed before selecting a production approach.

The third histogram method also led on development data. But it missed seven brightened variants and flagged an unchanged photo. The demo uses it only as an experimental check, not a compliance verdict or validated exposure detector. A next experiment should measure brightness on the product rather than mostly on its background, then test on more independent images, including human-labeled exposure problems.

## Keep marketplace rules separate

The exposure check should return a photo measurement without knowing the marketplace. A later, separate policy layer can select a marketplace and category and evaluate the supported requirements. A failed supported check can be reported as such; if any required check is unimplemented or the platform offers only qualitative guidance, report incomplete validation rather than a blanket pass. This pilot does not add the marketplace selector.

## Reproduce

```bash
uv run --locked python -m scripts.evaluate_exposure --originals .cache/exposure-originals --download
```

The download reads the public originals from [Amazon Berkeley Objects](https://amazon-berkeley-objects.s3.amazonaws.com/index.html) by Amazon.com, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The script keeps the generated variants in memory and writes local CSV and JSON results under `.cache/exposure-pilot`. No photographs are included in these code changes.
