# Marketplace AI — Project Specification

The implemented scope is the published v0.1.0 blur baseline and the local v0.2.0 dataset engineering candidate. The [roadmap](ROADMAP.md) defines the next milestone. The broader product-listing ideas below describe possible later work.

## 1. Project overview

Marketplace AI is an independent AI engineering project focused on evaluating and improving the quality of product listings in e-commerce platforms.

Product images and descriptions are important elements of online marketplaces. However, sellers may upload images with poor quality, incorrect information or visual elements that do not follow marketplace guidelines.

The project explores different techniques to detect these problems, compares their performance and combines the most suitable methods into an intelligent evaluation system.

The system will also explore the use of Generative AI and AI agents to provide useful recommendations based on detected problems and marketplace guidelines.

## 2. Objectives

### General objective

Develop an intelligent system for product listing quality assessment using computer vision, machine learning and generative AI.

### Specific objectives

- Build a reproducible dataset using public product images and controlled transformations.
- Identify and evaluate common image-quality problems in e-commerce listings.
- Compare classical computer vision, traditional machine learning, deep learning and multimodal AI techniques.
- Evaluate the performance, computational cost and limitations of each approach.
- Develop a hybrid system based on experimental results.
- Explore AI agents for generating recommendations supported by marketplace guidelines.
- Integrate the selected methods into a functional application.

## 3. Project scope

The project will be developed incrementally, starting with simple image-quality problems and gradually introducing more complex tasks.

| Task | Description |
|---|---|
| Image sharpness | Detect blurred or poorly focused images. |
| Exposure | Identify images that are too dark or too bright. |
| Resolution | Evaluate image dimensions and resolution requirements. |
| Compression | Identify compression artefacts. |
| Text overlays | Detect promotional text and watermarks. |
| Product framing | Evaluate product visibility and positioning. |
| Background quality | Identify distracting or unsuitable backgrounds. |
| Semantic consistency | Evaluate the relationship between product images and titles. |
| Recommendations | Generate suggestions to improve product listings. |

The final scope may change depending on data availability, experimental results and computational resources.

Automatic image correction and other marketplace applications may be explored in future versions.

## 4. Data sources

The project is designed to support multiple data sources and marketplace guidelines. Initial development will focus on Amazon Berkeley Objects and Mercado Libre, but additional sources may be included as the project evolves.

### 4.1 Amazon Berkeley Objects (ABO)

Amazon Berkeley Objects is the initial and primary data source for the project.

The dataset contains:

- 147,702 product listings.
- 398,212 product images.
- Product titles and categories.
- Additional product and image metadata.

ABO provides real product images, but it was not originally designed for image-quality assessment. A new dataset with specific quality labels will therefore be developed from selected images.

Additional public datasets may be integrated to increase data diversity, improve generalisation and support new evaluation tasks.

**Licence:** Creative Commons Attribution 4.0 (CC BY 4.0).

**References:**

- [Official dataset](https://amazon-berkeley-objects.s3.amazonaws.com/index.html)
- [AWS Open Data Registry](https://registry.opendata.aws/amazon-berkeley-objects/)
- [Official documentation](https://amazon-berkeley-objects.s3.us-east-1.amazonaws.com/README.md)
- [Hugging Face dataset](https://huggingface.co/datasets/huggingface/amazon-berkeley-objects)
- [Original research paper](https://amazon-berkeley-objects.s3.us-east-1.amazonaws.com/static_html/ABO_CVPR2022.pdf)

### 4.2 Marketplace guidelines

Public marketplace guidelines will be used as a reference to define image-quality requirements and recommendation criteria.

The initial reference will be the official Mercado Libre seller documentation.

- [Mercado Libre — Product photography guidelines](https://vendedores.mercadolibre.com.co/aprender/nota/fotos-de-calidad-la-clave-para-destacar-y-vender-mas)

The system will be designed to separate general image-quality assessment from marketplace-specific requirements. This will allow the integration of guidelines from other e-commerce platforms without redesigning the core system.

## 5. Dataset engineering

### 5.1 Data acquisition

The project downloads selected source objects to control storage and computational requirements.

| Stage | Original images |
|---|---:|
| [v0.1.0 blur pilot](BLUR_EVALUATION.md) | 10 |
| [v0.2.0 local dataset build](DATASET_V020.md) | 120 |

The original images should be downloaded selectively rather than downloading the complete dataset.

The acquisition process will preserve original images, product identifiers, metadata and source information.

### 5.2 Data exploration

The initial analysis will focus on:

- Product categories and their distribution.
- Image dimensions and formats.
- Missing or incomplete metadata.
- Duplicate and similar images.
- Existing image-quality problems.
- Available product titles and languages.

The results will support decisions about product selection and dataset construction.

### 5.3 Synthetic data generation

Controlled transformations will be applied to selected product images to simulate common quality problems.

Initial transformations may include:

- Gaussian and motion blur.
- Underexposure and overexposure.
- Image resizing.
- JPEG compression.
- Text and watermark overlays.
- Cropping and positioning changes.

Each transformation will include its parameters, severity level, source image identifier and random seed where applicable.

### 5.4 Manual annotation

Synthetic transformations provide known labels but do not fully represent real-world image-quality problems.

A separate set of manually annotated images will be used to evaluate naturally occurring defects.

Original images will not automatically be considered high-quality images.

Synthetic transformation labels and manual quality annotations will be stored separately.

### 5.5 Dataset partitioning

The dataset will be divided into training, validation and test sets.

Images from the same product, including transformed versions and shared or duplicate images, must remain in the same partition to prevent data leakage.

The test set will remain independent from model selection and parameter tuning.

Dataset composition, transformations, licences and limitations will be documented to support reproducibility.

## 6. Experimental methodology

The project follows a comparative experimental approach.

Different techniques will be evaluated under consistent conditions to identify their advantages, limitations and computational requirements.

### 6.1 Classical computer vision

Explore image-processing techniques and numerical features to detect quality problems without training complex models.

Potential methods include:

- Laplacian variance.
- Gradient-based features.
- Image histograms.
- Brightness and contrast statistics.
- Frequency-domain analysis.
- Optical character recognition (OCR).

These methods will provide the initial experimental baselines.

### 6.2 Traditional machine learning

Evaluate whether trained models improve detection by combining different image features.

Potential models include logistic regression, random forests and gradient boosting.

Model selection will depend on the characteristics of the dataset and the detection task.

### 6.3 Deep learning

Explore pretrained computer vision models and transfer learning for image-quality assessment.

Experiments will evaluate whether deep learning improves detection, robustness and generalisation compared with simpler methods.

### 6.4 Multimodal and generative AI

Explore models capable of processing both images and text.

Potential applications include:

- Image-title consistency.
- Contextual image-quality assessment.
- Product understanding.
- Detection of complex visual problems.
- Structured descriptions of detected issues.

### 6.5 Hybrid approach

Develop a system that combines different techniques based on their experimental performance.

The objective is not to use the most complex model for every task, but to select the most suitable method according to accuracy, latency, computational cost and reliability.

The final hybrid architecture will be defined after evaluating the individual approaches.

### 6.6 Agentic AI

Explore the use of AI agents to generate recommendations using structured detection results and marketplace guidelines.

Potential techniques include:

- Retrieval-Augmented Generation (RAG).
- Tool calling.
- Structured model outputs.
- Context-aware recommendations.

The agentic approach will be compared with simpler recommendation methods to evaluate its actual contribution.

## 7. Research questions

The following questions will guide the experiments:

| ID | Research question |
|---|---|
| RQ1 | Can classical computer vision detect common image-quality problems reliably? |
| RQ2 | Does traditional machine learning improve detection when combining image features? |
| RQ3 | Does deep learning improve robustness and generalisation? |
| RQ4 | Can multimodal AI improve contextual and semantic evaluation? |
| RQ5 | Can a hybrid system achieve a better balance between performance and computational cost? |
| RQ6 | Do AI agents generate more useful recommendations than simpler approaches? |

These questions may be refined as the project develops.

## 8. Evaluation metrics

The methods will be evaluated using metrics appropriate to each task.

### Detection performance

- Precision.
- Recall.
- F1-score.
- Confusion matrix.
- False-positive rate.
- PR-AUC, when applicable.

### Computational performance

- Inference time.
- Processing throughput.
- Memory consumption.
- Computational cost.

### Robustness

- Performance across product categories.
- Performance across defect types and severity levels.
- Performance on synthetic and naturally occurring defects.

### Recommendation quality

- Correctness.
- Relevance.
- Clarity.
- Actionability.
- Consistency with marketplace guidelines.

Experimental comparisons will use consistent evaluation conditions. Confidence intervals and statistical tests will be considered when the amount of data supports them.

## 9. Proposed system architecture

The system is expected to include the following components:

1. Data acquisition and preprocessing.
2. Image-quality detection.
3. Machine learning and multimodal models.
4. Experimental evaluation.
5. Hybrid inference engine.
6. Recommendation system.
7. Application interface.

The architecture will evolve according to experimental results and technical requirements.

Specific technologies and models will be selected during development rather than fixed in advance.

## 10. Limitations

- Public catalogue images may not represent all real marketplace conditions.
- Synthetic defects may differ from naturally occurring defects.
- Image-quality requirements may vary across product categories and marketplaces.
- Some models may require additional computational resources.
- Public datasets do not provide access to internal marketplace performance or sales information.

The project evaluates technical performance. Improvements in sales, conversion rates or other commercial metrics cannot be confirmed without appropriate business data.

Marketplace AI is an independent project and is not affiliated with Amazon or Mercado Libre.

## 11. Technical decisions

| Decision | Status |
|---|---|
| Use one main repository | Defined |
| Compare techniques before combining them | Defined |
| Use an incremental development approach | Defined |
| Build a derived image-quality dataset | Defined |
| Use ABO as the initial data source | Used in both builds |
| Select initial product categories | 12 product types in the v0.2.0 configuration |
| Define the dataset composition for v0.2.0 | 120 originals, 1,560 synthetic variants |
| Select machine learning and deep learning models | Pending |
| Define the final hybrid architecture | Pending |

New technical decisions will be documented as the project evolves.

## 12. Development roadmap

Development stages, planned releases and expected deliverables are described in [ROADMAP.md](ROADMAP.md).
