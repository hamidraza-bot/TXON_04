#!/usr/bin/env python3
"""
TXON_04 — Rule-Based AI Assistant (terminal interface)
========================================================

Interactive command-line chat loop built on the shared core in
``assistant.py``. Run it with:

    python cli.py

Commands (also work as slash-commands inside the chat):
    /help     — show what the assistant can do
    /history  — show the last N turns (default 10; use /history 5)
    /clear    — clear the conversation memory
    /quit     — exit the chat (also: quit, exit, bye)

Every helper call prints a clear ``[tool]`` status line, e.g.
``[tool] calculator called: 12 * 8 = 96``.
"""

import sys

import assistant
from assistant import (
    clear_memory,
    memory_size,
    show_history,
)

BANNER = r"""
╔══════════════════════════════════════════════════════════════╗
║                  🤖  TXON ASSISTANT  🤖                     ║
║        Rule-Based AI Assistant with Basic Utilities          ║
║            TXON Internship · Level-01 · Week 4               ║
╠══════════════════════════════════════════════════════════════╣
║  I can calculate maths, show demo weather, and tell you      ║
║  the date and time. Type /help to see everything I do.       ║
║  Commands: /help  /history [n]  /clear  /quit               ║
╚══════════════════════════════════════════════════════════════╝
"""


def print_history(n: int = 10) -> None:
    """Print the last ``n`` turns of conversation memory."""
    turns = show_history(n)
    if not turns:
        print("Assistant: No conversation history yet — memory is empty.")
        return
    print(f"Assistant: Last {len(turns)} turn(s) in memory:")
    for turn in turns:
        who = "You" if turn["role"] == "user" else "Assistant"
        print(f"  [{turn['time']}] {who}: {turn['content']}")


def handle_command(command: str) -> bool:
    """Handle a slash-command. Returns True if the loop should exit."""
    parts = command.strip().split()
    cmd = parts[0].lower()

    if cmd in ("/quit", "/exit", "/bye"):
        print("Assistant: Goodbye! Thanks for chatting with TXON Assistant.")
        return True
    if cmd == "/help":
        print(assistant.HELP_REPLY)
        return False
    if cmd == "/history":
        n = 10
        if len(parts) > 1:
            try:
                n = int(parts[1])
            except ValueError:
                print("Assistant: Usage: /history [n] — e.g. /history 5")
                return False
        print_history(n)
        return False
    if cmd == "/clear":
        clear_memory()
        print("Assistant: Memory cleared. Starting fresh!")
        return False

    print(f"Assistant: Unknown command '{cmd}'. Try /help.")
    return False


def main() -> int:
    """Run the interactive chat loop."""
    print(BANNER)
    if assistant.openai_enabled():
        print("[info] OpenAI mode is ON (OPENAI_API_KEY is set).")
    else:
        print("[info] Rule-based mode — no API key needed. "
              "Set OPENAI_API_KEY to enable optional OpenAI replies.")
    print("Assistant: Hello! I'm TXON Assistant. How can I help you today?")

    while True:
        try:
            user_input = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAssistant: Goodbye! Thanks for chatting with TXON Assistant.")
            return 0

        if not user_input:
            continue

        if user_input.startswith("/"):
            if handle_command(user_input):
                return 0
            continue

        reply = assistant.respond(user_input)
        print(f"Assistant: {reply}")

        # Exit words ("bye", "quit", ...) end the loop after the reply.
        if assistant.detect_intent(user_input) == "exit":
            return 0

        # Small footer so the user can see the memory growing.
        print(f"[memory] {memory_size()} turn(s) stored.")


if __name__ == "__main__":
    sys.exit(main())
