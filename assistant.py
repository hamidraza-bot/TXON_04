"""
TXON_04 — Rule-Based AI Assistant with Basic Utilities
========================================================

Shared core module used by both the terminal interface (cli.py) and the
Streamlit web interface (app.py).

What this module does
---------------------
* Rule-based intent matching — keyword/regex rules, no ML model involved.
  Intents: greeting, help, capabilities, small talk, time/date,
  calculator, weather, exit, and a fallback "unknown" intent.
* Conversation memory — every turn is appended to a plain Python list
  (``conversation_history``). ``show_history(n)`` returns the last N turns.
* Three helper tools, each printing a clear ``[tool]`` status line:
    1. ``safe_calculate`` — evaluates maths with ``ast`` parsing ONLY.
       No ``eval()`` of arbitrary code. Supports + - * / ** % ( ) and a
       small allow-list of math functions (sqrt, abs, round, min, max).
    2. ``get_weather`` — MOCK / DEMO data only. A fixed dict of sample
       values for a handful of cities. Every weather reply says it is
       sample/demo data — it is NOT a live forecast.
    3. ``date_time_info`` — current date and time, day of week, and
       days-until a given date.
* Optional OpenAI mode — only used when the environment variable
  ``OPENAI_API_KEY`` is set. Off by default; the assistant is fully
  rule-based when no key is present. (Requires the optional ``openai``
  package; see requirements.txt.)

Author: Hamid Raza — TXON Internship, Level-01 (Beginner), Week 4.
"""

from __future__ import annotations

import ast
import datetime
import math
import os
import re

# ---------------------------------------------------------------------------
# Optional OpenAI mode (off by default)
# ---------------------------------------------------------------------------
# The assistant works 100% rule-based without any API key. If the user sets
# OPENAI_API_KEY, free-form replies may be delegated to OpenAI as a fallback
# for messages no rule matches. The import is lazy so the module never fails
# when the optional `openai` package is not installed.

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")


def openai_enabled() -> bool:
    """True only when an API key is configured (optional mode)."""
    return bool(OPENAI_API_KEY)


def _openai_reply(user_text: str, history: list[dict]) -> str | None:
    """Ask OpenAI for a free-form reply. Returns None on any failure."""
    if not openai_enabled():
        return None
    try:
        from openai import OpenAI  # lazy import; package is optional

        client = OpenAI(api_key=OPENAI_API_KEY)
        messages = [
            {
                "role": "system",
                "content": (
                    "You are a helpful, concise rule-based-style assistant "
                    "called TXON Assistant. Answer briefly and helpfully."
                ),
            }
        ]
        for turn in history[-6:]:  # keep only recent context
            messages.append({"role": turn["role"], "content": turn["content"]})
        messages.append({"role": "user", "content": user_text})
        response = client.chat.completions.create(
            model=OPENAI_MODEL, messages=messages, max_tokens=300
        )
        reply = response.choices[0].message.content.strip()
        print(f"[tool] openai called (model={OPENAI_MODEL}): reply generated")
        return reply
    except Exception as exc:  # never crash the assistant on an API failure
        print(f"[tool] openai call failed: {exc}")
        return None


# ---------------------------------------------------------------------------
# Conversation memory
# ---------------------------------------------------------------------------
# A plain list of turns. Each turn: {"role": "user"|"assistant",
# "content": str, "time": "HH:MM:SS"}. Both interfaces share this list.

conversation_history: list[dict] = []


def add_to_memory(role: str, content: str) -> None:
    """Append one turn to the conversation memory."""
    conversation_history.append(
        {
            "role": role,
            "content": content,
            "time": datetime.datetime.now().strftime("%H:%M:%S"),
        }
    )


def show_history(n: int = 10) -> list[dict]:
    """Return the last ``n`` turns from conversation memory."""
    if n <= 0:
        return []
    return conversation_history[-n:]


def clear_memory() -> None:
    """Empty the conversation memory."""
    conversation_history.clear()
    print("[memory] conversation memory cleared")


def memory_size() -> int:
    """Number of turns currently stored in memory."""
    return len(conversation_history)


# ---------------------------------------------------------------------------
# Helper 1 — Safe calculator (ast parsing only, NO eval())
# ---------------------------------------------------------------------------

# Allowed AST node types and functions. Anything else is rejected.
_ALLOWED_BINOPS = {
    ast.Add: "+",
    ast.Sub: "-",
    ast.Mult: "*",
    ast.Div: "/",
    ast.Mod: "%",
    ast.Pow: "**",
}
_ALLOWED_UNARYOPS = {ast.UAdd: "+", ast.USub: "-"}
_ALLOWED_FUNCS = {
    "sqrt": math.sqrt,
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
}


def _eval_node(node: ast.AST) -> float:
    """Recursively evaluate one AST node. Raises ValueError on anything
    that is not an allowed number, operator, or allow-listed function."""
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)) and not isinstance(
            node.value, bool
        ):
            return node.value
        raise ValueError(f"unsupported constant: {node.value!r}")
    if isinstance(node, ast.BinOp):
        op = _ALLOWED_BINOPS.get(type(node.op))
        if op is None:
            raise ValueError(f"operator not allowed: {type(node.op).__name__}")
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            if right == 0:
                raise ValueError("division by zero")
            return left / right
        if isinstance(node.op, ast.Mod):
            if right == 0:
                raise ValueError("modulo by zero")
            return left % right
        if isinstance(node.op, ast.Pow):
            return left**right
    if isinstance(node, ast.UnaryOp):
        if type(node.op) not in _ALLOWED_UNARYOPS:
            raise ValueError(f"operator not allowed: {type(node.op).__name__}")
        value = _eval_node(node.operand)
        return +value if isinstance(node.op, ast.UAdd) else -value
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise ValueError("only plain function names are allowed")
        func = _ALLOWED_FUNCS.get(node.func.id)
        if func is None:
            raise ValueError(
                f"function not allowed: {node.func.id!r} "
                f"(allowed: {', '.join(sorted(_ALLOWED_FUNCS))})"
            )
        if node.keywords:
            raise ValueError("keyword arguments are not allowed")
        args = [_eval_node(arg) for arg in node.args]
        return func(*args)
    raise ValueError(f"unsupported expression: {type(node).__name__}")


def safe_calculate(expression: str) -> tuple[bool, str]:
    """Safely evaluate a maths expression.

    Returns ``(True, result_string)`` on success or
    ``(False, error_message)`` when the expression is invalid or unsafe.
    Never uses ``eval()`` / ``exec()``.
    """
    expr = expression.strip()
    if not expr:
        return False, "Empty expression — nothing to calculate."
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        print(f"[tool] calculator called: {expr!r} -> rejected (syntax error)")
        return False, f"I couldn't parse that expression ({exc.msg})."
    try:
        result = _eval_node(tree)
    except (ValueError, ZeroDivisionError, OverflowError) as exc:
        print(f"[tool] calculator called: {expr!r} -> rejected ({exc})")
        return False, f"I can't calculate that: {exc}."
    except Exception as exc:  # e.g. math domain error from sqrt(-1)
        print(f"[tool] calculator called: {expr!r} -> rejected ({exc})")
        return False, f"I can't calculate that: {exc}."
    # Tidy output: show integers without a trailing ".0".
    if isinstance(result, float) and result.is_integer():
        result_str = str(int(result))
    else:
        result_str = str(result)
    print(f"[tool] calculator called: {expr} = {result_str}")
    return True, result_str


# ---------------------------------------------------------------------------
# Helper 2 — Weather lookup (MOCK / DEMO data only)
# ---------------------------------------------------------------------------
# IMPORTANT: these are fixed sample values for demonstration purposes.
# They are NOT live weather data and must never be presented as real.
# Every weather reply built from this dict carries the demo notice.

MOCK_WEATHER: dict[str, dict[str, str | int]] = {
    "sahiwal": {"city": "Sahiwal", "temp_c": 31, "condition": "Sunny", "humidity": 42},
    "lahore": {"city": "Lahore", "temp_c": 33, "condition": "Hazy sunshine", "humidity": 38},
    "karachi": {"city": "Karachi", "temp_c": 30, "condition": "Partly cloudy", "humidity": 61},
    "islamabad": {"city": "Islamabad", "temp_c": 27, "condition": "Clear sky", "humidity": 48},
    "london": {"city": "London", "temp_c": 14, "condition": "Light rain", "humidity": 78},
    "new york": {"city": "New York", "temp_c": 19, "condition": "Cloudy", "humidity": 55},
}

WEATHER_DEMO_NOTICE = (
    "Note: this is sample/demo weather data, not a live forecast."
)


def get_weather(city: str) -> tuple[bool, str]:
    """Return a weather reply for ``city`` from the mock dataset.

    Returns ``(True, reply)`` when the city is known, otherwise
    ``(False, error_message)`` listing the supported demo cities.
    """
    key = city.strip().lower()
    data = MOCK_WEATHER.get(key)
    if data is None:
        known = ", ".join(d["city"] for d in MOCK_WEATHER.values())
        print(f"[tool] weather called: {city!r} -> not in mock data")
        return (
            False,
            f"I don't have demo weather data for {city.strip() or 'that city'}. "
            f"Try one of these demo cities: {known}. {WEATHER_DEMO_NOTICE}",
        )
    reply = (
        f"Weather in {data['city']}: {data['temp_c']}°C, "
        f"{data['condition']}, humidity {data['humidity']}%. "
        f"{WEATHER_DEMO_NOTICE}"
    )
    print(
        f"[tool] weather called: {data['city']} -> "
        f"{data['temp_c']}°C, {data['condition']} (mock/demo data)"
    )
    return True, reply


# ---------------------------------------------------------------------------
# Helper 3 — Date / time
# ---------------------------------------------------------------------------

def date_time_info() -> str:
    """Current date, time and day of the week."""
    now = datetime.datetime.now()
    info = (
        f"Today is {now.strftime('%A, %d %B %Y')}, "
        f"and the time is {now.strftime('%I:%M %p')} "
        f"({now.strftime('%H:%M:%S')} local time)."
    )
    print(f"[tool] datetime called: {now.strftime('%Y-%m-%d %H:%M:%S %A')}")
    return info


def days_until(date_text: str) -> tuple[bool, str]:
    """Days from today until ``date_text`` (``YYYY-MM-DD`` or ``DD-MM-YYYY``).

    Returns ``(True, reply)`` or ``(False, error_message)``.
    """
    text = date_text.strip()
    target = None
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            target = datetime.datetime.strptime(text, fmt).date()
            break
        except ValueError:
            continue
    if target is None:
        print(f"[tool] days-until called: {text!r} -> rejected (bad date format)")
        return (
            False,
            "Please give the date as YYYY-MM-DD, e.g. 'days until 2026-12-25'.",
        )
    today = datetime.date.today()
    delta = (target - today).days
    print(f"[tool] days-until called: {text} -> {delta} day(s)")
    if delta == 0:
        return True, f"{target.strftime('%d %B %Y')} is today!"
    if delta > 0:
        return (
            True,
            f"{target.strftime('%d %B %Y')} is in {delta} day(s) "
            f"({target.strftime('%A')}).",
        )
    return (
        True,
        f"{target.strftime('%d %B %Y')} was {-delta} day(s) ago "
        f"({target.strftime('%A')}).",
    )


# ---------------------------------------------------------------------------
# Intent matching (rule-based)
# ---------------------------------------------------------------------------
# Each intent is a list of regex patterns checked in order. The first match
# wins. "unknown" is the fallback when nothing matches.

INTENT_PATTERNS: dict[str, list[str]] = {
    "exit": [
        r"\b(quit|exit|bye|goodbye|good bye|see you|close)\b",
    ],
    "greeting": [
        r"\b(hello|hi|hey|hiya|assalam|aoa|salam|good morning|good afternoon|good evening)\b",
    ],
    "help": [
        r"\b(help|commands|how do i use|options)\b",
        r"^/help$",
    ],
    "capabilities": [
        r"\b(what can you do|your capabilities|your features|who are you|what are you|about yourself)\b",
    ],
    "small_talk": [
        r"\b(how are you|how's it going|how are u|what's up|whats up|how do you feel)\b",
        r"\b(thank you|thanks|thankyou|shukran|shukriya)\b",
        r"\b(your name|who made you|who created you)\b",
    ],
    "calculator": [
        r"\b(calculate|calc|compute|what is|what's|solve)\b.*[\d\+\-\*/\%\(\)]",
        r"^[\d\s\+\-\*/\%\.\(\)]+$",
        r"\b(sqrt|square root) of\b",
    ],
    "weather": [
        r"\bweather\b",
        r"\b(temperature|temp|forecast|rain|sunny|cloudy)\b.*\bin\b",
    ],
    "date_time": [
        r"\b(time|date|today|day is it|what day)\b",
        r"\bdays? until\b",
    ],
}

# Matches a date string inside a "days until ..." message.
_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2}|\d{2}-\d{2}-\d{4}|\d{2}/\d{2}/\d{4})")
# Matches a city name after "weather in/for <city>".
_CITY_RE = re.compile(r"weather\s+(?:in|for|of)\s+([a-zA-Z ]+?)(?:\?|\.|$)", re.IGNORECASE)
# Matches a maths expression after "calculate / what is / solve ...".
_EXPR_RE = re.compile(
    r"(?:calculate|calc|compute|solve|what is|what's)\s+(.+?)(?:\?|\.|$)",
    re.IGNORECASE,
)


def detect_intent(text: str) -> str:
    """Return the intent name for ``text`` (first matching rule wins)."""
    lowered = text.strip().lower()
    for intent, patterns in INTENT_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, lowered):
                return intent
    return "unknown"


# Static replies for the simple intents.
GREETING_REPLY = (
    "Hello! I'm TXON Assistant, a rule-based AI assistant. "
    "I can calculate maths, show demo weather, tell you the date and time, "
    "and chat a little. Type /help to see what I can do."
)
HELP_REPLY = (
    "Here's what I can do:\n"
    "• Greet me — say 'hello' or 'hi'\n"
    "• Calculate — e.g. 'calculate 12 * 8' or 'what is (5 + 3) ** 2?'\n"
    "• Weather (demo data) — e.g. 'weather in Lahore'\n"
    "• Date & time — e.g. 'what time is it?' or 'days until 2026-12-25'\n"
    "• Small talk — e.g. 'how are you?' or 'thank you'\n"
    "• /history — show the last turns of our conversation\n"
    "• /clear — clear the conversation memory\n"
    "• /quit — end the chat"
)
CAPABILITIES_REPLY = (
    "I'm a rule-based assistant built for TXON Task 04 (Level-01, Week 4). "
    "I match your message against simple rules — I don't truly understand "
    "language. My tools are: a safe calculator, demo weather lookup, and "
    "date/time helpers. I also remember our conversation in this session."
)
SMALL_TALK_REPLIES = {
    "how are you": (
        "I'm running smoothly, thanks for asking! "
        "How can I help you today?"
    ),
    "thank": "You're welcome! Anything else I can help with?",
    "name": (
        "I'm TXON Assistant, built by Hamid Raza for the TXON internship "
        "(Level-01, Week 4). My creator is Hamid Raza."
    ),
}
UNKNOWN_REPLY = (
    "I didn't understand that — I'm a simple rule-based assistant, so I "
    "only know a few kinds of messages. Type /help to see what I can do, "
    "or try 'calculate 12 * 8' or 'weather in Lahore'."
)


def _small_talk_reply(text: str) -> str:
    lowered = text.lower()
    if "how are you" in lowered or "how's it going" in lowered or "what's up" in lowered:
        return SMALL_TALK_REPLIES["how are you"]
    if "thank" in lowered:
        return SMALL_TALK_REPLIES["thank"]
    if "your name" in lowered or "who made you" in lowered or "who created you" in lowered:
        return SMALL_TALK_REPLIES["name"]
    return "Nice chatting with you! Is there anything I can help with?"


def _extract_expression(text: str) -> str | None:
    """Pull the maths expression out of a calculator message, if any."""
    stripped = text.strip()
    # A bare expression like "12 * 8" or "(5 + 3) ** 2".
    if re.fullmatch(r"[\d\s\+\-\*/\%\.\(\)]+", stripped):
        return stripped
    match = _EXPR_RE.search(stripped)
    if match:
        return match.group(1).strip()
    sqrt_match = re.search(r"(sqrt\s*\(?\s*[\d\.]+)", stripped, re.IGNORECASE)
    if sqrt_match:
        return sqrt_match.group(1)
    return None


def respond(user_text: str) -> str:
    """Main entry point: detect the intent, run the right helper, and
    return the assistant's reply. Also records the turn in memory."""
    text = user_text.strip()
    if not text:
        return "Please type something — or /help to see what I can do."

    intent = detect_intent(text)

    if intent == "exit":
        reply = "Goodbye! Thanks for chatting with TXON Assistant."
    elif intent == "greeting":
        reply = GREETING_REPLY
    elif intent == "help":
        reply = HELP_REPLY
    elif intent == "capabilities":
        reply = CAPABILITIES_REPLY
    elif intent == "small_talk":
        reply = _small_talk_reply(text)
    elif intent == "calculator":
        expr = _extract_expression(text)
        if expr is None:
            reply = (
                "I can calculate maths like 'calculate 12 * 8' or "
                "'what is sqrt(144)?'. Supported: + - * / ** % ( ) "
                "and sqrt, abs, round, min, max."
            )
        else:
            ok, result = safe_calculate(expr)
            reply = (
                f"{expr} = {result}" if ok
                else f"Sorry, {result}"
            )
    elif intent == "weather":
        city_match = _CITY_RE.search(text)
        if city_match:
            ok, result = get_weather(city_match.group(1))
            reply = result
        else:
            known = ", ".join(d["city"] for d in MOCK_WEATHER.values())
            reply = (
                "Which city? Try e.g. 'weather in Lahore'. "
                f"Demo cities: {known}. {WEATHER_DEMO_NOTICE}"
            )
    elif intent == "date_time":
        date_match = _DATE_RE.search(text)
        if date_match and "until" in text.lower():
            ok, result = days_until(date_match.group(1))
            reply = result
        else:
            reply = date_time_info()
    else:  # unknown
        if openai_enabled():
            ai_reply = _openai_reply(text, conversation_history)
            if ai_reply:
                reply = ai_reply + "\n(OpenAI mode — optional, enabled by OPENAI_API_KEY.)"
            else:
                reply = UNKNOWN_REPLY
        else:
            reply = UNKNOWN_REPLY

    add_to_memory("user", text)
    add_to_memory("assistant", reply)
    return reply


__all__ = [
    "OPENAI_API_KEY",
    "MOCK_WEATHER",
    "WEATHER_DEMO_NOTICE",
    "conversation_history",
    "add_to_memory",
    "show_history",
    "clear_memory",
    "memory_size",
    "safe_calculate",
    "get_weather",
    "date_time_info",
    "days_until",
    "detect_intent",
    "openai_enabled",
    "respond",
]
