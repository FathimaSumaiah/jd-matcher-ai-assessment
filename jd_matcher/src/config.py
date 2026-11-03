"""
config.py — Centralized environment and application configuration.

Loads settings from the .env file using python-dotenv.
Provides constants, default models, and configuration validation.
"""

import os
import sys
from dotenv import load_dotenv

# Load variables from .env file
load_dotenv()

# OpenRouter API Key
OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")

# Default AI Model (Primary: meta-llama/llama-3.3-70b-instruct, Fallbacks: free models)
OPENROUTER_MODEL: str = os.getenv(
    "OPENROUTER_MODEL",
    "meta-llama/llama-3.3-70b-instruct"
)

# OpenRouter API endpoint
OPENROUTER_API_URL: str = "https://openrouter.ai/api/v1/chat/completions"

# List of free and reliable fallback models if rate-limited
FALLBACK_MODELS: list[str] = [
    "meta-llama/llama-3.3-70b-instruct",
    "google/gemma-4-31b-it:free",
    "google/gemma-4-26b-a4b-it:free",
    "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"
]


def validate_config() -> bool:
    """
    Validate that essential environment variables are set.

    Returns:
        bool: True if configuration is valid.

    Raises:
        SystemExit: If OPENROUTER_API_KEY is missing or invalid.
    """
    if not OPENROUTER_API_KEY or OPENROUTER_API_KEY == "your_api_key_here":
        sys.stderr.write(
            "ERROR: OPENROUTER_API_KEY is not set or still contains the placeholder value.\n"
            "Please configure your real API key in the .env file.\n"
            "Get a key at: https://openrouter.ai/keys\n"
        )
        sys.exit(1)
    return True
