"""Integration tests for end-to-end steganography round-trips (Phase 7)."""

import hashlib
import tempfile
from pathlib import Path
from PIL import Image

from stego.image_io import load_carrier, save_stego_image
from stego.lsb import decode_message, encode_message
from stego.validators import calculate_capacity


def _create_sample_carrier(size=(80, 80), color=(120, 80, 200)) -> Image.Image:
    """Helper to generate a clean synthetic RGB carrier."""
    return Image.new("RGB", size, color=color)


def test_round_trip_ascii_text():
    carrier = _create_sample_carrier()
    message = "Steganography enables hidden communication within plain sight."

    stego_img = encode_message(carrier, message)
    recovered = decode_message(stego_img)

    assert recovered == message


def test_round_trip_multilingual_and_emoji():
    carrier = _create_sample_carrier((100, 100))
    message = "Unicode Test: 🌍 Hello, 世界, مرحبا, Привет, नमस्ते! 🕵️‍♂️🔐✨"

    stego_img = encode_message(carrier, message)
    recovered = decode_message(stego_img)

    assert recovered == message


def test_round_trip_exact_capacity_boundary():
    # 20x20 image = 400 pixels = 1200 bits = 150 raw bytes
    # Usable capacity = 150 - 10 = 140 bytes
    carrier = _create_sample_carrier((20, 20))
    max_capacity = calculate_capacity(carrier, encrypted=False)
    assert max_capacity == 140

    boundary_message = "A" * max_capacity  # exactly 140 UTF-8 bytes

    stego_img = encode_message(carrier, boundary_message)
    recovered = decode_message(stego_img)

    assert recovered == boundary_message


def test_round_trip_file_save_and_reopen():
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        carrier_path = tmp_path / "carrier.png"
        stego_png_path = tmp_path / "output.png"
        stego_bmp_path = tmp_path / "output.bmp"

        # 1. Create and save carrier
        orig_img = _create_sample_carrier((50, 50))
        orig_img.save(carrier_path, format="PNG")
        orig_hash = hashlib.sha256(carrier_path.read_bytes()).hexdigest()

        # 2. Load carrier through image_io
        loaded_carrier, _ = load_carrier(carrier_path)
        message = "File persistence verified losslessly!"

        # 3. Encode & save as PNG
        stego_img = encode_message(loaded_carrier, message)
        save_stego_image(stego_img, stego_png_path, "PNG")

        # 4. Verify source file hash is untouched
        current_source_hash = hashlib.sha256(carrier_path.read_bytes()).hexdigest()
        assert current_source_hash == orig_hash, "Source file was modified!"

        # 5. Load stego PNG and decode
        reloaded_img, _ = load_carrier(stego_png_path)
        recovered = decode_message(reloaded_img)
        assert recovered == message

        # 6. Save as BMP and verify decode
        save_stego_image(stego_img, stego_bmp_path, "BMP")
        reloaded_bmp, _ = load_carrier(stego_bmp_path)
        assert decode_message(reloaded_bmp) == message


def test_round_trip_password_encrypted():
    carrier = _create_sample_carrier((60, 60))
    message = "Highly confidential payload inside an ordinary image."
    password = "CorrectPassphrase!@#123"

    stego_img = encode_message(carrier, message, password=password)
    recovered = decode_message(stego_img, password=password)

    assert recovered == message
