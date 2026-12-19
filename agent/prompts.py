"""System prompt builders for the Groq AI Agent."""

from __future__ import annotations

from typing import List


def build_system_prompt(enabled_tools: List[str]) -> str:
    """Build a clear, grounded system prompt reflecting currently enabled tools."""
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
        "Respond directly, clearly, and in well-structured Markdown."
    )

