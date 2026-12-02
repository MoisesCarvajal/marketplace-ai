# v0.1.0 — Image Quality Analyzer

- Analyse one local product image with a Python CLI. Variance of Laplacian is the default, with Tenengrad and Brenner gradient available for comparison.
- Reproduce the ABO pilot with 10 independent originals and five Gaussian blur levels per original. Evaluation keeps related images in the same partition and calibrates cutoffs on development groups.
- On the three held-out source groups, the default flagged 14 of 15 synthetic blur variants and none of the three originals. Laplacian led grouped development validation. Brenner classified all 18 held-out files correctly in this pilot.

The cutoffs describe a small synthetic blur experiment. The AI-assisted annotations on originals provide separate context. See the repository README and blur evaluation for installation, usage, and limitations.
