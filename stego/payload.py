"""Payload serialization and parsing module.

Defines the binary header structure:
- 4 bytes: Magic signature (b"STEG")
- 1 byte:  Version (uint8, currently 1)
- 1 byte:  Flags (uint8 bitfield; bit 0 = encrypted, others reserved)
- 4 bytes: Payload byte length (uint32 big-endian)
Total header: 10 bytes (80 bits).
Followed by variable-length payload bytes.
"""

from __future__ import annotations

import struct
from typing import Any

from stego import InvalidHeaderError, PayloadTooLargeError

MAGIC_SIGNATURE: bytes = b"STEG"
FORMAT_VERSION: int = 1
HEADER_SIZE: int = 10  # 4 + 1 + 1 + 4 bytes

# Header flags bitfield
FLAG_ENCRYPTED: int = 0x01
RESERVED_FLAGS_MASK: int = 0xFE  # Bits 1-7 reserved, must be 0


def build_payload(payload_bytes: bytes, flags: int = 0) -> bytes:
    """Construct complete binary payload by prepending the 10-byte header.

    Args:
        payload_bytes: Raw bytes to embed (UTF-8 encoded text or encrypted bundle).
        flags: 8-bit flags (e.g. FLAG_ENCRYPTED).

    Returns:
        Combined header + payload bytes.

    Raises:
        ValueError: If flags contain unsupported reserved bits.
        PayloadTooLargeError: If payload exceeds 32-bit unsigned length limit.
    """
    if not isinstance(payload_bytes, (bytes, bytearray)):
        raise TypeError("payload_bytes must be bytes or bytearray.")

    if flags & RESERVED_FLAGS_MASK != 0:
        raise ValueError(f"Invalid flags 0x{flags:02X}: reserved bits must be 0.")

    length = len(payload_bytes)
    if length > 0xFFFFFFFF:
        raise PayloadTooLargeError(f"Payload size {length} bytes exceeds maximum 32-bit limit.")

    header = struct.pack(">4sBBI", MAGIC_SIGNATURE, FORMAT_VERSION, flags, length)
    return header + bytes(payload_bytes)


def parse_header(header_bytes: bytes) -> dict[str, Any]:
    """Parse and validate the 10-byte header from extracted raw bytes.

    Args:
        header_bytes: Exactly 10 bytes extracted from the carrier image.

    Returns:
        Dictionary with:
            - magic: bytes
            - version: int
            - flags: int
            - is_encrypted: bool
            - payload_length: int

    Raises:
        InvalidHeaderError: If the magic signature, version, or flags are invalid,
                            or if header is shorter than 10 bytes.
    """
    if len(header_bytes) < HEADER_SIZE:
        raise InvalidHeaderError(
            f"Header data incomplete: received {len(header_bytes)} bytes, expected {HEADER_SIZE}."
        )

    magic, version, flags, length = struct.unpack(">4sBBI", header_bytes[:HEADER_SIZE])

    if magic != MAGIC_SIGNATURE:
        raise InvalidHeaderError(
            "No valid hidden message found: magic signature 'STEG' not present."
        )

    if version != FORMAT_VERSION:
        raise InvalidHeaderError(
            f"Unsupported stego format version {version} (expected {FORMAT_VERSION})."
        )

    if flags & RESERVED_FLAGS_MASK != 0:
        raise InvalidHeaderError(
            f"Header flags 0x{flags:02X} contain unsupported reserved bits."
        )

    return {
        "magic": magic,
        "version": version,
        "flags": flags,
        "is_encrypted": bool(flags & FLAG_ENCRYPTED),
        "payload_length": length,
    }
