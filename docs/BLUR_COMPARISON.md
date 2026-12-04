# Classical and CNN blur comparison

## Dataset and threshold protocol

The ABO v0.2.0 manifest already groups assets by source photo, product and exact duplicates. This comparison verifies the recorded assignments and uses the same files for all four methods. Validation and test each contain 18 separate source groups, 18 unmodified originals and 90 Gaussian variants at radii of 1.5, 3, 6, 12 and 24 px. Other synthetic transformations and the training split are outside this comparison.

The synthetic task detects **added Gaussian blur**. An unmodified original is the negative control for that operation and can already contain blur. Each threshold maximizes validation balanced accuracy. Ties prefer higher specificity and then the highest threshold. The program freezes all four thresholds before scoring the test images. The classical methods use their existing native-resolution grayscale scores with the sign reversed, so all methods flag higher scores.

The separate natural-blur task uses only held-out originals reviewed by a human as `present` or `absent`. It uses the same frozen thresholds. On MCA, all **36 reviews were pending**, including 10 test originals in the review sample. The run produced no natural-blur metrics. The AI-assisted v0.1.0 annotations are outside the comparison. [Dataset guide](DATASET_V020.md) · [Human annotation guide](IMAGE_ANNOTATION_GUIDE.md)

## Frozen CNN

CollexHub publishes the bundled ONNX as a MobileNetV3-Large trained to classify defocus blur, Gaussian blur, motion blur and sharp images. The run used the supplied weights at revision `4d79bb8c8c1cca85f3af08cecc8b568d0d20fc63`, without fine-tuning or test-time augmentation. The pinned README declares MIT for the project and lists this ONNX as its trained model. The revision has no separate weights license file or model card. The rights and provenance of individual training photos, and any overlap with ABO, remain unverified. [Pinned README](https://github.com/CollexHub/ImageBlurDetection/blob/4d79bb8c8c1cca85f3af08cecc8b568d0d20fc63/README.md) · [Pinned weights](https://github.com/CollexHub/ImageBlurDetection/blob/4d79bb8c8c1cca85f3af08cecc8b568d0d20fc63/models/blur_detector.onnx)

Inputs are EXIF-oriented RGB with transparency composited against white for all four methods. The CNN resizes the whole frame to 224 × 224 with bilinear interpolation, matching the upstream Python evaluation path. Input is NCHW float32 with ImageNet normalization after dividing by 255. The score is the sum of the first three softmax outputs, in the published class order. ONNX Runtime 1.24.4 loaded the pinned graph with a `1 × 3 × 224 × 224` test input and returned four finite logits on the CPU provider. The score is a ranking signal for this experiment. [Upstream Python transforms](https://github.com/CollexHub/ImageBlurDetection/blob/4d79bb8c8c1cca85f3af08cecc8b568d0d20fc63/training/evaluate.py)

## Held-out synthetic results

| Method | Validation threshold | Misses / 90 | False alarms / 18 | Balanced accuracy | Median / p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Variance of Laplacian | −34.7827 | 1 | 0 | 99.4% | 44.70 / 75.35 ms |
| Tenengrad | −1,493.9425 | 12 | 1 | 90.6% | 66.54 / 115.96 ms |
| Brenner gradient | −60.6777 | 8 | 2 | 90.0% | 26.79 / 45.44 ms |
| MobileNetV3 | 0.103039 | 24 | 1 | 83.9% | 18.07 / 24.78 ms |

All misses occurred at 1.5 or 3 px. The CNN missed 16 of 18 variants at 1.5 px and 8 of 18 at 3 px. Timings use one image at a time on the AMD Ryzen 5 5600H in MCA, with one ONNX Runtime CPU thread. Each method gets one untimed call and three timed calls per test image. The table summarizes the median per image across all 108 test files from the first run. Timings include method-specific preprocessing and scoring. File I/O, common decode and model initialization are outside the timing window. A repeat with Python network calls blocked reproduced all 864 scores, thresholds and classifications, with normal timing variation.

### Error examples

| Test asset | What happened |
| --- | --- |
| `91bn+b8Wm+L--gaussian_blur-1` (boot, 1.5 px) | All four missed it. Laplacian fell from 1,484.67 on the original to 39.56, still above the cutoff of 34.78 in native sharpness units. It flagged the 3 px variant from the same source. |
| `71PtrHDCNWL--gaussian_blur-2` (phone case, 3 px) | The CNN scored it 0.0541 against 0.1030 and missed it. All three classical methods flagged the variant. Brenner also flagged its unmodified original. |
| `71u+oZHAELL` (unmodified lamp) | The CNN scored 0.5075 and was the only method to flag it. Its natural sharpness remains unverified. |
| `71WmEzNpTFL` (unmodified lamp) | Tenengrad and Brenner flagged this control. Its natural sharpness remains unverified. |

The test represents 18 source groups, with five correlated synthetic variants per original. The fixed-size CNN resize can attenuate mild blur measured in native pixels, and the native classical scores can depend on texture and image dimensions. The results give a comparison for these files and Gaussian radii. Real defocus, motion blur and seller photos remain outside the verified result.

**Recommendation for the demo** · Start with Variance of Laplacian as a possible-blur indicator. It led validation and missed one synthetic test example at a median of about 45 ms, with zero flags on the 18 controls. Keep the threshold frozen for the natural-blur test. Any later recalibration should use human-reviewed validation images and reserve the test originals for confirmation. The faster CNN missed substantially more mild blur in this run.

## Reproduce on MCA

Run from the project root in PowerShell with the [ABO dataset](DATASET_V020.md#reproduce-the-build) prepared and the locked project environment installed. The model and runtime are stored in ignored workspace paths. Only the setup downloads the public model and packages.

```powershell
New-Item -ItemType Directory -Force .cache/marketplace-models | Out-Null
curl.exe -fL "https://raw.githubusercontent.com/CollexHub/ImageBlurDetection/4d79bb8c8c1cca85f3af08cecc8b568d0d20fc63/models/blur_detector.onnx" -o ".cache/marketplace-models/collex-blur-detector.onnx"
uv pip install --python .venv/Scripts/python.exe --link-mode copy --target .cache/blur-benchmark-runtime onnxruntime==1.24.4 numpy==2.5.5
$env:PYTHONPATH = (Join-Path (Get-Location) '.cache/blur-benchmark-runtime')
.\.venv\Scripts\python.exe -B -m scripts.compare_blur
```

The runner checks SHA-256 `50791e3e73756eac5b454ae304709782e88a58cbf5bd64da8bad95a1b3850baf` before loading the weights. It reads the photos and performs inference locally with ONNX Runtime telemetry disabled. Outputs are `data/processed/blur_comparison/summary.json`, `scores.csv` and `errors.csv`. Copy completed labels to `human_annotations.csv` under the dataset directory to enable the separate natural-blur report.
