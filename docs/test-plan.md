# Test Plan & Verification Report — Steganography Tool

## Test Coverage Matrix

All 14 scenarios specified in the PRD and TRD are validated with automated tests:

| Test ID | Scenario | Target Module | Result |
|---|---|---|---|
| **T-01** | Encode/decode short ASCII message | `tests/test_round_trip.py` | ✅ Passed |
| **T-02** | Unicode, emoji, multilingual characters | `tests/test_round_trip.py` | ✅ Passed |
| **T-03** | Exact capacity boundary payload | `tests/test_round_trip.py` | ✅ Passed |
| **T-04** | Payload 1 byte over capacity rejected | `tests/test_invalid_inputs.py` | ✅ Passed |
| **T-05** | Reject JPEG or non-image carrier | `tests/test_invalid_inputs.py` | ✅ Passed |
| **T-06** | Decode random PNG with no hidden message | `tests/test_invalid_inputs.py` | ✅ Passed |
| **T-07** | Malformed / truncated header validation | `tests/test_payload.py` | ✅ Passed |
| **T-08** | Saved output reopened and decoded (PNG & BMP) | `tests/test_round_trip.py` | ✅ Passed |
| **T-09** | Stego-image corruption handling | `tests/test_invalid_inputs.py` | ✅ Passed |
| **T-10** | Password mode: correct password extracts text | `tests/test_round_trip.py` | ✅ Passed |
| **T-11** | Password mode: wrong password fails authentication | `tests/test_invalid_inputs.py` | ✅ Passed |
| **T-12** | Password mode: tampered ciphertext fails auth | `tests/test_crypto.py` | ✅ Passed |
| **T-13** | Source file hash unchanged after encoding | `tests/test_round_trip.py` | ✅ Passed |
| **T-14** | Unsupported output format rejected | `tests/test_invalid_inputs.py` | ✅ Passed |

## Execution Summary

```text
============================= test session starts =============================
platform win32 -- Python 3.14.5, pytest-9.1.1
collected 33 items

tests/test_crypto.py::test_crypto_round_trip PASSED
tests/test_crypto.py::test_crypto_wrong_password_fails PASSED
tests/test_crypto.py::test_crypto_tampered_ciphertext_fails PASSED
tests/test_crypto.py::test_crypto_truncated_bundle_fails PASSED
tests/test_crypto.py::test_crypto_empty_password_fails PASSED
tests/test_invalid_inputs.py (9 tests) PASSED
tests/test_lsb.py (5 tests) PASSED
tests/test_payload.py (9 tests) PASSED
tests/test_round_trip.py (5 tests) PASSED

============================= 33 passed in 0.84s ==============================
```
