/* Lean Formalization Engine — front-end controller.
 *
 * Wires the dropdown, run button, and tab bar to the back-end API.
 * Renders two vis-network graphs:
 *   - the pipeline workflow (top-left), which lights up stage by stage
 *   - the logic graph for the selected theorem (top-right)
 * Plus an output panel with tabs for Lean code, compile output,
 * the mathematician-friendly diagnostic, and the full stage trace.
 */

const STATE = {
  cases: [],
  selectedId: null,
  pipelineGraph: null, // vis Network instance
  logicGraph: null,    // vis Network instance
  pipelineNodes: null, // vis DataSet
  pipelineEdges: null,
  stageOrder: [],      // ordered list of stage ids
  running: false,
  stepDelayMs: 650,
};

// --- styling for logic-graph node kinds (mirrors engine/logic_graph.py) ---
const KIND_STYLE = {
  object:       { color: "#6c8ebf", shape: "box",     font: { color: "#ffffff" } },
  typeclass:    { color: "#9673a6", shape: "ellipse", font: { color: "#ffffff" } },
  hypothesis:   { color: "#82b366", shape: "box",     font: { color: "#0f1115" } },
  construction: { color: "#d79b00", shape: "diamond", font: { color: "#0f1115" } },
  fact:         { color: "#b85450", shape: "ellipse", font: { color: "#ffffff" } },
  conclusion:   { color: "#e8a33d", shape: "star",    font: { color: "#0f1115" } },
  import:       { color: "#999999", shape: "dot",     font: { color: "#ffffff" } },
};

const LEGEND_ENTRIES = [
  ["object",       "Object (R, a, f)"],
  ["typeclass",    "Typeclass [Ring R]"],
  ["hypothesis",   "Hypothesis"],
  ["construction", "Construction"],
  ["fact",         "Mathlib fact"],
  ["conclusion",   "Goal"],
];

// --- pipeline-stage colours by state ---
const STAGE_STATE = {
  pending: { background: "#1d2230", border: "#262b38", color: "#9aa3b2" },
  active:  { background: "#2c3550", border: "#7aa2f7", color: "#e8ecf1" },
  done:    { background: "#1f3a2a", border: "#9ece6a", color: "#e8ecf1" },
  warn:    { background: "#3a311e", border: "#e0af68", color: "#e8ecf1" },
  fail:    { background: "#3a2026", border: "#f7768e", color: "#e8ecf1" },
};

// --------------------------------------------------------------------------
// Bootstrap
// --------------------------------------------------------------------------
document.addEventListener("DOMContentLoaded", async () => {
  bindTabs();
  document.getElementById("run-btn").addEventListener("click", runPipeline);
  document.getElementById("reset-btn").addEventListener("click", resetUi);
  document.getElementById("copy-snapshot-btn").addEventListener("click", copySnapshot);
  document.getElementById("case-select").addEventListener("change", onCaseChange);

  await loadCases();
  await renderPipelineGraph();
  renderLegend();
  initChat();
  if (STATE.cases.length) {
    document.getElementById("case-select").value = STATE.cases[0].id;
    await onCaseChange();
  }
});

// --------------------------------------------------------------------------
// Data loading
// --------------------------------------------------------------------------
async function loadCases() {
  const res = await fetch("/api/cases");
  STATE.cases = await res.json();
  const select = document.getElementById("case-select");
  select.innerHTML = "";
  for (const c of STATE.cases) {
    const opt = document.createElement("option");
    opt.value = c.id;
    opt.textContent = `${c.id}  —  ${c.informal}`;
    select.appendChild(opt);
  }
}

async function renderPipelineGraph() {
  const res = await fetch("/api/pipeline");
  const g = await res.json();
  STATE.stageOrder = g.nodes.map(n => n.id);

  const nodes = new vis.DataSet(g.nodes.map(n => ({
    id: n.id,
    label: n.label,
    shape: "box",
    margin: 10,
    widthConstraint: { minimum: 110, maximum: 160 },
    color: STAGE_STATE.pending,
    font: { color: STAGE_STATE.pending.color, size: 13, face: "Inter, sans-serif" },
    borderWidth: 2,
  })));
  const edges = new vis.DataSet(g.edges.map(e => ({
    from: e.from, to: e.to, arrows: "to",
    color: { color: "#3a4151", highlight: "#7aa2f7" },
    smooth: { type: "cubicBezier", roundness: 0.35 },
  })));

  const container = document.getElementById("pipeline-graph");
  STATE.pipelineNodes = nodes;
  STATE.pipelineEdges = edges;
  STATE.pipelineGraph = new vis.Network(container, { nodes, edges }, {
    layout: {
      hierarchical: {
        enabled: true, direction: "LR", sortMethod: "directed",
        levelSeparation: 150, nodeSpacing: 120,
      }
    },
    physics: false,
    interaction: { dragNodes: false, zoomView: true, dragView: true },
  });
}

function renderLegend() {
  const el = document.getElementById("legend");
  el.innerHTML = "";
  for (const [kind, label] of LEGEND_ENTRIES) {
    const span = document.createElement("span");
    const sw = document.createElement("span");
    sw.className = "swatch";
    sw.style.background = KIND_STYLE[kind].color;
    span.appendChild(sw);
    span.appendChild(document.createTextNode(label));
    el.appendChild(span);
  }
}

// --------------------------------------------------------------------------
// Selecting a case
// --------------------------------------------------------------------------
async function onCaseChange() {
  const id = document.getElementById("case-select").value;
  STATE.selectedId = id;
  resetPipelineColours();
  setStatus("idle");

  const summary = STATE.cases.find(c => c.id === id);
  document.getElementById("informal").textContent = summary ? `“${summary.informal}”` : "";
  updateChatContextBar(summary);

  const res = await fetch(`/api/case/${id}`);
  const c = await res.json();

  // Render the case's logic graph immediately so the user can inspect it
  // before running the pipeline.
  renderLogicGraph(c.logic_graph || { nodes: [], edges: [] });

  // Pre-fill the output panes from the case data so the user can see
  // what a final state looks like; running the pipeline replays the
  // arrival of each piece.
  fillLeanPane(c);
  document.getElementById("compile-pre").textContent = c.compiler_output || "(no output)";
  fillDiagnosticPane(c);
  clearTrace();
}

function fillLeanPane(c) {
  const stmt = (c.generated_statement || "").trim();
  const proof = (c.generated_proof || "").trim();
  const file = c.lean_file || "";
  const text = (file ? `-- ${file}\n` : "") + (stmt ? stmt + "\n" : "") + (proof ? "  " + proof : "");
  document.getElementById("lean-pre").textContent = text || "(no Lean yet)";
}

function fillDiagnosticPane(c) {
  document.getElementById("diagnostic-block").textContent = c.diagnostic || "(no diagnostic)";
  const ns = c.next_step || "";
  document.getElementById("next-step-block").innerHTML =
    ns ? `<strong>Next exact step:</strong> ${escapeHtml(ns)}` : "";
}

function clearTrace() {
  document.getElementById("trace-list").innerHTML = "";
}

// --------------------------------------------------------------------------
// Pipeline run (animated playback)
// --------------------------------------------------------------------------
async function runPipeline() {
  if (STATE.running || !STATE.selectedId) return;
  STATE.running = true;
  setRunDisabled(true);
  resetPipelineColours();
  clearTrace();
  setStatus("running");

  const res = await fetch(`/api/run/${STATE.selectedId}`);
  const data = await res.json();
  const events = data.events;

  for (let i = 0; i < events.length; i++) {
    const ev = events[i];
    paintStage(ev.stage, "active");
    appendTrace(ev);
    applyEventToPanes(ev);
    await sleep(STATE.stepDelayMs);
    paintStage(ev.stage, "done");
  }

  // Finalise stage colours based on final classification.
  const last = events[events.length - 1];
  const status = (last && last.payload && last.payload.status) || "UNKNOWN";
  finaliseStageColours(status, events);
  setStatus(statusToPill(status));

  STATE.running = false;
  setRunDisabled(false);
}

function applyEventToPanes(ev) {
  const p = ev.payload || {};
  switch (ev.stage) {
    case "build_logic_graph":
      renderLogicGraph(p);
      break;
    case "generate_statement": {
      const stmt = (p.generated_statement || "").trim();
      const file = p.lean_file || "";
      const cur = document.getElementById("lean-pre").textContent;
      const text = (file ? `-- ${file}\n` : "") + (stmt ? stmt : "");
      document.getElementById("lean-pre").textContent = text;
      break;
    }
    case "generate_proof": {
      const proof = (p.generated_proof || "").trim();
      const cur = document.getElementById("lean-pre").textContent;
      document.getElementById("lean-pre").textContent =
        cur + (proof ? "\n  " + proof : "");
      break;
    }
    case "compile":
      document.getElementById("compile-pre").textContent =
        p.compiler_output && p.compiler_output.trim()
          ? p.compiler_output
          : "(Lean accepted the file silently)";
      break;
    case "classify":
      // status pill flips to the classification while diagnose pane is
      // populated in the next step.
      setStatus(statusToPill(p.status));
      break;
    case "diagnose":
      document.getElementById("diagnostic-block").textContent = p.diagnostic || "";
      document.getElementById("next-step-block").innerHTML =
        p.next_step ? `<strong>Next exact step:</strong> ${escapeHtml(p.next_step)}` : "";
      break;
  }
}

function appendTrace(ev) {
  const li = document.createElement("li");
  const stage = document.createElement("span");
  stage.className = "stage-name";
  stage.textContent = ev.label;
  li.appendChild(stage);
  if (ev.note) {
    const note = document.createElement("span");
    note.className = "note";
    note.textContent = ev.note;
    li.appendChild(note);
  }
  document.getElementById("trace-list").appendChild(li);
}

// --------------------------------------------------------------------------
// Logic-graph rendering
// --------------------------------------------------------------------------
function renderLogicGraph(graph) {
  const nodes = new vis.DataSet((graph.nodes || []).map(n => {
    const style = KIND_STYLE[n.kind] || KIND_STYLE.object;
    return {
      id: n.id,
      label: n.label,
      shape: style.shape,
      color: { background: style.color, border: "#0f1115", highlight: { background: style.color, border: "#ffffff" } },
      font: style.font,
      margin: 8,
      widthConstraint: { maximum: 180 },
    };
  }));
  const edges = new vis.DataSet((graph.edges || []).map((e, i) => ({
    id: `e${i}`,
    from: e.from, to: e.to,
    label: e.label || "",
    arrows: "to",
    color: { color: "#4a5168", highlight: "#bb9af7" },
    font: { color: "#9aa3b2", size: 10, strokeWidth: 0, align: "middle", face: "Inter, sans-serif" },
    smooth: { type: "dynamic" },
  })));

  const container = document.getElementById("logic-graph");
  if (STATE.logicGraph) STATE.logicGraph.destroy();
  STATE.logicGraph = new vis.Network(container, { nodes, edges }, {
    physics: {
      enabled: true,
      solver: "forceAtlas2Based",
      forceAtlas2Based: { gravitationalConstant: -55, centralGravity: 0.012, springLength: 110, springConstant: 0.08 },
      stabilization: { iterations: 220 },
    },
    interaction: { hover: true, dragView: true, zoomView: true },
  });
}

// --------------------------------------------------------------------------
// Pipeline-stage colour helpers
// --------------------------------------------------------------------------
function paintStage(stageId, stateKey) {
  const c = STAGE_STATE[stateKey] || STAGE_STATE.pending;
  STATE.pipelineNodes.update({
    id: stageId,
    color: { background: c.background, border: c.border },
    font: { color: c.color, size: 13, face: "Inter, sans-serif" },
    borderWidth: stateKey === "active" ? 3 : 2,
  });
}

function resetPipelineColours() {
  if (!STATE.pipelineNodes) return;
  for (const id of STATE.stageOrder) paintStage(id, "pending");
}

function finaliseStageColours(status, events) {
  // For SUCCESS, leave green. For STATEMENT_SUCCESS, paint compile/classify yellow.
  // For FAIL/PARTIAL, paint compile red.
  if (status === "SUCCESS") return;
  if (status === "STATEMENT_SUCCESS") {
    paintStage("compile", "warn");
    paintStage("classify", "warn");
    return;
  }
  if (status === "PARTIAL") {
    paintStage("compile", "warn");
    paintStage("classify", "warn");
    return;
  }
  if (typeof status === "string" && status.startsWith("FAIL")) {
    paintStage("compile", "fail");
    paintStage("classify", "fail");
  }
}

// --------------------------------------------------------------------------
// Tabs, status pill, misc
// --------------------------------------------------------------------------
function bindTabs() {
  document.querySelectorAll(".tab").forEach(btn => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.tab;
      document.querySelectorAll(".tab").forEach(b => b.classList.toggle("active", b === btn));
      document.querySelectorAll(".tab-pane").forEach(p =>
        p.classList.toggle("active", p.dataset.pane === target));
    });
  });
}

function setStatus(kind) {
  // kind is one of: idle, running, success, partial, fail
  const pill = document.getElementById("status-pill");
  pill.classList.remove("running", "success", "partial", "fail");
  if (kind === "idle") {
    pill.textContent = "idle";
    return;
  }
  pill.classList.add(kind);
  pill.textContent = kind;
}

function statusToPill(status) {
  if (status === "SUCCESS") return "success";
  if (status === "STATEMENT_SUCCESS" || status === "PARTIAL") return "partial";
  if (typeof status === "string" && status.startsWith("FAIL")) return "fail";
  return "idle";
}

function setRunDisabled(disabled) {
  document.getElementById("run-btn").disabled = disabled;
  document.getElementById("reset-btn").disabled = disabled;
  document.getElementById("case-select").disabled = disabled;
}

function resetUi() {
  resetPipelineColours();
  setStatus("idle");
  onCaseChange();
}

function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

function escapeHtml(s) {
  return s.replace(/[&<>"']/g, ch => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[ch]));
}

// --------------------------------------------------------------------------
// Copy snapshot → clipboard (the dev-loop helper)
// --------------------------------------------------------------------------
async function copySnapshot() {
  const id = STATE.selectedId;
  if (!id) return;
  let caseDetail = {};
  try {
    const r = await fetch(`/api/case/${id}`);
    caseDetail = await r.json();
  } catch (_) { /* still copy what we can */ }

  const lean       = (document.getElementById("lean-pre").textContent || "").trim();
  const compileTxt = (document.getElementById("compile-pre").textContent || "").trim();
  const diag       = (document.getElementById("diagnostic-block").textContent || "").trim();
  const status     = (document.getElementById("status-pill").textContent || "").trim();

  const md =
`# Engine snapshot — \`${id}\`

**Status:** ${status}
**Informal:** ${caseDetail.informal || ""}
**File:** \`${caseDetail.lean_file || ""}\`

## Generated Lean
\`\`\`lean
${lean || "(none)"}
\`\`\`

## Compiler output
\`\`\`
${compileTxt || "(none)"}
\`\`\`

## Engine diagnostic
${diag || "(none)"}

## What I want you to do
<!-- describe the fix here, then paste this whole block into your Claude (Cowork) chat -->
`;

  try {
    await navigator.clipboard.writeText(md);
    flashSnapshotButton("Copied — paste into Cowork");
  } catch (err) {
    // Fallback: stuff it into a hidden textarea and select it.
    const ta = document.createElement("textarea");
    ta.value = md; document.body.appendChild(ta);
    ta.select(); document.execCommand("copy"); ta.remove();
    flashSnapshotButton("Copied (fallback)");
  }
}

function flashSnapshotButton(msg) {
  const btn = document.getElementById("copy-snapshot-btn");
  const original = btn.textContent;
  btn.textContent = msg;
  btn.disabled = true;
  setTimeout(() => { btn.textContent = original; btn.disabled = false; }, 1600);
}

// --------------------------------------------------------------------------
// Chat sidebar
// --------------------------------------------------------------------------
const CHAT = {
  history: [],         // array of {role, content}
  sending: false,
  configured: false,
};

async function initChat() {
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  const reset = document.getElementById("chat-reset-btn");

  form.addEventListener("submit", e => { e.preventDefault(); sendChat(); });
  // Enter to send, Shift+Enter for newline.
  input.addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendChat();
    }
  });
  reset.addEventListener("click", clearChat);

  // Probe the server for chat configuration so we can show a clear hint.
  try {
    const res = await fetch("/api/chat/status");
    const status = await res.json();
    CHAT.configured = !!status.configured;
    const badge = document.getElementById("chat-model-badge");
    if (CHAT.configured) {
      badge.textContent = status.model || "claude";
      badge.style.color = "var(--ok)";
    } else {
      badge.textContent = "no API key";
      badge.style.color = "var(--warn)";
      appendChatMsg("system",
        "This sidebar is for the eventual end-user (a mathematician with " +
        "their own API key). For your own dev loop, you're already chatting " +
        "with Claude in Cowork — and that conversation has direct access to " +
        "your repo files. Click \"Copy snapshot\" in the top bar to paste " +
        "the current case state into Cowork in one move.");
    }
  } catch {
    document.getElementById("chat-model-badge").textContent = "offline";
  }
}

function updateChatContextBar(summary) {
  const bar = document.getElementById("chat-context-bar");
  const label = document.getElementById("chat-context-label");
  if (summary) {
    bar.classList.remove("no-case");
    label.textContent = `context attached: ${summary.id}`;
  } else {
    bar.classList.add("no-case");
    label.textContent = "no case selected";
  }
}

async function sendChat() {
  if (CHAT.sending) return;
  const input = document.getElementById("chat-input");
  const message = input.value.trim();
  if (!message) return;

  appendChatMsg("user", message);
  input.value = "";
  CHAT.history.push({ role: "user", content: message });
  CHAT.sending = true;
  setChatSendDisabled(true);
  const thinking = appendChatMsg("thinking", "Claude is thinking…");

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message,
        history: CHAT.history.slice(0, -1), // exclude the message we just added
        case_id: STATE.selectedId,
      }),
    });
    const data = await res.json();
    thinking.remove();

    if (data.error && data.error !== "no_api_key") {
      appendChatMsg("error", data.reply || `error: ${data.error}`);
      return;
    }
    const reply = data.reply || "(empty reply)";
    appendChatMsg("assistant", reply);
    CHAT.history.push({ role: "assistant", content: reply });
  } catch (err) {
    thinking.remove();
    appendChatMsg("error", `Network error: ${err.message || err}`);
  } finally {
    CHAT.sending = false;
    setChatSendDisabled(false);
    input.focus();
  }
}

function clearChat() {
  CHAT.history = [];
  const box = document.getElementById("chat-messages");
  box.innerHTML = "";
  appendChatMsg("system", "Chat history cleared.");
}

function setChatSendDisabled(disabled) {
  document.getElementById("chat-send-btn").disabled = disabled;
  document.getElementById("chat-input").disabled = disabled;
}

function appendChatMsg(kind, text) {
  // kind ∈ {"user","assistant","system","error","thinking"}
  const box = document.getElementById("chat-messages");
  const div = document.createElement("div");
  div.className = `chat-msg ${kind}`;
  if (kind === "user" || kind === "assistant") {
    const role = document.createElement("span");
    role.className = "role";
    role.textContent = kind === "user" ? "You" : "Claude";
    div.appendChild(role);
  }
  if (kind === "assistant") {
    div.appendChild(renderAssistantBody(text));
  } else {
    const body = document.createElement("span");
    body.textContent = text;
    div.appendChild(body);
  }
  box.appendChild(div);
  box.scrollTop = box.scrollHeight;
  return div;
}

/** Minimal renderer: split on triple-backtick fences, render fenced
 *  segments as <pre>, leave the rest as plain text with newlines. */
function renderAssistantBody(text) {
  const frag = document.createDocumentFragment();
  const parts = text.split(/```(\w*)\n?/);
  // parts: [text, lang, code, text, lang, code, text, ...]
  for (let i = 0; i < parts.length; i++) {
    if (i % 3 === 0) {
      // prose
      if (parts[i]) {
        const span = document.createElement("span");
        span.appendChild(document.createTextNode(parts[i]));
        frag.appendChild(span);
      }
    } else if (i % 3 === 2) {
      // code body (parts[i-1] is the lang)
      const pre = document.createElement("pre");
      pre.textContent = parts[i].replace(/\n$/, "");
      frag.appendChild(pre);
    }
  }
  return frag;
}
