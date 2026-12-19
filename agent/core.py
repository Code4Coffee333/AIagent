"""Core Groq tool-calling agent loop."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from agent.prompts import build_system_prompt
from config import Settings
from tools.registry import ToolRegistry, build_default_registry


@dataclass
class AgentStep:
    """Record of a single tool invocation made while answering a user turn."""

    tool_name: str
    arguments: str
    result: str


@dataclass
class AgentResponse:
    """Final response and metadata produced by GroqAgent.run()."""

    content: str
    steps: List[AgentStep] = field(default_factory=list)
    model: str = ""
    error: Optional[str] = None


StepCallback = Callable[[AgentStep], None]


def _format_api_error(exc: Exception) -> str:
    """Turn Groq/network exceptions into clear, user-friendly messages."""
    exc_name = type(exc).__name__
    message = str(exc)
    if "AuthenticationError" in exc_name or "401" in message:
        return (
            "Authentication failed: check that `GROQ_API_KEY` in `.env` (or the sidebar) "
            "is valid and active at https://console.groq.com/keys."
        )
    if "RateLimitError" in exc_name or "429" in message:
        return "Groq rate limit reached. Please wait a moment and try again."
    if "APIConnectionError" in exc_name:
        return "Could not connect to Groq API. Check your internet connection and try again."
    if "NotFoundError" in exc_name or "model_not_found" in message.lower():
        return f"Selected Groq model was not found or is unavailable: {message}"
    return f"Groq API error ({exc_name}): {message}"


def _sanitize_history(history: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """Keep only valid user/assistant text messages from UI conversation history."""
    cleaned: List[Dict[str, str]] = []
    for msg in history:
        role = msg.get("role")
        content = msg.get("content")
        if role in {"user", "assistant"} and isinstance(content, str) and content.strip():
            cleaned.append({"role": role, "content": content})
    return cleaned


def _pretty_json(raw: Any) -> str:
    if isinstance(raw, str):
        stripped = raw.strip()
        if not stripped:
            return "{}"
        try:
            return json.dumps(json.loads(stripped), indent=2)
        except json.JSONDecodeError:
            return stripped
    try:
        return json.dumps(raw, indent=2)
    except TypeError:
        return str(raw)


class GroqAgent:
    """Multi-step tool-calling agent backed by the Groq Chat Completions API."""

    def __init__(
        self,
        settings: Settings,
        registry: Optional[ToolRegistry] = None,
        client: Optional[Any] = None,
        system_prompt: Optional[str] = None,
    ) -> None:
        self.settings = settings
        self.registry = registry if registry is not None else build_default_registry(settings)
        self._client = client
        self.system_prompt = system_prompt

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        if not self.settings.has_valid_api_key:
            raise ValueError(
                "Missing GROQ_API_KEY. Set it in your `.env` file or enter it in the sidebar."
            )
        from groq import Groq  # type: ignore[import-not-found]

        self._client = Groq(api_key=self.settings.groq_api_key)
        return self._client

    def run(
        self,
        user_message: str,
        history: Optional[List[Dict[str, Any]]] = None,
        on_step: Optional[StepCallback] = None,
    ) -> AgentResponse:
        """Run the agent loop for a single user prompt and return the final response."""
        prompt = (user_message or "").strip()
        if not prompt:
            return AgentResponse(
                content="Please enter a message.",
                model=self.settings.groq_model,
                error="Empty prompt",
            )

        try:
            client = self._get_client()
        except ValueError as exc:
            msg = str(exc)
            return AgentResponse(content=msg, model=self.settings.groq_model, error=msg)
        except ImportError:
            msg = "The `groq` package is not installed. Run `pip install -r requirements.txt`."
            return AgentResponse(content=msg, model=self.settings.groq_model, error=msg)

        system_text = (
            self.system_prompt.strip()
            if self.system_prompt and self.system_prompt.strip()
            else build_system_prompt(
                self.registry.list_names(),
                mode=getattr(self.settings, "system_prompt_mode", "balanced"),
            )
        )

        messages: List[Dict[str, Any]] = [{"role": "system", "content": system_text}]
        if history:
            messages.extend(_sanitize_history(history))
        messages.append({"role": "user", "content": prompt})

        schemas = self.registry.get_schemas()
        steps: List[AgentStep] = []
        max_iterations = max(1, self.settings.max_agent_iterations)

        for _ in range(max_iterations):
            request_kwargs: Dict[str, Any] = {
                "model": self.settings.groq_model,
                "messages": messages,
                "temperature": self.settings.model_temperature,
                "max_tokens": self.settings.max_tokens,
            }
            if schemas:
                request_kwargs["tools"] = schemas
                request_kwargs["tool_choice"] = "auto"

            try:
                completion = client.chat.completions.create(**request_kwargs)
            except Exception as exc:
                friendly = _format_api_error(exc)
                return AgentResponse(
                    content=friendly,
                    steps=steps,
                    model=self.settings.groq_model,
                    error=friendly,
                )

            if not getattr(completion, "choices", None):
                msg = "Groq returned an empty response with no choices."
                return AgentResponse(
                    content=msg,
                    steps=steps,
                    model=self.settings.groq_model,
                    error=msg,
                )

            assistant_msg = completion.choices[0].message
            tool_calls = getattr(assistant_msg, "tool_calls", None) or []

            if not tool_calls:
                final_text = getattr(assistant_msg, "content", None) or ""
                if not final_text.strip():
                    final_text = "I completed the request, but the model returned an empty answer."
                return AgentResponse(
                    content=final_text,
                    steps=steps,
                    model=self.settings.groq_model,
                )

            # Append assistant tool-call turn as a clean JSON-serializable dict.
            serialized_tool_calls: List[Dict[str, Any]] = []
            for tc in tool_calls:
                serialized_tool_calls.append(
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments or "{}",
                        },
                    }
                )

            assistant_entry: Dict[str, Any] = {
                "role": "assistant",
                "tool_calls": serialized_tool_calls,
            }
            if getattr(assistant_msg, "content", None):
                assistant_entry["content"] = assistant_msg.content
            messages.append(assistant_entry)

            # Execute each requested tool call and append its result.
            for tc in tool_calls:
                tool_name = tc.function.name
                raw_args = tc.function.arguments or "{}"
                result = self.registry.execute(tool_name, raw_args)
                step = AgentStep(
                    tool_name=tool_name,
                    arguments=_pretty_json(raw_args),
                    result=result,
                )
                steps.append(step)
                if on_step is not None:
                    on_step(step)

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "name": tool_name,
                        "content": result,
                    }
                )

        # Max iterations reached — ask model once without tools for a final summary.
        try:
            summary_completion = client.chat.completions.create(
                model=self.settings.groq_model,
                messages=messages
                + [
                    {
                        "role": "user",
                        "content": (
                            "You reached the maximum number of tool steps. "
                            "Please summarize your best answer using the information gathered so far."
                        ),
                    }
                ],
                temperature=self.settings.model_temperature,
                max_tokens=self.settings.max_tokens,
            )
            final_text = summary_completion.choices[0].message.content or ""
            if final_text.strip():
                return AgentResponse(
                    content=final_text,
                    steps=steps,
                    model=self.settings.groq_model,
                )
        except Exception:
            pass

        return AgentResponse(
            content=(
                f"Reached the maximum number of tool iterations ({max_iterations}). "
                "Try narrowing your question or increasing MAX_AGENT_ITERATIONS."
            ),
            steps=steps,
            model=self.settings.groq_model,
            error="Max iterations reached",
        )

