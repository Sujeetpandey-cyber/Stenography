"""Flask Web Server for Steganography Tool.

Provides REST API endpoints and serves the modern Web UI.
Uses the tested 'stego' package for all core logic.
"""

from __future__ import annotations

import base64
import io
import os
from pathlib import Path
from PIL import Image
from flask import Flask, jsonify, render_template, request, send_file

from stego import StegoError, UnsupportedFormatError
from stego.crypto import CRYPTO_OVERHEAD
from stego.image_io import SUPPORTED_FORMATS, save_stego_image
from stego.lsb import decode_message, encode_message
from stego.validators import calculate_capacity, calculate_raw_capacity_bytes

BASE_DIR = Path(__file__).parent.resolve()
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
SAMPLES_DIR = BASE_DIR / "samples"

app = Flask(
    __name__,
    template_folder=str(TEMPLATES_DIR),
    static_folder=str(STATIC_DIR),
)
app.config["MAX_CONTENT_LENGTH"] = 32 * 1024 * 1024  # 32 MB max upload


def _load_image_from_bytes(file_bytes: bytes) -> tuple[Image.Image, dict]:
    """Helper to open and validate an image uploaded in memory."""
    try:
        with Image.open(io.BytesIO(file_bytes)) as raw_img:
            detected_format = raw_img.format
            if detected_format not in SUPPORTED_FORMATS:
                raise UnsupportedFormatError(
                    f"Unsupported format '{detected_format}'. Supported formats are: {', '.join(SUPPORTED_FORMATS)}."
                )

            width, height = raw_img.size
            if width * height > 50_000_000:
                raise UnsupportedFormatError("Image exceeds 50 megapixel safety limit.")

            rgb_image = raw_img.convert("RGB")
            meta = {
                "width": width,
                "height": height,
                "format": detected_format,
                "mode": raw_img.mode,
                "raw_capacity": calculate_raw_capacity_bytes(rgb_image),
                "usable_capacity": calculate_capacity(rgb_image, encrypted=False),
                "usable_capacity_encrypted": calculate_capacity(rgb_image, encrypted=True),
            }
            return rgb_image, meta
    except Exception as exc:
        if isinstance(exc, UnsupportedFormatError):
            raise
        raise UnsupportedFormatError(f"Cannot read image file: {exc}") from exc


def _img_to_data_url(image: Image.Image, fmt: str = "PNG") -> str:
    """Convert a PIL image to a Base64 data URL for instant browser rendering."""
    buf = io.BytesIO()
    # If the image is large, create a thumbnail for the data URL preview
    preview = image.copy()
    if preview.width > 800 or preview.height > 800:
        preview.thumbnail((800, 800))
    preview.save(buf, format=fmt)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/{fmt.lower()};base64,{b64}"


@app.route("/")
def index():
    """Render the single-page application."""
    return render_template("index.html")


@app.route("/api/sample/<filename>")
def get_sample(filename: str):
    """Serve a sample carrier image."""
    safe_name = Path(filename).name
    sample_path = SAMPLES_DIR / safe_name
    if not sample_path.is_file():
        return jsonify({"error": "Sample image not found"}), 404
    return send_file(sample_path, mimetype="image/png" if sample_path.suffix == ".png" else "image/bmp")


@app.route("/api/inspect", methods=["POST"])
def inspect_image():
    """Inspect an uploaded carrier and return dimensions and capacities."""
    if "image" not in request.files:
        return jsonify({"error": "No image uploaded"}), 400

    file = request.files["image"]
    try:
        file_bytes = file.read()
        image, meta = _load_image_from_bytes(file_bytes)
        preview_url = _img_to_data_url(image, meta["format"])
        return jsonify({
            "success": True,
            "filename": file.filename,
            "meta": meta,
            "preview_url": preview_url,
        })
    except StegoError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Failed to inspect image: {exc}"}), 500


@app.route("/api/encode", methods=["POST"])
def api_encode():
    """Encode secret message into carrier image and return downloadable stego-image."""
    if "image" not in request.files:
        return jsonify({"error": "Carrier image is required"}), 400

    file = request.files["image"]
    message = request.form.get("message", "").strip()
    password = request.form.get("password", "").strip() or None
    out_format = request.form.get("format", "PNG").upper()

    if not message:
        return jsonify({"error": "Secret message cannot be empty"}), 400

    if out_format not in SUPPORTED_FORMATS:
        return jsonify({"error": f"Invalid format '{out_format}'. Must be PNG or BMP."}), 400

    try:
        file_bytes = file.read()
        carrier, meta = _load_image_from_bytes(file_bytes)

        stego_img = encode_message(carrier, message, password=password)

        # Save to in-memory bytes
        buf = io.BytesIO()
        stego_img.save(buf, format=out_format)
        buf.seek(0)
        output_bytes = buf.getvalue()

        # Compute difference map for visual demonstration
        diff_url = None
        try:
            from PIL import ImageChops
            diff = ImageChops.difference(carrier, stego_img)
            # Enhance difference 50x so LSB changes can be seen by eyes
            enhanced_diff = diff.point(lambda p: min(255, p * 64))
            diff_url = _img_to_data_url(enhanced_diff, "PNG")
        except Exception:
            diff_url = None

        stego_b64 = base64.b64encode(output_bytes).decode("ascii")
        data_url = f"data:image/{out_format.lower()};base64,{stego_b64}"

        msg_bytes = len(message.encode("utf-8"))
        overhead = 10 + (CRYPTO_OVERHEAD if password else 0)
        total_embedded = msg_bytes + overhead

        return jsonify({
            "success": True,
            "data_url": data_url,
            "diff_url": diff_url,
            "filename": f"stego_{Path(file.filename).stem}.{out_format.lower()}",
            "stats": {
                "message_bytes": msg_bytes,
                "total_embedded_bytes": total_embedded,
                "usable_capacity": meta["usable_capacity_encrypted"] if password else meta["usable_capacity"],
                "capacity_percent": round(total_embedded / meta["raw_capacity"] * 100, 2),
                "is_encrypted": bool(password),
                "format": out_format,
            }
        })
    except StegoError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Encoding failed: {exc}"}), 500


@app.route("/api/decode", methods=["POST"])
def api_decode():
    """Extract and decode hidden payload from stego-image."""
    if "image" not in request.files:
        return jsonify({"error": "Stego-image is required"}), 400

    file = request.files["image"]
    password = request.form.get("password", "").strip() or None

    try:
        file_bytes = file.read()
        carrier, meta = _load_image_from_bytes(file_bytes)

        recovered_text = decode_message(carrier, password=password)

        return jsonify({
            "success": True,
            "message": recovered_text,
            "stats": {
                "byte_length": len(recovered_text.encode("utf-8")),
                "char_length": len(recovered_text),
                "image_resolution": f"{meta['width']}x{meta['height']}",
                "format": meta["format"],
            }
        })
    except StegoError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Decoding failed: {exc}"}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"\nSteganography Web Server running on: http://127.0.0.1:{port}\n")
    app.run(host="127.0.0.1", port=port, debug=False)
