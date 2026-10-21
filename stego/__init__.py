"""Steganography Tool - Core Package.

Provides LSB-based steganographic encoding and decoding for lossless images (PNG, BMP),
with optional authenticated encryption (AES-256-GCM).
"""

__version__ = "1.0.0"


class StegoError(Exception):
    """Base exception for all steganography tool errors."""
    pass


class UnsupportedFormatError(StegoError):
    """Raised when an image format is unsupported or unreadable."""
    pass


class CarrierTooSmallError(StegoError):
    """Raised when the carrier image is too small to store even the header."""
    pass


class PayloadTooLargeError(StegoError):
    """Raised when the payload exceeds carrier image capacity."""
    pass


class InvalidHeaderError(StegoError):
    """Raised when the image does not contain a valid stego header."""
    pass


class CorruptedPayloadError(StegoError):
    """Raised when payload data is truncated, altered, or invalid UTF-8."""
    pass


class DecryptionError(StegoError):
    """Raised when decryption or authentication fails (e.g. wrong password or tampered data)."""
    pass


__all__ = [
    "StegoError",
    "UnsupportedFormatError",
    "CarrierTooSmallError",
    "PayloadTooLargeError",
    "InvalidHeaderError",
    "CorruptedPayloadError",
    "DecryptionError",
]
