"""Restricted Python execution tool using AST validation and a subprocess timeout.

Note: This is a lightweight educational sandbox meant for quick calculations,
data transformations, and algorithm snippets — not an OS-level security boundary
for untrusted adversarial workloads.
"""

from __future__ import annotations

import ast
import os
import subprocess
import sys
import tempfile
from typing import Set

_MAX_CODE_LENGTH = 4000
_MAX_OUTPUT_LENGTH = 4000

_ALLOWED_IMPORTS: Set[str] = {
    "collections",
    "datetime",
    "decimal",
    "fractions",
    "functools",
    "itertools",
    "json",
    "math",
    "random",
    "re",
    "statistics",
    "string",
}

_BLOCKED_NAMES: Set[str] = {
    "__import__",
    "breakpoint",
    "compile",
    "delattr",
    "eval",
    "exec",
    "exit",
    "globals",
    "help",
    "input",
    "locals",
    "memoryview",
    "open",
    "quit",
    "setattr",
    "vars",
}


def _validate_ast(code: str) -> str:
    """Validate Python source code before running it. Returns an error string or ''."""
    try:
        tree = ast.parse(code, mode="exec")
    except SyntaxError as exc:
        return f"SyntaxError: {exc.msg} (line {exc.lineno})"

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root not in _ALLOWED_IMPORTS:
                    return (
                        f"Blocked import '{alias.name}'. Allowed modules: "
                        f"{', '.join(sorted(_ALLOWED_IMPORTS))}"
                    )
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".")[0]
            if root not in _ALLOWED_IMPORTS:
                return (
                    f"Blocked import from '{node.module}'. Allowed modules: "
                    f"{', '.join(sorted(_ALLOWED_IMPORTS))}"
                )
        elif isinstance(node, ast.Name) and node.id in _BLOCKED_NAMES:
            return f"Blocked built-in or name: '{node.id}'"
        elif isinstance(node, ast.Attribute) and node.attr.startswith("__") and node.attr.endswith("__"):
            return f"Blocked dunder attribute access: '{node.attr}'"

    return ""


def _truncate(text: str, limit: int = _MAX_OUTPUT_LENGTH) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n... [output truncated at {limit} characters]"


def run_python(code: str, timeout: int = 5) -> str:
    """Execute a restricted Python snippet in a separate subprocess with a timeout."""
    if not isinstance(code, str) or not code.strip():
        return "Error: Please provide non-empty Python code."

    if len(code) > _MAX_CODE_LENGTH:
        return f"Error: Code exceeds maximum length of {_MAX_CODE_LENGTH} characters."

    validation_error = _validate_ast(code)
    if validation_error:
        return f"Error: {validation_error}"

    safe_timeout = max(1, min(int(timeout or 5), 30))

    # Minimal environment so secrets (like GROQ_API_KEY) are never exposed to snippets.
    minimal_env = {
        "PYTHONIOENCODING": "utf-8",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    if "SYSTEMROOT" in os.environ:
        minimal_env["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
    if "WINDIR" in os.environ:
        minimal_env["WINDIR"] = os.environ["WINDIR"]

    with tempfile.TemporaryDirectory(prefix="aiagent_py_") as tmpdir:
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-S", "-c", code],
                capture_output=True,
                text=True,
                timeout=safe_timeout,
                cwd=tmpdir,
                env=minimal_env,
            )
        except subprocess.TimeoutExpired:
            return f"Error: Python execution timed out after {safe_timeout} seconds."
        except Exception as exc:
            return f"Error running Python code: {exc}"

    stdout = proc.stdout.strip()
    stderr = proc.stderr.strip()

    if proc.returncode != 0:
        combined = stderr or stdout or f"Exited with status {proc.returncode}"
        return f"Python Error:\n{_truncate(combined)}"

    if stdout and stderr:
        return f"Output:\n{_truncate(stdout)}\n\nStderr:\n{_truncate(stderr)}"
    if stdout:
        return f"Output:\n{_truncate(stdout)}"
    if stderr:
        return f"Stderr:\n{_truncate(stderr)}"
    return "Code executed successfully with no printed output. Use print(...) to display values."

