"""Unit tests for the new tools, memory manager, exporter, and prompt modes."""

from __future__ import annotations

from pathlib import Path

from agent.exporter import export_as_json, export_as_markdown, export_as_text
from agent.memory import (
    delete_conversation,
    list_conversations,
    load_conversation,
    save_conversation,
)
from agent.prompts import build_system_prompt
from config import Settings
from tools.json_tool import json_helper
from tools.notes_tool import manage_notes
from tools.registry import build_default_registry
from tools.text_tool import text_tool
from tools.unit_converter import convert_units


class TestUnitConverter:
    def test_length_and_temperature(self) -> None:
        assert "1 km" in convert_units(1, "km", "m")
        assert "1000" in convert_units(1, "km", "m")
        assert "212" in convert_units(100, "C", "F")
        assert "0" in convert_units(273.15, "K", "C")

    def test_data_storage(self) -> None:
        assert "1024" in convert_units(1, "GB", "MB")

    def test_incompatible_categories(self) -> None:
        assert "different categories" in convert_units(5, "km", "kg")


class TestNotesTool:
    def test_crud_lifecycle(self, tmp_path: Path) -> None:
        notes_file = tmp_path / "notes.json"
        assert "No saved notes" in manage_notes("list", notes_file=notes_file)
        assert "Saved note" in manage_notes(
            "save", title="Groceries", content="Milk, eggs", notes_file=notes_file
        )
        assert "Updated note" in manage_notes(
            "save", title="Groceries", content="Milk, eggs, bread", notes_file=notes_file
        )
        assert "bread" in manage_notes("search", query="bread", notes_file=notes_file)
        assert "Groceries" in manage_notes("list", notes_file=notes_file)
        assert "Deleted note" in manage_notes("delete", title="Groceries", notes_file=notes_file)
        assert "No saved notes" in manage_notes("list", notes_file=notes_file)


class TestJsonTool:
    def test_validate_format_minify_extract(self) -> None:
        sample = '{"user":{"name":"Ada"},"items":[10,20]}'
        assert "Valid JSON" in json_helper(sample, action="validate")
        assert "\n" in json_helper(sample, action="format")
        assert json_helper(sample, action="minify") == sample
        assert json_helper(sample, action="extract", path="user.name") == "Ada"
        assert json_helper(sample, action="extract", path="items.1") == "20"

    def test_invalid_json(self) -> None:
        assert "Invalid JSON" in json_helper("{bad}")


class TestTextTool:
    def test_stats_and_transforms(self) -> None:
        stats = text_tool("Hello world. Second sentence!", action="stats")
        assert "Words: 4" in stats
        assert text_tool("hello", action="upper") == "HELLO"
        assert text_tool("b\na\nc", action="sort_lines") == "a\nb\nc"
        assert text_tool("a\na\nb", action="dedupe_lines") == "a\nb"
        assert "42" in text_tool("value=42, other=9", action="extract_regex", pattern=r"\d+")


class TestMemoryAndExporter:
    def test_conversation_persistence(self, tmp_path: Path) -> None:
        messages = [
            {"role": "user", "content": "Hi"},
            {"role": "assistant", "content": "Hello!"},
        ]
        save_conversation("Test Session", messages, model="llama-3.3-70b-versatile", base_dir=tmp_path)
        assert "Test-Session" in list_conversations(base_dir=tmp_path)
        loaded = load_conversation("Test Session", base_dir=tmp_path)
        assert loaded is not None
        assert len(loaded["messages"]) == 2
        assert delete_conversation("Test Session", base_dir=tmp_path) is True
        assert load_conversation("Test Session", base_dir=tmp_path) is None

    def test_exporters(self) -> None:
        messages = [
            {"role": "user", "content": "2+2?"},
            {"role": "assistant", "content": "4", "steps": [{"tool_name": "calculator", "arguments": "{}", "result": "4"}]},
        ]
        assert '"model": "llama"' in export_as_json(messages, model="llama")
        md = export_as_markdown(messages, model="llama")
        assert "## User" in md
        assert "## Assistant" in md
        assert "calculator" in md
        txt = export_as_text(messages)
        assert "[USER]" in txt
        assert "[ASSISTANT]" in txt


class TestPromptsAndRegistry:
    def test_prompt_modes(self) -> None:
        coder_prompt = build_system_prompt(["run_python"], mode="coder")
        assert "idiomatic" in coder_prompt.lower()
        researcher_prompt = build_system_prompt(["web_search"], mode="researcher")
        assert "cite" in researcher_prompt.lower()

    def test_new_tools_registered(self) -> None:
        registry = build_default_registry(Settings())
        names = registry.list_names()
        for expected in ["convert_units", "manage_notes", "json_helper", "text_tool"]:
            assert expected in names
