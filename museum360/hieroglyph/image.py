"""One upright, bounded image decoder for local detection and web inference."""
import io
from pathlib import Path

MAX_BYTES = 12 * 1024 * 1024
MAX_PIXELS = 20_000_000
FORMATS = {"JPEG", "PNG", "WEBP", "BMP", "TIFF"}


def open_image(source):
    from PIL import Image, ImageOps, UnidentifiedImageError
    if not isinstance(source, bytes):
        with Path(source).open("rb") as f:
            source = f.read(MAX_BYTES + 1)
    if not source or len(source) > MAX_BYTES:
        raise ValueError("Choose an image up to 12 MB.")
    try:
        with Image.open(io.BytesIO(source)) as img:
            if img.format not in FORMATS or getattr(img, "n_frames", 1) != 1:
                raise ValueError("Choose a single JPEG, PNG, WebP, BMP or TIFF image.")
            if img.width * img.height > MAX_PIXELS:
                raise ValueError("Image is too large (maximum 20 megapixels).")
            upright = ImageOps.exif_transpose(img).convert("RGBA")
            return Image.alpha_composite(Image.new("RGBA", upright.size, "white"), upright).convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, SyntaxError) as exc:
        raise ValueError("That file is not a readable image.") from exc
