"""Local persistent notes tool stored as JSON in the configured data directory."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_NOTES_FILE = Path(__file__).resolve().parent.parent / "data" / "notes.json"


def _load_notes(notes_file: Path) -> List[Dict[str, Any]]:
    if not notes_file.exists():
        return []
    try:
        data = json.loads(notes_file.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (OSError, json.JSONDecodeError):
        return []


def _save_notes(notes_file: Path, notes: List[Dict[str, Any]]) -> None:
    notes_file.parent.mkdir(parents=True, exist_ok=True)
    notes_file.write_text(json.dumps(notes, indent=2), encoding="utf-8")


def manage_notes(
    action: str,
    title: Optional[str] = None,
    content: Optional[str] = None,
    query: Optional[str] = None,
    notes_file: Optional[Path] = None,
) -> str:
    """Create, list, search, or delete local notes.

    Supported actions: 'save', 'list', 'search', 'delete'.
    """
    target = notes_file if notes_file is not None else DEFAULT_NOTES_FILE
    act = (action or "").strip().lower()
    notes = _load_notes(target)

    if act == "save":
        clean_title = (title or "").strip()
        clean_content = (content or "").strip()
        if not clean_title or not clean_content:
            return "Error: Both 'title' and 'content' are required to save a note."
        now = datetime.now().isoformat(timespec="seconds")
        for note in notes:
            if note.get("title", "").lower() == clean_title.lower():
                note["content"] = clean_content
                note["updated_at"] = now
                _save_notes(target, notes)
                return f"Updated note '{clean_title}'."
        notes.append(
            {
                "title": clean_title,
                "content": clean_content,
                "created_at": now,
                "updated_at": now,
            }
        )
        _save_notes(target, notes)
        return f"Saved note '{clean_title}'."

    if act == "list":
        if not notes:
            return "No saved notes yet."
        lines = [f"Saved notes ({len(notes)}):"]
        for idx, note in enumerate(notes, start=1):
            lines.append(f"{idx}. {note.get('title', 'Untitled')}: {note.get('content', '')}")
        return "\n".join(lines)

    if act == "search":
        term = (query or title or "").strip().lower()
        if not term:
            return "Error: Provide a 'query' to search notes."
        matches = [
            n
            for n in notes
            if term in n.get("title", "").lower() or term in n.get("content", "").lower()
        ]
        if not matches:
            return f"No notes found matching '{term}'."
        lines = [f"Matching notes ({len(matches)}):"]
        for idx, note in enumerate(matches, start=1):
            lines.append(f"{idx}. {note.get('title', 'Untitled')}: {note.get('content', '')}")
        return "\n".join(lines)

    if act == "delete":
        clean_title = (title or "").strip().lower()
        if not clean_title:
            return "Error: Provide the 'title' of the note to delete."
        remaining = [n for n in notes if n.get("title", "").lower() != clean_title]
        if len(remaining) == len(notes):
            return f"No note found with title '{title}'."
        _save_notes(target, remaining)
        return f"Deleted note '{title}'."

    return f"Error: Unsupported action '{action}'. Use 'save', 'list', 'search', or 'delete'."
