"""Steganography Tool - Main Application Entry Point.

Provides:
1. Interactive Tkinter Desktop GUI (default when launched without CLI arguments).
2. Command-Line Interface (CLI) via '--cli' for headless automation and testing.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image

from stego import StegoError, UnsupportedFormatError
from stego.crypto import CRYPTO_OVERHEAD
from stego.image_io import SUPPORTED_FORMATS, load_carrier, save_stego_image
from stego.lsb import decode_message, encode_message
from stego.validators import calculate_capacity


# ----------------------------------------------------------------------
# CLI Implementation
# ----------------------------------------------------------------------

def run_cli(args: argparse.Namespace) -> int:
    """Execute command-line operations."""
    if args.action == "encode":
        if not args.image:
            print("Error: --image is required for encoding.", file=sys.stderr)
            return 1
        if not args.message and not args.message_file:
            print("Error: --message or --message-file is required.", file=sys.stderr)
            return 1

        message = args.message
        if args.message_file:
            try:
                message = Path(args.message_file).read_text(encoding="utf-8")
            except Exception as exc:
                print(f"Error reading message file: {exc}", file=sys.stderr)
                return 1

        output_path = args.output
        if not output_path:
            input_p = Path(args.image)
            output_path = str(input_p.with_name(f"{input_p.stem}.stego.png"))

        try:
            carrier, meta = load_carrier(args.image)
            print(f"Loaded: {meta['filename']} ({meta['width']}x{meta['height']}, {meta['original_format']})")
            stego_img = encode_message(carrier, message, password=args.password)
            saved_to = save_stego_image(stego_img, output_path, image_format=args.format or "PNG")
            print(f"Success: Stego-image saved to '{saved_to}'.")
            return 0
        except StegoError as exc:
            print(f"Stego Error: {exc}", file=sys.stderr)
            return 2
        except Exception as exc:
            print(f"Unexpected Error: {exc}", file=sys.stderr)
            return 3

    elif args.action == "decode":
        if not args.image:
            print("Error: --image is required for decoding.", file=sys.stderr)
            return 1

        try:
            carrier, meta = load_carrier(args.image)
            print(f"Loaded stego-image: {meta['filename']} ({meta['width']}x{meta['height']})")
            recovered = decode_message(carrier, password=args.password)
            print("\n--- Extracted Message ---")
            print(recovered)
            print("-------------------------")

            if args.output:
                Path(args.output).write_text(recovered, encoding="utf-8")
                print(f"Extracted text saved to '{args.output}'.")
            return 0
        except StegoError as exc:
            print(f"Stego Error: {exc}", file=sys.stderr)
            return 2
        except Exception as exc:
            print(f"Unexpected Error: {exc}", file=sys.stderr)
            return 3

    else:
        print(f"Unknown action: {args.action}", file=sys.stderr)
        return 1


# ----------------------------------------------------------------------
# Tkinter GUI Implementation
# ----------------------------------------------------------------------

class SteganographyApp(tk.Tk):
    """Modern Desktop GUI for Steganography Tool."""

    def __init__(self) -> None:
        super().__init__()
        self.title("Steganography Tool — Hide & Extract Text in Images")
        self.geometry("780x680")
        self.minsize(680, 560)

        # State tracking
        self.encode_carrier: Image.Image | None = None
        self.encode_meta: dict | None = None
        self.decode_carrier: Image.Image | None = None
        self.decode_meta: dict | None = None

        self._configure_styles()
        self._build_ui()

    def _configure_styles(self) -> None:
        """Set up ttk styling."""
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=[16, 6])
        style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"))
        style.configure("SubHeader.TLabel", font=("Segoe UI", 9), foreground="#555555")
        style.configure("StatusSuccess.TLabel", font=("Segoe UI", 9, "bold"), foreground="#007a3d")
        style.configure("StatusError.TLabel", font=("Segoe UI", 9, "bold"), foreground="#b30000")
        style.configure("Action.TButton", font=("Segoe UI", 10, "bold"), padding=6)

    def _build_ui(self) -> None:
        """Create main window layout."""
        # Top banner
        banner_frame = ttk.Frame(self, padding=(16, 12, 16, 8))
        banner_frame.pack(fill=tk.X)

        title_lbl = ttk.Label(banner_frame, text="🔒 Steganography Tool", style="Header.TLabel")
        title_lbl.pack(anchor=tk.W)
        sub_lbl = ttk.Label(
            banner_frame,
            text="Conceal and recover secret UTF-8 text using LSB steganography on lossless PNG/BMP images.",
            style="SubHeader.TLabel",
        )
        sub_lbl.pack(anchor=tk.W, pady=(2, 0))

        # Notebook tabs (Encode / Decode)
        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=16, pady=8)

        self.encode_tab = ttk.Frame(notebook, padding=12)
        self.decode_tab = ttk.Frame(notebook, padding=12)

        notebook.add(self.encode_tab, text="  Encode (Hide Text)  ")
        notebook.add(self.decode_tab, text="  Decode (Extract Text)  ")

        self._build_encode_tab()
        self._build_decode_tab()

    # ------------------ Encode Tab ------------------
    def _build_encode_tab(self) -> None:
        frame = self.encode_tab

        # 1. Carrier Image Selection
        img_box = ttk.LabelFrame(frame, text="1. Carrier Image (PNG or BMP)", padding=8)
        img_box.pack(fill=tk.X, pady=(0, 8))

        row1 = ttk.Frame(img_box)
        row1.pack(fill=tk.X)
        self.enc_path_var = tk.StringVar(value="No image selected")
        ttk.Label(row1, textvariable=self.enc_path_var, foreground="#333").pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(row1, text="Browse Image...", command=self._choose_encode_image).pack(side=tk.RIGHT, padx=4)

        self.enc_meta_var = tk.StringVar(value="Select a valid PNG or BMP image to see dimensions and capacity.")
        ttk.Label(img_box, textvariable=self.enc_meta_var, font=("Segoe UI", 8), foreground="#666").pack(anchor=tk.W, pady=(4, 0))

        # 2. Secret Message
        msg_box = ttk.LabelFrame(frame, text="2. Secret Message (UTF-8)", padding=8)
        msg_box.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        self.msg_text = tk.Text(msg_box, height=6, wrap=tk.WORD, font=("Consolas", 10))
        self.msg_text.pack(fill=tk.BOTH, expand=True)
        self.msg_text.bind("<KeyRelease>", lambda e: self._update_encode_capacity_display())

        self.enc_capacity_var = tk.StringVar(value="Message: 0 UTF-8 bytes | Usable capacity: 0 bytes")
        ttk.Label(msg_box, textvariable=self.enc_capacity_var, font=("Segoe UI", 8, "bold"), foreground="#333").pack(anchor=tk.W, pady=(4, 0))

        # 3. Security (Optional Password)
        sec_box = ttk.LabelFrame(frame, text="3. Security (Optional Password Encryption)", padding=8)
        sec_box.pack(fill=tk.X, pady=(0, 8))

        self.enc_use_pw = tk.BooleanVar(value=False)
        pw_check = ttk.Checkbutton(
            sec_box,
            text="Encrypt message with AES-256-GCM before embedding",
            variable=self.enc_use_pw,
            command=self._toggle_encode_password,
        )
        pw_check.pack(anchor=tk.W)

        self.enc_pw_frame = ttk.Frame(sec_box)
        ttk.Label(self.enc_pw_frame, text="Password:").pack(side=tk.LEFT, padx=(0, 6))
        self.enc_pw_entry = ttk.Entry(self.enc_pw_frame, show="*", width=30)
        self.enc_pw_entry.pack(side=tk.LEFT)
        self.enc_pw_entry.bind("<KeyRelease>", lambda e: self._update_encode_capacity_display())

        # 4. Output Destination & Action
        out_box = ttk.LabelFrame(frame, text="4. Output Stego-Image", padding=8)
        out_box.pack(fill=tk.X, pady=(0, 8))

        out_row = ttk.Frame(out_box)
        out_row.pack(fill=tk.X)
        self.enc_out_var = tk.StringVar(value="")
        ttk.Label(out_row, text="Save to:").pack(side=tk.LEFT, padx=(0, 6))
        ttk.Entry(out_row, textvariable=self.enc_out_var).pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(out_row, text="Choose Path...", command=self._choose_output_path).pack(side=tk.RIGHT, padx=4)

        # Action button and status
        self.encode_btn = ttk.Button(
            frame,
            text="🔒 Encode & Save Stego-Image",
            style="Action.TButton",
            command=self._do_encode,
        )
        self.encode_btn.pack(fill=tk.X, pady=(4, 2))

        self.enc_status_var = tk.StringVar(value="")
        self.enc_status_lbl = ttk.Label(frame, textvariable=self.enc_status_var, style="StatusSuccess.TLabel")
        self.enc_status_lbl.pack(anchor=tk.W)

    def _toggle_encode_password(self) -> None:
        if self.enc_use_pw.get():
            self.enc_pw_frame.pack(fill=tk.X, pady=(4, 0))
        else:
            self.enc_pw_frame.pack_forget()
        self._update_encode_capacity_display()

    def _choose_encode_image(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Select Carrier Image",
            filetypes=[("Lossless Images", "*.png *.bmp"), ("PNG Files", "*.png"), ("BMP Files", "*.bmp")],
        )
        if not file_path:
            return

        try:
            img, meta = load_carrier(file_path)
            self.encode_carrier = img
            self.encode_meta = meta
            self.enc_path_var.set(f"{meta['filename']} ({meta['path']})")

            cap = calculate_capacity(img, encrypted=False)
            self.enc_meta_var.set(
                f"Resolution: {meta['width']}x{meta['height']} | Original Mode: {meta['original_mode']} | "
                f"Format: {meta['original_format']} | Raw Capacity: {meta['width'] * meta['height'] * 3 // 8:,} bytes"
            )

            # Auto suggest output path
            p = Path(file_path)
            suggested_out = str(p.with_name(f"{p.stem}.stego.png"))
            self.enc_out_var.set(suggested_out)

            self._update_encode_capacity_display()
            self._set_encode_status("Carrier image loaded successfully.", is_error=False)
        except Exception as exc:
            self.encode_carrier = None
            self.encode_meta = None
            self.enc_meta_var.set("Failed to load image.")
            self._set_encode_status(str(exc), is_error=True)

    def _update_encode_capacity_display(self) -> None:
        if not self.encode_carrier:
            self.enc_capacity_var.set("No carrier loaded. Capacity: 0 bytes.")
            return

        is_enc = self.enc_use_pw.get()
        usable = calculate_capacity(self.encode_carrier, encrypted=is_enc)

        msg = self.msg_text.get("1.0", tk.END).rstrip("\r\n")
        msg_bytes = len(msg.encode("utf-8"))

        status = f"Message: {msg_bytes:,} UTF-8 bytes | Usable capacity: {usable:,} bytes"
        if msg_bytes > usable:
            status += f" (⚠️ OVER CAPACITY by {msg_bytes - usable:,} bytes)"
            self.enc_capacity_var.set(status)
        else:
            pct = (msg_bytes / usable * 100) if usable > 0 else 0
            status += f" ({pct:.1f}% used)"
            self.enc_capacity_var.set(status)

    def _choose_output_path(self) -> None:
        out_file = filedialog.asksaveasfilename(
            title="Save Stego-Image As",
            defaultextension=".png",
            filetypes=[("PNG Image", "*.png"), ("BMP Image", "*.bmp")],
        )
        if out_file:
            self.enc_out_var.set(out_file)

    def _set_encode_status(self, text: str, is_error: bool = False) -> None:
        self.enc_status_var.set(text)
        self.enc_status_lbl.configure(style="StatusError.TLabel" if is_error else "StatusSuccess.TLabel")

    def _do_encode(self) -> None:
        if not self.encode_carrier:
            self._set_encode_status("Please select a valid carrier image first.", is_error=True)
            return

        message = self.msg_text.get("1.0", tk.END).rstrip("\r\n")
        if not message:
            self._set_encode_status("Please enter a text message to hide.", is_error=True)
            return

        out_path = self.enc_out_var.get().strip()
        if not out_path:
            self._set_encode_status("Please specify an output save path.", is_error=True)
            return

        password = None
        if self.enc_use_pw.get():
            password = self.enc_pw_entry.get().strip()
            if not password:
                self._set_encode_status("Password encryption is enabled, but no password was entered.", is_error=True)
                return

        try:
            # Determine save format based on file extension
            ext = Path(out_path).suffix.lower()
            save_format = "BMP" if ext == ".bmp" else "PNG"

            stego_img = encode_message(self.encode_carrier, message, password=password)
            saved_file = save_stego_image(stego_img, out_path, image_format=save_format)
            self._set_encode_status(f"✅ Success! Encoded message saved to: {saved_file}", is_error=False)
            messagebox.showinfo("Encoding Complete", f"Stego-image saved successfully to:\n{saved_file}")
        except StegoError as exc:
            self._set_encode_status(f"❌ {exc}", is_error=True)
        except Exception as exc:
            self._set_encode_status(f"❌ Error: {exc}", is_error=True)

    # ------------------ Decode Tab ------------------
    def _build_decode_tab(self) -> None:
        frame = self.decode_tab

        # 1. Stego-Image Selection
        stego_box = ttk.LabelFrame(frame, text="1. Select Stego-Image", padding=8)
        stego_box.pack(fill=tk.X, pady=(0, 8))

        row1 = ttk.Frame(stego_box)
        row1.pack(fill=tk.X)
        self.dec_path_var = tk.StringVar(value="No image selected")
        ttk.Label(row1, textvariable=self.dec_path_var, foreground="#333").pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(row1, text="Browse Image...", command=self._choose_decode_image).pack(side=tk.RIGHT, padx=4)

        self.dec_meta_var = tk.StringVar(value="Select an image produced by this tool to extract payload.")
        ttk.Label(stego_box, textvariable=self.dec_meta_var, font=("Segoe UI", 8), foreground="#666").pack(anchor=tk.W, pady=(4, 0))

        # 2. Password (if encrypted)
        sec_box = ttk.LabelFrame(frame, text="2. Decryption Password (if encrypted)", padding=8)
        sec_box.pack(fill=tk.X, pady=(0, 8))

        pw_row = ttk.Frame(sec_box)
        pw_row.pack(fill=tk.X)
        ttk.Label(pw_row, text="Password:").pack(side=tk.LEFT, padx=(0, 6))
        self.dec_pw_entry = ttk.Entry(pw_row, show="*", width=30)
        self.dec_pw_entry.pack(side=tk.LEFT)
        ttk.Label(pw_row, text="(Leave empty if the message was not password-protected)", font=("Segoe UI", 8), foreground="#666").pack(side=tk.LEFT, padx=8)

        # 3. Action Button
        self.decode_btn = ttk.Button(
            frame,
            text="🔓 Extract & Decode Hidden Message",
            style="Action.TButton",
            command=self._do_decode,
        )
        self.decode_btn.pack(fill=tk.X, pady=(4, 8))

        # 4. Recovered Message Display
        res_box = ttk.LabelFrame(frame, text="3. Recovered Secret Message", padding=8)
        res_box.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        self.rec_text = tk.Text(res_box, height=8, wrap=tk.WORD, font=("Consolas", 10))
        self.rec_text.pack(fill=tk.BOTH, expand=True)

        res_actions = ttk.Frame(res_box)
        res_actions.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(res_actions, text="📋 Copy Message to Clipboard", command=self._copy_recovered_text).pack(side=tk.LEFT)

        # Status
        self.dec_status_var = tk.StringVar(value="")
        self.dec_status_lbl = ttk.Label(frame, textvariable=self.dec_status_var, style="StatusSuccess.TLabel")
        self.dec_status_lbl.pack(anchor=tk.W)

    def _choose_decode_image(self) -> None:
        file_path = filedialog.askopenfilename(
            title="Select Stego-Image",
            filetypes=[("Lossless Images", "*.png *.bmp"), ("PNG Files", "*.png"), ("BMP Files", "*.bmp")],
        )
        if not file_path:
            return

        try:
            img, meta = load_carrier(file_path)
            self.decode_carrier = img
            self.decode_meta = meta
            self.dec_path_var.set(f"{meta['filename']} ({meta['path']})")
            self.dec_meta_var.set(
                f"Resolution: {meta['width']}x{meta['height']} | Format: {meta['original_format']}"
            )
            self._set_decode_status("Stego-image loaded. Click 'Extract & Decode' to recover text.", is_error=False)
        except Exception as exc:
            self.decode_carrier = None
            self.decode_meta = None
            self.dec_meta_var.set("Failed to load image.")
            self._set_decode_status(str(exc), is_error=True)

    def _set_decode_status(self, text: str, is_error: bool = False) -> None:
        self.dec_status_var.set(text)
        self.dec_status_lbl.configure(style="StatusError.TLabel" if is_error else "StatusSuccess.TLabel")

    def _do_decode(self) -> None:
        if not self.decode_carrier:
            self._set_decode_status("Please select an image to decode.", is_error=True)
            return

        password = self.dec_pw_entry.get().strip() or None

        try:
            recovered = decode_message(self.decode_carrier, password=password)
            self.rec_text.delete("1.0", tk.END)
            self.rec_text.insert("1.0", recovered)
            self._set_decode_status(f"✅ Success! Recovered {len(recovered.encode('utf-8')):,} UTF-8 bytes.", is_error=False)
        except StegoError as exc:
            self.rec_text.delete("1.0", tk.END)
            self._set_decode_status(f"❌ {exc}", is_error=True)
        except Exception as exc:
            self.rec_text.delete("1.0", tk.END)
            self._set_decode_status(f"❌ Error: {exc}", is_error=True)

    def _copy_recovered_text(self) -> None:
        content = self.rec_text.get("1.0", tk.END).rstrip("\r\n")
        if not content:
            return
        self.clipboard_clear()
        self.clipboard_append(content)
        self._set_decode_status("Message copied to clipboard!", is_error=False)


# ----------------------------------------------------------------------
# Main Router
# ----------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Steganography Tool - Embed and extract UTF-8 text in PNG/BMP images."
    )
    parser.add_argument("--cli", action="store_true", help="Run in command-line mode without GUI.")
    parser.add_argument("action", nargs="?", choices=["encode", "decode"], help="Action to perform in CLI mode.")
    parser.add_argument("-i", "--image", help="Input image file path.")
    parser.add_argument("-o", "--output", help="Output stego-image path (encode) or text file path (decode).")
    parser.add_argument("-m", "--message", help="Secret text message to encode.")
    parser.add_argument("--message-file", help="Path to text file containing message to encode.")
    parser.add_argument("-p", "--password", help="Optional password for AES-256-GCM encryption.")
    parser.add_argument("-f", "--format", choices=["PNG", "BMP"], default="PNG", help="Output image format.")

    args = parser.parse_args()

    # If --cli specified or action provided, run CLI
    if args.cli or args.action:
        sys.exit(run_cli(args))
    else:
        # Launch Tkinter GUI
        app = SteganographyApp()
        app.mainloop()


if __name__ == "__main__":
    main()
