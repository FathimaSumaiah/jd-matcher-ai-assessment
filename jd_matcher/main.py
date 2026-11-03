"""
main.py — CLI entry point for the JD Matcher Evaluation Pipeline.

Usage examples:
    python main.py --resume sample_resumes/candidate1_strong.pdf
    python main.py --resume sample_resumes/candidate2_weak.docx --jd jd.txt
    python main.py (interactive prompt mode)
"""

import argparse
import json
import os
import sys

from src.config import validate_config
from src.parsers import extract_document_text, validate_file
from src.preprocessor import clean_text, compute_preliminary_overlap
from src.openrouter_client import call_llm_with_retry
from src.evaluator import (
    build_evaluation_prompt,
    parse_evaluation_json,
    format_console_report,
    format_markdown_report
)


def _save_reports(report, prefix: str) -> None:
    """Helper to save structured JSON and Markdown files."""
    json_filename = f"{prefix}.json"
    md_filename = f"{prefix}.md"

    with open(json_filename, "w", encoding="utf-8") as json_file:
        json.dump(report.model_dump(), json_file, indent=2)
    print(f"-> Saved structured JSON: {os.path.abspath(json_filename)}")

    with open(md_filename, "w", encoding="utf-8") as md_file:
        md_file.write(format_markdown_report(report))
    print(f"-> Saved Markdown report: {os.path.abspath(md_filename)}")


def run_pipeline(
    resume_path: str,
    jd_path: str = "jd.txt",
    output_prefix: str = "evaluation_report"
) -> int:
    """
    Execute end-to-end evaluation pipeline for a candidate resume against benchmark JD.

    Args:
        resume_path (str): File path to candidate resume (.pdf or .docx).
        jd_path (str): File path to job description (default: 'jd.txt').
        output_prefix (str): File prefix for saved reports (default: 'evaluation_report').

    Returns:
        int: Exit status code (0 for success, 1 for error).
    """
    try:
        validate_config()

        print(f"\n[1/5] Ingesting Job Description: {jd_path}...")
        cleaned_jd = clean_text(extract_document_text(jd_path))

        print(f"[2/5] Ingesting Resume: {resume_path}...")
        cleaned_resume = clean_text(extract_document_text(resume_path))

        overlap_score, terms = compute_preliminary_overlap(cleaned_resume, cleaned_jd)
        print(
            f"[3/5] Pre-optimization complete. "
            f"Lexical overlap: {overlap_score}% ({len(terms)} terms)."
        )

        print("[4/5] Calling OpenRouter LLM for human-grade evaluation...")
        prompt_messages = build_evaluation_prompt(cleaned_resume, cleaned_jd)
        raw_llm_json = call_llm_with_retry(prompt_messages)

        print("[5/5] Validating output against Pydantic schema...")
        report = parse_evaluation_json(raw_llm_json)

        print("\n" + format_console_report(report) + "\n")
        _save_reports(report, output_prefix)
        return 0

    except KeyboardInterrupt:
        sys.stderr.write("\nEvaluation canceled by user.\n")
        return 130
    except (ValueError, RuntimeError, FileNotFoundError) as err:
        sys.stderr.write(f"\n[ERROR] Pipeline failed: {err}\n")
        return 1


def parse_arguments() -> argparse.Namespace:
    """Parse CLI command line arguments."""
    parser = argparse.ArgumentParser(
        description="JD Matcher: AI-Powered Candidate Evaluation Pipeline (ASSIGN-AI-01)"
    )
    parser.add_argument(
        "--resume",
        type=str,
        default=None,
        help="Path to candidate resume file (.pdf or .docx)"
    )
    parser.add_argument(
        "--jd",
        type=str,
        default="jd.txt",
        help="Path to benchmark Job Description file (default: jd.txt)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="evaluation_report",
        help="Output report prefix without extension (default: evaluation_report)"
    )
    return parser.parse_args()


def main() -> None:
    """CLI Entry point."""
    args = parse_arguments()
    resume_path = args.resume

    if not resume_path:
        print("=" * 65)
        print("    JD Matcher — Python AI & Data Science Candidate Evaluator")
        print("=" * 65)
        while True:
            prompt_msg = "Enter resume file (.pdf/.docx): "
            candidate_input = input(prompt_msg).strip().strip('"').strip("'")
            if not candidate_input:
                continue
            try:
                resume_path = validate_file(candidate_input)
                break
            except (ValueError, FileNotFoundError) as err:
                print(f"Invalid file: {err}. Please try again.")

    status = run_pipeline(resume_path, args.jd, args.output)
    sys.exit(status)


if __name__ == "__main__":
    main()
