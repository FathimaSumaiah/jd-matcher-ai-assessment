"""
app.py — FastAPI Web Application for JD Matcher.

Provides:
- GET  /             : Web dashboard interface
- GET  /api/health   : Checks API key and server status
- POST /api/evaluate : Evaluates uploaded resume against job description
"""

import os
import shutil
import tempfile
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from src.config import OPENROUTER_API_KEY
from src.parsers import extract_document_text
from src.preprocessor import clean_text, compute_preliminary_overlap
from src.evaluator import (
    build_evaluation_prompt,
    parse_evaluation_json,
    format_console_report,
    format_markdown_report
)
from src.openrouter_client import call_llm_with_retry


app = FastAPI(title="JD Matcher Web API", version="1.0.0")

STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def _extract_uploaded_file_text(file: UploadFile) -> str:
    """Helper to extract text from an uploaded resume/JD file."""
    filename = file.filename or "unknown"
    _, ext = os.path.splitext(filename)
    ext = ext.lower()

    if ext not in {".pdf", ".docx", ".txt"}:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format: '{ext}'. Allowed: .pdf, .docx, .txt"
        )

    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        raw_text = extract_document_text(tmp_path)
        return clean_text(raw_text)
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


@app.get("/", response_class=HTMLResponse)
async def serve_home():
    """Serve the single-page application dashboard."""
    index_path = os.path.join(STATIC_DIR, "index.html")
    if not os.path.exists(index_path):
        return HTMLResponse("<h1>Frontend not found in static/index.html</h1>", status_code=404)
    with open(index_path, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@app.get("/api/health")
async def health_check():
    """Check if the backend and configuration are ready."""
    configured = bool(OPENROUTER_API_KEY and OPENROUTER_API_KEY != "your_api_key_here")
    return {
        "status": "ready" if configured else "needs_api_key",
        "api_key_configured": configured
    }


@app.post("/api/evaluate")
async def evaluate_match(
    resume: UploadFile = File(...),
    jd_text: Optional[str] = Form(None),
    jd_file: Optional[UploadFile] = File(None)
):
    """
    Evaluate uploaded resume against the job description.
    """
    if not OPENROUTER_API_KEY or OPENROUTER_API_KEY == "your_api_key_here":
        raise HTTPException(
            status_code=400,
            detail="OPENROUTER_API_KEY is not configured in .env. Please add a valid key."
        )

    try:
        cleaned_resume = _extract_uploaded_file_text(resume)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to process resume: {exc}")

    cleaned_jd = ""
    if jd_file and jd_file.filename:
        try:
            cleaned_jd = _extract_uploaded_file_text(jd_file)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"Failed to process JD file: {exc}")
    elif jd_text:
        cleaned_jd = clean_text(jd_text)

    if not cleaned_jd or len(cleaned_jd) < 50:
        raise HTTPException(
            status_code=400,
            detail="Job description is too short (minimum 50 characters required)."
        )

    try:
        overlap_score, terms = compute_preliminary_overlap(cleaned_resume, cleaned_jd)
        messages = build_evaluation_prompt(cleaned_resume, cleaned_jd)
        raw_llm_json = call_llm_with_retry(messages)
        report = parse_evaluation_json(raw_llm_json)

        return {
            "success": True,
            "data": report.model_dump(),
            "overlap_score": overlap_score,
            "matching_terms_count": len(terms),
            "formatted_console": format_console_report(report),
            "formatted_markdown": format_markdown_report(report)
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"AI Evaluation error: {exc}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)
