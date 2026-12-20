from __future__ import annotations

import re
from io import BytesIO
from pathlib import PurePath

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
PREVIEW_LIMIT = 4000

ACCEPTED_EXTENSIONS: dict[str, str] = {
    ".txt": "text/plain",
    ".md": "text/markdown",
    ".csv": "text/csv",
    ".json": "application/json",
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


def accepted_extensions_label() -> str:
    return ", ".join(sorted(ACCEPTED_EXTENSIONS))


def classify_kind(filename: str, extension: str) -> str:
    stem = re.sub(r"[^a-z0-9]+", " ", PurePath(filename).stem.lower()).strip()
    if re.search(r"\b(resume|curriculum vitae|cv)\b", stem):
        return "resume"
    if extension in {".pdf", ".docx"}:
        return "document"
    if extension in {".csv", ".json"}:
        return "dataset"
    if extension in {".txt", ".md"}:
        return "note"
    return "document"


def _decode_text(data: bytes) -> str:
    return data.decode("utf-8", errors="replace").lstrip("\ufeff")


def _extract_pdf(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(BytesIO(data))
    pages = [(page.extract_text() or "").strip() for page in reader.pages]
    return "\n\n".join(page for page in pages if page)


def _extract_docx(data: bytes) -> str:
    from docx import Document

    document = Document(BytesIO(data))
    parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)


def extract_text(data: bytes, extension: str) -> str:
    if extension == ".pdf":
        text = _extract_pdf(data)
    elif extension == ".docx":
        text = _extract_docx(data)
    else:
        text = _decode_text(data)

    return text.replace("\r\n", "\n").replace("\r", "\n").strip()


def build_preview(text: str) -> tuple[str, int]:
    return text[:PREVIEW_LIMIT], len(text)


def default_name(filename: str) -> str:
    stem = PurePath(filename).stem
    cleaned = re.sub(r"[_\s]+", " ", stem).strip()
    return cleaned or filename
