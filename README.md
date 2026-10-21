# 🔒 Steganography Tool

A robust, beginner-friendly local Python application to **hide and extract secret UTF-8 text inside images** using Least Significant Bit (LSB) steganography, with optional authenticated encryption (AES-256-GCM).

---

## Features

- **Lossless Carrier Support**: Supports PNG and BMP images.
- **UTF-8 Support**: Full Unicode, emoji, multilingual characters, and multiline text.
- **Deterministic LSB Engine**: Row-major RGB channel traversal, 1 bit per channel.
- **Robust 10-Byte Header**: Magic signature (`STEG`), versioning, flag bits, and big-endian payload length.
- **Capacity Pre-Validation**: Prevents buffer overflow and rejects oversized payloads before modifying pixel data.
- **Safe I/O**: Never mutates or overwrites the carrier image in place.
- **Optional Authenticated Encryption**: AES-256-GCM with `scrypt` key derivation, random salts, and fresh nonces. Wrong passwords or tampering immediately fail authentication.
- **Dual Interface**:
  - **Tkinter Desktop GUI**: Modern tabbed interface with live capacity gauges and clipboard support.
  - **Command-Line Interface (CLI)**: Full headless automation via `--cli`.
- **Comprehensive Test Suite**: 33 automated tests covering 100% of PRD/TRD functional requirements.

---

## Project Structure

```text
Project 1/
├── README.md                                       # User and developer guide
├── requirements.txt                                # Production dependencies
├── pytest.ini                                      # Pytest test path config
├── .gitignore                                      # Ignored artifacts
├── app.py                                          # Application entry (GUI + CLI)
├── stego/
│   ├── __init__.py                                 # Exception hierarchy
│   ├── image_io.py                                 # Carrier loading, validation, saving
│   ├── payload.py                                  # Binary header serialization & parsing
│   ├── lsb.py                                      # Bit manipulation & LSB encode/decode
│   ├── validators.py                               # Image capacity calculation & limits
│   └── crypto.py                                   # AES-256-GCM + scrypt encryption
├── tests/
│   ├── test_payload.py                             # Header serialization tests
│   ├── test_lsb.py                                 # Bit and capacity unit tests
│   ├── test_crypto.py                              # Authenticated encryption tests
│   ├── test_round_trip.py                          # End-to-end integration tests
│   └── test_invalid_inputs.py                      # Error handling & negative tests
├── samples/
│   ├── README.md                                   # Sample guidelines
│   ├── generate_samples.py                         # Synthetic carrier generator
│   ├── carrier_sample.png                          # Sample PNG carrier
│   └── carrier_sample.bmp                          # Sample BMP carrier
└── docs/
    ├── architecture.md                             # Architectural specification
    └── test-plan.md                                # Test matrix and validation report
```

---

## Installation & Setup

### Prerequisites
- Python 3.10+ (tested on Python 3.14 on Windows)

### 1. Create and Activate Virtual Environment

**Windows PowerShell:**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install Dependencies
```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

---

## Usage

### 1. Launch Web Browser UI (Recommended Modern Dark UI)
```powershell
.\.venv\Scripts\python server.py
```
Open your browser and navigate to: **[http://127.0.0.1:5000](http://127.0.0.1:5000)**
- **Drag-and-Drop Carrier Upload** (PNG / BMP)
- **One-Click Sample Image**: Test immediately without searching for an image
- **Live Dynamic Capacity Meter**: Real-time byte count and visual threshold bar
- **AES-256-GCM Password Protection Toggle**
- **Side-by-Side Visual Comparison & 64x Enhanced Pixel Difference Map**
- **One-Click Download & Clipboard Copy**

### 2. Launch Tkinter Desktop GUI
```powershell
.\.venv\Scripts\python app.py
```

### 3. Command-Line Interface (CLI)

#### Encode a Message
```powershell
# Plaintext embedding
python app.py --cli encode -i samples/carrier_sample.png -o output.stego.png -m "Secret meeting at dawn."

# Password-protected embedding (AES-256-GCM)
python app.py --cli encode -i samples/carrier_sample.png -o output.stego.png -m "Top secret intelligence" -p "MyPassword123"
```

#### Decode a Message
```powershell
# Decode unencrypted stego-image
python app.py --cli decode -i output.stego.png

# Decode password-protected stego-image
python app.py --cli decode -i output.stego.png -p "MyPassword123"
```

---

## Running Automated Tests

Run the full pytest suite:
```powershell
pytest -v
```

All 33 test cases validate round-trips, capacities, tampering, wrong passwords, and boundary conditions.

---

## Limitations & Security Notice

1. **Lossy Compression Warning**: Never save or transmit stego-images using lossy formats (such as JPEG/WebP) or messaging services that recompress images. Recompression modifies pixel values and corrupts LSB payloads.
2. **Transformations**: Cropping, resizing, color grading, or rotation will alter pixel coordinates and destroy embedded bits.
3. **Steganography vs. Cryptography**: LSB steganography conceals the presence of data, but does not provide confidentiality against steganalysis. When confidentiality is required, always enable password encryption (AES-256-GCM).
4. **Permitted Use**: This software is intended strictly for authorized learning, cybersecurity laboratories, and legitimate privacy demonstrations.
