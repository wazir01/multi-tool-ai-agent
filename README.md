# 🤖 Multi-Tool AI Agent

> A local AI **agent** that decides which tools to call to answer your question, runs them, and shows its reasoning as a live trace — 100% local, no API keys.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Ollama](https://img.shields.io/badge/Ollama-tool%20calling-000000?logo=ollama&logoColor=white)
![Status](https://img.shields.io/badge/status-complete-success)

Unlike a plain chatbot, this agent is given a set of **tools** and uses **Ollama's
native function-calling** to decide, step by step, which to invoke — then feeds the
results back to itself until it can answer. The whole reasoning loop streams to the
browser as a **live trace timeline**.

## 🖼️ Demo

> 📸 *Add a screenshot or GIF of the trace timeline here (e.g. `docs/demo.png`).*

## ✨ Features

- **Autonomous tool selection** — the model chooses and calls tools on its own.
- **Live reasoning trace** — every `tool_call → tool_result → token` event streams in real time (NDJSON).
- **Safe calculator** — arithmetic is AST-evaluated, never `eval()`.
- **Graceful offline degradation** — internet tools fail softly and the agent falls back to its own knowledge.
- **Modular tool registry** — add a new tool by dropping in a function + schema.

## 🧰 The tools

| Tool | What it does | Offline? |
|------|--------------|:--------:|
| 🧮 **Calculator** | Safe arithmetic — `+ - * / ** %`, `sqrt`, `sin`, `log`, `factorial`, `pi`… | ✅ |
| 🕐 **Clock** | Current local date & time, day of week | ✅ |
| 🌐 **Web Search** | DuckDuckGo search for current/factual info | 🌐 |
| 📚 **Wikipedia** | Encyclopedic summary of a topic | 🌐 |

## 🧠 How it works

```
You ─▶ Agent ─▶ "this needs math" ─▶ 🧮 calculator((15/100)*240+30) ─▶ 66
                   │
                   └─▶ has enough info ─▶ final answer, with its work shown
```

The model returns a structured request to call a tool, the backend runs it, feeds the
result back, and loops until the model is ready to answer.

## 🛠️ Tech stack

**Python** · **FastAPI** · **Ollama** native tool-calling (`llama3.2`) · **ddgs** · vanilla **HTML/CSS/JS**

## 🚀 Quick start

**Prerequisites:** [Python 3.10+](https://www.python.org/downloads/) and [Ollama](https://ollama.com/download).

```bash
# 1. pull a tool-capable model (3B picks tools reliably)
ollama pull llama3.2

# 2. install
git clone https://github.com/wazir01/multi-tool-ai-agent.git
cd multi-tool-ai-agent
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt

# 3. run
python -m uvicorn api:app --port 8001
```

Open **http://localhost:8001** (or double-click **`run.bat`** on Windows).

**Try it:**
- *"What is 15% of 240, plus 30?"* → calculator
- *"What day of the week is it today?"* → clock
- *"Who was Ada Lovelace?"* → Wikipedia
- *"Latest news about AI agents"* → web search

## 📁 Project structure

| File | Role |
|------|------|
| `tools.py` | Tool implementations + their schemas + UI metadata |
| `agent.py` | The tool-calling loop; yields trace events |
| `api.py` | FastAPI backend — streams the trace as NDJSON, serves the UI |
| `web/` | Custom UI (`index.html`, `style.css`, `app.js`) with the trace timeline |

## 📚 Concepts demonstrated

Agentic LLM loops · native function / tool calling · structured tool schemas ·
safe expression evaluation (AST) · event streaming · graceful degradation.

## 🔮 Roadmap

- More tools: unit converter, file reader, or plug in Project #1's document index
- Short-term memory across turns
- Multi-step planning (chain several tools for one question)

## 🧩 Part of a 4-project local-LLM series

| # | Project | Focus |
|---|---------|-------|
| 1 | [Chat With Your Docs](https://github.com/wazir01/chat-with-your-docs) | RAG over your documents |
| **2** | **Multi-Tool AI Agent** (this repo) | **Tool-calling agent** |
| 3 | [AI Code Reviewer](https://github.com/wazir01/ai-code-reviewer) | Structured LLM output |
| 4 | [Evaluated RAG Pipeline](https://github.com/wazir01/evaluated-rag-pipeline) | RAG evaluation |

All four run **100% locally** via Ollama — no API keys, no cloud.
