# TXON_04 — Rule-Based AI Assistant with Basic Utilities

A rule-based AI assistant built in Python for the **TXON Internship —
Level-01 (Beginner), Week 4**. It matches your message against simple
keyword/regex rules, remembers the conversation, and offers three helper
tools: a safe calculator, a demo weather lookup, and date/time helpers.
It runs in the terminal **and** as a Streamlit web chat — both sharing the
same core module.

> **Author:** Hamid Raza · **Task:** TXON_04 · **Level:** 01 (Beginner) · **Week:** 4

---

## What it does

| Feature | How it works |
|---|---|
| Greetings & small talk | Rule-based replies to `hello`, `how are you?`, `thank you`, `your name` … |
| Help & capabilities | `/help` / `help` lists everything; `what can you do?` explains the assistant |
| Safe calculator | `calculate 12 * 8` → `96`. Parses maths with `ast` only — **no `eval()`** |
| Weather (demo data) | `weather in Lahore` → sample temperature/condition. **Mock data only — not a live forecast** |
| Date & time | `what time is it?`, `days until 2026-12-25` |
| Conversation memory | Every turn is stored in a list; `/history` shows the last N turns, `/clear` wipes it |
| Optional OpenAI mode | Free-form replies via OpenAI when `OPENAI_API_KEY` is set — off by default |

---

## Tech stack

- **Python 3.10+** (standard library only for the core: `ast`, `re`, `datetime`, `math`)
- **Streamlit** — web chat UI (`app.py` only)
- **OpenAI Python SDK** — optional, only for OpenAI mode

---

## Setup

```bash
# 1. Clone / enter the project
cd TXON_04

# 2. (Recommended) create a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies (only needed for the Streamlit UI / OpenAI mode)
pip install -r requirements.txt

# 4. (Optional) enable OpenAI mode
cp .env.example .env            # then put your key in .env
# Without a key the assistant is fully rule-based — nothing else to set up.
```

---

## How to run

### Terminal interface

```bash
python cli.py
```

### Streamlit web interface

```bash
streamlit run app.py
```

Then open the URL Streamlit prints (usually http://localhost:8501).

---

## Demo — terminal session (real transcript)

```
$ printf 'hello\ncalculate 12 * 8\nweather in Lahore\nwhat time is it?\n/history\n/clear\n/quit\n' | python cli.py

╔══════════════════════════════════════════════════════════════╗
║                  🤖  TXON ASSISTANT  🤖                     ║
║        Rule-Based AI Assistant with Basic Utilities          ║
║            TXON Internship · Level-01 · Week 4               ║
╠══════════════════════════════════════════════════════════════╣
║  I can calculate maths, show demo weather, and tell you      ║
║  the date and time. Type /help to see everything I do.       ║
║  Commands: /help  /history [n]  /clear  /quit               ║
╚══════════════════════════════════════════════════════════════╝

[info] Rule-based mode — no API key needed. Set OPENAI_API_KEY to enable optional OpenAI replies.
Assistant: Hello! I'm TXON Assistant. How can I help you today?

You: hello
Assistant: Hello! I'm TXON Assistant, a rule-based AI assistant. I can calculate
maths, show demo weather, tell you the date and time, and chat a little.
Type /help to see what I can do.
[memory] 2 turn(s) stored.

You: calculate 12 * 8
[tool] calculator called: 12 * 8 = 96
Assistant: 12 * 8 = 96
[memory] 4 turn(s) stored.

You: weather in Lahore
[tool] weather called: Lahore -> 33°C, Hazy sunshine (mock/demo data)
Assistant: Weather in Lahore: 33°C, Hazy sunshine, humidity 38%.
Note: this is sample/demo weather data, not a live forecast.
[memory] 6 turn(s) stored.

You: what time is it?
[tool] datetime called: 2026-11-28 18:19:43 Saturday
Assistant: Today is Saturday, 28 November 2026, and the time is 06:19 PM
(18:19:43 local time).
[memory] 8 turn(s) stored.

You: /history
Assistant: Last 8 turn(s) in memory:
  [18:19:43] You: hello
  [18:19:43] Assistant: Hello! I'm TXON Assistant, ...
  [18:19:43] You: calculate 12 * 8
  [18:19:43] Assistant: 12 * 8 = 96
  [18:19:43] You: weather in Lahore
  [18:19:43] Assistant: Weather in Lahore: 33°C, Hazy sunshine, ...
  [18:19:43] You: what time is it?
  [18:19:43] Assistant: Today is Saturday, 28 November 2026, ...

You: /clear
[memory] conversation memory cleared
Assistant: Memory cleared. Starting fresh!

You: /quit
Assistant: Goodbye! Thanks for chatting with TXON Assistant.
```

(Piped input is not echoed by the terminal, so the `You:` lines above show
the prompt without the typed text in the raw output — the transcript here
adds the typed input for readability. Exit code: 0.)

### Streamlit UI

`streamlit run app.py` opens a chat page with the same assistant:
chat bubbles, a text input, sidebar buttons for `/help`, `/history`,
`/clear`, a live "Turns in memory" counter, and the mock-weather notice.

---

## How it works

### Intent matching (`assistant.py` → `detect_intent` / `respond`)

Each intent is a list of regex patterns, checked in a fixed order — the
first match wins, and anything unmatched falls back to `unknown`:

`exit` → `greeting` → `help` → `capabilities` → `small_talk` →
`calculator` → `weather` → `date_time` → `unknown`.

Example: `calculate 12 * 8` matches the calculator rule, the expression
is extracted, and `safe_calculate()` runs it. `blorp zibble wobble`
matches nothing and gets the honest fallback reply ("I didn't
understand that — I'm a simple rule-based assistant…"). With
`OPENAI_API_KEY` set, unknown messages are instead sent to OpenAI.

### Conversation memory

Memory is a plain Python list, `conversation_history`, shared by both
interfaces. Each turn is a dict: `{"role": "user"|"assistant",
"content": ..., "time": "HH:MM:SS"}`.

- `add_to_memory(role, content)` — append a turn
- `show_history(n=10)` — return the last `n` turns
- `clear_memory()` — empty the list
- `memory_size()` — number of stored turns

### Helper 1 — Safe calculator (`safe_calculate`)

Parses the expression with `ast.parse()` and walks the tree by hand.
**`eval()` / `exec()` are never used.** Allowed: numbers, `+ - * / ** %
( )`, unary `+`/`-`, and the functions `sqrt`, `abs`, `round`, `min`,
`max`. Anything else — attribute access, function calls outside the
allow-list, names, strings — is rejected with a clear error. Every call
prints a status line, e.g. `[tool] calculator called: 12 * 8 = 96`.

Rejected examples (verified by the test suite):

- `__import__('os').system('ls')` → rejected ("only plain function names are allowed")
- `open('/etc/passwd').read()` → rejected
- `1 / 0` → rejected ("division by zero")
- `sqrt(-1)` → rejected ("math domain error")

### Helper 2 — Weather lookup (`get_weather`) — MOCK / DEMO DATA

A fixed dict, `MOCK_WEATHER`, with sample values for six cities:
Sahiwal, Lahore, Karachi, Islamabad, London, New York. **These are not
live forecasts.** Every weather reply includes the notice *"Note: this is
sample/demo weather data, not a live forecast."* Unknown cities are
rejected with the list of demo cities. Every call prints a status line,
e.g. `[tool] weather called: Lahore -> 33°C, Hazy sunshine (mock/demo data)`.

### Helper 3 — Date / time (`date_time_info`, `days_until`)

- `date_time_info()` — current date, day of week and time.
- `days_until("2026-12-25")` — days from today until a date
  (`YYYY-MM-DD`, `DD-MM-YYYY` or `DD/MM/YYYY`). Prints e.g.
  `[tool] days-until called: 2026-12-25 -> 27 day(s)`.

---

## Environment variables

| Variable | Required? | Purpose |
|---|---|---|
| `OPENAI_API_KEY` | No | Enables optional OpenAI fallback replies. Leave unset for rule-based-only mode. |
| `OPENAI_MODEL` | No | Model used in OpenAI mode (default: `gpt-4o-mini`). |

See `.env.example`. **Never commit a real API key** — `.env` is in
`.gitignore`.

---

## Project structure

```
TXON_04/
├── assistant.py        # Core: intents, memory, calculator, weather, date/time, OpenAI mode
├── cli.py              # Terminal chat loop (/help, /history, /clear, /quit)
├── app.py              # Streamlit chat UI (same assistant.py core)
├── test_assistant.py   # Test suite — run: python test_assistant.py
├── requirements.txt    # streamlit (+ optional openai)
├── .env.example        # Optional OPENAI_API_KEY template (no real value)
├── .gitignore          # venv/, __pycache__/, .env, *.pyc
├── LICENSE             # MIT, copyright (c) 2026 Hamid Raza
└── README.md           # This file
```

---

## Honest limitations

- **Rule-based only.** The assistant matches keywords and regexes — it
  has no real understanding of language. Anything outside its rules gets
  the fallback reply (or an OpenAI reply, if that optional mode is on).
- **Weather is mock/demo data**, not live. Values are fixed samples for
  six cities and are labelled as such in every reply and in the UI.
- **Memory is in-session only.** Conversation history lives in a list
  and is lost when the program exits — there is no database or file
  storage.
- **OpenAI mode needs a key and network access**, and is untested here
  (no key was used during development or testing).
- The calculator only supports the operators/functions listed above;
  it is not a full maths engine.

---

## Tested

Tested on **2026-11-28** (Python 3.12.3, Streamlit 1.67.0) — all checks
run for real, nothing faked:

```bash
python -m py_compile assistant.py cli.py app.py test_assistant.py   # OK
python test_assistant.py    # RESULT: ALL TESTS PASSED
printf 'hello\ncalculate 12 * 8\nweather in Lahore\nwhat time is it?\n/history\n/clear\n/quit\n' | python cli.py
                            # full transcript above; exit code 0
streamlit run app.py --server.headless true
                            # health endpoint 200, main page 200, no errors in log
```

`test_assistant.py` covers: calculator — 6 valid expressions
(`12 * 8 = 96`, `(5 + 3) ** 2 = 64`, `100 / 4 + 7 = 32`, `17 % 5 = 2`,
`sqrt(144) = 12`, `2 ** 10 = 1024`) and 6 rejected unsafe/invalid ones;
weather for Lahore and London plus an unknown city; date/time and
days-until (valid + bad date); intent matching for 9 messages
(greeting, help, capabilities, small talk, calculator, weather,
date/time, exit, unknown); memory add / history / clear.
One bug was found and fixed during testing: `what can you do?` was
matching the `help` rule before `capabilities` because of an overlapping
pattern — the pattern was removed from `help` and the test now passes.

**Not tested:** OpenAI mode (no API key was used or needed), and the
Streamlit UI was smoke-tested headlessly only (HTTP 200 + no errors) —
the chat bubbles were not clicked through in a browser.
