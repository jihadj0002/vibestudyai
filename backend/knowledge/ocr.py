"""Tesseract OCR wrapper with per-page/per-line confidence and language support."""

from __future__ import annotations

import io
import shutil
import subprocess
from dataclasses import dataclass, field

from django.conf import settings


class OCRUnavailable(Exception):
    pass


@dataclass
class OCRResult:
    text: str
    confidence: float
    language: str
    lines: list[dict] = field(default_factory=list)
    words: list[dict] = field(default_factory=list)
    available_languages: list[str] = field(default_factory=list)


def _tesseract_cmd() -> str:
    configured = str(getattr(settings, "TESSERACT_CMD", "") or "tesseract")
    if "/" in configured:
        return configured
    return shutil.which(configured) or configured


def _tessdata_dir() -> str:
    return str(getattr(settings, "TESSERACT_DATA_DIR", "") or "")


def _base_config() -> str:
    data_dir = _tessdata_dir()
    return f'--tessdata-dir "{data_dir}"' if data_dir else ""


def available_languages() -> list[str]:
    cmd = [_tesseract_cmd()]
    config = _base_config()
    if config:
        cmd.extend(["--tessdata-dir", _tessdata_dir()])
    cmd.append("--list-langs")
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise OCRUnavailable("Tesseract is not installed or cannot be executed.") from exc
    if proc.returncode != 0:
        raise OCRUnavailable(proc.stderr.strip() or "Tesseract could not list languages.")
    languages: list[str] = []
    for line in proc.stdout.splitlines():
        value = line.strip()
        if not value or value.startswith("List of available languages"):
            continue
        languages.append(value)
    if not languages:
        raise OCRUnavailable("Tesseract has no language data installed.")
    return languages


def resolve_languages(requested: str | None = None) -> tuple[str, list[str]]:
    available = available_languages()
    wanted = [
        item
        for item in str(requested or getattr(settings, "OCR_LANGUAGES", "eng+ben")).split("+")
        if item
    ]
    chosen = [item for item in wanted if item in available]
    if not chosen:
        raise OCRUnavailable(
            f"None of the requested OCR languages ({'+'.join(wanted)}) are installed "
            f"(available: {', '.join(available)})."
        )
    return "+".join(chosen), available


def detect_language(text: str) -> str:
    letters = [char for char in text if char.isalpha()]
    if not letters:
        return "unknown"
    bengali = sum(1 for char in letters if "\u0980" <= char <= "\u09ff")
    if bengali / len(letters) >= 0.15:
        return "bn"
    return "en"


def _line_key(word: dict) -> tuple[int, int, int]:
    return (
        int(word.get("block_num") or 0),
        int(word.get("par_num") or 0),
        int(word.get("line_num") or 0),
    )


def ocr_image(image, *, languages: str | None = None, psm: int | None = None) -> OCRResult:
    import pytesseract
    from pytesseract import Output

    lang, available = resolve_languages(languages)
    cmd = _tesseract_cmd()
    if "/" in cmd and not __import__("pathlib").Path(cmd).exists():
        raise OCRUnavailable(f"Tesseract binary not found at {cmd}.")
    pytesseract.pytesseract.tesseract_cmd = cmd
    config_parts = []
    base = _base_config()
    if base:
        config_parts.append(base)
    if psm is not None:
        config_parts.append(f"--psm {int(psm)}")
    config = " ".join(config_parts)

    if isinstance(image, (bytes, bytearray)):
        from PIL import Image

        image = Image.open(io.BytesIO(bytes(image)))
    try:
        data = pytesseract.image_to_data(
            image,
            lang=lang,
            config=config,
            output_type=Output.DICT,
        )
    except pytesseract.TesseractNotFoundError as exc:
        raise OCRUnavailable("Tesseract is not installed.") from exc
    except pytesseract.TesseractError as exc:
        raise OCRUnavailable(f"Tesseract failed: {exc}") from exc

    words: list[dict] = []
    line_order: list[tuple[int, int, int]] = []
    line_words: dict[tuple[int, int, int], list[dict]] = {}
    for index, raw_text in enumerate(data.get("text", [])):
        text = str(raw_text or "").strip()
        if not text:
            continue
        try:
            conf = float(data["conf"][index])
        except (KeyError, IndexError, TypeError, ValueError):
            conf = -1.0
        try:
            left = int(float(data["left"][index]))
            top = int(float(data["top"][index]))
            width = int(float(data["width"][index]))
            height = int(float(data["height"][index]))
        except (KeyError, IndexError, TypeError, ValueError):
            left = top = width = height = 0
        word = {
            "text": text,
            "confidence": max(0.0, min(1.0, conf / 100.0)) if conf >= 0 else 0.0,
            "left": left,
            "top": top,
            "width": width,
            "height": height,
            "block_num": int(data.get("block_num", [0] * (index + 1))[index] or 0),
            "par_num": int(data.get("par_num", [0] * (index + 1))[index] or 0),
            "line_num": int(data.get("line_num", [0] * (index + 1))[index] or 0),
        }
        words.append(word)
        key = _line_key(word)
        if key not in line_words:
            line_words[key] = []
            line_order.append(key)
        line_words[key].append(word)

    lines: list[dict] = []
    text_lines: list[str] = []
    weighted_sum = 0.0
    weight_total = 0
    for key in line_order:
        group = line_words[key]
        line_text = " ".join(item["text"] for item in group)
        if not line_text.strip():
            continue
        confidences = [item["confidence"] for item in group]
        line_conf = sum(confidences) / len(confidences) if confidences else 0.0
        left = min(item["left"] for item in group)
        top = min(item["top"] for item in group)
        right = max(item["left"] + item["width"] for item in group)
        bottom = max(item["top"] + item["height"] for item in group)
        lines.append(
            {
                "type": "ocr_line",
                "text": line_text,
                "confidence": round(line_conf, 4),
                "bbox": [left, top, right, bottom],
            }
        )
        text_lines.append(line_text)
        for item in group:
            weight = max(1, len(item["text"]))
            weighted_sum += item["confidence"] * weight
            weight_total += weight
    confidence = weighted_sum / weight_total if weight_total else 0.0
    text = "\n".join(text_lines).strip()
    return OCRResult(
        text=text,
        confidence=round(max(0.0, min(1.0, confidence)), 4),
        language=detect_language(text),
        lines=lines,
        words=words,
        available_languages=available,
    )
