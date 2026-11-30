# Marketplace AI

An AI engineering project for evaluating and improving e-commerce product listings using computer vision, machine learning, multimodal AI and agentic workflows.

**Status:** In development — First release (v0.1.0) planned.

## Overview

Product images and descriptions are essential elements of e-commerce platforms. However, listings may contain poor-quality images, incorrect information or visual elements that do not follow marketplace guidelines.

Marketplace AI explores different techniques to detect these problems, compares their performance and combines the most suitable methods into an intelligent evaluation system.

The project also explores the use of Generative AI and AI agents to provide recommendations based on detected problems and marketplace guidelines.

## Project objectives

- Build a reproducible dataset for product listing quality assessment.
- Compare classical computer vision, machine learning, deep learning and multimodal AI techniques.
- Evaluate detection performance, robustness and computational cost.
- Develop a hybrid evaluation engine based on experimental results.
- Generate recommendations supported by marketplace guidelines.
- Integrate the selected methods into a functional application.

## Proposed architecture

```mermaid
flowchart TD
    A[Data Sources] --> B[Data Engineering]

    B --> C[Classical Computer Vision]
    B --> D[Machine Learning]
    B --> E[Deep Learning]
    B --> F[Multimodal AI]

    C --> G[Comparative Evaluation]
    D --> G
    E --> G
    F --> G

    G --> H[Hybrid AI Engine]

    H --> I[Agentic Recommendations]
    J[Marketplace Guidelines] --> I

    I --> K[Integrated Application]
```

The architecture will evolve based on experimental results and technical requirements.

## Data sources

The initial data source is [Amazon Berkeley Objects (ABO)](https://amazon-berkeley-objects.s3.amazonaws.com/index.html), a public dataset containing product images and metadata.

Selected images will be used to build a reproducible dataset with controlled transformations and manual quality annotations.

The initial evaluation requirements will be based on [Mercado Libre's product photography guidelines](https://vendedores.mercadolibre.com.co/aprender/nota/fotos-de-calidad-la-clave-para-destacar-y-vender-mas).

The system is designed to support additional datasets and marketplace-specific guidelines without redesigning its core evaluation engine.

## Development roadmap

| Release | Objective | Status |
|---|---|---|
| v0.1.0 | Image Quality Analyzer | Planned |
| v0.2.0 | Dataset Engineering | Planned |
| v0.3.0 | Machine Learning Benchmark | Planned |
| v0.4.0 | Deep Learning | Planned |
| v0.5.0 | Multimodal AI | Planned |
| v0.6.0 | Hybrid AI Engine | Planned |
| v0.7.0 | Agentic Recommendations | Planned |
| v1.0.0 | Integrated Application | Planned |

See the [Development Roadmap](docs/ROADMAP.md) for more details.

## Getting started

### Requirements

- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- Git

### Installation

Clone the repository:

```bash
git clone https://github.com/MoisesCarvajal/marketplace-ai.git
cd marketplace-ai
```

Create the Python environment and install dependencies:

```bash
uv sync
```

Verify the environment:

```bash
uv run python --version
```

Project dependencies are managed through `pyproject.toml` and `uv.lock`.

Additional usage instructions will be added as new features are implemented.

## Documentation

- [Project Specification](docs/PROJECT_SPEC.md) — Objectives, datasets, methodology and evaluation criteria.
- [Development Roadmap](docs/ROADMAP.md) — Planned releases and future improvements.
- [Repository Guidelines](AGENTS.md) — Engineering standards and AI-assisted development.

## Licence

The source code is licensed under the [MIT License](LICENSE).

External datasets are subject to their respective licences and attribution requirements.

Marketplace AI is an independent project and is not affiliated with Amazon, Mercado Libre or other e-commerce platforms.