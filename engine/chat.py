"""Claude chat backend for the Lean Formalization Engine UI.

stdlib-only. If `ANTHROPIC_API_KEY` is not set in the environment, the
caller gets a friendly hint instead of a crash.

Environment variables
---------------------
ANTHROPIC_API_KEY   required for live chat
CHAT_MODEL          optional; defaults to "claude-sonnet-4-5"
CHAT_MAX_TOKENS     optional; defaults to 1500
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional


API_URL          = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
DEFAULT_MODEL    = "claude-opus-4-6"
DEFAULT_MAX_TOK  = 1500
HISTORY_LIMIT    = 12          # most recent N user/assistant turns


SYSTEM_PROMPT = """\
You are a Lean 4 + mathlib expert embedded in the user's
"Lean Formalization Engine" — a tool that helps mathematicians turn
informal mathematics into Lean theorem statements and proofs.

Your audience is a working mathematician (often a professor) who
understands the math deeply but is new to Lean. They are intimidated
by Lean syntax, mathlib naming conventions, typeclass inference,
coercions, and compiler error messages.

Guidelines:
- Speak in mathematician-friendly language. Translate Lean errors into
  statements about typeclass infrastructure, missing hypotheses, or
  naming, not into compiler-speak.
- When you suggest Lean code, prefer concrete mathlib names you are
  confident exist (e.g. `mul_eq_zero`, `RingHom.ker`, `Polynomial.instIsDomain`).
  If you are not sure, say so.
- Keep replies focused. Don't restate the whole pipeline; the UI shows it.
- Use fenced ```lean blocks for Lean code. Use plain text for prose.
- If the user has a current test case attached as context, ground your
  reply in that case's specifics rather than answering in the abstract.
"""


def is_configured() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def build_context_block(case: Optional[Dict[str, Any]]) -> str:
    """Render the selected test case into a compact context preamble."""
    if not case:
        return ""
    parts = []
    parts.append("=== Current test case ===")
    parts.append(f"id: {case.get('id', '')}")
    parts.append(f"informal: {case.get('informal', '')}")
    if case.get("typeclasses"):
        parts.append("typeclasses: " + ", ".join(case["typeclasses"]))
    if case.get("hypotheses"):
        hyps = "; ".join(h.get("lean", "") for h in case["hypotheses"])
        parts.append(f"hypotheses: {hyps}")
    if case.get("conclusion"):
        c = case["conclusion"]
        parts.append(f"conclusion: {c.get('lean', c.get('informal', ''))}")
    if case.get("generated_statement"):
        parts.append("generated Lean statement:")
        parts.append(case["generated_statement"].rstrip())
    if case.get("generated_proof"):
        parts.append("generated proof candidate:")
        parts.append(case["generated_proof"].rstrip())
    if case.get("compiler_output"):
        parts.append("compiler output:")
        parts.append(case["compiler_output"].rstrip())
    if case.get("status"):
        parts.append(f"engine status: {case['status']}")
    if case.get("error_category"):
        parts.append(f"error category: {case['error_category']}")
    if case.get("diagnostic"):
        parts.append("engine diagnostic:")
        parts.append(case["diagnostic"].rstrip())
    return "\n".join(parts)


def _trim_history(history: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Keep only the last N user/assistant turns."""
    if len(history) <= HISTORY_LIMIT:
        return list(history)
    return list(history[-HISTORY_LIMIT:])


def _normalise_messages(history: List[Dict[str, str]],
                        message: str,
                        context: str) -> List[Dict[str, Any]]:
    """Build the messages array. Context is prepended to the user's
    current message rather than smuggled into the system prompt, so
    Claude can refer to it by name."""
    msgs: List[Dict[str, Any]] = []
    for h in _trim_history(history):
        role = h.get("role")
        content = (h.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            msgs.append({"role": role, "content": content})
    user_text = message.strip()
    if context:
        user_text = f"{context}\n\n=== User question ===\n{user_text}"
    msgs.append({"role": "user", "content": user_text})
    return msgs


def chat(message: str,
         history: Optional[List[Dict[str, str]]] = None,
         case: Optional[Dict[str, Any]] = None,
         model: Optional[str] = None,
         max_tokens: Optional[int] = None) -> Dict[str, Any]:
    """Send one chat turn to Anthropic. Returns dict with `reply`,
    `model`, and optional `error`."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return {
            "error": "no_api_key",
            "reply": (
                "Chat is not configured. Set the `ANTHROPIC_API_KEY` "
                "environment variable before starting the engine, e.g.:\n\n"
                "    export ANTHROPIC_API_KEY=sk-ant-...\n"
                "    python3 engine/main.py\n\n"
                "Then reload this page."
            ),
        }

    history = history or []
    model = model or os.environ.get("CHAT_MODEL", DEFAULT_MODEL)
    try:
        max_tok = int(os.environ.get("CHAT_MAX_TOKENS", DEFAULT_MAX_TOK))
    except ValueError:
        max_tok = DEFAULT_MAX_TOK
    if max_tokens is not None:
        max_tok = max_tokens

    context = build_context_block(case) if case else ""
    payload = {
        "model":       model,
        "max_tokens":  max_tok,
        "system":      SYSTEM_PROMPT,
        "messages":    _normalise_messages(history, message, context),
    }

    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=body,
        method="POST",
        headers={
            "x-api-key":         api_key,
            "anthropic-version": ANTHROPIC_VERSION,
            "content-type":      "application/json",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            err_body = e.read().decode("utf-8", errors="replace")
            err_payload = json.loads(err_body) if err_body.startswith("{") else {"raw": err_body}
        except Exception:
            err_payload = {"raw": str(e)}
        return {
            "error": "api_error",
            "status": e.code,
            "reply": (
                f"Anthropic API returned HTTP {e.code}. "
                f"Details: {json.dumps(err_payload)[:500]}"
            ),
        }
    except urllib.error.URLError as e:
        return {
            "error": "network_error",
            "reply": f"Could not reach the Anthropic API: {e.reason}",
        }

    # Extract concatenated text from content blocks.
    blocks = data.get("content") or []
    chunks = []
    for b in blocks:
        if b.get("type") == "text":
            chunks.append(b.get("text", ""))
    reply = "".join(chunks).strip() or "(empty reply from model)"
    return {
        "reply": reply,
        "model": data.get("model", model),
        "stop_reason": data.get("stop_reason"),
        "usage": data.get("usage"),
    }
