"""File-format extractors: PDFs, Office files, text, spreadsheets and images."""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field

from django.conf import settings

from documents.models import FileKind
from documents.validation import _decode_text

from .ocr import OCRUnavailable, detect_language, ocr_image

MATH_PATTERN = re.compile(
    r"[=∫√∑^±≤≥∞π]|\\(?:frac|sqrt|sum|int)|[0-9A-Za-z]\s*[+\-*/]\s*[0-9A-Za-z]"
)
MAX_TABLE_ROWS = 1000
MAX_SHEET_ROWS = 5000
MAX_COLUMNS = 100


@dataclass
class PageData:
    page_number: int
    text: str = ""
    method: str = "native"
    confidence: float = 1.0
    layout: list = field(default_factory=list)
    tables: list = field(default_factory=list)
    image_key: str = ""
    language: str = ""
    metadata: dict = field(default_factory=dict)
    vision_reasons: list[str] = field(default_factory=list)

    @property
    def low_confidence(self) -> bool:
        return self.confidence < float(getattr(settings, "OCR_LOW_CONFIDENCE_THRESHOLD", 0.75))

    @property
    def vision_recommended(self) -> bool:
        return bool(self.vision_reasons)


def _normalize(text: str) -> str:
    lines = [re.sub(r"[ \t\f\v]+", " ", line).strip() for line in (text or "").splitlines()]
    output: list[str] = []
    for line in lines:
        if line:
            output.append(line)
        elif output and output[-1] != "":
            output.append("")
    return "\n".join(output).strip()


def _math_like(text: str) -> bool:
    return bool(MATH_PATTERN.search(text or ""))


def _vision_reasons(
    *,
    text: str,
    confidence: float,
    method: str,
    options: dict,
    is_visual: bool,
) -> list[str]:
    threshold = float(getattr(settings, "OCR_LOW_CONFIDENCE_THRESHOLD", 0.75))
    reasons: list[str] = []
    if method not in {"ocr", "vision"} and not is_visual:
        return reasons
    if confidence < threshold:
        reasons.append("low_confidence")
    if not (text or "").strip():
        reasons.append("no_text")
    hint = str(options.get("content_hint") or "auto").lower()
    if hint == "handwriting" and is_visual:
        reasons.append("handwriting")
    if hint == "equation" and (method == "ocr" or is_visual):
        reasons.append("equation")
    if method == "ocr" and confidence < 0.9 and _math_like(text):
        reasons.append("equation")
    seen: list[str] = []
    for reason in reasons:
        if reason not in seen:
            seen.append(reason)
    return seen


def _table_rows(raw_rows) -> list[list[str]]:
    rows: list[list[str]] = []
    for row in raw_rows or []:
        rows.append(["" if cell is None else " ".join(str(cell).split()) for cell in row])
        if len(rows) >= MAX_TABLE_ROWS:
            break
    return rows


def _render_rows(rows: list[list[str]]) -> str:
    return "\n".join("\t".join(row).rstrip() for row in rows if any(cell for cell in row))


def _pdf_layout(page) -> list[dict]:
    try:
        raw = page.get_text("dict")
    except Exception:
        return []
    blocks: list[dict] = []
    for block in raw.get("blocks", []):
        if block.get("type", 0) != 0:
            blocks.append({"type": "image", "bbox": list(block.get("bbox", []))})
            continue
        lines: list[dict] = []
        for line in block.get("lines", []):
            spans = []
            for span in line.get("spans", []):
                spans.append(
                    {
                        "text": span.get("text", ""),
                        "size": round(float(span.get("size", 0)), 2),
                        "font": span.get("font", ""),
                        "flags": int(span.get("flags", 0)),
                    }
                )
            line_text = "".join(span["text"] for span in spans).strip()
            if line_text:
                lines.append(
                    {
                        "bbox": [round(float(value), 2) for value in line.get("bbox", [])],
                        "text": line_text,
                        "spans": spans,
                    }
                )
        if lines:
            blocks.append(
                {
                    "type": "text",
                    "bbox": [round(float(value), 2) for value in block.get("bbox", [])],
                    "lines": lines,
                }
            )
    return blocks


def _pdf_tables(page) -> list[dict]:
    try:
        found = page.find_tables()
        tables = list(getattr(found, "tables", []) or [])
    except Exception:
        return []
    output: list[dict] = []
    for table in tables:
        try:
            rows = _table_rows(table.extract())
        except Exception:
            continue
        if not rows:
            continue
        bbox = getattr(table, "bbox", None)
        output.append(
            {
                "bbox": [round(float(value), 2) for value in bbox] if bbox else [],
                "rows": rows,
            }
        )
    return output


def extract_pdf(
    data: bytes,
    *,
    options: dict | None = None,
    store_image=None,
    progress=None,
) -> list[PageData]:
    import pymupdf

    options = options or {}
    pages: list[PageData] = []
    document = pymupdf.open(stream=data, filetype="pdf")
    try:
        if document.needs_pass:
            raise ValueError("Password-protected PDFs are not supported.")
        max_pages = int(getattr(settings, "DOCUMENT_MAX_PAGES", 500))
        if document.page_count > max_pages:
            raise ValueError(f"PDF has more than {max_pages} pages.")
        for index, page in enumerate(document, start=1):
            layout = _pdf_layout(page)
            tables = _pdf_tables(page)
            raw_text = _normalize(page.get_text("text") or "")
            image_key = ""
            try:
                page_pix = page.get_pixmap(
                    dpi=int(getattr(settings, "PDF_PAGE_IMAGE_DPI", 110)), alpha=False
                )
                image_bytes = page_pix.tobytes("jpeg", jpg_quality=80)
                if store_image is not None:
                    image_key = store_image(index, image_bytes, "jpg")
            except Exception:
                pass

            alnum = sum(1 for char in raw_text if char.isalnum())
            has_visual = bool(page.get_images(full=True)) or bool(page.get_drawings())
            needs_ocr = alnum < 10 and has_visual
            metadata: dict = {}
            if needs_ocr:
                if progress:
                    progress("ocr", f"OCR page {index}/{document.page_count}")
                ocr_pix = page.get_pixmap(
                    dpi=int(getattr(settings, "OCR_IMAGE_DPI", 200)), alpha=False
                )
                ocr_bytes = ocr_pix.tobytes("png")
                try:
                    result = ocr_image(
                        ocr_bytes,
                        languages=options.get("ocr_languages"),
                        psm=3,
                    )
                    text = result.text.strip()
                    confidence = result.confidence
                    page_layout = result.lines if result.lines else layout
                    metadata["ocr_languages"] = result.available_languages
                    if not text:
                        confidence = 0.0
                    method = "ocr"
                    language = result.language
                except OCRUnavailable as exc:
                    text = raw_text
                    confidence = 0.0
                    page_layout = layout
                    method = "ocr"
                    language = detect_language(text)
                    metadata["ocr_error"] = str(exc)
                reasons = _vision_reasons(
                    text=text,
                    confidence=confidence,
                    method=method,
                    options=options,
                    is_visual=True,
                )
            else:
                text = raw_text
                confidence = 1.0
                page_layout = layout
                method = "native"
                language = detect_language(text)
                reasons = []
            metadata["needs_ocr"] = needs_ocr
            if progress:
                progress("extract", f"Extracted page {index}/{document.page_count}")
            pages.append(
                PageData(
                    page_number=index,
                    text=text,
                    method=method,
                    confidence=confidence,
                    layout=page_layout,
                    tables=tables,
                    image_key=image_key,
                    language=language,
                    metadata=metadata,
                    vision_reasons=reasons,
                )
            )
    finally:
        document.close()
    return pages


def _extract_docx(data: bytes, options: dict) -> list[PageData]:
    from docx import Document

    document = Document(io.BytesIO(data))
    texts: list[str] = []
    layout: list[dict] = []
    tables: list[dict] = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if not text:
            continue
        texts.append(text)
        layout.append(
            {
                "type": "paragraph",
                "style": paragraph.style.name if paragraph.style is not None else "",
                "text": text,
            }
        )
    for table in document.tables:
        rows = _table_rows([[cell.text for cell in row.cells] for row in table.rows])
        if not rows:
            continue
        tables.append({"rows": rows})
        layout.append({"type": "table", "rows": rows})
        rendered = _render_rows(rows)
        if rendered:
            texts.append(rendered)
    text = "\n\n".join(texts).strip()
    return [
        PageData(
            page_number=1,
            text=text,
            method="document",
            confidence=1.0,
            layout=layout,
            tables=tables,
            language=detect_language(text),
            metadata={"paragraphs": len(document.paragraphs), "tables": len(tables)},
        )
    ]


def _extract_pptx(data: bytes, options: dict) -> list[PageData]:
    from pptx import Presentation

    presentation = Presentation(io.BytesIO(data))
    pages: list[PageData] = []
    for index, slide in enumerate(presentation.slides, start=1):
        texts: list[str] = []
        layout: list[dict] = []
        tables: list[dict] = []
        for shape in slide.shapes:
            if getattr(shape, "has_table", False) and getattr(shape, "table", None) is not None:
                rows = _table_rows([[cell.text for cell in row.cells] for row in shape.table.rows])
                if rows:
                    tables.append({"rows": rows})
                    layout.append({"type": "table", "rows": rows})
                    rendered = _render_rows(rows)
                    if rendered:
                        texts.append(rendered)
            elif getattr(shape, "has_text_frame", False) and shape.text_frame is not None:
                text = shape.text_frame.text.strip()
                if text:
                    texts.append(text)
                    layout.append(
                        {
                            "type": "text",
                            "shape_type": str(getattr(shape, "shape_type", "")),
                            "text": text,
                        }
                    )
        page_text = "\n".join(texts).strip()
        pages.append(
            PageData(
                page_number=index,
                text=page_text,
                method="presentation",
                confidence=1.0,
                layout=layout,
                tables=tables,
                language=detect_language(page_text),
                metadata={"slide": index},
            )
        )
    return pages


def _extract_xlsx(data: bytes, options: dict) -> list[PageData]:
    import openpyxl

    workbook = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=False)
    pages: list[PageData] = []
    try:
        for index, sheet in enumerate(workbook.worksheets, start=1):
            rows: list[list[str]] = []
            text_lines: list[str] = []
            for row_index, row in enumerate(sheet.iter_rows(values_only=True)):
                if row_index >= MAX_SHEET_ROWS:
                    break
                values = [
                    "" if value is None else str(value).strip() for value in row[:MAX_COLUMNS]
                ]
                while values and not values[-1]:
                    values.pop()
                if not any(values):
                    continue
                if len(rows) < MAX_TABLE_ROWS:
                    rows.append(values)
                text_lines.append("\t".join(values))
            text = "\n".join(text_lines).strip()
            tables = [{"rows": rows, "sheet": sheet.title}] if rows else []
            pages.append(
                PageData(
                    page_number=index,
                    text=text,
                    method="spreadsheet",
                    confidence=1.0,
                    layout=[{"type": "sheet", "title": sheet.title}],
                    tables=tables,
                    language=detect_language(text),
                    metadata={"sheet": sheet.title, "rows": len(text_lines)},
                )
            )
    finally:
        workbook.close()
    return pages


def _extract_csv(data: bytes, options: dict):
    text = _decode_text(data)
    delimiter = "\t" if str(options.get("_extension") or "") == ".tsv" else ","
    try:
        parsed = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    except csv.Error:
        parsed = []
    rows = _table_rows(parsed)
    rendered = _render_rows(rows)
    final_text = rendered or _normalize(text)
    return [
        PageData(
            page_number=1,
            text=final_text,
            method="spreadsheet",
            confidence=1.0,
            layout=[{"type": "csv", "rows": len(rows)}],
            tables=[{"rows": rows}] if rows else [],
            language=detect_language(final_text),
            metadata={"rows": len(rows)},
        )
    ]


def _extract_text(data: bytes, options: dict, *, page_number: int = 1) -> list[PageData]:
    raw_text = _decode_text(data).replace("\r\n", "\n").replace("\r", "\n")
    text = raw_text.strip("\n") if options.get("_extension") != ".py" else raw_text.rstrip()
    return [
        PageData(
            page_number=page_number,
            text=text,
            method="text",
            confidence=1.0,
            layout=[],
            tables=[],
            language=detect_language(text),
            metadata={"characters": len(text), "lines": len(text.splitlines())},
        )
    ]


def _extract_image(data: bytes, options: dict, *, filename: str = "") -> list[PageData]:
    from PIL import Image, ImageOps

    try:
        image = Image.open(io.BytesIO(data))
        image = ImageOps.exif_transpose(image)
        if image.mode not in {"RGB", "L"}:
            image = image.convert("RGB")
        width, height = image.size
        if width < 1000:
            scale = min(2.5, 1000 / max(1, width))
            image = image.resize((max(1, int(width * scale)), max(1, int(height * scale))))
        metadata = {"width": width, "height": height}
        try:
            result = ocr_image(image, languages=options.get("ocr_languages"), psm=6)
            text = result.text.strip()
            confidence = result.confidence if text else 0.0
            reasons = _vision_reasons(
                text=text,
                confidence=confidence,
                method="ocr",
                options=options,
                is_visual=True,
            )
            return [
                PageData(
                    page_number=1,
                    text=text,
                    method="ocr",
                    confidence=confidence,
                    layout=result.lines,
                    language=result.language,
                    metadata=metadata,
                    vision_reasons=reasons,
                )
            ]
        except OCRUnavailable as exc:
            metadata["ocr_error"] = str(exc)
            reasons = _vision_reasons(
                text="",
                confidence=0.0,
                method="ocr",
                options=options,
                is_visual=True,
            )
            return [
                PageData(
                    page_number=1,
                    text="",
                    method="ocr",
                    confidence=0.0,
                    layout=[],
                    language="unknown",
                    metadata=metadata,
                    vision_reasons=reasons,
                )
            ]
    except Exception as exc:
        raise ValueError(f"The image could not be processed: {exc}") from exc


def extract_document(
    data: bytes,
    kind: str,
    *,
    options: dict | None = None,
    store_image=None,
    filename: str = "",
    progress=None,
) -> list[PageData]:
    options = dict(options or {})
    extension = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    options.setdefault("_extension", extension)
    if progress:
        progress("extract", f"Extracting {kind} content")
    if kind == FileKind.PDF:
        return extract_pdf(data, options=options, store_image=store_image, progress=progress)
    if kind == FileKind.DOCX:
        return _extract_docx(data, options)
    if kind == FileKind.PPTX:
        return _extract_pptx(data, options)
    if kind == FileKind.XLSX:
        return _extract_xlsx(data, options)
    if kind == FileKind.CSV:
        return _extract_csv(data, options)
    if kind in {FileKind.TEXT, FileKind.CODE, FileKind.HTML}:
        return _extract_text(data, options)
    if kind == FileKind.IMAGE:
        return _extract_image(data, options, filename=filename)
    raise ValueError(f"Unsupported document kind: {kind}")
