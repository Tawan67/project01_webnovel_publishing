"""Turn uploaded `.txt` / `.docx` files into chapter title + HTML (req_005, Mode 2).

Every non-empty line (`.txt`) or paragraph (`.docx`) becomes one `<p>`. Formatting, images and tables
inside a `.docx` are dropped: only the text is kept. The result goes through the same sanitiser as Mode 1.
"""

import html
import re
import zipfile
from pathlib import PurePath

import docx

from .sanitize import sanitize_chapter_html

ALLOWED_EXTENSIONS = {".txt", ".docx"}
FILE_MAX_BYTES = 2 * 1024 * 1024
DOCX_MAX_UNPACKED_BYTES = 20 * 1024 * 1024  # stops "zip bomb" files
TITLE_MAX_LENGTH = 300


class UnreadableFile(Exception):
    """The file is not a UTF-8 text file / a valid .docx."""


def extension(file_name):
    return PurePath(file_name).suffix.lower()


def title_from(file_name):
    """File name without extension (req_005)."""
    return PurePath(file_name).stem.strip()[:TITLE_MAX_LENGTH] or "Untitled"


def natural_key(text):
    """Sort key so that `Ch 2` comes before `Ch 10` (req_005 ALPHABETICAL)."""
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", text.casefold())]


def _paragraphs_to_html(paragraphs):
    lines = (line.strip() for line in paragraphs)
    return "".join(f"<p>{html.escape(line, quote=False)}</p>" for line in lines if line)


def _txt_paragraphs(upload):
    try:
        text = upload.read().decode("utf-8-sig")  # UTF-8, with or without BOM
    except UnicodeDecodeError:
        raise UnreadableFile("Text files must be UTF-8.")
    return text.splitlines()


def _docx_paragraphs(upload):
    try:
        with zipfile.ZipFile(upload) as archive:
            if sum(info.file_size for info in archive.infolist()) > DOCX_MAX_UNPACKED_BYTES:
                raise UnreadableFile("The .docx file is too large once unpacked.")
        upload.seek(0)
        document = docx.Document(upload)
    except UnreadableFile:
        raise
    except Exception:  # not a zip, not a Word document, broken XML, ...
        raise UnreadableFile("Not a valid .docx file.")
    return [paragraph.text for paragraph in document.paragraphs]


def read_chapter_file(upload):
    """(title, sanitised content_html) for one uploaded file. Raises UnreadableFile."""
    if extension(upload.name) == ".txt":
        paragraphs = _txt_paragraphs(upload)
    else:
        paragraphs = _docx_paragraphs(upload)
    return title_from(upload.name), sanitize_chapter_html(_paragraphs_to_html(paragraphs))
