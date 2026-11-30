# Marketplace AI — Development Roadmap

## Development approach

Marketplace AI follows an incremental development approach. Each release introduces new capabilities, experiments or improvements.

Development starts with simple techniques and gradually explores more advanced methods. Technical decisions are based on experimental results, available resources and project requirements.

The roadmap may change as the project evolves.

## Planned releases

### v0.1.0 — Image Quality Analyzer

- Explore the initial data source.
- Build a small and reproducible pilot dataset.
- Generate controlled image-quality defects.
- Implement initial computer vision techniques.
- Evaluate and document the first experimental results.

**Expected outcome:** A functional prototype for basic image-quality assessment.

### v0.2.0 — Dataset Engineering

- Develop a reproducible data acquisition pipeline.
- Expand the dataset.
- Implement additional image transformations.
- Define quality labels and manual annotations.
- Create training, validation and test sets.
- Document the dataset structure and limitations.

**Expected outcome:** A structured dataset for reproducible experiments.

### v0.3.0 — Machine Learning Benchmark

- Extract relevant image features.
- Explore traditional machine learning models.
- Compare trained models with classical computer vision techniques.
- Evaluate detection performance and computational requirements.

**Expected outcome:** An experimental comparison of classical and machine learning approaches.

### v0.4.0 — Deep Learning

- Explore pretrained computer vision models.
- Evaluate transfer learning and fine-tuning.
- Compare deep learning with previous methods.
- Analyse model performance, robustness and limitations.

**Expected outcome:** A comparative evaluation of deep learning techniques for image-quality assessment.

### v0.5.0 — Multimodal AI

- Explore models that process images and text.
- Evaluate image-title consistency.
- Investigate contextual image-quality assessment.
- Compare multimodal models with previous approaches.

**Expected outcome:** An evaluation system that considers both visual and textual product information.

### v0.6.0 — Hybrid AI Engine

- Analyse the results of previous experiments.
- Select suitable techniques for each detection task.
- Combine different methods into a single evaluation pipeline.
- Evaluate the balance between detection performance, processing time and cost.

**Expected outcome:** An integrated evaluation engine supported by experimental results.

### v0.7.0 — Agentic Recommendations

- Build a knowledge base using marketplace guidelines.
- Explore Retrieval-Augmented Generation (RAG).
- Integrate specialised evaluation tools.
- Generate recommendations based on detected problems.
- Compare agentic workflows with simpler recommendation methods.

**Expected outcome:** A recommendation system that provides useful suggestions supported by evaluation results and marketplace guidelines.

### v1.0.0 — Integrated Application

- Integrate the evaluation and recommendation systems.
- Develop an API and a user interface.
- Improve testing, reproducibility and documentation.
- Evaluate deployment options.
- Publish a functional application.

**Expected outcome:** An end-to-end system for product listing quality assessment and recommendations.

## Future improvements

After the initial releases, the project may explore:

- Integration of additional datasets.
- Support for guidelines from different marketplaces.
- Automatic image enhancement.
- Multimodal product search.
- Duplicate product detection.
- Catalogue moderation.
- Batch image processing.
- Model optimisation and monitoring.
- Scalable deployment.
- Marketplace analytics.

Future improvements will be selected based on their relevance and technical value.

## Development tracking

Individual tasks, experiments, issues and improvements are managed through GitHub Issues and GitHub Projects.

Completed releases and major changes will be documented through GitHub Releases.

For detailed technical information, see [PROJECT_SPEC.md](PROJECT_SPEC.md).