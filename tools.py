"""Tool implementations for the multi-tool agent.

Each tool is a plain Python function returning a string (what the model sees).
Two tools (calculator, clock) work fully offline; two (web_search, wikipedia)
reach the internet and degrade gracefully if it's unavailable.
"""

import ast
import json
import math
import operator
import urllib.parse
import urllib.request
from datetime import datetime

# ─────────────────────────── calculator ───────────────────────────
_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
    ast.FloorDiv: operator.floordiv, ast.USub: operator.neg, ast.UAdd: operator.pos,
}
_FUNCS = {
    "sqrt": math.sqrt, "sin": math.sin, "cos": math.cos, "tan": math.tan,
    "log": math.log, "log10": math.log10, "exp": math.exp, "abs": abs,
    "round": round, "floor": math.floor, "ceil": math.ceil, "factorial": math.factorial,
}
_CONSTS = {"pi": math.pi, "e": math.e, "tau": math.tau}


def _eval(node):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.BinOp):
        return _OPS[type(node.op)](_eval(node.left), _eval(node.right))
    if isinstance(node, ast.UnaryOp):
        return _OPS[type(node.op)](_eval(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        return _FUNCS[node.func.id](*[_eval(a) for a in node.args])
    if isinstance(node, ast.Name) and node.id in _CONSTS:
        return _CONSTS[node.id]
    raise ValueError("unsupported expression")


def calculator(expression: str) -> str:
    """Safely evaluate an arithmetic expression (no eval, AST-whitelisted)."""
    try:
        result = _eval(ast.parse(str(expression), mode="eval").body)
        return f"{expression} = {result}"
    except Exception as e:
        return f"Error: could not evaluate '{expression}' ({e})"


# ─────────────────────────── clock ───────────────────────────
def current_datetime() -> str:
    return "Current date and time: " + datetime.now().strftime("%A, %B %d, %Y, %I:%M %p")


# ─────────────────────────── web search ───────────────────────────
def web_search(query: str, max_results: int = 4) -> str:
    try:
        from ddgs import DDGS
        with DDGS() as d:
            results = list(d.text(query, max_results=max_results))
        if not results:
            return "No web results found."
        return "\n".join(
            f"- {r.get('title', '')}: {r.get('body', '')}" for r in results
        )
    except Exception as e:
        return f"Web search unavailable ({e}). Answer from your own knowledge instead."


# ─────────────────────────── wikipedia ───────────────────────────
def wikipedia(query: str) -> str:
    try:
        title = urllib.parse.quote(query.strip().replace(" ", "_"))
        url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{title}"
        req = urllib.request.Request(url, headers={"User-Agent": "LocalAgent/1.0 (educational)"})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.load(r)
        extract = data.get("extract")
        return extract or f"No Wikipedia summary found for '{query}'."
    except Exception as e:
        return f"Wikipedia lookup failed ({e})."


# ─────────────────────────── registry + schemas ───────────────────────────
REGISTRY = {
    "calculator": calculator,
    "current_datetime": current_datetime,
    "web_search": web_search,
    "wikipedia": wikipedia,
}

# Tool schemas in the OpenAI/Ollama function-calling format.
SCHEMAS = [
    {"type": "function", "function": {
        "name": "calculator",
        "description": "Evaluate an arithmetic math expression. Use for ANY calculation. "
                       "Supports + - * / ** %, parentheses, and sqrt, sin, cos, log, factorial, pi, e.",
        "parameters": {"type": "object",
                       "properties": {"expression": {"type": "string",
                                      "description": "e.g. '(12.5 * 8) + sqrt(144)'"}},
                       "required": ["expression"]}}},
    {"type": "function", "function": {
        "name": "current_datetime",
        "description": "Get the current local date and time. Use for 'today', 'now', day-of-week questions.",
        "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {
        "name": "web_search",
        "description": "Search the web for current events, recent facts, prices, or anything you are unsure about.",
        "parameters": {"type": "object",
                       "properties": {"query": {"type": "string", "description": "the search query"}},
                       "required": ["query"]}}},
    {"type": "function", "function": {
        "name": "wikipedia",
        "description": "Get an encyclopedic summary of a well-known person, place, concept, or thing.",
        "parameters": {"type": "object",
                       "properties": {"query": {"type": "string", "description": "the topic title"}},
                       "required": ["query"]}}},
]

# Metadata for the UI (icon + colour per tool).
META = {
    "calculator": {"icon": "🧮", "color": "#5b8cff", "label": "Calculator"},
    "current_datetime": {"icon": "🕐", "color": "#2dd4bf", "label": "Clock"},
    "web_search": {"icon": "🌐", "color": "#ffb347", "label": "Web Search"},
    "wikipedia": {"icon": "📚", "color": "#a66cff", "label": "Wikipedia"},
}


def execute(name: str, args: dict) -> str:
    fn = REGISTRY.get(name)
    if not fn:
        return f"Unknown tool: {name}"
    try:
        return fn(**(args or {}))
    except TypeError as e:
        return f"Error calling {name}: {e}"
