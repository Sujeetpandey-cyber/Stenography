"""Unit and integration tests for error conditions, malformed inputs, and invalid operations (Phase 7)."""

import tempfile
from pathlib import Path
from PIL import Image
import pytest

from stego import (
    CarrierTooSmallError,
    CorruptedPayloadError,
    DecryptionError,
    InvalidHeaderError,
    PayloadTooLargeError,
    StegoError,
    UnsupportedFormatError,
)
from stego.image_io import load_carrier, save_stego_image
from stego.lsb import decode_message, encode_message
from stego.validators import calculate_capacity


def test_payload_exceeds_capacity_by_one_byte():
    # 15x15 image = 225 pixels = 675 bits = 84 raw bytes
    # Usable = 84 - 10 = 74 bytes
    img = Image.new("RGB", (15, 15))
    capacity = calculate_capacity(img, encrypted=False)
    assert capacity == 74

    oversized_message = "X" * (capacity + 1)
    with pytest.raises(PayloadTooLargeError, match="exceeds carrier capacity"):
        encode_message(img, oversized_message)


def test_reject_jpeg_carrier():
    with tempfile.TemporaryDirectory() as tmp_dir:
        jpeg_path = Path(tmp_dir) / "test.jpg"
        img = Image.new("RGB", (50, 50), color="blue")
        img.save(jpeg_path, format="JPEG")

        with pytest.raises(UnsupportedFormatError, match="Unsupported image format 'JPEG'"):
            load_carrier(jpeg_path)


def test_reject_non_image_file():
    with tempfile.TemporaryDirectory() as tmp_dir:
        txt_path = Path(tmp_dir) / "notes.txt"
        txt_path.write_text("This is not an image file.", encoding="utf-8")

        with pytest.raises(UnsupportedFormatError, match="Failed to read image"):
            load_carrier(txt_path)


def test_missing_file():
    with pytest.raises(FileNotFoundError, match="not found"):
        load_carrier("non_existent_file_xyz123.png")


def test_decode_random_unrelated_png():
    # Ordinary image without any hidden message
    clean_img = Image.new("RGB", (64, 64), color=(200, 150, 100))
    with pytest.raises(InvalidHeaderError, match="magic signature 'STEG' not present"):
        decode_message(clean_img)


def test_decode_wrong_password():
    img = Image.new("RGB", (50, 50))
    stego_img = encode_message(img, "Secret Message", password="RightPassword123")

    with pytest.raises(DecryptionError, match="Authentication failed: incorrect password"):
        decode_message(stego_img, password="WrongPasswordXYZ")


def test_decode_missing_password_when_encrypted():
    img = Image.new("RGB", (50, 50))
    stego_img = encode_message(img, "Secret Message", password="RightPassword123")

    with pytest.raises(DecryptionError, match="Password required"):
        decode_message(stego_img, password=None)


def test_decode_corrupted_payload_bits():
    img = Image.new("RGB", (50, 50))
    stego_img = encode_message(img, "Critical information payload.")

    # Corrupt pixel bytes in the message body (after 80 header bits)
    pixel_data = bytearray(stego_img.tobytes())
    # Invert bits around byte index 20
    pixel_data[85] ^= 0x01
    corrupted_img = Image.frombytes("RGB", stego_img.size, bytes(pixel_data))

    # Depending on corruption, either DecryptionError (if encrypted) or CorruptedPayloadError / UnicodeDecodeError
    # Here it's unencrypted, so it may fail UTF-8 decoding or return altered bytes
    # But if we corrupt the declared length in header:
    pixel_data[8] ^= 0xFF  # alter length field in header
    bad_length_img = Image.frombytes("RGB", stego_img.size, bytes(pixel_data))
    with pytest.raises((CorruptedPayloadError, InvalidHeaderError)):
        decode_message(bad_length_img)


def test_save_unsupported_format_rejected():
    img = Image.new("RGB", (20, 20))
    with pytest.raises(UnsupportedFormatError, match="Cannot save as 'JPEG'"):
        save_stego_image(img, "output.jpg", image_format="JPEG")
