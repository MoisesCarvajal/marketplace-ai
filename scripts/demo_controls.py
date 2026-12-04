"""Create synthetic controls for the local demo under the ignored cache."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter


def sharp_control():
    image = Image.new("RGB", (640, 480), "#e1ebe4")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((201, 83, 449, 414), radius=20, fill="#c5d7ca")
    draw.rounded_rectangle((190, 72, 438, 403), radius=20, fill="#fbf5e8", outline="#28443a", width=4)
    draw.rectangle((194, 230, 434, 360), fill="#285d4d")
    draw.rectangle((217, 111, 289, 119), fill="#2c614e")
    draw.text((218, 138), "CONTROL", fill="#142f25", font_size=30)
    draw.text((218, 179), "Prueba de nitidez", fill="#315747", font_size=17)
    for x in range(217, 410, 8):
        draw.line((x, 286, x, 334), fill="#d8efce", width=2)
    draw.line((218, 378, 405, 378), fill="#b2bdab", width=2)
    return image


def main():
    output = Path(".cache/demo-controls")
    output.mkdir(parents=True, exist_ok=True)
    with sharp_control() as image:
        image.save(output / "sharp.png")
        with image.filter(ImageFilter.GaussianBlur(4)) as blurred:
            blurred.save(output / "blurred.png")
    (output / "invalid.jpg").write_bytes(b"This is a synthetic invalid-file control.\n")
    print(output)


if __name__ == "__main__":
    main()
