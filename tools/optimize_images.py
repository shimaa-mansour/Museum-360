"""One-off helper: resize the generated images for the app and cut out the
black backgrounds of the logo, medallion and cat statue.

Not used by the app at runtime (needs Pillow, numpy and scipy):
    python tools/optimize_images.py <source_folder> assets/images
"""

import os
import sys

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

# name -> (max width, max height, output format)
SIZES = {
    "header_banner": (2048, 768, "jpg"),
    "splash": (1600, 900, "jpg"),
    "quote_banner": (1400, 800, "jpg"),
    "sidebar_bg": (520, 920, "jpg"),
    "panel_frame": (620, 1100, "jpg"),
    "dialog_bg": (620, 1100, "jpg"),
    "event_exhibition": (560, 400, "jpg"),
    "event_workshop": (560, 400, "jpg"),
    "event_tour": (560, 400, "jpg"),
}
CUTOUTS = {"dashboard_medallion": 600, "bastet_statue": 640}


def fit(img, max_w, max_h):
    img = img.copy()
    img.thumbnail((max_w, max_h), Image.LANCZOS)
    return img


def cut_border_black(img, tolerance=16):
    """Make the black background transparent: only dark pixels CONNECTED to
    the image border are removed, so dark parts inside the object stay."""
    rgb = np.asarray(img.convert("RGB")).astype(np.int16)
    dark = rgb.max(axis=2) <= tolerance
    labels, _ = ndimage.label(dark)
    border = set(np.unique(np.concatenate([labels[0], labels[-1],
                                           labels[:, 0], labels[:, -1]])))
    border.discard(0)
    background = np.isin(labels, list(border))
    alpha = Image.fromarray(np.where(background, 0, 255).astype(np.uint8))
    alpha = alpha.filter(ImageFilter.GaussianBlur(1.2))      # soft edge
    out = img.convert("RGBA")
    out.putalpha(alpha)
    return out.crop(out.getbbox())


def gold_logo(img):
    """Gold-on-black logo: brightness becomes opacity."""
    rgb = np.asarray(img.convert("RGB")).astype(np.float32)
    a = np.clip(rgb.max(axis=2) * 2.2, 0, 255)
    safe = np.maximum(a, 1)[..., None] / 255.0
    color = np.clip(rgb / safe, 0, 255)                       # un-premultiply
    out = np.dstack([color, a]).astype(np.uint8)
    im = Image.fromarray(out, "RGBA")
    return im.crop(im.getbbox())


def main(src, dst):
    os.makedirs(dst, exist_ok=True)
    for name in sorted(os.listdir(src)):
        stem, _ = os.path.splitext(name)
        img = Image.open(os.path.join(src, name))
        if stem == "logo_eye_of_horus":
            out, ext = fit(gold_logo(img), 512, 512), "png"
        elif stem in CUTOUTS:
            size = CUTOUTS[stem]
            out, ext = fit(cut_border_black(img), size, size), "png"
        else:
            if stem in SIZES:
                w, h, ext = SIZES[stem]
            elif stem.startswith("header_"):
                w, h, ext = 1600, 900, "jpg"
            else:                                   # artifact photos
                w, h, ext = 720, 720, "jpg"
            out = fit(img.convert("RGB"), w, h)
        path = os.path.join(dst, f"{stem}.{ext}")
        if ext == "jpg":
            out.save(path, quality=86, optimize=True, progressive=True)
        else:
            out.save(path, optimize=True)
        print(f"{name:32s} -> {os.path.basename(path):28s} {out.size} "
              f"{os.path.getsize(path) // 1024} KB")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
