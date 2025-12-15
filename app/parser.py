from pathlib import Path

import fitz  # PyMuPDF
import docx


class UnsupportedFile(Exception):
    pass


def extract_text(file_path: str) -> str:
    """Return extracted text based on file extension."""
    suffix = Path(file_path).suffix.lower()
    if suffix == ".pdf":
        return _extract_pdf(file_path)
    if suffix == ".docx":
        return _extract_docx(file_path)
    if suffix == ".txt":
        return _extract_txt(file_path)
    raise UnsupportedFile(f"Unsupported file extension: {suffix}")


def _extract_pdf(path: str) -> str:
    doc = fitz.open(path)
    parts = [page.get_text() for page in doc]
    doc.close()
    return "\n".join(parts)


def _extract_docx(path: str) -> str:
    document = docx.Document(path)
    return "\n".join(p.text for p in document.paragraphs)


def _extract_txt(path: str) -> str:
    return Path(path).read_text(encoding="utf-8", errors="ignore")

