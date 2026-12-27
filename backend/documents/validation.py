"""Strict document validation: magic bytes, limits, zip bombs and macros."""

from __future__ import annotations

import hashlib
import io
import warnings
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

from django.conf import settings

from .models import FileKind

LEGACY_OR_MACRO_EXTENSIONS = {".doc", ".ppt", ".xls", ".docm", ".pptm", ".xlsm", ".dotm"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
TEXT_EXTENSIONS = {".txt", ".md", ".rst", ".log", ".json", ".xml", ".yaml", ".yml"}
CODE_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".java",
    ".c",
    ".h",
    ".cpp",
    ".hpp",
    ".cs",
    ".go",
    ".rs",
    ".rb",
    ".php",
    ".html",
    ".htm",
    ".css",
    ".scss",
    ".sql",
    ".sh",
    ".bash",
    ".ipynb",
    ".r",
    ".swift",
    ".kt",
}
HTML_EXTENSIONS = {".html", ".htm"}
CSV_EXTENSIONS = {".csv", ".tsv"}

CONTENT_TYPES = {
    FileKind.PDF: "application/pdf",
    FileKind.DOCX: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    FileKind.PPTX: "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    FileKind.XLSX: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    FileKind.TEXT: "text/plain",
    FileKind.CSV: "text/csv",
    FileKind.CODE: "text/plain",
    FileKind.HTML: "text/html",
    FileKind.IMAGE: "image/*",
}
IMAGE_FORMATS = {
    "JPEG": ("jpg", "image/jpeg"),
    "PNG": ("png", "image/png"),
    "WEBP": ("webp", "image/webp"),
    "BMP": ("bmp", "image/bmp"),
    "TIFF": ("tiff", "image/tiff"),
}


class DocumentValidationError(ValueError):
    def __init__(self, message: str, *, code: str = "invalid_document") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


@dataclass
class ValidationResult:
    kind: str
    content_type: str
    original_filename: str
    size_bytes: int
    sha256: str
    page_count: int | None = None
    metadata: dict | None = None

    def as_dict(self) -> dict:
        return {
            "kind": self.kind,
            "content_type": self.content_type,
            "original_filename": self.original_filename,
            "size_bytes": self.size_bytes,
            "sha256": self.sha256,
            "page_count": self.page_count,
        }


def extension_for(filename: str) -> str:
    return Path(str(filename or "")).suffix.lower()


def _extension_kind(ext: str) -> str | None:
    if ext == ".pdf":
        return FileKind.PDF
    if ext == ".docx":
        return FileKind.DOCX
    if ext == ".pptx":
        return FileKind.PPTX
    if ext == ".xlsx":
        return FileKind.XLSX
    if ext in CSV_EXTENSIONS:
        return FileKind.CSV
    if ext in HTML_EXTENSIONS:
        return FileKind.HTML
    if ext in TEXT_EXTENSIONS:
        return FileKind.TEXT
    if ext in CODE_EXTENSIONS:
        return FileKind.CODE
    if ext in IMAGE_EXTENSIONS:
        return FileKind.IMAGE
    return None


def _decode_text(data: bytes) -> str:
    if b"\x00" in data[:4096]:
        if data.startswith((b"\xff\xfe", b"\xfe\xff")):
            try:
                return data.decode("utf-16")
            except UnicodeDecodeError as exc:
                raise DocumentValidationError("The text file is not valid UTF-16.") from exc
        raise DocumentValidationError("Binary content is not allowed for text files.")
    for encoding in ("utf-8-sig", "utf-8"):
        try:
            text = data.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    else:
        try:
            text = data.decode("latin-1")
        except UnicodeDecodeError as exc:
            raise DocumentValidationError("The text file could not be decoded.") from exc
    control = sum(
        1 for char in text[:4000] if ord(char) < 32 and char not in {"\n", "\r", "\t", "\f"}
    )
    if text and control / max(1, len(text[:4000])) > 0.02:
        raise DocumentValidationError("The file does not look like readable text.")
    return text


def _inspect_zip(data: bytes, ext: str) -> tuple[str, int | None]:
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise DocumentValidationError("The Office file is not a valid ZIP archive.") from exc

    infos = archive.infolist()
    if len(infos) > settings.DOCUMENT_MAX_ZIP_ENTRIES:
        raise DocumentValidationError(
            "The archive contains too many entries (possible zip bomb).", code="zip_bomb"
        )
    total_uncompressed = 0
    names = set()
    for info in infos:
        if info.flag_bits & 0x1:
            raise DocumentValidationError("Encrypted Office files are not supported.")
        normalized = info.filename.replace("\\", "/")
        if normalized.startswith("/") or ".." in Path(normalized).parts:
            raise DocumentValidationError(
                "The archive contains an unsafe path.", code="unsafe_archive"
            )
        mode = (info.external_attr >> 16) & 0o170000
        if mode == 0o120000:
            raise DocumentValidationError(
                "The archive contains a symbolic link.", code="unsafe_archive"
            )
        if normalized.lower().endswith("vbaproject.bin"):
            raise DocumentValidationError(
                "Macro-enabled Office documents are not allowed.", code="macro_blocked"
            )
        total_uncompressed += max(0, info.file_size)
        if total_uncompressed > settings.DOCUMENT_MAX_ZIP_UNCOMPRESSED_BYTES:
            raise DocumentValidationError(
                "The archive expands beyond the allowed size (possible zip bomb).",
                code="zip_bomb",
            )
        if info.file_size > 10 * 1024 * 1024:
            ratio = info.file_size / max(1, info.compress_size)
            if ratio > settings.DOCUMENT_MAX_ZIP_RATIO:
                raise DocumentValidationError(
                    "The archive compression ratio looks like a zip bomb.",
                    code="zip_bomb",
                )
        names.add(normalized)

    if ext == ".docx":
        if "word/document.xml" not in names:
            raise DocumentValidationError("The file is not a valid DOCX document.")
        page_count = None
        if "docProps/app.xml" in names:
            try:
                root = ElementTree.fromstring(archive.read("docProps/app.xml"))
                for element in root.iter():
                    if element.tag.endswith("Pages") and element.text:
                        page_count = int(element.text)
                        break
            except (ElementTree.ParseError, ValueError, KeyError):
                page_count = None
        if page_count and page_count > settings.DOCUMENT_MAX_PAGES:
            raise DocumentValidationError(
                f"The document has more than {settings.DOCUMENT_MAX_PAGES} pages."
            )
        return FileKind.DOCX, page_count
    if ext == ".pptx":
        if "ppt/presentation.xml" not in names:
            raise DocumentValidationError("The file is not a valid PPTX presentation.")
        slides = [
            name for name in names if name.startswith("ppt/slides/slide") and name.endswith(".xml")
        ]
        slide_count = len(slides)
        if slide_count > settings.DOCUMENT_MAX_PAGES:
            raise DocumentValidationError(
                f"The presentation has more than {settings.DOCUMENT_MAX_PAGES} slides."
            )
        return FileKind.PPTX, slide_count
    if ext == ".xlsx":
        if "xl/workbook.xml" not in names:
            raise DocumentValidationError("The file is not a valid XLSX workbook.")
        sheets = [
            name
            for name in names
            if name.startswith("xl/worksheets/sheet") and name.endswith(".xml")
        ]
        if len(sheets) > settings.DOCUMENT_MAX_PAGES:
            raise DocumentValidationError(
                f"The workbook has more than {settings.DOCUMENT_MAX_PAGES} sheets."
            )
        return FileKind.XLSX, len(sheets) or None
    raise DocumentValidationError("Unsupported Office document type.")


def _validate_pdf(data: bytes) -> int:
    import pymupdf

    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise DocumentValidationError("The PDF could not be opened.") from exc
    try:
        if doc.needs_pass:
            raise DocumentValidationError("Password-protected PDFs are not supported.")
        pages = doc.page_count
    finally:
        doc.close()
    if pages <= 0:
        raise DocumentValidationError("The PDF contains no pages.")
    if pages > settings.DOCUMENT_MAX_PAGES:
        raise DocumentValidationError(
            f"The PDF has {pages} pages; the limit is {settings.DOCUMENT_MAX_PAGES}."
        )
    return pages


def _validate_image(data: bytes, ext: str):
    from PIL import Image, UnidentifiedImageError

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as image:
                image.verify()
            with Image.open(io.BytesIO(data)) as image:
                fmt = image.format
                width, height = image.size
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        raise DocumentValidationError("The image file is invalid.") from exc
    except Image.DecompressionBombWarning as exc:
        raise DocumentValidationError("The image dimensions are too large.") from exc
    if fmt not in IMAGE_FORMATS:
        raise DocumentValidationError(f"Unsupported image format: {fmt or 'unknown'}.")
    family = (
        "jpg"
        if ext in {".jpg", ".jpeg", ".tif", ".tiff"}
        else "webp"
        if ext == ".webp"
        else "bmp"
        if ext == ".bmp"
        else "png"
    )
    expected = {
        "jpg": {"jpg", "tif", "tiff"},
        "png": {"png"},
        "webp": {"webp"},
        "bmp": {"bmp"},
    }
    if fmt.lower() not in expected[family] and not (family == "jpg" and fmt in {"JPEG", "TIFF"}):
        # Mismatched extension (for example a PNG renamed to .jpg) is rejected.
        raise DocumentValidationError("The image extension does not match its content.")
    if width * height > 50_000_000:
        raise DocumentValidationError("The image resolution is too large.")
    canonical_ext, mime = IMAGE_FORMATS[fmt]
    return f"{mime}", {"width": width, "height": height, "format": canonical_ext}


def validate_document_bytes(
    data: bytes,
    filename: str,
    *,
    declared_content_type: str = "",
) -> ValidationResult:
    if not data:
        raise DocumentValidationError("The file is empty.")
    if len(data) > settings.DOCUMENT_MAX_UPLOAD_BYTES:
        limit_mb = settings.DOCUMENT_MAX_UPLOAD_BYTES // (1024 * 1024)
        raise DocumentValidationError(
            f"The file exceeds the {limit_mb} MB upload limit.", code="too_large"
        )
    original = Path(str(filename or "document")).name[:500]
    ext = extension_for(original)
    if not original or "." not in original or not ext:
        raise DocumentValidationError("A file extension is required.")
    if ext in LEGACY_OR_MACRO_EXTENSIONS:
        raise DocumentValidationError(
            "Legacy or macro-enabled Office files are not supported.", code="macro_blocked"
        )

    page_count = None
    metadata: dict = {}
    if data.startswith(b"%PDF-"):
        kind = FileKind.PDF
        if ext != ".pdf":
            raise DocumentValidationError("The PDF extension does not match its content.")
        page_count = _validate_pdf(data)
        content_type = CONTENT_TYPES[kind]
    elif data.startswith((b"PK\x03\x04", b"PK\x05\x06")):
        if ext not in {".docx", ".pptx", ".xlsx"}:
            raise DocumentValidationError("The ZIP archive extension is not supported.")
        kind, page_count = _inspect_zip(data, ext)
        content_type = CONTENT_TYPES[kind]
    elif data.startswith(b"\xd0\xcf\x11\xe0"):
        raise DocumentValidationError(
            "Legacy Office files are not supported.", code="macro_blocked"
        )
    else:
        expected_kind = _extension_kind(ext)
        if expected_kind is None:
            raise DocumentValidationError(f"Unsupported file type: {ext}")
        if expected_kind == FileKind.IMAGE:
            content_type, image_meta = _validate_image(data, ext)
            kind = FileKind.IMAGE
            metadata.update(image_meta)
        else:
            _decode_text(data)
            kind = expected_kind
            content_type = CONTENT_TYPES[kind]
    if declared_content_type and kind == FileKind.IMAGE:
        declared = declared_content_type.split(";")[0].strip().lower()
        if declared.startswith("image/") and declared not in {content_type, "image/jpg"}:
            raise DocumentValidationError("The image content type does not match its content.")
    from .clamav import scan_bytes

    scan = scan_bytes(data)
    if scan.infected:
        raise DocumentValidationError(
            "The uploaded file failed the malware scan.", code="malware_detected"
        )
    if scan.status == "error":
        raise DocumentValidationError(
            "The malware scanner is unavailable; try again later.", code="scanner_unavailable"
        )
    return ValidationResult(
        kind=kind,
        content_type=content_type,
        original_filename=original,
        size_bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
        page_count=page_count,
        metadata=metadata,
    )


def validate_text_snapshot(
    text: str, *, filename: str, source_url: str = "", content_type: str = "text/plain"
) -> ValidationResult:
    data = text.encode("utf-8")
    if len(data) > settings.DOCUMENT_MAX_UPLOAD_BYTES:
        raise DocumentValidationError("The URL content is too large.", code="too_large")
    if not text.strip():
        raise DocumentValidationError("The URL did not contain readable text.")
    return ValidationResult(
        kind=FileKind.TEXT,
        content_type=content_type or "text/plain",
        original_filename=Path(str(filename or "source.txt")).name[:500],
        size_bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
        page_count=1,
        metadata={"source_url": source_url} if source_url else {},
    )
