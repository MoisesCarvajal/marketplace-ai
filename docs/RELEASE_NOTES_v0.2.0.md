# Marketplace AI v0.2.0 - Dataset Engineering

- Adds a terminal pipeline for deterministic selection, resumable ABO downloads, five controlled image transformations and a versioned manifest.
- Introduces grouped train, validation and test partitions using source identity, product identity and exact byte and pixel checksums.
- Adds a separate stratified human-review template and annotation guide for natural defects on original images.
- Preserves the v0.1.0 pilot, blur benchmark and sharpness CLI interface.

The verified dataset contains 120 ABO originals across 12 categories and 1,560 variants. Its 84/18/18 train, validation and test split was reproduced in a full offline rebuild, with byte-identical manifests. All 16 unit tests pass. The 36-image sample is ready for human review. [Dataset guide](DATASET_V020.md)
