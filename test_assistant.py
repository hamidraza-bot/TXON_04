"""TXON_04 — smoke tests for assistant.py (run: python3 test_assistant.py).

Covers: safe calculator (valid + unsafe/rejected), mock weather (2 cities
+ unknown city), date/time helpers, intent matching, and memory
add / history / clear. No network, no API key needed.
"""

import assistant
from assistant import (
    clear_memory,
    date_time_info,
    days_until,
    detect_intent,
    get_weather,
    memory_size,
    respond,
    safe_calculate,
    show_history,
)

failures = []


def check(name, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {name} {detail}")
    if not condition:
        failures.append(name)


print("=== 1. Safe calculator ===")
for expr, expected in [
    ("12 * 8", "96"),
    ("(5 + 3) ** 2", "64"),
    ("100 / 4 + 7", "32"),
    ("17 % 5", "2"),
    ("sqrt(144)", "12"),
    ("2 ** 10", "1024"),
]:
    ok, result = safe_calculate(expr)
    check(f"calc {expr!r} == {expected}", ok and result == expected, f"-> {result}")

print("=== 1b. Unsafe / invalid expressions must be REJECTED ===")
for bad in [
    "__import__('os').system('ls')",   # code execution attempt
    "open('/etc/passwd').read()",      # file access attempt
    "1 / 0",                           # division by zero
    "sqrt(-1)",                        # math domain error
    "len('abc')",                      # disallowed function
    "2 + ",                            # syntax error
]:
    ok, result = safe_calculate(bad)
    check(f"calc {bad!r} rejected", not ok, f"-> {result}")

print("=== 2. Weather (mock/demo data) ===")
for city in ("Lahore", "London"):
    ok, reply = get_weather(city)
    check(
        f"weather {city}",
        ok and "sample/demo" in reply,
        f"-> {reply}",
    )
ok, reply = get_weather("Atlantis")
check("weather unknown city rejected", not ok, f"-> {reply}")

print("=== 3. Date / time helpers ===")
info = date_time_info()
check("date_time_info non-empty", bool(info), f"-> {info}")
ok, reply = days_until("2026-12-25")
check("days_until 2026-12-25", ok, f"-> {reply}")
ok, reply = days_until("not-a-date")
check("days_until bad date rejected", not ok, f"-> {reply}")

print("=== 4. Intent matching ===")
for text, expected in [
    ("hello", "greeting"),
    ("help", "help"),
    ("what can you do?", "capabilities"),
    ("how are you?", "small_talk"),
    ("calculate 12 * 8", "calculator"),
    ("weather in Karachi", "weather"),
    ("what time is it?", "date_time"),
    ("bye", "exit"),
    ("blorp zibble wobble", "unknown"),
]:
    got = detect_intent(text)
    check(f"intent {text!r} == {expected}", got == expected, f"-> {got}")

print("=== 5. Memory: add / history / clear ===")
clear_memory()
check("memory empty after clear", memory_size() == 0)
respond("hello")
respond("calculate 12 * 8")
respond("weather in Lahore")
check("memory has 6 turns (3 exchanges)", memory_size() == 6,
      f"-> size={memory_size()}")
last2 = show_history(2)
check("show_history(2) returns 2 turns", len(last2) == 2,
      f"-> {[t['content'][:40] for t in last2]}")
clear_memory()
check("memory empty after second clear", memory_size() == 0)

print("=== 6. Full respond() replies ===")
for msg in ("hello", "calculate 12 * 8", "weather in Karachi",
            "what time is it?", "how are you?", "blorp zibble wobble"):
    print(f"  You: {msg}\n  Assistant: {respond(msg)}")

print()
if failures:
    print(f"RESULT: {len(failures)} FAILURE(S): {failures}")
    raise SystemExit(1)
print("RESULT: ALL TESTS PASSED")
