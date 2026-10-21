"""Image I/O module for loading, validating, normalizing, and saving carrier images.

Accepts PNG and BMP formats; normalizes images to RGB mode for deterministic LSB manipulation.
Never overwrites original files.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any
from PIL import Image, UnidentifiedImageError

from stego import StegoError, UnsupportedFormatError

# Allowed lossless formats for carriers
SUPPORTED_FORMATS = ("PNG", "BMP")

# Configurable safety limit to prevent DecompressionBomb / resource exhaustion (e.g. 100 MP)
MAX_PIXELS = 100_000_000
Image.MAX_IMAGE_PIXELS = MAX_PIXELS


def load_carrier(path: str | Path) -> tuple[Image.Image, dict[str, Any]]:
    """Validate, load, and normalize a carrier image.

    Args:
        path: Filepath to the carrier image.

    Returns:
        A tuple of (normalized_rgb_image, metadata_dict).

    Raises:
        FileNotFoundError: If the file does not exist.
        UnsupportedFormatError: If the image format is unsupported or unreadable.
    """
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"Carrier image file not found: {file_path}")

    try:
        with Image.open(file_path) as raw_img:
            # Pillow sets .format on open
            detected_format = raw_img.format
            if detected_format not in SUPPORTED_FORMATS:
                raise UnsupportedFormatError(
                    f"Unsupported image format '{detected_format}'. "
                    f"Supported formats are: {', '.join(SUPPORTED_FORMATS)}."
                )

            width, height = raw_img.size
            if width * height > MAX_PIXELS:
                raise UnsupportedFormatError(
                    f"Image resolution {width}x{height} exceeds maximum allowed pixel count ({MAX_PIXELS})."
                )

            original_mode = raw_img.mode

            # Normalize to RGB mode for predictable 3-channel LSB embedding
            # Make a detached copy in memory so original file handle is released
            rgb_image = raw_img.convert("RGB")

            metadata = {
                "path": str(file_path.resolve()),
                "filename": file_path.name,
                "width": width,
                "height": height,
                "original_mode": original_mode,
                "original_format": detected_format,
                "channels": 3,
            }

            return rgb_image, metadata

    except (UnidentifiedImageError, OSError) as exc:
        if isinstance(exc, UnsupportedFormatError):
            raise
        raise UnsupportedFormatError(f"Failed to read image '{file_path.name}': {exc}") from exc


def save_stego_image(
    image: Image.Image,
    output_path: str | Path,
    image_format: str = "PNG"
) -> str:
    """Safely save a stego-image to a target path without overwriting source without permission.

    Args:
        image: PIL Image object containing the encoded data.
        output_path: Destination file path.
        image_format: Lossless format ('PNG' or 'BMP'). Default is 'PNG'.

    Returns:
        Resolved absolute string path to the saved image.

    Raises:
        UnsupportedFormatError: If format is not PNG or BMP.
        StegoError: If saving fails due to OS or permission errors.
    """
    fmt = image_format.upper()
    if fmt not in SUPPORTED_FORMATS:
        raise UnsupportedFormatError(
            f"Cannot save as '{fmt}'. Output must be a lossless format ({', '.join(SUPPORTED_FORMATS)}). "
            "Never save stego-images as lossy formats like JPEG."
        )

    out_file = Path(output_path).resolve()

    # Ensure parent directories exist
    try:
        out_file.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise StegoError(f"Cannot create destination directory '{out_file.parent}': {exc}") from exc

    try:
        # Save image losslessly
        image.save(out_file, format=fmt)
        return str(out_file)
    except OSError as exc:
        raise StegoError(f"Failed to write stego-image to '{out_file}': {exc}") from exc
