"""Local conversation persistence helpers for saving and reloading chats."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_CONVERSATIONS_DIR = Path(__file__).resolve().parent.parent / "data" / "conversations"


def _slugify(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", (name or "").strip()).strip("-_")
    return cleaned[:60] or f"chat-{datetime.now().strftime('%Y%m%d-%H%M%S')}"


def list_conversations(base_dir: Optional[Path] = None) -> List[str]:
    """Return saved conversation IDs sorted newest first."""
    target = base_dir if base_dir is not None else DEFAULT_CONVERSATIONS_DIR
    if not target.exists():
        return []
    files = sorted(target.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    return [f.stem for f in files]


def save_conversation(
    name: str,
    messages: List[Dict[str, Any]],
    model: str = "",
    base_dir: Optional[Path] = None,
) -> Path:
    """Persist a conversation as a JSON file and return its path."""
    target = base_dir if base_dir is not None else DEFAULT_CONVERSATIONS_DIR
    target.mkdir(parents=True, exist_ok=True)
    slug = _slugify(name)
    file_path = target / f"{slug}.json"
    payload = {
        "name": name.strip() or slug,
        "model": model,
        "saved_at": datetime.now().isoformat(timespec="seconds"),
        "messages": messages,
    }
    file_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return file_path


def load_conversation(name: str, base_dir: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    """Load a saved conversation payload by ID/slug, or return None if missing."""
    target = base_dir if base_dir is not None else DEFAULT_CONVERSATIONS_DIR
    file_path = target / f"{_slugify(name)}.json"
    if not file_path.exists():
        return None
    try:
        data = json.loads(file_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def delete_conversation(name: str, base_dir: Optional[Path] = None) -> bool:
    """Delete a saved conversation file. Returns True if removed."""
    target = base_dir if base_dir is not None else DEFAULT_CONVERSATIONS_DIR
    file_path = target / f"{_slugify(name)}.json"
    if not file_path.exists():
        return False
    file_path.unlink()
    return True
