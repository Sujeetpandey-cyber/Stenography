# Technical Requirements Document (TRD)
## Steganography Tool — Hide and Extract Text in Images

**Version:** 1.0  
**Date:** 21 October 2026  
**Status:** Proposed technical specification  
**Related document:** Product Requirements Document (PRD) — Steganography Tool

---

## 1. Purpose

This Technical Requirements Document defines the implementation approach, components, data formats, interfaces, validation rules, testing strategy, and delivery requirements for a local Python application that embeds a text message inside an image and extracts it later.

The MVP uses **Least Significant Bit (LSB) steganography** with Pillow. Optional password protection is a later phase and must use a vetted authenticated-encryption library rather than custom cryptography.

## 2. Technical Goals

- Implement a reliable encode → save → load → decode workflow.
- Preserve exact UTF-8 text, including punctuation, emoji, and non-English characters.
- Detect unsupported images, malformed payloads, and messages that exceed image capacity.
- Keep the core algorithm independent from the user interface.
- Process files locally in the MVP; do not upload image or message data.
- Provide automated tests and reproducible setup instructions.

## 3. Scope and Assumptions

### 3.1 MVP Scope

- Input carrier images: PNG and BMP.
- Output stego-images: PNG by default; BMP may be offered.
- Payload: UTF-8 text.
- Embedding method: one least-significant bit per eligible RGB colour channel.
- User interface: begin with a command-line implementation; add Tkinter after the core passes tests.
- Encryption: optional later phase.
- Platform: develop and test on Windows first; document other platforms only after testing.

### 3.2 Explicit Limitations

- Do not use JPEG as the encoded output format; lossy compression can damage LSB data.
- Resizing, cropping, filtering, colour conversion, or recompression may corrupt the payload.
- LSB steganography does not guarantee undetectability.
- Steganography alone does not encrypt a message.
- MVP does not embed executable files or arbitrary binary payloads.

## 4. Recommended Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| Language | Python 3 | Application and algorithm |
| Image handling | Pillow | Load, inspect, manipulate, and save images |
| UI (later phase) | Tkinter | Local desktop interface |
| Testing | pytest | Unit and integration tests |
| Optional cryptography | `cryptography` package | Authenticated encryption |
| Version control | Git | Track changes and milestones |
| Editor | VS Code | Development environment |

Keep dependencies minimal. Install optional cryptography dependencies only when that phase is approved.

## 5. Runtime and Environment

### 5.1 Suggested Environment

- A supported Python 3 release.
- VS Code with Python extension.
- Git.
- A virtual environment named `.venv`.
- Pillow for image processing.
- pytest for tests.

### 5.2 Initial Setup (Windows PowerShell)

```powershell
mkdir steganography-tool
cd steganography-tool
git init
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install pillow pytest
```

Create `requirements.txt` after confirming the environment:

```text
Pillow
pytest
```

For reproducible submissions, record and test the exact dependency versions used by the project. Do not commit `.venv/`.

## 6. Proposed Repository Structure

```text
steganography-tool/
├── README.md
├── requirements.txt
├── .gitignore
├── app.py
├── stego/
│   ├── __init__.py
│   ├── image_io.py
│   ├── payload.py
│   ├── lsb.py
│   ├── validators.py
│   └── crypto.py              # optional phase
├── tests/
│   ├── test_payload.py
│   ├── test_lsb.py
│   ├── test_round_trip.py
│   └── test_invalid_inputs.py
├── samples/
│   └── README.md
└── docs/
    ├── architecture.md
    └── test-plan.md
```

### Module Responsibilities

| Module | Responsibility |
|---|---|
| `app.py` | Entry point; initially CLI, later UI launch |
| `image_io.py` | Load, normalize, validate, and safely save images |
| `payload.py` | Serialize and parse the payload header and bytes |
| `lsb.py` | Convert payload to bits and embed/extract them |
| `validators.py` | Validate format, dimensions, payload size, and limits |
| `crypto.py` | Optional encryption/decryption; not required for base MVP |
| `tests/` | Unit, integration, and invalid-input tests |

The UI must call these modules; it must not contain the encoding algorithm itself.

## 7. High-Level Architecture

```text
User
  |
  v
CLI / Tkinter UI
  |
  v
Input Validation
  |
  +--------------------------+
  |                          |
  v                          v
Image I/O                Text Input
  |                          |
  +------------+-------------+
               |
               v
        Payload Serializer
               |
       [Optional Encryption]
               |
               v
          LSB Encoder
               |
               v
       Output PNG / BMP

Decode follows the reverse path:
Input Image -> Header Reader -> Payload Extractor
-> [Optional Authenticated Decryption] -> UTF-8 Text
```

## 8. Image Handling Requirements

### 8.1 Loading

The image loader must:

1. Verify that the path exists and points to a readable file.
2. Open the file with Pillow and catch image decoding errors.
3. Accept PNG and BMP for the MVP.
4. Convert supported inputs to a documented pixel mode, preferably RGB or RGBA.
5. Exclude the alpha channel from the MVP's eligible embedding channels.
6. Enforce a configurable maximum image size/pixel count to reduce resource-exhaustion risk.
7. Never modify the source file in place.

Do not trust file extensions alone; inspect the image through Pillow and validate the decoded format.

### 8.2 Saving

- Save output to a new path by default.
- Use PNG as the default output.
- Handle permission errors, invalid paths, and insufficient disk space gracefully.
- Reopen the saved output in tests and verify that the message can still be decoded.
- Do not claim that a file is saved until the save operation completes successfully.

## 9. Payload Format Specification

A versioned binary payload format allows the decoder to identify valid data and determine how much to read.

### 9.1 Proposed Header

Use fixed field sizes and document them in `payload.py`. One recommended initial layout is:

| Field | Size | Description |
|---|---:|---|
| Magic signature | 4 bytes | Fixed marker such as `STEG` |
| Version | 1 byte | Initial format version `1` |
| Flags | 1 byte | Bit flags; bit 0 indicates encryption in a future version |
| Payload length | 4 bytes | Unsigned big-endian payload byte length |
| Payload | Variable | UTF-8 text bytes, or encrypted bytes in optional mode |

The initial header is **10 bytes**. The exact magic signature is an implementation choice but must be constant and tested. Reserve unused flag bits and reject unknown required flags.

### 9.2 Parsing Rules

- Read only enough image bits to reconstruct the fixed header.
- Validate magic signature and version before processing the payload.
- Parse payload length as an unsigned integer in the documented byte order.
- Verify declared length against actual available image capacity before allocating or reading payload data.
- Reject truncated data, unsupported versions, invalid flags, and payloads exceeding configured limits.
- Decode text using strict UTF-8; do not silently replace invalid bytes.
- An image without a valid header must return a clear “No valid message found” result.

### 9.3 Bit and Pixel Order

Define these choices once and use them identically in encoder and decoder:

- Byte-to-bit order: most-significant bit first.
- Pixel traversal: row-major order, left to right and top to bottom.
- Channel order: R, then G, then B for each pixel.
- One payload bit per selected colour channel.
- Alpha channel: excluded.

These conventions must be locked down with deterministic unit tests before implementation.

## 10. LSB Encoding and Decoding

### 10.1 Encoding Procedure

1. Encode the input string as UTF-8 bytes.
2. Build the payload header and append the message bytes.
3. Convert the payload bytes to a bit sequence using the defined bit order.
4. Calculate available capacity and reject if the complete payload does not fit.
5. Traverse eligible RGB channels deterministically.
6. Set each selected channel's least significant bit to the next payload bit while preserving its other bits.
7. Leave unused channels unchanged.
8. Return a new image object and save it to the output path.

For a channel value `v` and payload bit `b`, the basic operation is:

```python
new_value = (v & 0b11111110) | b
```

This sets the least significant bit to `b` and leaves the higher bits unchanged.

### 10.2 Decoding Procedure

1. Load and normalize the image using the same channel policy.
2. Read the number of bits required for the fixed header.
3. Reconstruct and validate the header.
4. Calculate the full required bit count from header size plus declared payload length.
5. Reject lengths that exceed the image's available capacity.
6. Read exactly the declared payload bytes.
7. If encrypted mode is enabled, authenticate and decrypt the payload.
8. Decode plaintext bytes as strict UTF-8.
9. Return the message or a structured error.

### 10.3 Capacity Formula

If the implementation uses one bit per RGB channel:

- Eligible channel count = `width × height × 3`
- Raw capacity in bits = `width × height × 3`
- Raw capacity in bytes = `floor(width × height × 3 / 8)`
- Maximum message bytes = raw capacity bytes minus header bytes and any additional payload overhead

The exact capacity checker must use the same image mode and channel-selection rules as the encoder. Report capacity in bytes and, where useful, characters as an estimate only; Unicode characters can require multiple UTF-8 bytes.

## 11. API / Function Contracts

The core may be implemented as Python functions. Suggested contracts:

```python
# stego/image_io.py
def load_carrier(path):
    """Validate and return a normalized image plus metadata."""

def save_stego_image(image, output_path, image_format="PNG"):
    """Save a new output image or raise a documented application error."""

# stego/payload.py
def build_payload(message_bytes, flags=0) -> bytes:
    """Create header + payload bytes."""

def parse_header(header_bytes):
    """Validate and return version, flags, and payload length."""

# stego/lsb.py
def encode_message(image, message_bytes):
    """Return a new image with the payload embedded."""

def decode_message(image) -> bytes:
    """Extract payload bytes or raise a documented decode error."""

# stego/validators.py
def calculate_capacity(image) -> int:
    """Return maximum payload bytes after header overhead."""
```

Use project-specific exception classes or a small, documented error hierarchy. Avoid returning ambiguous strings from core functions; reserve user-friendly message formatting for the UI layer.

## 12. Error Handling

| Condition | Required behavior |
|---|---|
| File not found | Report that the selected file could not be found |
| Unsupported or unreadable image | Explain accepted formats and do not crash |
| Image too small | Explain that the header/payload cannot fit |
| Message too large | Show available capacity and ask the user to shorten the message or select a larger image |
| No valid header | Report that no compatible hidden message was found |
| Invalid header/version/flags | Report unsupported or damaged payload |
| Truncated payload | Report that the image may be altered or corrupted |
| Invalid UTF-8 | Report payload decoding failure rather than silently altering text |
| Wrong password / authentication failure | Report that decryption failed; do not display unauthenticated plaintext |
| Output save failure | Report the path/permission issue without claiming success |

Do not show full stack traces to normal users. Log diagnostic details only when useful, and never log message plaintext, passwords, or keys.

## 13. Optional Encryption Design

This section applies only if password protection is added.

- Encrypt the message bytes **before** embedding them.
- Use a maintained library and authenticated encryption, such as AES-GCM or ChaCha20-Poly1305.
- Derive the encryption key from the password with a suitable password-based KDF such as scrypt or Argon2id, depending on library support and design review.
- Generate a fresh random salt and nonce for every encryption.
- Store the salt, nonce, KDF parameters, and algorithm/version identifiers in a documented payload envelope; these values are not secret.
- Never store the password or derived key in the image header.
- Authenticate before releasing decrypted plaintext.
- A wrong password or modified ciphertext must fail safely.
- Do not implement custom encryption or describe the feature as secure until the design and tests are complete.

Plan for encryption metadata overhead when calculating image capacity.

## 14. Testing Requirements

### 14.1 Unit Tests

- Byte-to-bit and bit-to-byte conversion.
- LSB write/read operations for values 0, 1, 254, and 255.
- Payload serialization and header parsing.
- Header signature, version, flags, and length validation.
- Capacity calculation and boundary conditions.

### 14.2 Integration Tests

- Encode and decode a short ASCII message.
- Encode and decode Unicode, emoji, punctuation, and multiline text.
- Encode at the maximum supported capacity.
- Reject a payload one byte over capacity.
- Save and reopen output PNG before decoding.
- Verify that the original source file is unchanged.
- Attempt decoding on a random image and an unsupported input.
- Simulate truncated or corrupted payload data.

### 14.3 Optional Encryption Tests

- Correct password succeeds.
- Wrong password fails authentication.
- Modified ciphertext fails authentication.
- Fresh encryption produces fresh salt/nonce values.
- Capacity calculation includes encryption overhead.

### 14.4 Suggested Test Commands

```powershell
pytest -q
pytest --cov=stego
```

The coverage command requires `pytest-cov` to be installed. Treat coverage as a diagnostic, not a substitute for meaningful test cases.

## 15. Security and Privacy Requirements

- MVP processing should be local-only.
- Do not execute extracted content or treat it as a command.
- Validate all header lengths against real image capacity before reading or allocating.
- Apply a maximum image-pixel limit and handle malformed files defensively.
- Keep dependencies updated and avoid unnecessary third-party packages.
- Do not overwrite the carrier image by default.
- Explain that LSB payloads can be detected by steganalysis and can be destroyed by image transformations.
- Use authenticated encryption if message confidentiality is a requirement; embedding alone is not confidentiality.
- Use only for authorized learning, testing, and legitimate privacy use cases.

## 16. Performance and Resource Constraints

- The implementation should process images in a predictable, bounded manner.
- Avoid making unnecessary full-size copies of image pixel data.
- Validate capacity before attempting to embed payload bits.
- Keep a configurable maximum image size and message size.
- Benchmark with representative small, medium, and large images on the target machine.
- If the UI is added, avoid freezing it for long operations; introduce progress updates or background work only if measurements show it is needed.

## 17. Development Sequence and Exit Criteria

### Phase 0 — Repository and environment
**Tasks:** Create repository, virtual environment, requirements, README, and `.gitignore`.  
**Exit criteria:** A clean Python script runs and dependencies install inside `.venv`.

### Phase 1 — Image I/O
**Tasks:** Load, inspect, normalize, and save PNG/BMP images.  
**Exit criteria:** Test images open and save correctly; source files remain unchanged.

### Phase 2 — Payload format
**Tasks:** Implement header serialization/parsing and strict validation.  
**Exit criteria:** Round-trip payload tests pass; malformed headers are rejected.

### Phase 3 — Bit utilities
**Tasks:** Implement byte/bit conversion and LSB read/write helpers.  
**Exit criteria:** Deterministic bit-level unit tests pass.

### Phase 4 — Capacity and traversal
**Tasks:** Implement capacity calculation and fixed pixel/channel traversal.  
**Exit criteria:** Boundary tests pass and encoder/decoder use the same conventions.

### Phase 5 — Encoder
**Tasks:** Embed a complete payload into a new image object and save output.  
**Exit criteria:** Valid payloads encode; oversized payloads fail before saving.

### Phase 6 — Decoder
**Tasks:** Read and validate header, extract payload, decode UTF-8.  
**Exit criteria:** Exact round trips succeed; invalid images fail safely.

### Phase 7 — Integration testing
**Tasks:** Add round-trip, corruption, invalid-input, and source-preservation tests.  
**Exit criteria:** Core test suite passes.

### Phase 8 — UI
**Tasks:** Add Encode and Decode screens using Tkinter, with clear validation and status messages.  
**Exit criteria:** A user can encode and decode without terminal commands.

### Phase 9 — Optional encryption
**Tasks:** Add KDF, authenticated encryption, metadata, and password error handling.  
**Exit criteria:** Correct password succeeds; wrong password/tampering fails safely.

### Phase 10 — Documentation and release
**Tasks:** Complete README, screenshots, test report, install instructions, and demo.  
**Exit criteria:** A new developer can install, run, test, and understand the application.

## 18. Definition of Done

The MVP is technically complete when:

- Encode and decode return identical UTF-8 text for valid supported cases.
- Header and capacity validation prevent out-of-bounds reads and writes.
- PNG output survives save/reopen and still decodes.
- Invalid, malformed, oversized, or unsupported inputs fail safely.
- The source image is not overwritten by default.
- Tests pass from a fresh environment.
- Documentation accurately states the supported formats and limitations.
- Optional encryption, if included, uses authenticated encryption and has negative tests.

## 19. Release Checklist

- [ ] Repository and `.gitignore` are correct.
- [ ] Dependencies are recorded and install cleanly.
- [ ] Payload format and bit order are documented.
- [ ] Capacity limits are tested.
- [ ] Encode/decode round-trip tests pass.
- [ ] Invalid image and malformed payload tests pass.
- [ ] Original image remains unchanged.
- [ ] Output format is PNG/BMP, not JPEG.
- [ ] Password mode (if present) passes wrong-password and tamper tests.
- [ ] README and demo instructions are complete.
- [ ] Limitations and responsible-use guidance are included.

---

## 20. Technical Decision Log

| Decision | Initial choice | Reason |
|---|---|---|
| Encoding method | LSB | Simple, explainable, suitable for an educational MVP |
| Image library | Pillow | Common Python image processing library |
| Payload encoding | UTF-8 | Supports international text |
| Header | Fixed-size, versioned | Enables identification and safer decoding |
| Pixel traversal | Row-major, RGB order | Deterministic and easy to test |
| Output format | PNG default | Lossless pixel storage |
| UI | CLI first, Tkinter later | Core logic can be validated before UI complexity |
| Encryption | Optional later phase | Avoid mixing cryptography work into initial algorithm debugging |

**End of TRD**
