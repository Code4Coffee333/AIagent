# Groq AI Agent (Streamlit)

A modular, tool-calling AI agent powered by **Groq** and **Streamlit**.

## Features

- **Groq Function / Tool Calling**: Multi-step agent loop supporting parallel and sequential tool calls.
- **Built-in Tools**:
  - `calculator` — Safe AST-based math evaluator (`sqrt`, trig, logs, `factorial`, `gcd`, `comb`, `perm`, constants `pi`, `e`, `tau`).
  - `get_current_datetime` — Local/UTC date & time plus IANA timezone lookups (e.g., `Asia/Kolkata`, `America/New_York`).
  - `web_search` — Live web search using DuckDuckGo (`ddgs`).
  - `wikipedia_summary` — Concise encyclopedic summaries and URLs from Wikipedia.
  - `run_python` — Restricted Python snippet runner in an isolated subprocess with a timeout and safe standard library allowlist.
  - `convert_units` — Offline unit converter for length, mass, volume, speed, time, data storage, and temperature.
  - `manage_notes` — Persistent local notes (`save`, `list`, `search`, `delete`) stored in `data/notes.json`.
  - `json_helper` — JSON validator, formatter, minifier, and dot-path extractor.
  - `text_tool` — Text statistics, case transforms, line sorting/deduplication, and regex extraction.
- **Conversation Memory & Export**: Save, reload, and delete local chats in `data/conversations/`, and export as JSON or Markdown.
- **Persona Modes**: Switch between `balanced`, `concise`, `coder`, and `researcher` system prompt styles via `.env` or the sidebar.
- **Environment Configuration**: Managed cleanly via `.env` and `config.py` (with `.env.example` template and `.gitignore` protection).
- **Interactive Streamlit UI**: Model switcher, temperature/max tokens/iteration sliders, per-tool toggles, live tool execution status, collapsible tool call logs, API key session override, and JSON chat export.

## Project Structure

```text
AIagent-1/
├── .env                  # Local environment variables (gitignored — add your key here)
├── .env.example          # Safe environment variable template
├── .gitignore            # Keeps .env, .venv, and caches out of git
├── requirements.txt      # Python dependencies
├── config.py             # .env loader, validation, and model list
├── app.py                # Streamlit web app entry point
├── agent/
│   ├── __init__.py
│   ├── core.py           # GroqAgent tool-calling loop and error handling
│   └── prompts.py        # System prompt builder
├── tools/
│   ├── __init__.py
│   ├── registry.py       # Tool registry, JSON schemas, and safe dispatcher
│   ├── calculator.py     # Safe AST math evaluator
│   ├── datetime_tool.py  # Current date/time & timezone tool
│   ├── web_search.py     # DuckDuckGo web search (ddgs)
│   ├── wikipedia_tool.py # Wikipedia lookup
│   └── python_sandbox.py # Restricted subprocess Python runner
└── tests/
    ├── __init__.py
    └── test_tools.py     # Unit tests (no API key required)
```

## Setup

### 1. Create and activate the virtual environment

On **Windows (PowerShell)**:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure `.env`

Open `.env` (or copy `.env.example` to `.env`) and set your Groq API key from [console.groq.com/keys](https://console.groq.com/keys):

```env
GROQ_API_KEY=gsk_your_actual_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

> Tip: You can also leave `.env` blank and paste a key temporarily in the Streamlit sidebar for the current session.

## Run the App

```powershell
streamlit run app.py
```

The app will open in your browser (typically `http://localhost:8501`).

## Supported Groq Models

Configured in `config.py` and selectable in the sidebar:

- `llama-3.3-70b-versatile` (Recommended)
- `llama-3.1-8b-instant` (Fastest)
- `openai/gpt-oss-120b` (Reasoning + Tools)
- `openai/gpt-oss-20b` (Lightweight + Tools)

You can also set any other Groq model ID via `GROQ_MODEL` in `.env`.

## Run Tests

```powershell
pytest -v
```

All unit tests run locally with mocked Groq responses, so no API key or internet connection is required.

## Security Note

The `run_python` tool uses AST validation, blocked dangerous builtins/imports, a minimal subprocess environment (so `GROQ_API_KEY` is never exposed to snippets), and a strict execution timeout. It is designed as a lightweight educational sandbox rather than OS-level container isolation for untrusted adversarial code.
