"""Generate synthetic test carrier images for demonstrations and labs."""

from pathlib import Path
from PIL import Image, ImageDraw


def generate_samples(target_dir: Path) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)

    # 1. Medium gradient sample PNG (400x300)
    img_grad = Image.new("RGB", (400, 300))
    draw = ImageDraw.Draw(img_grad)
    for y in range(300):
        r = int(255 * (y / 300))
        g = int(200 * (1 - y / 300))
        b = 180
        draw.line([(0, y), (400, y)], fill=(r, g, b))

    # Add some geometric shapes
    draw.rectangle([50, 50, 150, 150], fill=(240, 240, 250), outline=(20, 20, 60), width=3)
    draw.ellipse([220, 80, 340, 200], fill=(60, 180, 120), outline=(10, 80, 40), width=3)

    sample_png = target_dir / "carrier_sample.png"
    img_grad.save(sample_png, format="PNG")
    print(f"Generated sample PNG: {sample_png} (400x300, ~45 KB raw capacity)")

    # 2. Pattern BMP sample (200x200)
    img_bmp = Image.new("RGB", (200, 200), color=(245, 245, 245))
    draw_bmp = ImageDraw.Draw(img_bmp)
    for i in range(0, 200, 20):
        draw_bmp.line([(i, 0), (i, 200)], fill=(200, 210, 225), width=2)
        draw_bmp.line([(0, i), (200, i)], fill=(200, 210, 225), width=2)

    sample_bmp = target_dir / "carrier_sample.bmp"
    img_bmp.save(sample_bmp, format="BMP")
    print(f"Generated sample BMP: {sample_bmp} (200x200, ~15 KB raw capacity)")


if __name__ == "__main__":
    generate_samples(Path(__file__).parent)
