"""FastAPI backend for the multi-tool agent.

Streams the agent's trace (tool calls, results, answer tokens) to the frontend
as newline-delimited JSON, and serves the custom UI in ./web.

Run with:  python -m uvicorn api:app --port 8000
"""

import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import tools
from agent import run_agent, available_models, CHAT_MODEL

BASE = Path(__file__).parent
app = FastAPI(title="Multi-Tool Agent")


class AskIn(BaseModel):
    question: str
    model: str | None = None


@app.get("/api/status")
def status():
    models = available_models()
    ollama_ok = bool(models)
    return {
        "ollama": ollama_ok,
        "models": models,
        "default_model": CHAT_MODEL,
        "tools": [
            {"name": n, **tools.META.get(n, {})}
            for n in tools.REGISTRY
        ],
    }


@app.post("/api/ask")
def ask(payload: AskIn):
    def generate():
        for event in run_agent(payload.question, model=payload.model):
            yield json.dumps(event) + "\n"

    return StreamingResponse(generate(), media_type="application/x-ndjson")


app.mount("/", StaticFiles(directory=str(BASE / "web"), html=True), name="web")
