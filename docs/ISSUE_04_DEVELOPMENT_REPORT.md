# Issue #4 - Selective image acquisition

`notebooks/02_abo_image_acquisition.ipynb` joins listing `main_image_id` to the ABO image index. It sorts candidates and samples with seed 42, preferring different product types. The notebook downloads only the selected originals and saves their source URLs, IDs, product types, dimensions, and local paths in a CSV manifest.

## Results

- The run read 16 listing shards, found 145,818 eligible listing rows, and matched 123,511 main image IDs in the index. It downloaded 10 original JPEGs for 10 distinct products and product types and wrote 10 manifest rows.
- Pillow verified and decoded all 10 files. Their dimensions matched the index. The manifest IDs, product types, URLs, and paths agreed with the listings and index.
- A read-only replay reused all 10 images with zero HTTP requests. The image bytes stayed the same, and the CSV reproduced in memory matched the saved manifest byte for byte.
- A failed download leaves completed images available for retry. The notebook writes a manifest only after all selected images pass validation. The index supplies no checksums, so a valid replacement image with the same dimensions can pass the reuse check.

## Reproduce the run

1. From the repository root, run `uv sync --locked` with Python 3.12.
2. For a fresh checkout, download and extract the listing archive and download the image index. The commands below use PowerShell.

   ```powershell
   $abo = 'data/raw/AmazonBerkeleyObjects'
   curl.exe --fail --location --create-dirs --remove-on-error --output "$abo/abo-listings.tar" https://amazon-berkeley-objects.s3.amazonaws.com/archives/abo-listings.tar
   tar.exe -xf "$abo/abo-listings.tar" -C "$abo"
   curl.exe --fail --location --create-dirs --remove-on-error --output "$abo/images/metadata/images.csv.gz" https://amazon-berkeley-objects.s3.us-east-1.amazonaws.com/images/metadata/images.csv.gz
   ```

3. Open `notebooks/02_abo_image_acquisition.ipynb` in VS Code, select the project's `.venv` kernel, and run all cells. The notebook fetches the selected files under the official S3 `images/original/` prefix. It saves them under `data/raw/AmazonBerkeleyObjects/images/original/` and writes `data/raw/AmazonBerkeleyObjects/images/sample_manifest.csv`.
4. Check that the manifest has 10 data rows. Run all cells again and check that all 10 images are reported as `reused`. Git excludes the files under `data/`.

## Dataset sources

Amazon Berkeley Objects is licensed under CC BY 4.0. The original images are credited to Amazon.com.

- [Official dataset and credits](https://amazon-berkeley-objects.s3.amazonaws.com/index.html)
- [AWS Open Data Registry](https://registry.opendata.aws/amazon-berkeley-objects/)
- [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/)
