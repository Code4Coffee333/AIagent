"""Unit tests covering config, tools, registry, and the GroqAgent loop."""

from __future__ import annotations

from types import SimpleNamespace

from agent.core import GroqAgent
from config import Settings
from tools.calculator import calculate
from tools.datetime_tool import get_current_datetime
from tools.python_sandbox import run_python
from tools.registry import build_default_registry


class TestCalculator:
    def test_arithmetic_and_functions(self) -> None:
        assert calculate("sqrt(144) + 2**5") == "sqrt(144) + 2**5 = 44"
        assert calculate("factorial(5)") == "factorial(5) = 120"
        assert calculate("round(pi, 2)") == "round(pi, 2) = 3.14"

    def test_division_by_zero(self) -> None:
        assert "Division by zero" in calculate("10 / 0")

    def test_blocks_unsafe_expressions(self) -> None:
        assert "Error" in calculate("__import__('os').system('echo hi')")
        assert "Error" in calculate("open('secret.txt').read()")

    def test_guards_huge_exponent(self) -> None:
        assert "limit" in calculate("9 ** 99999")


class TestDateTimeTool:
    def test_default_local_and_utc(self) -> None:
        output = get_current_datetime()
        assert "Local date/time:" in output
        assert "UTC date/time:" in output

    def test_utc_timezone(self) -> None:
        output = get_current_datetime("UTC")
        assert "UTC" in output

    def test_invalid_timezone(self) -> None:
        output = get_current_datetime("Mars/Olympus_Mons")
        assert "Unknown timezone" in output


class TestPythonSandbox:
    def test_runs_allowed_code(self) -> None:
        output = run_python("import statistics\nprint(statistics.mean([2, 4, 6]))")
        assert "Output:" in output
        assert "4" in output

    def test_blocks_disallowed_import(self) -> None:
        output = run_python("import os\nprint(os.listdir('.'))")
        assert "Blocked import" in output

    def test_blocks_open_builtin(self) -> None:
        output = run_python("f = open('x.txt', 'w')")
        assert "Blocked built-in" in output

    def test_blocks_dunder_attribute(self) -> None:
        output = run_python("print((1).__class__.__mro__)")
        assert "Blocked dunder" in output

    def test_enforces_timeout(self) -> None:
        output = run_python("while True:\n    pass", timeout=1)
        assert "timed out" in output


class TestConfigAndRegistry:
    def test_placeholder_api_key_invalid(self) -> None:
        assert not Settings(groq_api_key="your_groq_api_key_here").has_valid_api_key
        assert not Settings(groq_api_key="").has_valid_api_key
        assert Settings(groq_api_key="gsk_example_real_token").has_valid_api_key

    def test_registry_respects_toggles(self) -> None:
        settings = Settings(
            enable_calculator=True,
            enable_datetime=False,
            enable_web_search=False,
            enable_wikipedia=False,
            enable_python_sandbox=True,
            enable_unit_converter=False,
            enable_notes=False,
            enable_json_tool=False,
            enable_text_tool=False,
        )
        registry = build_default_registry(settings)
        assert registry.list_names() == ["calculator", "run_python"]
        assert len(registry.get_schemas()) == 2

    def test_registry_executes_and_handles_bad_json(self) -> None:
        registry = build_default_registry(Settings())
        assert "10" in registry.execute("calculator", '{"expression": "5 + 5"}')
        assert "Invalid JSON" in registry.execute("calculator", "{bad json")
        assert "not enabled" in registry.execute("missing_tool", "{}")


class _FakeCompletions:
    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self._responses.pop(0)


class _FakeClient:
    def __init__(self, responses):
        self.chat = SimpleNamespace(completions=_FakeCompletions(responses))


class TestGroqAgent:
    def test_missing_api_key_returns_error(self) -> None:
        agent = GroqAgent(settings=Settings(groq_api_key=""))
        response = agent.run("Hello")
        assert response.error is not None
        assert "GROQ_API_KEY" in response.content

    def test_tool_calling_loop(self) -> None:
        tool_call = SimpleNamespace(
            id="call_1",
            function=SimpleNamespace(name="calculator", arguments='{"expression": "6 * 7"}'),
        )
        first_reply = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=None, tool_calls=[tool_call]))]
        )
        second_reply = SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content="6 * 7 equals 42.", tool_calls=None)
                )
            ]
        )
        fake_client = _FakeClient([first_reply, second_reply])
        recorded_steps = []

        agent = GroqAgent(
            settings=Settings(
                groq_api_key="gsk_fake_key",
                enable_web_search=False,
                enable_wikipedia=False,
            ),
            client=fake_client,
        )
        response = agent.run("What is 6 * 7?", on_step=recorded_steps.append)

        assert response.error is None
        assert response.content == "6 * 7 equals 42."
        assert len(response.steps) == 1
        assert len(recorded_steps) == 1
        assert response.steps[0].tool_name == "calculator"
        assert "42" in response.steps[0].result
        assert len(fake_client.chat.completions.calls) == 2

    def test_no_tools_omits_tools_param(self) -> None:
        reply = SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="Hi there!", tool_calls=None))]
        )
        fake_client = _FakeClient([reply])
        settings = Settings(
            groq_api_key="gsk_fake_key",
            enable_calculator=False,
            enable_datetime=False,
            enable_web_search=False,
            enable_wikipedia=False,
            enable_python_sandbox=False,
            enable_unit_converter=False,
            enable_notes=False,
            enable_json_tool=False,
            enable_text_tool=False,
        )
        agent = GroqAgent(settings=settings, client=fake_client)
        response = agent.run("Say hi")

        assert response.content == "Hi there!"
        assert "tools" not in fake_client.chat.completions.calls[0]

