"""Unit tests for authenticated encryption and password protection (Phase 9)."""

import pytest
from stego import DecryptionError
from stego.crypto import (
    CRYPTO_OVERHEAD,
    decrypt_payload,
    encrypt_payload,
)


def test_crypto_round_trip():
    secret = b"Top secret operational intelligence."
    password = "SuperStrongPassword123!"

    encrypted = encrypt_payload(secret, password)
    assert len(encrypted) == len(secret) + CRYPTO_OVERHEAD

    decrypted = decrypt_payload(encrypted, password)
    assert decrypted == secret


def test_crypto_wrong_password_fails():
    secret = b"Confidential data."
    password = "CorrectPassword"
    wrong_password = "WrongPassword"

    encrypted = encrypt_payload(secret, password)

    with pytest.raises(DecryptionError, match="Authentication failed"):
        decrypt_payload(encrypted, wrong_password)


def test_crypto_tampered_ciphertext_fails():
    secret = b"Integrity protected payload."
    password = "Password123"

    encrypted = bytearray(encrypt_payload(secret, password))
    # Tamper with the last byte (auth tag)
    encrypted[-1] ^= 0x01

    with pytest.raises(DecryptionError, match="Authentication failed"):
        decrypt_payload(bytes(encrypted), password)


def test_crypto_truncated_bundle_fails():
    with pytest.raises(DecryptionError, match="truncated"):
        decrypt_payload(b"short", "pass")


def test_crypto_empty_password_fails():
    with pytest.raises(ValueError, match="cannot be empty"):
        encrypt_payload(b"data", "")

    with pytest.raises(ValueError, match="cannot be empty"):
        decrypt_payload(b"data", "")
