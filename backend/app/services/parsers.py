import csv
import io
import json
import re
from pathlib import Path

import fitz
import pandas as pd
import pytesseract
from PIL import Image
from docx import Document as WordDocument
from pptx import Presentation

from app.config import get_settings


SUPPORTED_EXTENSIONS = {"pdf", "docx", "pptx", "xlsx", "csv", "txt", "md", "markdown", "json", "png", "jpg", "jpeg", "tif", "tiff", "bmp", "webp"}


def _ocr_image(image: Image.Image) -> str:
    command = get_settings().TESSERACT_CMD
    if command:
        pytesseract.pytesseract.tesseract_cmd = command
    return pytesseract.image_to_string(image)


def extract_text(filename: str, content: bytes) -> tuple[str, int]:
    """Extract readable text from supported office, text, image, and PDF files."""
    extension = Path(filename).suffix.lower().lstrip(".")
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: .{extension or 'unknown'}")

    if extension == "pdf":
        pdf = fitz.open(stream=content, filetype="pdf")
        pages = []
        for page in pdf:
            text = page.get_text("text").strip()
            if len(text) < 20:
                pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                text = _ocr_image(Image.open(io.BytesIO(pixmap.tobytes("png")))).strip()
            pages.append(text)
        return "\n\n".join(f"[Page {i + 1}]\n{value}" for i, value in enumerate(pages) if value), len(pdf)

    if extension == "docx":
        doc = WordDocument(io.BytesIO(content))
        blocks = [paragraph.text for paragraph in doc.paragraphs if paragraph.text.strip()]
        for table in doc.tables:
            blocks.extend(" | ".join(cell.text.strip() for cell in row.cells) for row in table.rows)
        return "\n".join(blocks), 1

    if extension == "pptx":
        presentation = Presentation(io.BytesIO(content))
        slides = []
        for index, slide in enumerate(presentation.slides, start=1):
            lines = [shape.text for shape in slide.shapes if getattr(shape, "has_text_frame", False) and shape.text.strip()]
            slides.append(f"[Page {index}]\n" + "\n".join(lines))
        return "\n\n".join(slides), len(presentation.slides)

    if extension in {"xlsx"}:
        workbook = pd.ExcelFile(io.BytesIO(content))
        pieces = [f"[Sheet: {sheet}]\n{workbook.parse(sheet).fillna('').to_csv(index=False)}" for sheet in workbook.sheet_names]
        return "\n\n".join(pieces), len(workbook.sheet_names)

    if extension == "csv":
        text = content.decode("utf-8-sig", errors="replace")
        rows = list(csv.reader(io.StringIO(text)))
        return "\n".join(" | ".join(row) for row in rows), 1

    if extension in {"png", "jpg", "jpeg", "tif", "tiff", "bmp", "webp"}:
        return _ocr_image(Image.open(io.BytesIO(content))), 1

    text = content.decode("utf-8-sig", errors="replace")
    if extension == "json":
        try:
            text = json.dumps(json.loads(text), indent=2, ensure_ascii=False)
        except json.JSONDecodeError:
            pass
    return re.sub(r"\r\n?", "\n", text), 1
