# Human review of original product images

Copy `annotation_template.csv` to `human_annotations.csv` in the dataset output directory. The template starts with `status=pending` and empty defect fields. Keep its asset identifiers, split and paths. Review the original identified by `path`, relative to the output directory.

View the full image and inspect the product at native resolution. Judge visible loss of useful detail. Use `present` when the evidence is clear, `absent` when no meaningful instance is visible, and `uncertain` when the image cannot support a confident decision. Each field is independent.

| Field | Look for | Example |
| --- | --- | --- |
| `blur` | Soft edges or directional smear that obscures the product | Lettering smeared across the packaging |
| `underexposure` | Shadow clipping or darkness that hides important detail | A dark shoe with a sole that merges into a uniform black area |
| `overexposure` | Highlight clipping that hides texture or shape | White fabric with large blown regions and no visible weave |
| `low_resolution` | Too few native pixels for the product detail needed | A small product crop whose labels are unreadable at native size |
| `compression_artifacts` | Blocks, ringing or banding around the product | Visible JPEG blocks in a smooth background near the product edge |

Use `uncertain` when intentional depth of field, studio lighting, smooth textures or another defect makes attribution ambiguous. In `notes`, identify the affected area and record the reason for difficult decisions. After completing all five judgments, set `status=human_reviewed` and enter a reviewer identifier. Leave unfinished rows pending.

The pipeline counts completed human reviews only from the returned CSV. The original and synthetic manifest labels serve a separate purpose. The AI-assisted notes for the v0.1.0 pilot have their own provenance and are excluded from the v0.2.0 human count. Use validation data for methodological decisions and keep the test split independent.
