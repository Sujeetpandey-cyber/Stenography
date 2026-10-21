"""Unit tests for LSB bit manipulation, capacity calculation, and traversal (Phase 3 & 4)."""

import pytest
from PIL import Image

from stego import CarrierTooSmallError, PayloadTooLargeError
from stego.lsb import bits_to_bytes, bytes_to_bits, get_lsb, set_lsb
from stego.validators import calculate_capacity, calculate_raw_capacity_bytes, validate_capacity


def test_bytes_to_bits_and_back():
    data = b"\x00\xFF\x55\xAA\x42"
    bits = bytes_to_bits(data)
    assert len(bits) == len(data) * 8

    # Check MSB-first for 0x55 (01010101)
    bits_55 = bytes_to_bits(b"\x55")
    assert bits_55 == [0, 1, 0, 1, 0, 1, 0, 1]

    # Check MSB-first for 0xAA (10101010)
    bits_aa = bytes_to_bits(b"\xAA")
    assert bits_aa == [1, 0, 1, 0, 1, 0, 1, 0]

    reconstructed = bits_to_bytes(bits)
    assert reconstructed == data


def test_bits_to_bytes_invalid_length():
    with pytest.raises(ValueError, match="not a multiple of 8"):
        bits_to_bytes([1, 0, 1])


def test_set_and_get_lsb_boundary_values():
    # Value 0
    assert set_lsb(0, 0) == 0
    assert set_lsb(0, 1) == 1
    assert get_lsb(0) == 0
    assert get_lsb(1) == 1

    # Value 255
    assert set_lsb(255, 0) == 254
    assert set_lsb(255, 1) == 255
    assert get_lsb(254) == 0
    assert get_lsb(255) == 1

    # Value 128
    assert set_lsb(128, 0) == 128
    assert set_lsb(128, 1) == 129


def test_capacity_calculation_and_validation():
    # 10x10 image = 100 pixels * 3 channels = 300 bits = 37 raw bytes
    img = Image.new("RGB", (10, 10))
    raw_bytes = calculate_raw_capacity_bytes(img)
    assert raw_bytes == 37

    # Header is 10 bytes -> usable capacity is 37 - 10 = 27 bytes
    usable = calculate_capacity(img, encrypted=False)
    assert usable == 27

    # Validate boundary conditions
    validate_capacity(img, payload_byte_length=27)  # exact boundary fits

    with pytest.raises(PayloadTooLargeError, match="exceeds carrier capacity"):
        validate_capacity(img, payload_byte_length=28)  # 1 byte over capacity


def test_carrier_too_small():
    # 1x1 image = 3 bits = 0 raw bytes
    tiny_img = Image.new("RGB", (1, 1))
    assert calculate_raw_capacity_bytes(tiny_img) == 0
    assert calculate_capacity(tiny_img) == 0

    with pytest.raises(CarrierTooSmallError, match="too small"):
        validate_capacity(tiny_img, payload_byte_length=0)
