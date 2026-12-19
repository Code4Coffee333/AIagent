"""Export chat conversations to JSON, Markdown, or plain text."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List


def export_as_json(messages: List[Dict[str, Any]], model: str = "") -> str:
    """Serialize conversation history as formatted JSON."""
    payload = {
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "model": model,
        "messages": messages,
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def export_as_markdown(messages: List[Dict[str, Any]], model: str = "") -> str:
    """Render conversation history as readable Markdown."""
    lines: List[str] = [
        "# Groq AI Agent Conversation",
        f"- **Exported:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
    ]
    if model:
        lines.append(f"- **Model:** `{model}`")
    lines.append("")

    for msg in messages:
        role = msg.get("role", "unknown").capitalize()
        content = msg.get("content", "")
        lines.append(f"## {role}")
        lines.append(content)
        steps = msg.get("steps") or []
        if steps:
            lines.append("")
            lines.append(f"<details><summary>Tool activity ({len(steps)})</summary>")
            lines.append("")
            for idx, step in enumerate(steps, start=1):
                lines.append(f"**{idx}. `{step.get('tool_name', 'tool')}`**")
                lines.append("```json")
                lines.append(str(step.get("arguments", "{}")))
                lines.append("```")
                lines.append("```text")
                lines.append(str(step.get("result", "")))
                lines.append("```")
            lines.append("</details>")
        lines.append("")

    return "\n".join(lines).strip() + "\n"


def export_as_text(messages: List[Dict[str, Any]]) -> str:
    """Render conversation history as plain text."""
    lines: List[str] = []
    for msg in messages:
        role = msg.get("role", "unknown").upper()
        lines.append(f"[{role}]")
        lines.append(str(msg.get("content", "")))
        lines.append("")
    return "\n".join(lines).strip() + "\n"
