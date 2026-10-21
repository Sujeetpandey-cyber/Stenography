"""Unit tests for payload header serialization and parsing (Phase 2)."""

import pytest
from stego import InvalidHeaderError, PayloadTooLargeError
from stego.payload import (
    FLAG_ENCRYPTED,
    HEADER_SIZE,
    MAGIC_SIGNATURE,
    build_payload,
    parse_header,
)


def test_payload_build_and_parse_basic():
    msg = b"Hello, Steganography!"
    payload = build_payload(msg, flags=0)

    assert len(payload) == HEADER_SIZE + len(msg)
    header_info = parse_header(payload[:HEADER_SIZE])

    assert header_info["magic"] == MAGIC_SIGNATURE
    assert header_info["version"] == 1
    assert header_info["flags"] == 0
    assert not header_info["is_encrypted"]
    assert header_info["payload_length"] == len(msg)
    assert payload[HEADER_SIZE:] == msg


def test_payload_build_with_encrypted_flag():
    msg = b"\x00\x01\x02\x03\x04"
    payload = build_payload(msg, flags=FLAG_ENCRYPTED)

    header_info = parse_header(payload[:HEADER_SIZE])
    assert header_info["is_encrypted"] is True
    assert header_info["flags"] == FLAG_ENCRYPTED
    assert header_info["payload_length"] == len(msg)


def test_payload_empty_message():
    msg = b""
    payload = build_payload(msg)
    assert len(payload) == HEADER_SIZE

    header_info = parse_header(payload[:HEADER_SIZE])
    assert header_info["payload_length"] == 0
    assert payload[HEADER_SIZE:] == b""


def test_payload_unicode_utf8_bytes():
    msg = "Stego 🕵️‍♂️ 密码 тест".encode("utf-8")
    payload = build_payload(msg)

    header_info = parse_header(payload[:HEADER_SIZE])
    assert header_info["payload_length"] == len(msg)
    assert payload[HEADER_SIZE:].decode("utf-8") == "Stego 🕵️‍♂️ 密码 тест"


def test_payload_invalid_flags_rejected():
    with pytest.raises(ValueError, match="reserved bits"):
        build_payload(b"test", flags=0b00000010)  # bit 1 is reserved


def test_parse_header_too_short():
    with pytest.raises(InvalidHeaderError, match="incomplete"):
        parse_header(b"STEG\x01")


def test_parse_header_wrong_magic():
    bad_header = b"BAD!" + b"\x01\x00\x00\x00\x00\x05"
    with pytest.raises(InvalidHeaderError, match="magic signature"):
        parse_header(bad_header)


def test_parse_header_unsupported_version():
    bad_header = b"STEG" + b"\x02\x00\x00\x00\x00\x05"  # Version 2
    with pytest.raises(InvalidHeaderError, match="version 2"):
        parse_header(bad_header)


def test_parse_header_reserved_flag_bits():
    bad_header = b"STEG" + b"\x01\x04\x00\x00\x00\x05"  # Flags has 0x04 set
    with pytest.raises(InvalidHeaderError, match="reserved bits"):
        parse_header(bad_header)
