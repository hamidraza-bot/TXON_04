"""
TXON_04 — Rule-Based AI Assistant (Streamlit web interface)
=============================================================

Chat UI built on the same shared core as the terminal app
(``assistant.py``). Run it with:

    streamlit run app.py

Features:
* Chat history display (user / assistant bubbles).
* Text input, plus the same slash-commands as buttons:
  /help, /history, /clear, /quit.
* Sidebar showing the conversation memory size and the
  mock/demo weather notice.

No API key is needed — the assistant is fully rule-based by default.
Set the OPENAI_API_KEY environment variable to enable the optional
OpenAI fallback for messages no rule matches.
"""

import streamlit as st

import assistant
from assistant import (
    WEATHER_DEMO_NOTICE,
    clear_memory,
    memory_size,
    show_history,
)

st.set_page_config(
    page_title="TXON Assistant — Rule-Based AI",
    page_icon="🤖",
    layout="centered",
)

st.title("🤖 TXON Assistant")
st.caption(
    "Rule-Based AI Assistant with Basic Utilities · "
    "TXON Internship · Level-01 (Beginner) · Week 4"
)

# ---------------------------------------------------------------------------
# Sidebar — memory size + mock-data notice
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("About")
    st.write(
        "A rule-based assistant: it matches your message against simple "
        "rules — it does not truly understand language. Tools: safe "
        "calculator, demo weather lookup, and date/time helpers."
    )
    st.metric("Turns in memory", memory_size())
    st.info(f"⚠️ Weather data is mock/demo data. {WEATHER_DEMO_NOTICE}")
    if assistant.openai_enabled():
        st.success("OpenAI mode is ON (OPENAI_API_KEY set).")
    else:
        st.warning(
            "Rule-based mode — no API key. "
            "Set OPENAI_API_KEY to enable optional OpenAI replies."
        )
    st.divider()
    st.subheader("Quick commands")
    if st.button("Show help (/help)"):
        st.session_state["pending_command"] = "/help"
    if st.button("Show history (/history)"):
        st.session_state["pending_command"] = "/history"
    if st.button("Clear memory (/clear)"):
        clear_memory()
        st.session_state["messages"] = []
        st.success("Memory cleared.")
        st.rerun()

# ---------------------------------------------------------------------------
# Session state — chat messages shown in the UI
# ---------------------------------------------------------------------------
if "messages" not in st.session_state:
    st.session_state["messages"] = [
        {
            "role": "assistant",
            "content": (
                "Hello! I'm TXON Assistant. I can calculate maths, "
                "show demo weather, and tell you the date and time. "
                "Try 'calculate 12 * 8' or 'weather in Lahore' — "
                "or use the quick commands in the sidebar."
            ),
        }
    ]

# ---------------------------------------------------------------------------
# Chat history display
# ---------------------------------------------------------------------------
for msg in st.session_state["messages"]:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# ---------------------------------------------------------------------------
# Handle a pending sidebar command, or a typed message
# ---------------------------------------------------------------------------
pending = st.session_state.pop("pending_command", None)
user_text = st.chat_input("Type a message, or /help, /history, /clear, /quit …")

if pending == "/help":
    st.session_state["messages"].append(
        {"role": "assistant", "content": assistant.HELP_REPLY}
    )
    st.rerun()
elif pending == "/history":
    turns = show_history(10)
    if not turns:
        history_text = "No conversation history yet — memory is empty."
    else:
        lines = [
            f"[{t['time']}] {'You' if t['role'] == 'user' else 'Assistant'}: {t['content']}"
            for t in turns
        ]
        history_text = "Last turns in memory:\n" + "\n".join(lines)
    st.session_state["messages"].append(
        {"role": "assistant", "content": history_text}
    )
    st.rerun()
elif user_text:
    text = user_text.strip()
    if text.lower() in ("/quit", "/exit", "/bye", "quit", "exit", "bye"):
        st.session_state["messages"].append(
            {"role": "user", "content": text}
        )
        st.session_state["messages"].append(
            {
                "role": "assistant",
                "content": "Goodbye! Thanks for chatting with TXON Assistant.",
            }
        )
        st.rerun()
    elif text.lower() == "/help":
        st.session_state["messages"].append({"role": "user", "content": text})
        st.session_state["messages"].append(
            {"role": "assistant", "content": assistant.HELP_REPLY}
        )
        st.rerun()
    elif text.lower().startswith("/history"):
        parts = text.split()
        n = 10
        if len(parts) > 1:
            try:
                n = int(parts[1])
            except ValueError:
                n = 10
        turns = show_history(n)
        if not turns:
            history_text = "No conversation history yet — memory is empty."
        else:
            lines = [
                f"[{t['time']}] {'You' if t['role'] == 'user' else 'Assistant'}: {t['content']}"
                for t in turns
            ]
            history_text = "Last turns in memory:\n" + "\n".join(lines)
        st.session_state["messages"].append({"role": "user", "content": text})
        st.session_state["messages"].append(
            {"role": "assistant", "content": history_text}
        )
        st.rerun()
    elif text.lower() == "/clear":
        clear_memory()
        st.session_state["messages"] = [
            {
                "role": "assistant",
                "content": "Memory cleared. Starting fresh! How can I help?",
            }
        ]
        st.rerun()
    elif text.startswith("/"):
        st.session_state["messages"].append({"role": "user", "content": text})
        st.session_state["messages"].append(
            {
                "role": "assistant",
                "content": f"Unknown command '{text}'. Try /help.",
            }
        )
        st.rerun()
    else:
        reply = assistant.respond(text)
        st.session_state["messages"].append({"role": "user", "content": text})
        st.session_state["messages"].append(
            {"role": "assistant", "content": reply}
        )
        st.rerun()
