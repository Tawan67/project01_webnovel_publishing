"""Small upload files built in memory for tests (CLAUDE.md → Testing → Files)."""

import io
import tempfile

import docx
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

CONTENT_TYPES = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp", "GIF": "image/gif"}


def temp_media_root():
    """A throwaway MEDIA_ROOT; use with @override_settings(MEDIA_ROOT=...) and clean it up in tearDown."""
    return tempfile.TemporaryDirectory(prefix="test-media-")


def image_file(name="picture.jpg", fmt="JPEG", size=(60, 40), exif=None):
    buffer = io.BytesIO()
    options = {"exif": exif} if exif is not None else {}
    Image.new("RGB", size, (200, 30, 30)).save(buffer, format=fmt, **options)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=CONTENT_TYPES.get(fmt, "application/octet-stream"))


def oversized_file(name, size_bytes, content_type="image/jpeg"):
    """A file just over a size limit (content does not matter: size is checked first)."""
    return SimpleUploadedFile(name, b"\0" * size_bytes, content_type=content_type)


def txt_file(name, text, encoding="utf-8"):
    return SimpleUploadedFile(name, text.encode(encoding), content_type="text/plain")


def docx_file(name, paragraphs):
    document = docx.Document()
    for paragraph in paragraphs:
        document.add_paragraph(paragraph)
    buffer = io.BytesIO()
    document.save(buffer)
    return SimpleUploadedFile(
        name, buffer.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
