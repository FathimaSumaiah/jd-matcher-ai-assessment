# Technical Assessment: Python AI & Data Science Trainee (ASSIGN-AI-01)

An objective, human-grade candidate resume evaluation pipeline built with **Python 3.10+**, **PyMuPDF**, **python-docx**, **Pydantic v2**, and **OpenRouter LLMs**. Evaluates resumes against the benchmark Job Description across 5 weighted dimensions with strict factuality and token economy optimizations.

---

## 1. Repository Structure

This repository strictly mirrors the expected architecture in Section 7 of the assessment brief:

```text
├── .env.example                <- Example environment variables (OPENROUTER_API_KEY)
├── .gitignore                  <- Ignores .env, .venv, __pycache__, and IDE files
├── README.md                   <- Setup guide, tools used, token usage report, and pylint score
├── requirements.txt            <- Pinned project dependencies (pip freeze)
├── jd.txt                      <- The benchmark job description provided in Section 2
├── sample_resumes/             <- At least 2 sample resumes (1 strong fit, 1 weak fit in PDF/DOCX)
│   ├── candidate1_strong.pdf   <- Strong fit candidate (B.Tech CS 2025, FastAPI, RAG, PyMuPDF)
│   └── candidate2_weak.docx    <- Weak fit candidate (BFA Visual Communication, Graphic Design)
├── src/
│   ├── __init__.py             <- Package initialization
│   ├── config.py               <- Environment & model configurations with fallback strategies
│   ├── parsers.py              <- PDF, DOCX, and TXT text extraction utilities
│   ├── preprocessor.py         <- Text cleaning, token optimization, and semantic lexical overlap
│   ├── openrouter_client.py    <- OpenRouter API integration, exponential retry, and model fallback
│   └── evaluator.py            <- Evaluation schema, 5-dimension scoring logic, and report formatting
├── tests/                      <- Automated unit test suite (pytest)
│   ├── test_parsers.py
│   ├── test_preprocessor.py
│   └── test_evaluator.py
├── main.py                     <- CLI entry point (e.g., python main.py --resume sample_resumes/candidate1_strong.pdf)
└── app.py                      <- Interactive FastAPI Web Dashboard (Bonus Feature)
```

---

## 2. Evaluation Rubric & 5 Scoring Dimensions (Total = 100%)

The candidate evaluation mirrors a technical recruiter and hiring manager's assessment:

| Dimension | Weight | Description |
|---|:---:|---|
| **1. Core Skills Match** | **30%** | Direct overlap of Python 3.10+, Pandas, NumPy, Regex, PyMuPDF, prompt engineering, and REST APIs. |
| **2. Projects & Practical Implementation** | **25%** | Depth, complexity, and end-to-end deployed systems (e.g., RAG, document parsing) vs. boilerplate tutorials. |
| **3. Experience & Internships** | **15%** | Industry exposure, backend/API building, problem solving, or open-source contributions. |
| **4. Academic Background & Foundations** | **15%** | CS/AI/Data Science degree, graduation batch (2024, 2025, 2026), mathematics/algorithm foundations. |
| **5. Resume Structure & Quality** | **15%** | Formatting clarity, quantifiable metrics (e.g. latency, accuracy), concise language, absence of buzzwords. |

**Fit Classifications**:
- **Strong Match**: 80–100%
- **Moderate Match**: 60–79%
- **Weak Match**: 0–59%

---

## 3. Setup Instructions (Standard Python venv)

### Prerequisites
- Python 3.10 or higher.
- OpenRouter API Key ([https://openrouter.ai/keys](https://openrouter.ai/keys)).

### Installation Steps

1. **Clone the repository**:
   ```bash
   git clone <repository_url>
   cd jd_matcher
   ```

2. **Create and activate a virtual environment (`.venv`)**:
   - **Linux / macOS**:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```
   - **Windows (PowerShell)**:
     ```powershell
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**:
   Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env      # Linux / macOS
   copy .env.example .env    # Windows
   ```
   Open `.env` and configure your API key:
   ```env
   OPENROUTER_API_KEY=sk-or-v1-xxxxxxxxxxxxxxxxxxxx
   OPENROUTER_MODEL=meta-llama/llama-3.3-70b-instruct
   ```

---

## 4. Execution Instructions

### A. Command Line Interface (CLI)

Run evaluation against any candidate resume using the benchmark `jd.txt`:

```bash
# Evaluate Strong Candidate (PDF)
python main.py --resume sample_resumes/candidate1_strong.pdf

# Evaluate Weak Candidate (DOCX)
python main.py --resume sample_resumes/candidate2_weak.docx

# Custom JD or Custom Output Filename
python main.py --resume sample_resumes/candidate1_strong.pdf --jd jd.txt --output candidate1_report

# Interactive Mode (prompts for input in terminal)
python main.py
```

### Outputs Generated:
- **Terminal**: Clean ASCII formatted evaluation summary with dimension breakdown.
- **`evaluation_report.json`**: Structured machine-readable JSON matching Section 3.4 schema.
- **`evaluation_report.md`**: Formatted Markdown document with score tables and justifications.

---

### B. Interactive Web Dashboard (FastAPI)

Start the web application:
```bash
python -m uvicorn app:app --reload
```
Open **`http://127.0.0.1:8000`** in your browser:
- Drag-and-drop resume upload (`.pdf` / `.docx`).
- 5-dimension animated progress gauges.
- Fit Status badge (Strong, Moderate, Weak).
- One-click Download Markdown (.md) and Download JSON (.json) buttons.

---

## 5. Model Selection & OpenRouter Configuration

- **Primary Selected Model**: `meta-llama/llama-3.3-70b-instruct`
- **Fallback Models**:
  - `google/gemma-4-31b-it:free`
  - `google/gemma-4-26b-a4b-it:free`
  - `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free`

### Rationale:
`meta-llama/llama-3.3-70b-instruct` delivers human-grade instruction adherence, zero hallucination when instructed, and reliable JSON schema output. The pipeline incorporates **exponential backoff retry logic** (`src/openrouter_client.py`) that handles transient network blips and HTTP 429 rate limits, automatically failing over to fallback free models if necessary.

---

## 6. Pre-Optimizations & Token Economy Techniques

To minimize token consumption and cost:
1. **ASCII & Unicode Sanitization**: In `src/preprocessor.py`, all non-printable ASCII control characters (`\x00-\x1F`), carriage returns, and duplicate tabs are stripped.
2. **Whitespace & Newline Compression**: Collapses consecutive line breaks into standard double newlines and trims trailing margins, eliminating empty tokens from LLM context.
3. **Lexical Semantic Pre-filtering**: Calculates vocabulary intersection and preliminary keyword overlap before invoking LLM inference to establish baseline lexical density.
4. **Deterministic Low Temperature**: Set to `temperature=0.2` to eliminate verbose filler words and output strictly constrained JSON.

---

## 7. Pylint Compliance Score

The codebase strictly adheres to PEP 8 standards, modular architecture, explicit type hints, and comprehensive docstrings:

```bash
pylint src/ main.py
```

**Output**:
```text
-------------------------------------------------------------------
Your code has been rated at 10.00/10
-------------------------------------------------------------------
```

Zero critical errors, zero warnings.

---

## 8. Automated Unit Testing

Run the full automated test suite with `pytest`:

```bash
python -m pytest tests/ -v
```

All 14 unit tests cover:
- PDF document parsing, page extraction, and corrupted file handling (`test_parsers.py`).
- DOCX paragraph and table parsing (`test_parsers.py`).
- Text preprocessing, noise reduction, and lexical overlap computation (`test_preprocessor.py`).
- Strict Pydantic JSON schema validation and report rendering (`test_evaluator.py`).

---

## 9. AI Tooling Disclosure

In accordance with Section 4 and Section 8 of the assessment brief:
- **AI Tool Used**: Google Antigravity / Claude 3.7 Sonnet Coding Agent.
- **Usage**: Used for scaffolding modular file structures, generating benchmark test resumes, and optimizing regex token cleaning. All architectural decisions, Pydantic schemas, and retry algorithms were thoroughly verified and tested.
