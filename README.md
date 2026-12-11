# 🤖 Multi-Tool AI Agent

A local AI **agent** that decides which tools to call to answer your question,
runs them, and shows its reasoning as a live **trace timeline** before giving a
final answer. Runs 100% locally on [Ollama](https://ollama.com) — no API keys.

This is Project #2 of 4 in the LLM / RAG / agent track.

## What makes it an "agent"?

Unlike a plain chatbot, the model is given a set of **tools** and decides, step
by step, which to call:

```
You ─▶ Agent ─▶ "This needs math" ─▶ 🧮 calculator((15/100)*240+30) ─▶ 66
                      │
                      └─▶ has enough info ─▶ final answer, with its work shown
```

It uses **Ollama's native tool-calling** (function calling): the model returns a
structured request to call a tool, the backend runs it, feeds the result back,
and loops until the model is ready to answer.

## The tools

| Tool | What it does | Works offline? |
|------|--------------|:---:|
| 🧮 **Calculator** | Safe arithmetic (AST-evaluated, no `eval`) — `+ - * / ** %`, `sqrt`, `sin`, `log`, `factorial`, `pi`… | ✅ |
| 🕐 **Clock** | Current local date & time, day of week | ✅ |
| 🌐 **Web Search** | DuckDuckGo search for current/factual info | needs internet |
| 📚 **Wikipedia** | Encyclopedic summary of a topic | needs internet |

## Architecture

```
Browser (web/)  ──HTTP/NDJSON──▶  FastAPI (api.py)  ──▶  agent loop (agent.py)
                                                              │  ├─▶ Ollama (tool-calling)
   live trace timeline  ◀──────────────────────────────────  │  └─▶ tools.py (calculator, web, …)
```

| File | Role |
|------|------|
| `tools.py` | Tool implementations + their schemas + UI metadata |
| `agent.py` | The tool-calling loop; yields trace events (status, tool_call, tool_result, token) |
| `api.py` | FastAPI backend — streams the trace as NDJSON, serves the frontend |
| `web/` | Custom UI (`index.html`, `style.css`, `app.js`) with the trace timeline |

## Prerequisites

- **Ollama** running, with a tool-capable model pulled:
  ```powershell
  ollama pull llama3.2        # 3B — picks tools reliably (default)
  ollama pull llama3.2:1b     # optional, faster but weaker at tool selection
  ```

## Setup & run

```powershell
cd c:\Users\sohai\Desktop\projects\02-multi-tool-agent
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn api:app --port 8001
```

Then open **<http://localhost:8001>** — or just double-click **`run.bat`**.

> Use `.\.venv\Scripts\python.exe` (not bare `python`): on this machine bare
> `python` hits a Store stub and console-script `.exe` shims are blocked.

## Try it
- *"What is 15% of 240, plus 30?"* → uses the calculator
- *"What day of the week is it today?"* → uses the clock
- *"Who was Ada Lovelace?"* → uses Wikipedia
- *"Latest news about AI agents"* → uses web search

Watch the trace timeline fill in with each tool call and its result.

## Notes on this machine
- **3B model is the default** — it chooses tools far more reliably than 1B. It's
  slower on CPU (first query loads the model; later ones are quick while it stays
  warm).
- Web search / Wikipedia need internet and **degrade gracefully** — if offline,
  the tool returns a message and the agent answers from its own knowledge.

## Ideas to extend
- Add tools: a unit converter, a file reader, your Project #1 document index.
- Add memory so the agent remembers earlier turns.
- Let the agent plan multi-step tasks (chain several tools for one question).
