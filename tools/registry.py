"""Tool registry, JSON schema definitions, and safe execution dispatcher."""

from __future__ import annotations

import inspect
import json
from dataclasses import dataclass
from typing import Any, Callable, Dict, List

from config import Settings
from tools.calculator import calculate
from tools.datetime_tool import get_current_datetime
from tools.python_sandbox import run_python
from tools.web_search import web_search
from tools.wikipedia_tool import wikipedia_summary


@dataclass
class ToolSpec:
    """Metadata and callable handler for a single agent tool."""

    name: str
    description: str
    parameters: Dict[str, Any]
    func: Callable[..., str]

    def to_openai_schema(self) -> Dict[str, Any]:
        """Return Groq / OpenAI compatible function-calling tool schema."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


class ToolRegistry:
    """Holds enabled tools and dispatches tool calls safely."""

    def __init__(self) -> None:
        self._tools: Dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        self._tools[spec.name] = spec

    def list_names(self) -> List[str]:
        return list(self._tools.keys())

    def get_specs(self) -> List[ToolSpec]:
        return list(self._tools.values())

    def get_schemas(self) -> List[Dict[str, Any]]:
        return [spec.to_openai_schema() for spec in self._tools.values()]

    def execute(self, name: str, raw_arguments: Any) -> str:
        """Execute a registered tool by name with JSON string or dict arguments."""
        spec = self._tools.get(name)
        if spec is None:
            available = ", ".join(self._tools.keys()) or "none"
            return f"Error: Tool '{name}' is not enabled. Available tools: {available}"

        if isinstance(raw_arguments, str):
            raw_arguments = raw_arguments.strip() or "{}"
            try:
                args = json.loads(raw_arguments)
            except json.JSONDecodeError as exc:
                return f"Error: Invalid JSON arguments for tool '{name}': {exc}"
        elif isinstance(raw_arguments, dict):
            args = raw_arguments
        elif raw_arguments is None:
            args = {}
        else:
            return f"Error: Unsupported arguments type for tool '{name}'."

        if not isinstance(args, dict):
            return f"Error: Arguments for tool '{name}' must be a JSON object."

        # Filter unexpected keys gracefully when a model hallucinates an extra argument.
        sig = inspect.signature(spec.func)
        valid_params = set(sig.parameters.keys())
        filtered_args = {k: v for k, v in args.items() if k in valid_params}

        try:
            return str(spec.func(**filtered_args))
        except TypeError as exc:
            return f"Error: Invalid arguments for tool '{name}': {exc}"
        except Exception as exc:
            return f"Error executing tool '{name}': {exc}"


def build_default_registry(settings: Settings) -> ToolRegistry:
    """Create a ToolRegistry populated according to the supplied Settings."""
    registry = ToolRegistry()

    if settings.enable_calculator:
        registry.register(
            ToolSpec(
                name="calculator",
                description=(
                    "Safely evaluate a mathematical expression (arithmetic, powers, "
                    "sqrt, trig, log, factorial, gcd, comb, perm, constants pi/e/tau)."
                ),
                parameters={
                    "type": "object",
                    "properties": {
                        "expression": {
                            "type": "string",
                            "description": "Math expression using Python syntax, e.g. 'sqrt(144) + 2**5'.",
                        }
                    },
                    "required": ["expression"],
                },
                func=calculate,
            )
        )

    if settings.enable_datetime:
        registry.register(
            ToolSpec(
                name="get_current_datetime",
                description="Get the current date, day of week, and time locally/UTC or in an IANA timezone.",
                parameters={
                    "type": "object",
                    "properties": {
                        "timezone_name": {
                            "type": "string",
                            "description": (
                                "Optional IANA timezone name such as 'UTC', 'Asia/Kolkata', "
                                "'America/New_York', or 'Europe/London'."
                            ),
                        }
                    },
                    "required": [],
                },
                func=get_current_datetime,
            )
        )

    if settings.enable_web_search:
        default_max = settings.web_search_max_results

        def _web_search_bound(query: str, max_results: int = default_max) -> str:
            return web_search(query=query, max_results=max_results)

        registry.register(
            ToolSpec(
                name="web_search",
                description=(
                    "Search the live web using DuckDuckGo for recent events, facts, "
                    "documentation, prices, or links."
                ),
                parameters={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query string.",
                        },
                        "max_results": {
                            "type": "integer",
                            "description": "Maximum number of results to return (1-10).",
                            "default": default_max,
                        },
                    },
                    "required": ["query"],
                },
                func=_web_search_bound,
            )
        )

    if settings.enable_wikipedia:
        registry.register(
            ToolSpec(
                name="wikipedia_summary",
                description="Look up a concise factual summary and URL for a topic on Wikipedia.",
                parameters={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Topic or article title to look up.",
                        },
                        "sentences": {
                            "type": "integer",
                            "description": "Number of summary sentences to return (1-10).",
                            "default": 4,
                        },
                    },
                    "required": ["query"],
                },
                func=wikipedia_summary,
            )
        )

    if settings.enable_python_sandbox:
        sandbox_timeout = settings.python_sandbox_timeout

        def _run_python_bound(code: str) -> str:
            return run_python(code=code, timeout=sandbox_timeout)

        registry.register(
            ToolSpec(
                name="run_python",
                description=(
                    "Run a short, restricted Python script for multi-step calculations, "
                    "data analysis, sorting, or text processing. Only safe standard library "
                    "modules (math, statistics, random, datetime, decimal, fractions, itertools, "
                    "functools, collections, json, re, string) are allowed. Use print() to output results."
                ),
                parameters={
                    "type": "object",
                    "properties": {
                        "code": {
                            "type": "string",
                            "description": "Python code to execute. Call print(...) to show output.",
                        }
                    },
                    "required": ["code"],
                },
                func=_run_python_bound,
            )
        )

    return registry

