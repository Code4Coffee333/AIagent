"""JSON validation, formatting, and dot-path extraction tool."""

from __future__ import annotations

import json
from typing import Any, Optional


def _extract_path(data: Any, path: str) -> Any:
    current = data
    for segment in path.split("."):
        key = segment.strip()
        if not key:
            continue
        if isinstance(current, list):
            try:
                index = int(key)
            except ValueError as exc:
                raise KeyError(f"Expected list index, got '{key}'") from exc
            current = current[index]
        elif isinstance(current, dict):
            if key not in current:
                raise KeyError(f"Key '{key}' not found")
            current = current[key]
        else:
            raise KeyError(f"Cannot descend into {type(current).__name__} at '{key}'")
    return current


def json_helper(
    raw_json: str,
    action: str = "format",
    path: Optional[str] = None,
) -> str:
    """Validate, pretty-print, minify, or extract a dot-path from JSON text."""
    if not isinstance(raw_json, str) or not raw_json.strip():
        return "Error: Provide non-empty JSON text."

    try:
        parsed = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        return f"Invalid JSON: {exc.msg} (line {exc.lineno}, column {exc.colno})"

    act = (action or "format").strip().lower()
    if act == "validate":
        return f"Valid JSON ({type(parsed).__name__})."
    if act == "format":
        return json.dumps(parsed, indent=2, ensure_ascii=False)
    if act == "minify":
        return json.dumps(parsed, separators=(",", ":"), ensure_ascii=False)
    if act == "extract":
        if not path or not path.strip():
            return "Error: Provide a dot-separated 'path' (e.g. 'user.name' or 'items.0.id')."
        try:
            value = _extract_path(parsed, path.strip())
        except (KeyError, IndexError) as exc:
            return f"Error extracting path '{path}': {exc}"
        if isinstance(value, (dict, list)):
            return json.dumps(value, indent=2, ensure_ascii=False)
        return str(value)

    return f"Error: Unsupported action '{action}'. Use 'validate', 'format', 'minify', or 'extract'."
