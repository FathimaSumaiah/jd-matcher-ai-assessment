"""
evaluator.py — Evaluation schema, scoring logic, and report formatting.

Implements the official 5-dimension rubric (ASSIGN-AI-01):
1. Core Skills Match (30%)
2. Projects & Practical Implementation (25%)
3. Experience & Internships (15%)
4. Academic Background & Foundations (15%)
5. Resume Structure & Quality (15%)
Total = 100%

Enforces strict Pydantic JSON schema validation and produces formatted
console output, JSON reports, and Markdown reports.
"""

import json
from typing import Dict, List, Literal
from pydantic import BaseModel, Field


class CategoryScoreItem(BaseModel):
    """Individual dimension evaluation item with score, weight, and justification."""
    score: int = Field(..., ge=0, le=100, description="Score 0-100")
    weight: str = Field(..., description="Weight percentage string, e.g., '30%'")
    justification: str = Field(..., description="Objective reasoning based strictly on facts")


class CategoryScores(BaseModel):
    """The 5 evaluation dimensions prescribed by the technical assessment."""
    core_skills: CategoryScoreItem = Field(
        ...,
        description="Core Skills Match (Weight: 30%)"
    )
    projects_and_assignments: CategoryScoreItem = Field(
        ...,
        description="Projects & Practical Implementation (Weight: 25%)"
    )
    experience_internships: CategoryScoreItem = Field(
        ...,
        description="Experience & Internships (Weight: 15%)"
    )
    academic_qualification: CategoryScoreItem = Field(
        ...,
        description="Academic Background & Foundations (Weight: 15%)"
    )
    resume_quality: CategoryScoreItem = Field(
        ...,
        description="Resume Structure & Quality (Weight: 15%)"
    )


class EvaluationReport(BaseModel):
    """
    Standard output format conforming to Section 3.4 of the Technical Assessment.
    """
    candidate_name: str = Field(default="Candidate", description="Extracted Candidate Name")
    overall_match_score: int = Field(..., ge=0, le=100, description="Weighted total score 0-100")
    fit_status: Literal["Strong Match", "Moderate Match", "Weak Match"] = Field(
        ...,
        description="Fit level classification"
    )
    category_scores: CategoryScores = Field(
        ...,
        description="Detailed scores across all 5 evaluation dimensions"
    )
    key_strengths: List[str] = Field(
        default_factory=list,
        description="Demonstrated candidate strengths relevant to the role"
    )
    skill_gaps: List[str] = Field(
        default_factory=list,
        description="Missing skills or experience gaps relative to the benchmark JD"
    )
    hiring_manager_recommendation: str = Field(
        ...,
        description="Actionable recruitment next steps"
    )


def build_evaluation_prompt(resume_text: str, jd_text: str) -> List[Dict[str, str]]:
    """
    Construct system and user messages enforcing the 5-dimension rubric and schema.

    Args:
        resume_text (str): Preprocessed resume text.
        jd_text (str): Cleaned benchmark job description text.

    Returns:
        List[Dict[str, str]]: Prompt messages for chat completions API.
    """
    system_prompt = (
        "You are an expert technical recruiter and AI engineering hiring manager.\n"
        "Your task is to objectively evaluate a candidate's resume against a benchmark JD.\n\n"
        "STRICT EVALUATION RULES:\n"
        "1. STRICT FACTUALITY: Do not hallucinate qualifications not explicitly present.\n"
        "2. SCORING DIMENSIONS & EXACT WEIGHTS (Total = 100%):\n"
        "   - Core Skills Match (30% weight): Python 3.10+, Pandas, NumPy, Regex, PyMuPDF, APIs.\n"
        "   - Projects & Implementation (25% weight): Complexity of end-to-end projects.\n"
        "   - Experience & Internships (15% weight): Industry exposure, backend/API development.\n"
        "   - Academic Background (15% weight): CS/AI/Data Science degree, batch 2024-2026.\n"
        "   - Resume Quality (15% weight): Hierarchy, quantifiable impact metrics, no buzzwords.\n"
        "3. OVERALL SCORE CALCULATION:\n"
        "   overall_match_score = round((skills*0.30)+(projects*0.25)+(exp*0.15)+"
        "(acad*0.15)+(quality*0.15))\n"
        "4. FIT STATUS:\n"
        "   - 80-100: 'Strong Match'\n"
        "   - 60-79: 'Moderate Match'\n"
        "   - 0-59: 'Weak Match'\n"
        "5. OUTPUT FORMAT:\n"
        "   Return ONLY a valid JSON object matching the requested schema. No commentary."
    )

    schema_json = json.dumps(EvaluationReport.model_json_schema(), indent=2)

    user_prompt = (
        f"--- BENCHMARK JOB DESCRIPTION ---\n{jd_text}\n\n"
        f"--- CANDIDATE RESUME ---\n{resume_text}\n\n"
        f"--- REQUIRED JSON SCHEMA ---\n{schema_json}\n\n"
        "Return the raw JSON object now:"
    )

    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ]


def parse_evaluation_json(raw_json: str) -> EvaluationReport:
    """
    Validate and parse raw JSON text into an EvaluationReport instance.

    Args:
        raw_json (str): Sanitized JSON string.

    Returns:
        EvaluationReport: Validated report object.

    Raises:
        ValueError: If JSON syntax or validation fails.
    """
    try:
        data = json.loads(raw_json)
        return EvaluationReport.model_validate(data)
    except json.JSONDecodeError as err:
        raise ValueError(f"Failed to parse JSON response: {err}\nContent:\n{raw_json}") from err


def format_markdown_report(report: EvaluationReport) -> str:
    """
    Generate an evaluation report in GitHub-flavored Markdown.

    Args:
        report (EvaluationReport): Validated report.

    Returns:
        str: Formatted Markdown text.
    """
    cat = report.category_scores
    md = [
        f"# Evaluation Report: {report.candidate_name}",
        "",
        f"**Overall Match Score:** `{report.overall_match_score}/100`  ",
        f"**Fit Status:** **{report.fit_status}**",
        "",
        "## Category Scores Breakdown",
        "",
        "| Evaluation Dimension | Weight | Score | Justification |",
        "| :--- | :---: | :---: | :--- |",
        f"| **Core Skills Match** | {cat.core_skills.weight} | "
        f"{cat.core_skills.score}% | {cat.core_skills.justification} |",
        f"| **Projects & Implementation** | {cat.projects_and_assignments.weight} | "
        f"{cat.projects_and_assignments.score}% | {cat.projects_and_assignments.justification} |",
        f"| **Experience & Internships** | {cat.experience_internships.weight} | "
        f"{cat.experience_internships.score}% | {cat.experience_internships.justification} |",
        f"| **Academic Background** | {cat.academic_qualification.weight} | "
        f"{cat.academic_qualification.score}% | {cat.academic_qualification.justification} |",
        f"| **Resume Structure & Quality** | {cat.resume_quality.weight} | "
        f"{cat.resume_quality.score}% | {cat.resume_quality.justification} |",
        "",
        "## Key Strengths",
        ""
    ]

    if report.key_strengths:
        for strength in report.key_strengths:
            md.append(f"- {strength}")
    else:
        md.append("- None identified for this specific role.")

    md.extend(["", "## Skill Gaps & Areas for Improvement", ""])

    if report.skill_gaps:
        for gap in report.skill_gaps:
            md.append(f"- {gap}")
    else:
        md.append("- No critical skill gaps identified.")

    md.extend([
        "",
        "## Hiring Manager Recommendation",
        "",
        f"> {report.hiring_manager_recommendation}",
        ""
    ])

    return "\n".join(md)


def format_console_report(report: EvaluationReport) -> str:
    """
    Format evaluation report into clean ASCII text for the terminal.

    Args:
        report (EvaluationReport): Validated report.

    Returns:
        str: Terminal-friendly report.
    """
    cat = report.category_scores
    divider = "=" * 70
    sub_div = "-" * 70

    lines = [
        divider,
        "              CANDIDATE EVALUATION REPORT (ASSIGN-AI-01)",
        divider,
        f"Candidate Name:     {report.candidate_name}",
        f"Overall Match:      {report.overall_match_score}/100",
        f"Fit Classification: {report.fit_status}",
        sub_div,
        "DIMENSION BREAKDOWN:",
        f"1. Core Skills ({cat.core_skills.weight}): {cat.core_skills.score}/100\n"
        f"   - {cat.core_skills.justification}",
        f"2. Projects ({cat.projects_and_assignments.weight}): "
        f"{cat.projects_and_assignments.score}/100\n"
        f"   - {cat.projects_and_assignments.justification}",
        f"3. Experience ({cat.experience_internships.weight}): "
        f"{cat.experience_internships.score}/100\n"
        f"   - {cat.experience_internships.justification}",
        f"4. Academics ({cat.academic_qualification.weight}): "
        f"{cat.academic_qualification.score}/100\n"
        f"   - {cat.academic_qualification.justification}",
        f"5. Resume Quality ({cat.resume_quality.weight}): {cat.resume_quality.score}/100\n"
        f"   - {cat.resume_quality.justification}",
        sub_div,
        "KEY STRENGTHS:"
    ]

    if report.key_strengths:
        for s in report.key_strengths:
            lines.append(f"  + {s}")
    else:
        lines.append("  + None identified")

    lines.append("\nSKILL GAPS:")
    if report.skill_gaps:
        for g in report.skill_gaps:
            lines.append(f"  - {g}")
    else:
        lines.append("  - None identified")

    lines.extend([
        f"\nRECOMMENDATION:\n  {report.hiring_manager_recommendation}",
        divider
    ])

    return "\n".join(lines)
