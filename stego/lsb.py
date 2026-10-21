"""LSB encoding and decoding engine.

Conventions:
- Byte-to-bit order: Most-Significant Bit (MSB) first.
- Pixel traversal: Row-major (top-to-bottom, left-to-right).
- Channel traversal: R -> G -> B.
- Bits per channel: 1 (LSB only).
- Alpha channel: Excluded.
"""

from __future__ import annotations

from typing import Sequence
from PIL import Image

from stego import (
    CorruptedPayloadError,
    DecryptionError,
    InvalidHeaderError,
    StegoError,
)
from stego.crypto import (
    CRYPTO_OVERHEAD,
    decrypt_payload,
    encrypt_payload,
)
from stego.payload import (
    FLAG_ENCRYPTED,
    HEADER_SIZE,
    build_payload,
    parse_header,
)
from stego.validators import calculate_raw_capacity_bytes, validate_capacity


def bytes_to_bits(data: bytes | bytearray) -> list[int]:
    """Convert bytes to a list of bits (0 or 1), Most-Significant Bit (MSB) first."""
    bits: list[int] = []
    for byte in data:
        for shift in (7, 6, 5, 4, 3, 2, 1, 0):
            bits.append((byte >> shift) & 1)
    return bits


def bits_to_bytes(bits: Sequence[int]) -> bytes:
    """Reconstruct bytes from a sequence of bits (MSB-first). Length must be a multiple of 8."""
    if len(bits) % 8 != 0:
        raise ValueError(f"Bit sequence length ({len(bits)}) is not a multiple of 8.")

    result = bytearray()
    for i in range(0, len(bits), 8):
        byte = 0
        for b in bits[i:i + 8]:
            byte = (byte << 1) | (b & 1)
        result.append(byte)
    return bytes(result)


def set_lsb(channel_value: int, bit: int) -> int:
    """Set the least significant bit of an 8-bit channel value."""
    return (channel_value & 0xFE) | (bit & 1)


def get_lsb(channel_value: int) -> int:
    """Extract the least significant bit of an 8-bit channel value."""
    return channel_value & 1


def encode_message(
    image: Image.Image,
    message: str,
    password: str | None = None
) -> Image.Image:
    """Embed a UTF-8 message into an image using LSB steganography.

    Args:
        image: Source PIL Image (will NOT be mutated).
        message: Text message to embed.
        password: Optional password for AES-256-GCM encryption.

    Returns:
        A new PIL Image object in RGB mode with the embedded payload.

    Raises:
        PayloadTooLargeError: If payload exceeds carrier capacity.
        CarrierTooSmallError: If carrier cannot hold required overhead.
        ValueError: If message is empty or inputs are invalid.
    """
    if not isinstance(message, str):
        raise TypeError("Message must be a string.")

    raw_message_bytes = message.encode("utf-8")
    is_encrypted = bool(password)

    # Validate capacity before doing any work
    validate_capacity(
        image=image,
        payload_byte_length=len(raw_message_bytes),
        encrypted=is_encrypted,
        crypto_overhead=CRYPTO_OVERHEAD,
    )

    # Prepare payload bytes (either encrypted or raw plaintext)
    if is_encrypted:
        assert password is not None
        payload_bytes = encrypt_payload(raw_message_bytes, password)
        flags = FLAG_ENCRYPTED
    else:
        payload_bytes = raw_message_bytes
        flags = 0

    full_payload = build_payload(payload_bytes, flags=flags)
    payload_bits = bytes_to_bits(full_payload)

    # Normalize image to RGB
    rgb_img = image.convert("RGB")
    pixel_data = bytearray(rgb_img.tobytes())

    if len(payload_bits) > len(pixel_data):
        raise StegoError("Internal capacity calculation mismatch with pixel byte stream.")

    # Embed bits into sequential channel LSBs
    for i, bit in enumerate(payload_bits):
        pixel_data[i] = (pixel_data[i] & 0xFE) | bit

    # Create and return brand new detached image object
    return Image.frombytes("RGB", rgb_img.size, bytes(pixel_data))


def decode_message(
    image: Image.Image,
    password: str | None = None
) -> str:
    """Extract and decode a hidden message from a stego-image.

    Args:
        image: PIL Image object.
        password: Password string if the message was encrypted.

    Returns:
        The extracted and verified UTF-8 message.

    Raises:
        InvalidHeaderError: If the image contains no valid stego signature.
        CorruptedPayloadError: If the payload is truncated or invalid UTF-8.
        DecryptionError: If decryption fails (wrong password or altered data).
    """
    rgb_img = image.convert("RGB")
    pixel_data = rgb_img.tobytes()

    header_bits_needed = HEADER_SIZE * 8
    if len(pixel_data) < header_bits_needed:
        raise InvalidHeaderError("Image is too small to contain a stego header.")

    # 1. Read header bits (first 80 channels)
    header_bits = [pixel_data[i] & 1 for i in range(header_bits_needed)]
    header_bytes = bits_to_bytes(header_bits)
    header_info = parse_header(header_bytes)

    payload_length = header_info["payload_length"]
    is_encrypted = header_info["is_encrypted"]

    # 2. Validate declared length against available capacity
    raw_capacity_bytes = calculate_raw_capacity_bytes(rgb_img)
    if HEADER_SIZE + payload_length > raw_capacity_bytes:
        raise CorruptedPayloadError(
            f"Declared payload length ({payload_length} bytes) exceeds image capacity ({raw_capacity_bytes} bytes)."
        )

    # 3. Read payload bits
    total_bits_needed = (HEADER_SIZE + payload_length) * 8
    if total_bits_needed > len(pixel_data):
        raise CorruptedPayloadError(
            f"Image pixel data ({len(pixel_data)} channels) is shorter than required payload ({total_bits_needed} bits)."
        )

    payload_bits = [pixel_data[i] & 1 for i in range(header_bits_needed, total_bits_needed)]
    payload_bytes = bits_to_bytes(payload_bits)

    # 4. Decrypt or decode
    if is_encrypted:
        if not password:
            raise DecryptionError("Password required to decode this encrypted payload.")
        plaintext_bytes = decrypt_payload(payload_bytes, password)
    else:
        plaintext_bytes = payload_bytes

    try:
        return plaintext_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CorruptedPayloadError(
            f"Failed to decode message as UTF-8 (payload corrupted or modified): {exc}"
        ) from exc
