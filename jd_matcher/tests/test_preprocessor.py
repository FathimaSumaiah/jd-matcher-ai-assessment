"""
test_preprocessor.py — Unit tests for token optimization and pre-filtering.
"""

from src.preprocessor import clean_text, extract_keywords, compute_preliminary_overlap


def test_clean_text_removes_noise_and_extra_newlines():
    dirty_text = "Line 1\r\n\r\n\r\n\r\nLine 2   with   extra   spaces\x0c"
    cleaned = clean_text(dirty_text)
    assert "\r" not in cleaned
    assert "\x0c" not in cleaned
    assert "Line 2 with extra spaces" in cleaned
    # Ensure no more than 2 consecutive newlines
    assert "\n\n\n" not in cleaned


def test_extract_keywords():
    sample = "Python developer with FastAPI, Docker, and Pandas experience!"
    keywords = extract_keywords(sample)
    assert "python" in keywords
    assert "fastapi" in keywords
    assert "docker" in keywords
    assert "pandas" in keywords
    assert "and" not in keywords  # stop word removed


def test_compute_preliminary_overlap():
    resume = "Python, FastAPI, Docker, PostgreSQL, Pytest"
    jd = "Seeking Python developer with FastAPI and Docker experience"
    ratio, matching = compute_preliminary_overlap(resume, jd)
    assert ratio >= 50.0
    assert "python" in matching
    assert "fastapi" in matching
