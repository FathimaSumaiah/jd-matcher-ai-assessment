"""
parsers.py — Document ingestion and text extraction utilities.

Extracts text from candidate resumes and job descriptions supporting:
- PDF (.pdf) via PyMuPDF (fitz)
- Word documents (.docx) via python-docx
- Plain text (.txt) files
Gracefully handles tables, multi-column layouts, and unreadable characters.
"""

import os
from typing import Set
from docx import Document
import fitz

SUPPORTED_EXTENSIONS: Set[str] = {".pdf", ".docx", ".txt"}
MAX_FILE_SIZE_BYTES: int = 10 * 1024 * 1024  # 10 MB limit


def validate_file(file_path: str) -> str:
    """
    Validate that the file exists, has a supported extension, and is non-empty.

    Args:
        file_path (str): Path to the target file.

    Returns:
        str: Absolute, normalized path.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If file is empty, too large, or format is unsupported.
    """
    abs_path = os.path.abspath(file_path)

    if not os.path.isfile(abs_path):
        raise FileNotFoundError(f"File not found: {abs_path}")

    _, ext = os.path.splitext(abs_path)
    ext = ext.lower()

    if ext not in SUPPORTED_EXTENSIONS:
        formats = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(
            f"Unsupported file format '{ext}'. Supported formats: {formats}"
        )

    size = os.path.getsize(abs_path)
    if size == 0:
        raise ValueError(f"File is empty (0 bytes): {abs_path}")
    if size > MAX_FILE_SIZE_BYTES:
        raise ValueError(f"File exceeds maximum allowed size of 10MB: {abs_path}")

    return abs_path


def parse_pdf(file_path: str) -> str:
    """
    Extract text content cleanly from a PDF document using PyMuPDF.

    Args:
        file_path (str): Path to the PDF file.

    Returns:
        str: Extracted text.

    Raises:
        ValueError: If PDF cannot be opened or contains no extractable text.
    """
    valid_path = validate_file(file_path)
    try:
        doc = fitz.open(valid_path)
    except Exception as exc:
        raise ValueError(f"Corrupted or invalid PDF file: {exc}") from exc

    pages_text = []
    try:
        for page in doc:
            page_content = page.get_text("text")
            if page_content and page_content.strip():
                pages_text.append(page_content.strip())
    finally:
        doc.close()

    full_text = "\n\n".join(pages_text)
    if not full_text.strip():
        raise ValueError(
            f"PDF file contains no extractable text (may be scanned image): {file_path}"
        )

    return full_text


def parse_docx(file_path: str) -> str:
    """
    Extract text from a Word (.docx) document, including paragraphs and tables.

    Args:
        file_path (str): Path to the DOCX file.

    Returns:
        str: Extracted text.

    Raises:
        ValueError: If DOCX cannot be opened or contains no extractable text.
    """
    valid_path = validate_file(file_path)
    try:
        doc = Document(valid_path)
    except Exception as exc:
        raise ValueError(f"Corrupted or invalid DOCX file: {exc}") from exc

    parts = []

    # Extract regular paragraphs
    for para in doc.paragraphs:
        cleaned = para.text.strip()
        if cleaned:
            parts.append(cleaned)

    # Extract tables (common in resume layouts)
    for table in doc.tables:
        for row in table.rows:
            cells_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells_text:
                parts.append(" | ".join(cells_text))

    full_text = "\n".join(parts)
    if not full_text.strip():
        raise ValueError(
            f"DOCX document contains no extractable text: {file_path}"
        )

    return full_text


def parse_text_file(file_path: str) -> str:
    """
    Read plain text file with UTF-8 and fallback encoding.

    Args:
        file_path (str): Path to the text file.

    Returns:
        str: File content.
    """
    valid_path = validate_file(file_path)
    try:
        with open(valid_path, "r", encoding="utf-8") as file:
            return file.read()
    except UnicodeDecodeError:
        with open(valid_path, "r", encoding="latin-1", errors="replace") as file:
            return file.read()


def extract_document_text(file_path: str) -> str:
    """
    Unified entry point to extract text from PDF, DOCX, or TXT file.

    Args:
        file_path (str): Path to document.

    Returns:
        str: Extracted text content.
    """
    valid_path = validate_file(file_path)
    _, ext = os.path.splitext(valid_path)
    ext = ext.lower()

    if ext == ".pdf":
        return parse_pdf(valid_path)
    if ext == ".docx":
        return parse_docx(valid_path)
    return parse_text_file(valid_path)
