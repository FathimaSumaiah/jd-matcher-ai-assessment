"""
test_evaluator.py — Unit tests for evaluation schema and report formatting.
"""

from src.evaluator import (
    EvaluationReport,
    build_evaluation_prompt,
    parse_evaluation_json,
    format_console_report,
    format_markdown_report
)

SAMPLE_REPORT_JSON = """{
  "candidate_name": "Rohan Sharma",
  "overall_match_score": 92,
  "fit_status": "Strong Match",
  "category_scores": {
    "core_skills": {
      "score": 95,
      "weight": "30%",
      "justification": "Proficient in Python, Pandas, and PyMuPDF."
    },
    "projects_and_assignments": {
      "score": 90,
      "weight": "25%",
      "justification": "Built end-to-end RAG pipeline."
    },
    "experience_internships": {
      "score": 85,
      "weight": "15%",
      "justification": "Relevant backend engineering internship."
    },
    "academic_qualification": {
      "score": 95,
      "weight": "15%",
      "justification": "B.Tech CS 2025 batch with strong CGPA."
    },
    "resume_quality": {
      "score": 90,
      "weight": "15%",
      "justification": "Clear formatting with quantifiable impact."
    }
  },
  "key_strengths": [
    "Strong Python and AI tooling",
    "Production-ready RAG projects"
  ],
  "skill_gaps": [
    "No prior deployment on Kubernetes"
  ],
  "hiring_manager_recommendation": "Advance to technical interview."
}"""


def test_parse_evaluation_json():
    report = parse_evaluation_json(SAMPLE_REPORT_JSON)
    assert isinstance(report, EvaluationReport)
    assert report.candidate_name == "Rohan Sharma"
    assert report.overall_match_score == 92
    assert report.fit_status == "Strong Match"
    assert report.category_scores.core_skills.score == 95


def test_build_evaluation_prompt():
    messages = build_evaluation_prompt("Resume content", "Job Description content")
    assert len(messages) == 2
    assert messages[0]["role"] == "system"
    assert "Core Skills Match (30% weight)" in messages[0]["content"]
    assert "Resume content" in messages[1]["content"]


def test_format_console_report():
    report = parse_evaluation_json(SAMPLE_REPORT_JSON)
    console_text = format_console_report(report)
    assert "CANDIDATE EVALUATION REPORT (ASSIGN-AI-01)" in console_text
    assert "Rohan Sharma" in console_text
    assert "92/100" in console_text


def test_format_markdown_report():
    report = parse_evaluation_json(SAMPLE_REPORT_JSON)
    md_text = format_markdown_report(report)
    assert "# Evaluation Report: Rohan Sharma" in md_text
    assert "**Fit Status:** **Strong Match**" in md_text
    assert "| **Core Skills Match** |" in md_text
