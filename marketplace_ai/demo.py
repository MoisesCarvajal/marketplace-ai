"""Serve the local blur demo without writing uploaded photos to disk."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from PIL import Image

from .dataset.images import oriented_rgb
from .exposure import classify_exposure
from .sharpness import variance_of_laplacian


# Step 2 (57c276c) fitted -34.78266840648346 on negated sharpness scores.
LAPLACIAN_THRESHOLD = 34.78266840648346
MAX_BYTES = 12 * 1024 * 1024
MAX_PIXELS = 16_000_000
IMAGE_FORMATS = ("JPEG", "PNG", "WEBP")
ASSET_DIR = Path(__file__).with_name("demo_assets")
PAGES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}
CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; img-src blob:; "
    "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


def analyze_photo(content: bytes) -> dict[str, object]:
    with Image.open(BytesIO(content), formats=IMAGE_FORMATS) as image:
        if image.width * image.height > MAX_PIXELS:
            raise ValueError("La foto supera los 16 megapíxeles.")
        if min(image.size) < 3:
            raise ValueError("La foto debe medir al menos 3 × 3 píxeles.")
        grayscale = oriented_rgb(image).convert("L")
        pixels = np.asarray(grayscale)
        exposure = classify_exposure(grayscale.histogram())

    score = variance_of_laplacian(pixels)
    return {
        "score": score, "threshold": LAPLACIAN_THRESHOLD,
        "possible_blur": score <= LAPLACIAN_THRESHOLD, "exposure": exposure,
    }


class DemoHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # The demo has no request log.
        pass

    def respond(self, status, content_type, content=b""):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        try:
            self.end_headers()
            self.wfile.write(content)
        except (BrokenPipeError, ConnectionResetError):
            # A newer selection can cancel this request while Python is scoring it.
            pass

    def respond_json(self, status, payload):
        self.respond(status, "application/json; charset=utf-8", json.dumps(payload).encode("utf-8"))

    def verify_origin(self):
        port = self.server.server_port
        host = f"127.0.0.1:{port}" if port != 80 else "127.0.0.1"
        origin = f"http://{host}"
        if self.headers.get("Host") == host and self.headers.get("Origin", origin) == origin:
            return True
        self.respond_json(403, {"error": "Abre la demo desde su dirección local."})
        return False

    def do_GET(self):
        if not self.verify_origin():
            return
        if self.path == "/favicon.ico":
            self.respond(204, "image/x-icon")
        elif self.path in PAGES:
            filename, content_type = PAGES[self.path]
            self.respond(200, content_type, (ASSET_DIR / filename).read_bytes())
        else:
            self.respond_json(404, {"error": "Página no disponible."})

    def do_POST(self):
        if not self.verify_origin():
            return
        if self.path != "/analyze":
            self.respond_json(404, {"error": "Página no disponible."})
            return
        if self.headers.get("Content-Type") != "application/octet-stream" or self.headers.get("Transfer-Encoding"):
            self.respond_json(415, {"error": "Selecciona una foto desde la página."})
            return
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            length = 0
        if length <= 0:
            self.respond_json(400, {"error": "El archivo está vacío o incompleto."})
            return
        if length > MAX_BYTES:
            self.respond_json(413, {"error": "La foto supera los 12 MiB."})
            return

        try:
            self.connection.settimeout(15)
            content = self.rfile.read(length)
        except (TimeoutError, ConnectionResetError):
            return
        if len(content) != length:
            self.respond_json(400, {"error": "El archivo está vacío o incompleto."})
            return
        try:
            result = analyze_photo(content)
        except Image.DecompressionBombError:
            self.respond_json(422, {"error": "La foto supera los 16 megapíxeles."})
        except ValueError as error:
            self.respond_json(422, {"error": str(error)})
        except (OSError, SyntaxError):
            self.respond_json(422, {"error": "No se pudo abrir la foto. Usa un JPEG, PNG o WebP válido."})
        else:
            self.respond_json(200, result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000, help="Local port (default: 8000)")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), DemoHandler) as server:
        print(f"Marketplace AI: http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
