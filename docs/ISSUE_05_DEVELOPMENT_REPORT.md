# Issue #5 - ABO pilot dataset

The pilot uses the 10 original ABO images from Issue #4. This agreed sample size tests the workflow before scaling to the 100-200 images proposed in the issue.

## Results

| Check | Result |
| --- | --- |
| Sample | 10 RGB JPEGs, 10 distinct products and 10 product types |
| Dimensions | Widths 1,092-2,560 px and heights 690-2,560 px |
| Geometry | 1.04-6.55 MP and aspect ratios 0.80-2.32 |
| Orientation | 4 landscape, 3 portrait and 3 square |
| Data checks | All files decoded and matched the manifest dimensions. No missing required metadata or exact file duplicates. |
| Annotation coverage | Exactly one approved annotation row per image ID |

| Annotation field | Approved distribution |
| --- | --- |
| Sharpness | 9 Good, 1 Uncertain |
| Exposure | 8 Good, 2 Uncertain |
| Background | 10 White |
| Product visibility | 10 Good |
| Overall quality | 9 Good, 1 Uncertain |

## Files and decisions

- `notebooks/03_abo_pilot_dataset.ipynb` contains the executed exploration, labelled thumbnails, dimensions plot, annotation rubric and label validation.
- `data/processed/abo_pilot/image_properties.csv` is generated locally and stores native image properties, SHA-256 hashes and source references.
- [quality_annotations.csv](../data/processed/abo_pilot/quality_annotations.csv) is the approved annotation input. The Git ignore rules allow this one CSV under `data/` and exclude the raw inputs and generated properties.

Properties come from the original bytes. Thumbnails are created in memory. Hashes identify byte-identical files. Visual similarity and marketplace compliance are separate questions.

## Annotation methodology

The original ChatGPT review supplied the primary assessment. For each field marked Uncertain, the consolidation used the secondary AI review, which examined a full view and two native-resolution crops per image. Fields rated Uncertain by both reviewers retained that label. The developer approved the consolidation rule and the final labels. These are AI-assisted pilot annotations. Establishing independent human ground truth would require a separate human review.

The light bulb (`61gWKajTaqL`) has faint technical markings and remains Uncertain for sharpness, exposure and overall quality. The black boot (`61oE2Ce-mUL`) is Good overall. Its exposure remains Uncertain because the dark upper shows little surface detail. The CSV notes retain the secondary review's observations.

## Reproduction and validation

Use the project Python environment and the existing Issue #4 manifest and images. Run all cells from the repository root or `notebooks/`. The notebook validates the annotation columns, the one-to-one match between images and annotation rows, and the five approved label distributions. It reads the annotation input and regenerates the local properties CSV.

Windows application control blocked a pandas DLL in the project environment. The notebook now uses the Python standard library for CSV processing and descriptive statistics, with the same Pillow and Matplotlib workflows for image decoding and plotting.

All six code cells ran from both starting directories with identical notebook outputs. Both CSVs matched their respective pre-run versions byte for byte. The acquisition manifest and the original images' SHA-256 hashes, sizes and modification times also matched the pre-run snapshot.

## Limitations

With one example per product type, the pilot provides limited evidence about variation within a type or the frequency of defects.

Original images are credited to Amazon.com under CC BY 4.0. [Official ABO dataset and credits](https://amazon-berkeley-objects.s3.amazonaws.com/index.html)
