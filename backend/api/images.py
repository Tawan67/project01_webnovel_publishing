"""Image upload checks shared by covers (req_011) and chapter images (req_010), req_028 A05 / A06.

The file *content* decides the type (not the name or Content-Type). Every accepted image is decoded and
re-encoded to WebP, which drops metadata (EXIF / GPS) and anything hidden after the image data.
"""

import io
import warnings

from PIL import Image, ImageOps, UnidentifiedImageError

from .exceptions import FileTooLarge, UnsupportedFileType

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
MAX_PIXELS = 40_000_000  # e.g. 8000 x 5000; stops "decompression bomb" images
WEBP_QUALITY = 85

UNSUPPORTED_MESSAGE = "Only JPG, PNG and WebP images are accepted."


def open_image(upload, max_bytes):
    """Check size and type of an uploaded image; return it decoded, upright and in RGB / RGBA."""
    if upload is None:
        raise UnsupportedFileType(UNSUPPORTED_MESSAGE)
    if upload.size > max_bytes:
        raise FileTooLarge(f"The image is larger than {max_bytes // (1024 * 1024)} MB.",
                           details={"max_bytes": max_bytes})
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            image = Image.open(upload)
            if image.format not in ALLOWED_FORMATS:
                raise UnsupportedFileType(UNSUPPORTED_MESSAGE)
            if image.width * image.height > MAX_PIXELS:
                raise FileTooLarge("The image has too many pixels.", details={"max_pixels": MAX_PIXELS})
            image.load()
            image = ImageOps.exif_transpose(image)
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError,
            Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise UnsupportedFileType(UNSUPPORTED_MESSAGE)

    has_alpha = image.mode in ("RGBA", "LA", "PA") or (image.mode == "P" and "transparency" in image.info)
    return image.convert("RGBA" if has_alpha else "RGB")


def to_webp(image):
    """WebP bytes of `image` (first frame only, no metadata)."""
    buffer = io.BytesIO()
    image.save(buffer, format="WEBP", quality=WEBP_QUALITY)
    return buffer.getvalue()


def crop_to_ratio(image, width_ratio, height_ratio, max_width):
    """Centre-crop `image` to width:height and scale it down so it is at most `max_width` wide."""
    target = width_ratio / height_ratio
    if image.width / image.height > target:  # too wide → trim the sides
        new_width = round(image.height * target)
        left = (image.width - new_width) // 2
        image = image.crop((left, 0, left + new_width, image.height))
    else:  # too tall → trim top and bottom
        new_height = round(image.width / target)
        top = (image.height - new_height) // 2
        image = image.crop((0, top, image.width, top + new_height))
    if image.width > max_width:
        image = image.resize((max_width, round(max_width / target)), Image.Resampling.LANCZOS)
    return image
