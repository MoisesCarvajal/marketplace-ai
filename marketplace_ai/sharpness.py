"""Classical sharpness scores on native-resolution 8-bit grayscale pixels."""

from pathlib import Path

import numpy as np
from numpy.typing import ArrayLike, NDArray
from PIL import Image, ImageOps


def load_grayscale(path: str | Path) -> NDArray[np.uint8]:
    """Decode the first frame, apply EXIF orientation, and composite alpha on white."""
    with Image.open(path) as image:
        image = ImageOps.exif_transpose(image)
        if "A" in image.getbands() or "transparency" in image.info:
            rgba = image.convert("RGBA")
            image = Image.alpha_composite(Image.new("RGBA", rgba.size, "white"), rgba)
        return np.asarray(image.convert("L"))


def _pixels(image: ArrayLike) -> NDArray[np.float32]:
    pixels = np.asarray(image, dtype=np.float32)
    if pixels.ndim != 2 or min(pixels.shape) < 3:
        raise ValueError("Sharpness scoring requires a grayscale image at least 3 x 3 pixels.")
    return pixels


def variance_of_laplacian(image: ArrayLike) -> float:
    """Return the variance of the four-neighbour Laplacian on interior pixels."""
    pixels = _pixels(image)
    center = pixels[1:-1, 1:-1]
    laplacian = (
        pixels[:-2, 1:-1] + pixels[2:, 1:-1] + pixels[1:-1, :-2] + pixels[1:-1, 2:]
        - 4 * center
    )
    return float(np.var(laplacian, dtype=np.float64))


def tenengrad(image: ArrayLike) -> float:
    """Return the mean squared Sobel magnitude on interior pixels."""
    pixels = _pixels(image)
    horizontal = (
        pixels[:-2, 2:] - pixels[:-2, :-2]
        + 2 * (pixels[1:-1, 2:] - pixels[1:-1, :-2])
        + pixels[2:, 2:] - pixels[2:, :-2]
    )
    vertical = (
        pixels[2:, :-2] - pixels[:-2, :-2]
        + 2 * (pixels[2:, 1:-1] - pixels[:-2, 1:-1])
        + pixels[2:, 2:] - pixels[:-2, 2:]
    )
    return float(np.mean(horizontal**2 + vertical**2, dtype=np.float64))


def brenner_gradient(image: ArrayLike) -> float:
    """Average the horizontal and vertical mean squared two-pixel differences."""
    pixels = _pixels(image)
    horizontal = pixels[:, 2:] - pixels[:, :-2]
    vertical = pixels[2:, :] - pixels[:-2, :]
    horizontal_energy = np.mean(horizontal**2, dtype=np.float64)
    vertical_energy = np.mean(vertical**2, dtype=np.float64)
    return float((horizontal_energy + vertical_energy) / 2)


METHODS = {
    "laplacian": variance_of_laplacian,
    "tenengrad": tenengrad,
    "brenner": brenner_gradient,
}
