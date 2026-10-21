# Sample Test Carrier Images

This directory contains synthetic, royalty-free sample carrier images created for testing and demonstrating the Steganography Tool.

## Files

- `carrier_sample.png`: 400x300 RGB gradient PNG with geometric shapes. Usable capacity ~44,990 bytes.
- `carrier_sample.bmp`: 200x200 RGB grid pattern BMP. Usable capacity ~14,990 bytes.
- `generate_samples.py`: Python utility to deterministically regenerate clean synthetic sample images.

## Guidelines for Test Images

1. Only use lossless formats (`.png` or `.bmp`).
2. Never test with lossy formats (`.jpg`, `.jpeg`, `.webp`), as lossy compression corrupts LSB data.
3. Test carriers should not contain sensitive, confidential, or copyrighted personal information.
