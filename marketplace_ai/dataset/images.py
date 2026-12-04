"""Decode and fingerprint original and transformed images."""

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from .config import TRANSFORMS


@dataclass(frozen=True)
class ImageInfo:
    width: int
    height: int
    format: str
    sha256: str
    pixel_sha256: str


def oriented_rgb(image: Image.Image) -> Image.Image:
    image = ImageOps.exif_transpose(image)
    if "A" in image.getbands() or "transparency" in image.info:
        rgba = image.convert("RGBA")
        image = Image.alpha_composite(Image.new("RGBA", rgba.size, "white"), rgba)
    return image.convert("RGB")


def inspect_image(content: bytes) -> ImageInfo:
    with Image.open(BytesIO(content), formats=("JPEG", "PNG")) as source:
        source.verify()
    with Image.open(BytesIO(content), formats=("JPEG", "PNG")) as source:
        width, height = source.size
        image_format = source.format
        rgb = oriented_rgb(source)
    digest = sha256(f"{rgb.width}x{rgb.height}\0".encode())
    digest.update(rgb.tobytes())
    return ImageInfo(width, height, image_format, sha256(content).hexdigest(), digest.hexdigest())


def variants(original: Image.Image, levels: dict[str, list[float | int]]):
    """Yield each effect independently from the oriented, RGB original."""
    for name, parameter in TRANSFORMS.items():
        for severity, value in enumerate(levels[name], start=1):
            params = {parameter: value}
            if name == "gaussian_blur":
                image = original.filter(ImageFilter.GaussianBlur(radius=value))
            elif name in {"underexposure", "overexposure"}:
                image = ImageEnhance.Brightness(original).enhance(value)
            elif name == "resolution_reduction":
                size = tuple(max(1, int(dimension * value + 0.5)) for dimension in original.size)
                image = original.resize(size, Image.Resampling.LANCZOS)
                params["resampling"] = "lanczos"
            else:
                image = original
                params["subsampling"] = "4:2:0"

            image_format = "JPEG" if name == "jpeg_compression" else "PNG"
            with BytesIO() as output:
                if image_format == "JPEG":
                    image.save(output, format="JPEG", quality=value, subsampling=2)
                else:
                    image.save(output, format="PNG", compress_level=3)
                yield name, severity, params, output.getvalue()
