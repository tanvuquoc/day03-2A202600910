const $ = (q) => document.querySelector(q);
const messagesEl = $("#messages");
const composer = $("#composer");
const input = $("#input");
const sendBtn = $("#send");
const metricsEl = $("#last-metrics");

function getMode() {
  const r = document.querySelector('input[name="mode"]:checked');
  return r ? r.value : "agent_v2";
}

function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[c]));
}

function addUserMessage(text) {
  const div = document.createElement("div");
  div.className = "msg user";
  div.innerHTML = `<div class="bubble">${escapeHtml(text)}</div>`;
  messagesEl.appendChild(div);
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function addAssistantPlaceholder() {
  const div = document.createElement("div");
  div.className = "msg assistant";
  div.innerHTML = `<div class="bubble"><span class="spinner"></span> Thinking…</div>`;
  messagesEl.appendChild(div);
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return div;
}

function renderSteps(steps) {
  if (!steps || steps.length === 0) return "";
  let html = `<div class="steps">`;
  for (const s of steps) {
    const label = (s.type || "").toUpperCase();
    let body = "";
    if (s.type === "action") {
      body = `${escapeHtml(s.tool)}(${escapeHtml(JSON.stringify(s.args ?? {}))})`;
    } else {
      body = escapeHtml(s.content || "");
    }
    const latency = s.latency_ms ? ` <span style="color:#8a90a0">(${s.latency_ms}ms)</span>` : "";
    html += `<div class="step ${s.type}">
      <span class="label">Step ${s.step ?? ""} · ${label}</span>${latency}
      <div>${body}</div>
    </div>`;
  }
  html += `</div>`;
  return html;
}

function renderAssistant(node, data) {
  const steps = renderSteps(data.steps);
  const answer = `<div class="bubble">${escapeHtml(data.answer || "(no answer)")}</div>`;
  node.innerHTML = `<div style="width:100%">${steps}${answer}</div>`;
  const m = data.metrics || {};
  metricsEl.textContent =
    `mode=${data.mode}  steps=${m.steps_count ?? 0}  ` +
    `latency=${m.latency_ms ?? 0}ms  tokens=${m.total_tokens ?? 0}`;
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

async function sendMessage(text) {
  addUserMessage(text);
  const node = addAssistantPlaceholder();
  sendBtn.disabled = true;

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, mode: getMode() }),
    });
    const data = await res.json();
    if (!res.ok) {
      node.innerHTML = `<div class="bubble">❌ ${escapeHtml(data.error || "Server error")}</div>`;
    } else {
      renderAssistant(node, data);
    }
  } catch (err) {
    node.innerHTML = `<div class="bubble">❌ ${escapeHtml(err.message)}</div>`;
  } finally {
    sendBtn.disabled = false;
    input.focus();
  }
}

composer.addEventListener("submit", (e) => {
  e.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  input.style.height = "auto";
  sendMessage(text);
});

input.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    composer.requestSubmit();
  }
});
input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, 160) + "px";
});

async function loadTestCases() {
  try {
    const res = await fetch("/api/test-cases");
    const cases = await res.json();
    const container = $("#test-cases");
    container.innerHTML = "";
    for (const c of cases) {
      const btn = document.createElement("button");
      btn.className = "test-btn";
      btn.type = "button";
      btn.innerHTML = `
        <span class="test-name">${escapeHtml(c.name)}</span>
        <span class="test-q">${escapeHtml(c.query.slice(0, 80))}${c.query.length > 80 ? "…" : ""}</span>
      `;
      btn.addEventListener("click", () => {
        input.value = c.query;
        input.dispatchEvent(new Event("input"));
        sendMessage(c.query);
      });
      container.appendChild(btn);
    }
  } catch (e) {
    console.error("Failed to load test cases:", e);
  }
}

loadTestCases();
