"""Capacity calculation and validation functions for carrier images.

Computes raw and usable payload capacity based on eligible RGB channels (1 LSB per channel).
"""

from __future__ import annotations

from PIL import Image

from stego import CarrierTooSmallError, PayloadTooLargeError
from stego.payload import HEADER_SIZE


def calculate_raw_capacity_bytes(image: Image.Image) -> int:
    """Calculate the total raw byte capacity of an RGB image using 1 LSB per channel.

    Args:
        image: PIL Image object.

    Returns:
        Total raw bytes available: floor(width * height * 3 / 8).
    """
    width, height = image.size
    # 3 eligible colour channels (R, G, B); 1 bit per channel
    total_bits = width * height * 3
    return total_bits // 8


def calculate_capacity(
    image: Image.Image,
    encrypted: bool = False,
    crypto_overhead: int = 44
) -> int:
    """Calculate usable message payload capacity in bytes after deducting header and crypto overhead.

    Args:
        image: PIL Image object.
        encrypted: Whether encrypted mode is enabled.
        crypto_overhead: Additional bytes required for salt, nonce, and auth tag (default 44).

    Returns:
        Maximum message bytes that can be embedded (0 if carrier cannot hold overhead).
    """
    raw_bytes = calculate_raw_capacity_bytes(image)
    overhead = HEADER_SIZE + (crypto_overhead if encrypted else 0)
    usable = raw_bytes - overhead
    return max(0, usable)


def validate_capacity(
    image: Image.Image,
    payload_byte_length: int,
    encrypted: bool = False,
    crypto_overhead: int = 44
) -> None:
    """Check that the carrier image has sufficient capacity to embed the given payload.

    Args:
        image: PIL Image object.
        payload_byte_length: Length of message bytes to store.
        encrypted: Whether encrypted mode is enabled.
        crypto_overhead: Bytes for salt/nonce/tag if encrypted.

    Raises:
        CarrierTooSmallError: If the carrier cannot even fit the fixed header overhead.
        PayloadTooLargeError: If payload exceeds available carrier capacity.
    """
    raw_bytes = calculate_raw_capacity_bytes(image)
    required_overhead = HEADER_SIZE + (crypto_overhead if encrypted else 0)

    if raw_bytes < required_overhead:
        raise CarrierTooSmallError(
            f"Carrier image is too small ({image.width}x{image.height} = {raw_bytes} bytes raw capacity). "
            f"At least {required_overhead} bytes are required for headers/metadata."
        )

    available_bytes = raw_bytes - required_overhead
    if payload_byte_length > available_bytes:
        raise PayloadTooLargeError(
            f"Message payload ({payload_byte_length} bytes) exceeds carrier capacity "
            f"({available_bytes} bytes available; {raw_bytes} bytes total raw capacity)."
        )
