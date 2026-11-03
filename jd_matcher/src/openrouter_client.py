"""
openrouter_client.py — Robust OpenRouter API client with exponential backoff.

Handles:
- OpenRouter chat completion requests.
- Exponential backoff retry logic for HTTP 429 (rate limits) and transient network drops.
- Dynamic fallback to secondary free models if primary model fails.
- Markdown JSON block sanitization.
"""

import re
import time
from typing import Any, Dict, List, Optional
import requests

from src.config import (
    OPENROUTER_API_KEY,
    OPENROUTER_MODEL,
    OPENROUTER_API_URL,
    FALLBACK_MODELS
)


def clean_json_string(raw_content: str) -> str:
    """
    Sanitize raw LLM response to extract valid JSON string.
    Removes markdown code block delimiters (```json ... ```) or conversational commentary.

    Args:
        raw_content (str): Raw string from LLM response.

    Returns:
        str: Sanitized JSON string.
    """
    content = raw_content.strip()

    # Extract JSON inside markdown code fences
    fence_pattern = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE)
    match = fence_pattern.search(content)
    if match:
        return match.group(1).strip()

    # Extract outermost JSON object {...}
    first_brace = content.find("{")
    last_brace = content.rfind("}")
    if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
        return content[first_brace:last_brace + 1].strip()

    return content


def _send_request(
    model_name: str,
    messages: List[Dict[str, str]],
    timeout: int
) -> requests.Response:
    """Helper to execute single HTTP POST request to OpenRouter."""
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://github.com/ASSIGN-AI-01/jd_matcher",
        "X-Title": "JD-Matcher-Evaluator"
    }
    payload: Dict[str, Any] = {
        "model": model_name,
        "messages": messages,
        "temperature": 0.2
    }
    return requests.post(OPENROUTER_API_URL, headers=headers, json=payload, timeout=timeout)


def call_llm_with_retry(
    messages: List[Dict[str, str]],
    model: Optional[str] = None,
    max_retries: int = 3,
    initial_delay: float = 2.0,
    timeout: int = 60
) -> str:
    """
    Send messages to OpenRouter API with exponential backoff and model fallback.

    Args:
        messages (List[Dict[str, str]]): List of chat messages (system, user).
        model (Optional[str]): Target model identifier. Defaults to config setting.
        max_retries (int): Maximum retry attempts per model on 429 / transient failure.
        initial_delay (float): Initial backoff delay in seconds.
        timeout (int): Request timeout in seconds.

    Returns:
        str: Cleaned JSON response from LLM.

    Raises:
        RuntimeError: If all retries and fallback models fail.
    """
    selected_model = model or OPENROUTER_MODEL
    models_to_try = [selected_model] + [m for m in FALLBACK_MODELS if m != selected_model]
    last_error: Optional[Exception] = None

    for current_model in models_to_try:
        delay = initial_delay

        for _ in range(max_retries):
            try:
                response = _send_request(current_model, messages, timeout)

                if response.status_code == 200:
                    data = response.json()
                    return clean_json_string(data["choices"][0]["message"]["content"])

                if response.status_code == 429:
                    time.sleep(delay)
                    delay *= 2.0
                    continue

                if response.status_code in (404, 400):
                    last_error = ValueError(
                        f"Model {current_model} returned {response.status_code}: {response.text}"
                    )
                    break

                time.sleep(delay)
                delay *= 2.0

            except requests.RequestException as err:
                last_error = err
                time.sleep(delay)
                delay *= 2.0

    raise RuntimeError(
        f"OpenRouter API call failed across all candidate models. Last error: {last_error}"
    )
