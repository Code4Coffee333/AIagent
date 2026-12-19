"""Wikipedia lookup tool."""

from __future__ import annotations

from typing import List


def wikipedia_summary(query: str, sentences: int = 4) -> str:
    """Fetch a concise summary from Wikipedia for the given topic."""
    if not isinstance(query, str) or not query.strip():
        return "Error: Please provide a non-empty Wikipedia topic."

    cleaned_query = query.strip()
    num_sentences = max(1, min(int(sentences or 4), 10))

    try:
        import wikipedia  # type: ignore[import-not-found]
    except ImportError:
        return (
            "Error: Wikipedia package is not installed. "
            "Run `pip install wikipedia` to enable Wikipedia lookup."
        )

    try:
        wikipedia.set_lang("en")
        page_title = cleaned_query
        try:
            summary = wikipedia.summary(page_title, sentences=num_sentences, auto_suggest=False)
            page = wikipedia.page(page_title, auto_suggest=False)
        except wikipedia.exceptions.PageError:
            matches: List[str] = wikipedia.search(cleaned_query, results=3)
            if not matches:
                return f"No Wikipedia article found for '{cleaned_query}'."
            page_title = matches[0]
            summary = wikipedia.summary(page_title, sentences=num_sentences, auto_suggest=False)
            page = wikipedia.page(page_title, auto_suggest=False)

        return f"Wikipedia: {page.title}\nURL: {page.url}\n\n{summary}"
    except wikipedia.exceptions.DisambiguationError as exc:
        options = ", ".join(exc.options[:6])
        return (
            f"'{cleaned_query}' is ambiguous on Wikipedia. "
            f"Please search a more specific term from: {options}"
        )
    except wikipedia.exceptions.PageError:
        return f"No Wikipedia article found for '{cleaned_query}'."
    except Exception as exc:
        return f"Error fetching Wikipedia summary for '{cleaned_query}': {exc}"

