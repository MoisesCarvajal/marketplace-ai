# Image Quality Guidelines

Mercado Libre's image guidelines are the initial reference for Marketplace AI. Amazon Berkeley Objects (ABO) provides the images for our experiments.

## Quality criteria

| Criterion | Guidance | Proposed method |
|---|---|---|
| Sharpness | Clear, focused images | Laplacian variance |
| Lighting | Properly illuminated products | Intensity histogram |
| Resolution | 1200 × 1200 px recommended in general | Image dimensions |
| Aspect ratio | Square or similar proportions preferred in general | Width-to-height ratio |
| Background | Follow category-specific rules | Colour analysis and segmentation |
| Composition | Centred product, sufficient coverage and no cropping | Object detection |
| Text and logos | Avoid unauthorised overlays | OCR and visual detection |
| Watermarks | No watermarks | Visual detection |
| Product consistency | Show the item being sold | Multimodal models |
| File properties | JPG, JPEG or PNG; up to 10 MB; RGB preferred | Metadata validation |

The resolution, background and composition guidelines may vary by category. The proposed methods are our own implementation choices, not Mercado Libre's internal algorithms.

## Existing image diagnostics API

Mercado Libre documents four category-dependent diagnostic checks: `white_background`, `minimum_size`, `text_logo` and `watermark`. These provide a reference for future development.

## Initial scope — v0.1.0

- Select 10 original ABO main product images from different categories.
- Inspect the images and generate controlled blur levels.
- Compare Variance of Laplacian, Tenengrad and Brenner gradient on controlled Gaussian blur. [Blur evaluation](../BLUR_EVALUATION.md)

The original images are not assumed to be defect-free. This prototype tests the workflow; it does not establish a general quality threshold or production-level performance. Other criteria will be addressed in later releases.

## References

Mercado Libre Colombia (consulted 30 November 2026):

- [Seller guidelines: product photo quality](https://vendedores.mercadolibre.com.co/aprender/nota/fotos-de-calidad-la-clave-para-destacar-y-vender-mas)
- [Developer documentation: images](https://developers.mercadolibre.com.co/trabajar-con-imagenes)
- [Image moderation](https://developers.mercadolibre.com.co/es_co/moderaciones-de-imagenes)
- [Image diagnostics API](https://developers.mercadolibre.com.co/es_ar/mercadolider-tiendas-oficiales/diagnostico-imagenes)
