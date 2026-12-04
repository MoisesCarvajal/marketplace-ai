# Marketplace AI roadmap

## v0.1.0 · Published

A single-photo CLI with Variance of Laplacian, Tenengrad and Brenner gradient. The 10-source Gaussian blur pilot establishes a classical baseline with grouped development and test splits. [Release](https://github.com/MoisesCarvajal/marketplace-ai/releases/tag/v0.1.0) · [Evaluation](BLUR_EVALUATION.md)

## v0.2.0 · Local release candidate

The dataset CLI prepares and validates a versioned ABO dataset. The local build has 120 originals and 1,560 variants in product-grouped train, validation and test splits. All 36 sampled originals are pending human review. [Dataset guide](DATASET_V020.md)

## Next · Blur comparison and upload demo

1. Compare Laplacian, Tenengrad and Brenner with one pretrained blur CNN without fine-tuning. Use the same held-out product photos for all four methods and keep method and cutoff selection on development data.
2. Report synthetic blur and human-labelled natural blur separately. Include failure cases and runtime in the comparison.
3. Put the selected method behind a small photo upload demo. Publish the comparison and demo as one portfolio milestone and record individual experiments in the evaluation notes.

The [held-out comparison](BLUR_COMPARISON.md) covers synthetic blur. Natural-blur evaluation awaits human review.

## Later

Explore image–text consistency and recommendations through multimodal models and agents.
