"""Authenticated encryption module using scrypt key derivation and AES-256-GCM.

Provides encrypt_payload and decrypt_payload functions for optional password protection.
Guarantees message confidentiality and authenticity (tampering detection).
"""

from __future__ import annotations

import os
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from stego import DecryptionError

SALT_SIZE: int = 16    # 128-bit random salt
NONCE_SIZE: int = 12   # 96-bit standard AES-GCM nonce
TAG_SIZE: int = 16     # 128-bit authentication tag appended by AESGCM
CRYPTO_OVERHEAD: int = SALT_SIZE + NONCE_SIZE + TAG_SIZE  # 44 bytes total

# Recommended scrypt parameters (RFC 7914)
SCRYPT_N: int = 16384  # CPU/memory cost
SCRYPT_R: int = 8      # Block size
SCRYPT_P: int = 1      # Parallelization
KEY_LENGTH: int = 32   # 256-bit AES key


def _derive_key(password: str, salt: bytes) -> bytes:
    """Derive a 256-bit key from a password and salt using scrypt."""
    kdf = Scrypt(
        salt=salt,
        length=KEY_LENGTH,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
    )
    return kdf.derive(password.encode("utf-8"))


def encrypt_payload(plaintext_bytes: bytes, password: str) -> bytes:
    """Encrypt payload using AES-256-GCM with a key derived via scrypt.

    Format of output:
        [16 bytes salt] + [12 bytes nonce] + [ciphertext + 16 bytes auth tag]

    Args:
        plaintext_bytes: Message bytes to encrypt.
        password: User password string.

    Returns:
        Packaged encrypted bytes (salt + nonce + ciphertext + tag).

    Raises:
        ValueError: If password is empty.
    """
    if not password:
        raise ValueError("Password cannot be empty for encrypted mode.")

    salt = os.urandom(SALT_SIZE)
    nonce = os.urandom(NONCE_SIZE)

    key = _derive_key(password, salt)
    aesgcm = AESGCM(key)

    ciphertext_with_tag = aesgcm.encrypt(nonce, plaintext_bytes, associated_data=None)

    return salt + nonce + ciphertext_with_tag


def decrypt_payload(encrypted_bundle: bytes, password: str) -> bytes:
    """Decrypt and authenticate an encrypted payload bundle.

    Args:
        encrypted_bundle: The bundle containing salt + nonce + ciphertext + tag.
        password: User password string.

    Returns:
        Decrypted plaintext bytes.

    Raises:
        DecryptionError: If the password is wrong, data is truncated, or ciphertext is tampered with.
        ValueError: If password is empty.
    """
    if not password:
        raise ValueError("Password cannot be empty for encrypted payload.")

    min_length = SALT_SIZE + NONCE_SIZE + TAG_SIZE
    if len(encrypted_bundle) < min_length:
        raise DecryptionError(
            f"Encrypted payload is truncated ({len(encrypted_bundle)} bytes; expected at least {min_length})."
        )

    salt = encrypted_bundle[:SALT_SIZE]
    nonce = encrypted_bundle[SALT_SIZE:SALT_SIZE + NONCE_SIZE]
    ciphertext_with_tag = encrypted_bundle[SALT_SIZE + NONCE_SIZE:]

    try:
        key = _derive_key(password, salt)
        aesgcm = AESGCM(key)
        plaintext = aesgcm.decrypt(nonce, ciphertext_with_tag, associated_data=None)
        return plaintext
    except InvalidTag as exc:
        raise DecryptionError(
            "Authentication failed: incorrect password or corrupted/tampered payload."
        ) from exc
    except Exception as exc:
        raise DecryptionError(f"Decryption failed: {exc}") from exc
