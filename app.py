"""Streamlit web interface for the Groq Tool-Calling AI Agent."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import datetime
from typing import Any, Dict, List

import streamlit as st

from agent.core import AgentStep, GroqAgent
from config import AVAILABLE_MODELS, ENV_FILE, Settings, load_settings


st.set_page_config(
    page_title="Groq AI Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _init_session_state() -> None:
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "pending_prompt" not in st.session_state:
        st.session_state.pending_prompt = None
    if "env_settings" not in st.session_state:
        st.session_state.env_settings = load_settings(override=False)


def _render_tool_steps(steps: List[Dict[str, Any]]) -> None:
    if not steps:
        return
    label = f"Tool activity ({len(steps)} call{'s' if len(steps) != 1 else ''})"
    with st.expander(label, expanded=False):
        for idx, step in enumerate(steps, start=1):
            st.markdown(f"**{idx}. `{step['tool_name']}`**")
            st.caption("Arguments")
            st.code(step["arguments"], language="json")
            st.caption("Output")
            st.code(step["result"], language="text")
            if idx < len(steps):
                st.divider()


def _build_sidebar(base_settings: Settings) -> Settings:
    with st.sidebar:
        st.title("Groq AI Agent")
        st.caption("Tool-calling assistant powered by Groq & Streamlit")

        if st.button("Reload .env", help="Reload configuration values from .env"):
            st.session_state.env_settings = load_settings(override=True)
            st.rerun()

        st.divider()
        st.subheader("API Configuration")

        env_key_ready = base_settings.has_valid_api_key
        key_help = (
            "Loaded from .env. Leave blank to keep using your .env key, "
            "or paste a temporary key for this session only."
            if env_key_ready
            else "Paste your Groq API key (gsk_...) for this session, or add it to .env."
        )
        session_key = st.text_input(
            "Groq API Key Override",
            value="",
            type="password",
            placeholder="Loaded from .env" if env_key_ready else "gsk_...",
            help=key_help,
        )
        effective_api_key = session_key.strip() or base_settings.groq_api_key

        if session_key.strip():
            st.success("Using session API key override.")
        elif env_key_ready:
            st.success("API key loaded from `.env`.")
        else:
            st.warning(
                f"No valid `GROQ_API_KEY` found yet. Edit `{ENV_FILE.name}` or paste a key above."
            )

        st.divider()
        st.subheader("Model Settings")

        model_ids = [item[0] for item in AVAILABLE_MODELS]
        model_labels = {item[0]: item[1] for item in AVAILABLE_MODELS}
        if base_settings.groq_model not in model_ids:
            model_ids.insert(0, base_settings.groq_model)
            model_labels[base_settings.groq_model] = f"{base_settings.groq_model} (Custom)"

        selected_model = st.selectbox(
            "Model",
            options=model_ids,
            index=model_ids.index(base_settings.groq_model),
            format_func=lambda m: model_labels.get(m, m),
        )
        temperature = st.slider(
            "Temperature",
            min_value=0.0,
            max_value=1.5,
            value=float(min(1.5, base_settings.model_temperature)),
            step=0.05,
        )
        max_tokens = st.number_input(
            "Max Tokens",
            min_value=128,
            max_value=16384,
            value=int(min(16384, base_settings.max_tokens)),
            step=128,
        )
        max_iterations = st.number_input(
            "Max Tool Steps",
            min_value=1,
            max_value=20,
            value=int(base_settings.max_agent_iterations),
            step=1,
        )

        st.divider()
        st.subheader("Tools")
        enable_calculator = st.toggle("Calculator", value=base_settings.enable_calculator)
        enable_datetime = st.toggle("Date & Time", value=base_settings.enable_datetime)
        enable_web_search = st.toggle("Web Search (DuckDuckGo)", value=base_settings.enable_web_search)
        enable_wikipedia = st.toggle("Wikipedia Summary", value=base_settings.enable_wikipedia)
        enable_python_sandbox = st.toggle(
            "Python Sandbox",
            value=base_settings.enable_python_sandbox,
            help="Runs short restricted Python snippets with a timeout.",
        )

        st.divider()
        st.subheader("Conversation")
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Clear Chat"):
                st.session_state.messages = []
                st.session_state.pending_prompt = None
                st.rerun()
        with col2:
            export_payload = json.dumps(
                {
                    "exported_at": datetime.now().isoformat(),
                    "model": selected_model,
                    "messages": st.session_state.messages,
                },
                indent=2,
            )
            st.download_button(
                "Export JSON",
                data=export_payload,
                file_name="groq_agent_chat.json",
                mime="application/json",
                disabled=not st.session_state.messages,
            )

        return replace(
            base_settings,
            groq_api_key=effective_api_key,
            groq_model=selected_model,
            model_temperature=float(temperature),
            max_tokens=int(max_tokens),
            max_agent_iterations=int(max_iterations),
            enable_calculator=bool(enable_calculator),
            enable_datetime=bool(enable_datetime),
            enable_web_search=bool(enable_web_search),
            enable_wikipedia=bool(enable_wikipedia),
            enable_python_sandbox=bool(enable_python_sandbox),
        )


def _render_example_prompts() -> None:
    st.markdown("### Try asking:")
    examples = [
        "What is the current date and time in Asia/Kolkata and UTC?",
        "Calculate sqrt(123456) * pi**2 rounded to 4 decimals.",
        "Search the web for the latest Python release highlights.",
        "Use Wikipedia to summarize the Transformer neural network architecture.",
        "Run Python to compute the first 12 Fibonacci numbers and their mean.",
    ]
    cols = st.columns(2)
    for idx, example in enumerate(examples):
        with cols[idx % 2]:
            if st.button(example, key=f"example_{idx}"):
                st.session_state.pending_prompt = example
                st.rerun()


def main() -> None:
    _init_session_state()
    runtime_settings = _build_sidebar(st.session_state.env_settings)

    st.title("Groq AI Agent")
    enabled = runtime_settings.enabled_tool_names()
    tools_label = ", ".join(f"`{name}`" for name in enabled) if enabled else "None"
    st.caption(f"Model: `{runtime_settings.groq_model}` | Enabled tools: {tools_label}")

    if not runtime_settings.has_valid_api_key:
        st.info(
            "Get a Groq API key from https://console.groq.com/keys, add it to `.env` as "
            "`GROQ_API_KEY=gsk_...`, or paste it in the sidebar to start chatting."
        )

    if not st.session_state.messages:
        _render_example_prompts()

    # Render previous chat messages
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            if msg["role"] == "assistant" and msg.get("steps"):
                _render_tool_steps(msg["steps"])
            st.markdown(msg["content"])

    # Determine next prompt from chat input or example button click
    user_prompt = st.chat_input("Ask anything or request a tool (math, search, Wikipedia, Python)...")
    if not user_prompt and st.session_state.pending_prompt:
        user_prompt = st.session_state.pending_prompt
        st.session_state.pending_prompt = None

    if not user_prompt:
        return

    history_before_turn = list(st.session_state.messages)
    st.session_state.messages.append({"role": "user", "content": user_prompt})
    with st.chat_message("user"):
        st.markdown(user_prompt)

    with st.chat_message("assistant"):
        agent = GroqAgent(settings=runtime_settings)
        live_steps: List[Dict[str, Any]] = []

        with st.status("Thinking...", expanded=False) as status:
            def _handle_step(step: AgentStep) -> None:
                live_steps.append(
                    {
                        "tool_name": step.tool_name,
                        "arguments": step.arguments,
                        "result": step.result,
                    }
                )
                status.update(
                    label=f"Running `{step.tool_name}` ({len(live_steps)} step{'s' if len(live_steps) != 1 else ''})...",
                    state="running",
                )
                status.markdown(f"**`{step.tool_name}`**")
                status.code(step.arguments, language="json")
                status.code(step.result, language="text")

            response = agent.run(
                user_message=user_prompt,
                history=history_before_turn,
                on_step=_handle_step,
            )

            if response.error:
                status.update(label=f"Stopped: {response.error}", state="error", expanded=False)
            elif live_steps:
                status.update(
                    label=f"Completed using {len(live_steps)} tool call{'s' if len(live_steps) != 1 else ''}",
                    state="complete",
                    expanded=False,
                )
            else:
                status.update(label="Answered directly", state="complete", expanded=False)

        if response.error:
            st.error(response.content)
        else:
            st.markdown(response.content)

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": response.content,
            "steps": live_steps,
            "model": response.model,
        }
    )


if __name__ == "__main__":
    main()

