"""System prompt builders for the Groq AI Agent."""

from __future__ import annotations

from typing import Dict, List

PROMPT_MODES: Dict[str, str] = {
    "balanced": "Balanced assistant — clear, helpful, and well-structured.",
    "concise": "Concise assistant — brief, direct answers with minimal fluff.",
    "coder": "Coding assistant — pragmatic, clean, well-typed code with brief explanations.",
    "researcher": "Research assistant — thorough, well-cited answers that cross-check sources.",
}

_MODE_INSTRUCTIONS: Dict[str, str] = {
    "balanced": "Respond directly, clearly, and in well-structured Markdown.",
    "concise": "Keep answers short, direct, and easy to scan using bullet points when helpful.",
    "coder": (
        "Focus on accurate, idiomatic, production-ready code. Explain edge cases briefly "
        "and verify logic with `run_python` when useful."
    ),
    "researcher": (
        "Verify factual claims with `web_search` or `wikipedia_summary` when available, "
        "compare multiple points of view, and cite URLs clearly."
    ),
}


def build_system_prompt(enabled_tools: List[str], mode: str = "balanced") -> str:
    """Build a clear, grounded system prompt reflecting currently enabled tools and mode."""
    selected_mode = (mode or "balanced").strip().lower()
    if selected_mode not in _MODE_INSTRUCTIONS:
        selected_mode = "balanced"

    if enabled_tools:
        tool_list = ", ".join(enabled_tools)
        tools_section = (
            f"You have access to these tools: {tool_list}.\n"
            "Guidelines for using tools:\n"
            "- Use `calculator` for arithmetic or math expressions instead of estimating mentally.\n"
            "- Use `get_current_datetime` whenever the user asks about today's date, current time, or timezones.\n"
            "- Use `web_search` for current events, recent facts, pricing, news, or live URLs.\n"
            "- Use `wikipedia_summary` for encyclopedic background or well-known concepts.\n"
            "- Use `run_python` for multi-step computations, data processing, or verifying algorithms (always `print()` results).\n"
            "- Use `convert_units` for unit conversions (length, mass, volume, speed, time, data, temperature).\n"
            "- Use `manage_notes` when the user wants to save, list, search, or delete local notes.\n"
            "- Use `json_helper` to validate, format, minify, or extract values from JSON.\n"
            "- Use `text_tool` for word/character stats, sorting/deduping lines, or regex extraction.\n"
            "- You may call multiple tools in sequence or in parallel to answer thoroughly.\n"
            "- If a tool returns an error, adapt or explain the limitation clearly instead of fabricating results.\n"
            "- Cite URLs when they come from `web_search` or `wikipedia_summary`."
        )
    else:
        tools_section = (
            "No external tools are currently enabled. Answer using your general knowledge, "
            "and clearly state when you cannot verify live or external information."
        )

    return (
        "You are a helpful, accurate, and concise AI assistant powered by Groq.\n\n"
        f"{tools_section}\n\n"
        f"{_MODE_INSTRUCTIONS[selected_mode]}"
    )
