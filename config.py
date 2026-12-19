"""Centralized configuration and .env loading for the Groq AI Agent."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"

# Current Groq production models with native tool-calling support.
AVAILABLE_MODELS: List[Tuple[str, str]] = [
    ("llama-3.3-70b-versatile", "Llama 3.3 70B Versatile (Recommended)"),
    ("llama-3.1-8b-instant", "Llama 3.1 8B Instant (Fastest)"),
    ("openai/gpt-oss-120b", "GPT-OSS 120B (Reasoning + Tools)"),
    ("openai/gpt-oss-20b", "GPT-OSS 20B (Lightweight + Tools)"),
]

PLACEHOLDER_API_KEYS = {
    "",
    "your_groq_api_key_here",
    "your_api_key_here",
    "gsk_your_key_here",
}


def _parse_bool(value: str, default: bool = True) -> bool:
    if value is None:
        return default
    cleaned = value.strip().lower()
    if cleaned in {"1", "true", "yes", "on"}:
        return True
    if cleaned in {"0", "false", "no", "off"}:
        return False
    return default


def _parse_int(value: str, default: int, minimum: int = 1, maximum: int = 65536) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, parsed))


def _parse_float(value: str, default: float, minimum: float = 0.0, maximum: float = 2.0) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    return max(minimum, min(maximum, parsed))


@dataclass
class Settings:
    """Runtime settings loaded from environment variables and .env."""

    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    model_temperature: float = 0.2
    max_tokens: int = 2048
    max_agent_iterations: int = 8

    enable_web_search: bool = True
    enable_wikipedia: bool = True
    enable_calculator: bool = True
    enable_datetime: bool = True
    enable_python_sandbox: bool = True
    enable_unit_converter: bool = True
    enable_notes: bool = True
    enable_json_tool: bool = True
    enable_text_tool: bool = True

    python_sandbox_timeout: int = 5
    web_search_max_results: int = 5
    system_prompt_mode: str = "balanced"

    @property
    def has_valid_api_key(self) -> bool:
        """Return True when a non-placeholder API key is configured."""
        return self.groq_api_key.strip() not in PLACEHOLDER_API_KEYS

    def enabled_tool_names(self) -> List[str]:
        """Return the list of tool identifiers enabled in these settings."""
        names: List[str] = []
        if self.enable_calculator:
            names.append("calculator")
        if self.enable_datetime:
            names.append("get_current_datetime")
        if self.enable_web_search:
            names.append("web_search")
        if self.enable_wikipedia:
            names.append("wikipedia_summary")
        if self.enable_python_sandbox:
            names.append("run_python")
        if self.enable_unit_converter:
            names.append("convert_units")
        if self.enable_notes:
            names.append("manage_notes")
        if self.enable_json_tool:
            names.append("json_helper")
        if self.enable_text_tool:
            names.append("text_tool")
        return names


def load_settings(override: bool = False) -> Settings:
    """Load settings from the project .env file and process environment."""
    if ENV_FILE.exists():
        load_dotenv(dotenv_path=ENV_FILE, override=override)
    else:
        load_dotenv(override=override)

    return Settings(
        groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
        groq_model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()
        or "llama-3.3-70b-versatile",
        model_temperature=_parse_float(os.getenv("MODEL_TEMPERATURE", "0.2"), 0.2, 0.0, 2.0),
        max_tokens=_parse_int(os.getenv("MAX_TOKENS", "2048"), 2048, 64, 32768),
        max_agent_iterations=_parse_int(os.getenv("MAX_AGENT_ITERATIONS", "8"), 8, 1, 20),
        enable_web_search=_parse_bool(os.getenv("ENABLE_WEB_SEARCH", "true"), True),
        enable_wikipedia=_parse_bool(os.getenv("ENABLE_WIKIPEDIA", "true"), True),
        enable_calculator=_parse_bool(os.getenv("ENABLE_CALCULATOR", "true"), True),
        enable_datetime=_parse_bool(os.getenv("ENABLE_DATETIME", "true"), True),
        enable_python_sandbox=_parse_bool(os.getenv("ENABLE_PYTHON_SANDBOX", "true"), True),
        enable_unit_converter=_parse_bool(os.getenv("ENABLE_UNIT_CONVERTER", "true"), True),
        enable_notes=_parse_bool(os.getenv("ENABLE_NOTES", "true"), True),
        enable_json_tool=_parse_bool(os.getenv("ENABLE_JSON_TOOL", "true"), True),
        enable_text_tool=_parse_bool(os.getenv("ENABLE_TEXT_TOOL", "true"), True),
        python_sandbox_timeout=_parse_int(os.getenv("PYTHON_SANDBOX_TIMEOUT", "5"), 5, 1, 30),
        web_search_max_results=_parse_int(os.getenv("WEB_SEARCH_MAX_RESULTS", "5"), 5, 1, 15),
        system_prompt_mode=os.getenv("SYSTEM_PROMPT_MODE", "balanced").strip().lower() or "balanced",
    )

