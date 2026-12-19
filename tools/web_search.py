"""Web search tool powered by DuckDuckGo (ddgs)."""

from __future__ import annotations

from typing import Any, Dict, List


def _create_ddgs_client() -> Any:
    try:
        from ddgs import DDGS  # type: ignore[import-not-found]
    except ImportError:
        from duckduckgo_search import DDGS  # type: ignore[import-not-found]
    return DDGS()


def web_search(query: str, max_results: int = 5) -> str:
    """Search the web and return formatted titles, URLs, and snippets."""
    if not isinstance(query, str) or not query.strip():
        return "Error: Please provide a non-empty search query."

    limit = max(1, min(int(max_results or 5), 10))
    cleaned_query = query.strip()

    try:
        with _create_ddgs_client() as client:
            results: List[Dict[str, Any]] = list(client.text(cleaned_query, max_results=limit))
    except ImportError:
        return (
            "Error: Web search package is not installed. "
            "Run `pip install ddgs` to enable web search."
        )
    except Exception as exc:
        return f"Error during web search for '{cleaned_query}': {exc}"

    if not results:
        return f"No web search results found for '{cleaned_query}'."

    lines: List[str] = [f"Web search results for '{cleaned_query}':"]
    for idx, item in enumerate(results, start=1):
        title = str(item.get("title", "Untitled")).strip()
        href = str(item.get("href") or item.get("url") or "").strip()
        body = str(item.get("body", "")).strip()
        lines.append(f"{idx}. {title}")
        if href:
            lines.append(f"   URL: {href}")
        if body:
            lines.append(f"   Snippet: {body}")
    return "\n".join(lines)

