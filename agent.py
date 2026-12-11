"""The agent loop: ask the model, let it call tools, feed results back, repeat.

run_agent() is a generator that yields trace events as it works, so the UI can
show each step live:
    {"type": "status",     "text": ...}
    {"type": "tool_call",  "name", "args"}
    {"type": "tool_result","name", "result"}
    {"type": "token",      "text": ...}   # final-answer tokens
    {"type": "done",       "steps", "elapsed"}
    {"type": "error",      "text": ...}
"""

import os
import time

from ollama import Client

import tools

CHAT_MODEL = os.getenv("AGENT_MODEL", "llama3.2")  # 3B reasons about tools better than 1B
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
MAX_STEPS = 5

SYSTEM_PROMPT = """You are a capable assistant that can use tools to answer questions accurately.

Guidelines:
- Think about whether a tool is needed. Use the calculator for ANY arithmetic — never do math in your head.
- When writing a calculator expression, convert percentages to division: "15% of 240" becomes (15/100)*240. Write the full correct expression.
- Use current_datetime for questions about today, now, or the day of the week.
- Use web_search for current events, recent or changing facts, or anything you're unsure about.
- Use wikipedia for encyclopedic facts about well-known people, places, or concepts.
- You may call several tools, one step at a time, before answering.
- After a tool returns, USE ITS RESULT to directly answer the user's original question in a clear sentence. Never reply with a question of your own.
- When you have enough information, give a clear, concise final answer. Do not call a tool if you already know the answer."""

_client = Client(host=OLLAMA_HOST)


def available_models() -> list[str]:
    try:
        names = [m.get("model", "") for m in _client.list().get("models", [])]
        return [n for n in names if n and "embed" not in n]
    except Exception:
        return []


def run_agent(question: str, model: str | None = None, max_steps: int = MAX_STEPS):
    model = model or CHAT_MODEL
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    start = time.perf_counter()
    steps = 0

    try:
        for _ in range(max_steps):
            yield {"type": "status", "text": "Thinking…"}
            resp = _client.chat(model=model, messages=messages, tools=tools.SCHEMAS,
                                keep_alive="30m", options={"temperature": 0.1})
            msg = resp["message"]
            messages.append(msg)
            tool_calls = msg.get("tool_calls") or []

            if not tool_calls:
                # No tool wanted -> this is the final answer. Stream it for a typing effect.
                answer = msg.get("content") or ""
                if answer.strip():
                    for chunk in _chunks(answer):
                        yield {"type": "token", "text": chunk}
                    yield {"type": "done", "steps": steps,
                           "elapsed": round(time.perf_counter() - start, 1), "model": model}
                    return
                # Empty answer with no tool call -> nudge once more.
                messages.append({"role": "user", "content": "Please give your final answer."})
                continue

            # Execute each requested tool and feed results back.
            for tc in tool_calls:
                steps += 1
                fn = tc["function"]
                name = fn["name"]
                args = fn.get("arguments") or {}
                if isinstance(args, str):
                    import json
                    try:
                        args = json.loads(args)
                    except Exception:
                        args = {}
                yield {"type": "tool_call", "name": name, "args": args,
                       "meta": tools.META.get(name, {})}
                result = tools.execute(name, args)
                yield {"type": "tool_result", "name": name, "result": result,
                       "meta": tools.META.get(name, {})}
                messages.append({"role": "tool", "name": name, "content": str(result)})

        # Ran out of steps -> ask for a final answer without tools.
        yield {"type": "status", "text": "Summarizing…"}
        final = _client.chat(model=model, messages=messages + [
            {"role": "user", "content": "Give your best final answer now, no more tools."}
        ], keep_alive="30m")
        for chunk in _chunks(final["message"].get("content", "")):
            yield {"type": "token", "text": chunk}
        yield {"type": "done", "steps": steps,
               "elapsed": round(time.perf_counter() - start, 1), "model": model}

    except Exception as e:
        yield {"type": "error", "text": f"Agent error: {e}"}


def _chunks(text: str, size: int = 4):
    """Break text into small pieces so the UI can render a typing effect."""
    for i in range(0, len(text), size):
        yield text[i:i + size]
