"""
preprocessor.py — Text cleaning, token optimization, and semantic pre-filtering.

Implements token economics:
- Strips repetitive noise, form feeds, unreadable unicode artifacts.
- Compresses consecutive blank lines and redundant whitespaces.
- Computes preliminary keyword overlap before invoking LLM.
"""

import re
from typing import Set, Tuple


def clean_text(raw_text: str) -> str:
    """
    Clean extracted text to minimize LLM token usage while preserving semantic structure.

    Operations performed:
    1. Removes non-printable / unreadable ASCII control characters.
    2. Replaces multiple consecutive spaces and tabs with single spaces.
    3. Collapses more than two consecutive newlines into double newlines.
    4. Strips leading and trailing whitespaces on each line.

    Args:
        raw_text (str): Raw text extracted from document.

    Returns:
        str: Token-efficient cleaned text.
    """
    if not raw_text:
        return ""

    # Replace carriage returns
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")

    # Remove non-printable control characters (except newline and tab)
    text = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F]", " ", text)

    # Clean per-line trailing and redundant spaces
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]

    # Eliminate consecutive empty lines
    cleaned_lines = []
    previous_empty = False
    for line in lines:
        if line:
            cleaned_lines.append(line)
            previous_empty = False
        elif not previous_empty:
            cleaned_lines.append("")
            previous_empty = True

    return "\n".join(cleaned_lines).strip()


def extract_keywords(text: str) -> Set[str]:
    """
    Extract meaningful alphanumeric keywords from text for preliminary matching.

    Args:
        text (str): Source text.

    Returns:
        Set[str]: Unique lowercase keywords (length >= 3).
    """
    tokens = re.findall(r"\b[A-Za-z0-9+#.-]{3,}\b", text.lower())
    # Exclude common stop words
    stop_words = {
        "and", "the", "for", "with", "that", "this", "from", "have",
        "will", "your", "our", "are", "you", "all", "using", "work"
    }
    return {token for token in tokens if token not in stop_words}


def compute_preliminary_overlap(resume_text: str, jd_text: str) -> Tuple[float, Set[str]]:
    """
    Compute keyword overlap percentage between resume and job description.
    Provides an initial baseline signal prior to LLM evaluation.

    Args:
        resume_text (str): Cleaned resume text.
        jd_text (str): Cleaned job description text.

    Returns:
        Tuple[float, Set[str]]: (overlap_ratio 0.0 to 100.0, common_keywords)
    """
    resume_kw = extract_keywords(resume_text)
    jd_kw = extract_keywords(jd_text)

    if not jd_kw:
        return 0.0, set()

    intersection = resume_kw.intersection(jd_kw)
    overlap_ratio = (len(intersection) / len(jd_kw)) * 100.0
    return round(overlap_ratio, 2), intersection
