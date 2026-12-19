"""Text analysis and lightweight transformation utilities."""

from __future__ import annotations

import re
from typing import Optional


def text_tool(
    text: str,
    action: str = "stats",
    pattern: Optional[str] = None,
) -> str:
    """Analyze or transform text.

    Supported actions: 'stats', 'upper', 'lower', 'title',
    'sort_lines', 'dedupe_lines', 'extract_regex'.
    """
    if not isinstance(text, str):
        return "Error: Input text must be a string."

    act = (action or "stats").strip().lower()

    if act == "stats":
        chars = len(text)
        chars_no_space = len(re.sub(r"\s+", "", text))
        words = re.findall(r"\b\w+\b", text)
        word_count = len(words)
        lines = text.splitlines() or ([text] if text else [])
        sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
        reading_minutes = round(word_count / 200.0, 2) if word_count else 0.0
        return (
            f"Characters: {chars} (without spaces: {chars_no_space})\n"
            f"Words: {word_count}\n"
            f"Lines: {len(lines)}\n"
            f"Sentences: {len(sentences)}\n"
            f"Estimated reading time: {reading_minutes} min"
        )

    if act == "upper":
        return text.upper()
    if act == "lower":
        return text.lower()
    if act == "title":
        return text.title()
    if act == "sort_lines":
        return "\n".join(sorted(text.splitlines()))
    if act == "dedupe_lines":
        seen = set()
        unique = []
        for line in text.splitlines():
            if line not in seen:
                seen.add(line)
                unique.append(line)
        return "\n".join(unique)
    if act == "extract_regex":
        if not pattern:
            return "Error: Provide a regex 'pattern' for extract_regex."
        try:
            matches = re.findall(pattern, text)
        except re.error as exc:
            return f"Error: Invalid regex pattern: {exc}"
        if not matches:
            return "No matches found."
        return "\n".join(str(m) for m in matches)

    return (
        f"Error: Unsupported action '{action}'. Use 'stats', 'upper', 'lower', "
        "'title', 'sort_lines', 'dedupe_lines', or 'extract_regex'."
    )
