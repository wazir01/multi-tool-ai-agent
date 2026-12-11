const $ = (id) => document.getElementById(id);
const chat = $("chat");
let state = { model: null, busy: false };

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function renderMarkdown(s) {
  let h = escapeHtml(s);
  h = h.replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/`([^`]+)`/g, "<code>$1</code>");
  return h.split(/\n\n+/).map((p) => `<p>${p.replace(/\n/g, "<br>")}</p>`).join("");
}
function toast(msg) {
  let t = $("toast");
  if (!t) { t = document.createElement("div"); t.id = "toast"; t.className = "toast"; document.body.appendChild(t); }
  t.textContent = msg; t.classList.add("show");
  clearTimeout(t._t); t._t = setTimeout(() => t.classList.remove("show"), 2200);
}
const scrollDown = () => (chat.scrollTop = chat.scrollHeight);

// ───────────── status ─────────────
async function refreshStatus() {
  try {
    const s = await (await fetch("/api/status")).json();
    $("statusDot").className = "dot " + (s.ollama ? "online" : "offline");
    $("statusText").textContent = s.ollama ? "Ollama online" : "Ollama offline";
    // tools
    $("toolList").innerHTML = s.tools.map((t) => `
      <div class="tool-card" style="--c:${t.color || '#5b8cff'}">
        <div class="tool-ic">${t.icon || "🔧"}</div>
        <div><div class="tool-name">${escapeHtml(t.label || t.name)}</div></div>
      </div>`).join("");
    // models
    const sel = $("modelSelect");
    if (sel.options.length === 0 && s.models.length) {
      s.models.forEach((m) => { const o = document.createElement("option"); o.value = m; o.textContent = m; sel.appendChild(o); });
      const pref = s.models.find((m) => m === s.default_model) || s.models.find((m) => m.includes("llama3.2") && !m.includes("1b")) || s.models[0];
      sel.value = pref; state.model = pref; $("modelChip").textContent = pref;
    }
  } catch (e) {
    $("statusDot").className = "dot offline"; $("statusText").textContent = "Server unreachable";
  }
}

// ───────────── chat ─────────────
function addUser(text) {
  $("emptyState")?.remove();
  const m = document.createElement("div");
  m.className = "msg user";
  m.innerHTML = `<div class="avatar">🧑</div><div class="bubble">${renderMarkdown(text)}</div>`;
  chat.appendChild(m); scrollDown();
}
function addBot() {
  const m = document.createElement("div");
  m.className = "msg bot";
  m.innerHTML = `<div class="avatar">🤖</div>
    <div class="bot-body">
      <div class="agent-status"><span class="spinner"></span><span class="st-text">Thinking…</span></div>
      <div class="trace"></div>
      <div class="answer" hidden></div>
    </div>`;
  chat.appendChild(m); scrollDown();
  return {
    status: m.querySelector(".st-text"),
    statusWrap: m.querySelector(".agent-status"),
    trace: m.querySelector(".trace"),
    answer: m.querySelector(".answer"),
  };
}
function addStep(trace, name, args, meta) {
  const argStr = Object.values(args || {}).join(", ");
  const step = document.createElement("div");
  step.className = "step";
  step.style.setProperty("--c", meta.color || "#5b8cff");
  step.innerHTML = `
    <div class="step-head">
      <span class="step-ic">${meta.icon || "🔧"}</span>
      <span class="step-name">${escapeHtml(meta.label || name)}</span>
      ${argStr ? `<span class="step-args">${escapeHtml(argStr)}</span>` : ""}
      <span class="step-badge run">running…</span>
    </div>`;
  trace.appendChild(step); scrollDown();
  return step;
}

async function ask(text) {
  if (state.busy || !text.trim()) return;
  state.busy = true; $("sendBtn").disabled = true;
  addUser(text);
  const ui = addBot();
  let answer = "", currentStep = null;

  try {
    const res = await fetch("/api/ask", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: text, model: state.model }),
    });
    const reader = res.body.getReader();
    const dec = new TextDecoder();
    let buf = "";
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      let i;
      while ((i = buf.indexOf("\n")) >= 0) {
        const line = buf.slice(0, i); buf = buf.slice(i + 1);
        if (!line.trim()) continue;
        const ev = JSON.parse(line);
        if (ev.type === "status") ui.status.textContent = ev.text;
        else if (ev.type === "tool_call") currentStep = addStep(ui.trace, ev.name, ev.args, ev.meta || {});
        else if (ev.type === "tool_result") {
          if (currentStep) {
            currentStep.querySelector(".step-badge").className = "step-badge done";
            currentStep.querySelector(".step-badge").textContent = "done";
            const res = document.createElement("div");
            res.className = "step-res";
            res.innerHTML = `<span class="arrow">↳</span> ${escapeHtml(ev.result)}`;
            currentStep.appendChild(res); scrollDown();
          }
        } else if (ev.type === "token") {
          ui.answer.hidden = false;
          answer += ev.text;
          ui.answer.innerHTML = renderMarkdown(answer) + '<span class="cursor"></span>';
          scrollDown();
        } else if (ev.type === "done") {
          ui.statusWrap.remove();
          ui.answer.hidden = false;
          ui.answer.innerHTML = renderMarkdown(answer) +
            `<div class="meta"><span class="spark">⚡</span> ${ev.elapsed}s · ${ev.steps} tool call(s) · ${escapeHtml(ev.model)}</div>`;
          scrollDown();
        } else if (ev.type === "error") {
          ui.statusWrap.remove();
          ui.answer.hidden = false;
          ui.answer.innerHTML = renderMarkdown("⚠️ " + ev.text);
        }
      }
    }
  } catch (e) {
    ui.statusWrap.remove();
    ui.answer.hidden = false;
    ui.answer.innerHTML = renderMarkdown("⚠️ Could not reach the agent. Is Ollama running?");
  } finally {
    state.busy = false; $("sendBtn").disabled = false;
  }
}

// ───────────── wire up ─────────────
function autosize(el) { el.style.height = "auto"; el.style.height = Math.min(el.scrollHeight, 160) + "px"; }
window.addEventListener("DOMContentLoaded", () => {
  refreshStatus();
  setInterval(refreshStatus, 15000);
  const input = $("input");
  input.addEventListener("input", () => autosize(input));
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); const t = input.value; input.value = ""; autosize(input); ask(t); }
  });
  $("sendBtn").onclick = () => { const t = input.value; input.value = ""; autosize(input); ask(t); };
  document.querySelectorAll(".chip").forEach((c) => c.onclick = () => ask(c.textContent.replace(/^Search the web:\s*/, "")));
  $("modelSelect").onchange = (e) => { state.model = e.target.value; $("modelChip").textContent = e.target.value; };
  $("clearBtn").onclick = () => { chat.querySelectorAll(".msg").forEach((m) => m.remove()); toast("Conversation cleared"); };
});
