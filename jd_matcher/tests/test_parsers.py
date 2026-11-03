"""
test_parsers.py — Unit tests for document ingestion in src/parsers.py.
"""

import pytest
import fitz
from docx import Document
from src.parsers import (
    validate_file,
    parse_pdf,
    parse_docx,
    parse_text_file,
    extract_document_text
)


def test_validate_file_not_found():
    with pytest.raises(FileNotFoundError):
        validate_file("non_existent_file.pdf")


def test_validate_file_unsupported_format(tmp_path):
    bad_file = tmp_path / "test.csv"
    bad_file.write_text("data,1,2", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported file format"):
        validate_file(str(bad_file))


def test_validate_empty_file(tmp_path):
    empty_file = tmp_path / "empty.pdf"
    empty_file.write_bytes(b"")
    with pytest.raises(ValueError, match="File is empty"):
        validate_file(str(empty_file))


def test_parse_pdf_valid(tmp_path):
    pdf_file = tmp_path / "resume.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), "Python AI Trainee Resume\nSkills: Pandas, PyMuPDF", fontsize=11)
    doc.save(str(pdf_file))
    doc.close()

    text = parse_pdf(str(pdf_file))
    assert "Python AI Trainee Resume" in text
    assert "Pandas" in text


def test_parse_docx_valid(tmp_path):
    docx_file = tmp_path / "resume.docx"
    doc = Document()
    doc.add_heading("Jane Candidate", level=0)
    doc.add_paragraph("Skills: Python, FastAPI, Docker")
    table = doc.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "B.Tech"
    table.cell(0, 1).text = "Computer Science"
    doc.save(str(docx_file))

    text = parse_docx(str(docx_file))
    assert "Jane Candidate" in text
    assert "FastAPI" in text
    assert "B.Tech | Computer Science" in text


def test_parse_text_file_valid(tmp_path):
    txt_file = tmp_path / "jd.txt"
    txt_file.write_text("Job Title: Python AI Trainee", encoding="utf-8")
    text = parse_text_file(str(txt_file))
    assert "Python AI Trainee" in text


def test_extract_document_text_dispatcher(tmp_path):
    txt_file = tmp_path / "sample.txt"
    txt_file.write_text("Sample Job Description Text", encoding="utf-8")
    extracted = extract_document_text(str(txt_file))
    assert "Sample Job Description Text" in extracted
