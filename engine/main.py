"""HTTP server for the Lean Formalization Engine prototype.

stdlib only except for PyYAML. Run with:

    python3 engine/main.py

then open http://localhost:8765 in a browser.

Endpoints
---------
GET  /                      → static/index.html
GET  /static/<path>         → static files
GET  /api/cases             → [{id, informal, status, domain}, ...]
GET  /api/case/<id>         → full case dict (parsed YAML entry)
GET  /api/pipeline          → static pipeline graph (workflow panel)
GET  /api/run/<id>          → runs the pipeline and returns the full
                              ordered list of stage events as JSON.
                              The UI plays them back with a delay so
                              the user sees stages light up in turn.
"""

from __future__ import annotations

import json
import sys
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlparse

# Make `engine` importable when this file is run directly.
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine import logic_graph as lg            # noqa: E402
from engine import pipeline as pl               # noqa: E402
from engine import chat as chat_mod             # noqa: E402

try:
    import yaml  # PyYAML
except ImportError:                              # pragma: no cover
    sys.stderr.write(
        "\n[engine] PyYAML is required. Install with:\n"
        "    pip3 install pyyaml --break-system-packages\n\n"
    )
    raise

# --------------------------------------------------------------------------
# Test-case loader
# --------------------------------------------------------------------------

CASES_FILE = ROOT / "test-cases" / "rings_basic.yaml"
STATIC_DIR = HERE / "static"


def load_cases() -> Dict[str, Dict[str, Any]]:
    """Load every case from the YAML file, keyed by id."""
    with CASES_FILE.open("r") as f:
        data = yaml.safe_load(f)
    cases = data.get("cases", [])
    return {c["id"]: c for c in cases}


# --------------------------------------------------------------------------
# HTTP handler
# --------------------------------------------------------------------------

class EngineHandler(BaseHTTPRequestHandler):
    # Quieter logs.
    def log_message(self, fmt: str, *args: Any) -> None:
        sys.stderr.write("[engine] " + (fmt % args) + "\n")

    # -- helpers -----------------------------------------------------------

    def _send_json(self, payload: Any, status: int = 200) -> None:
        body = json.dumps(payload, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_static(self, rel_path: str) -> None:
        candidate = (STATIC_DIR / rel_path).resolve()
        if STATIC_DIR.resolve() not in candidate.parents and candidate != STATIC_DIR.resolve():
            self.send_error(403, "forbidden")
            return
        if not candidate.is_file():
            self.send_error(404, "not found")
            return
        ctype = {
            ".html": "text/html; charset=utf-8",
            ".js":   "application/javascript; charset=utf-8",
            ".css":  "text/css; charset=utf-8",
            ".svg":  "image/svg+xml",
        }.get(candidate.suffix, "application/octet-stream")
        body = candidate.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    # -- routing -----------------------------------------------------------

    def do_GET(self) -> None:                     # noqa: N802
        path = urlparse(self.path).path

        if path == "/" or path == "/index.html":
            self._send_static("index.html")
            return

        if path.startswith("/static/"):
            self._send_static(path[len("/static/"):])
            return

        if path == "/api/cases":
            cases = load_cases()
            summary = [
                {
                    "id":       c["id"],
                    "informal": c["informal"],
                    "status":   c.get("status", "UNKNOWN"),
                    "domain":   c.get("domain", ""),
                }
                for c in cases.values()
            ]
            self._send_json(summary)
            return

        if path.startswith("/api/case/"):
            cid = path[len("/api/case/"):]
            cases = load_cases()
            if cid not in cases:
                self.send_error(404, f"unknown case: {cid}")
                return
            self._send_json(cases[cid])
            return

        if path == "/api/pipeline":
            self._send_json(lg.pipeline_graph(pl.PIPELINE))
            return

        if path == "/api/chat/status":
            self._send_json({
                "configured": chat_mod.is_configured(),
                "model":      os.environ.get("CHAT_MODEL", chat_mod.DEFAULT_MODEL),
            })
            return

        if path.startswith("/api/run/"):
            cid = path[len("/api/run/"):]
            cases = load_cases()
            if cid not in cases:
                self.send_error(404, f"unknown case: {cid}")
                return
            case = cases[cid]
            events: List[Dict[str, Any]] = []
            for ev in pl.run_pipeline(case):
                ev_json = ev.to_json()
                # Annotate the logic-graph payload with style hints.
                if ev.stage == "build_logic_graph":
                    ev_json["payload"] = lg.annotate(ev_json["payload"])
                events.append(ev_json)
            self._send_json({
                "case_id":  cid,
                "events":   events,
                "pipeline": [{"id": s, "label": l} for s, l in pl.PIPELINE],
            })
            return

        self.send_error(404, "not found")

    def do_POST(self) -> None:                    # noqa: N802
        path = urlparse(self.path).path

        if path == "/api/chat":
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                length = 0
            raw = self.rfile.read(length) if length > 0 else b""
            try:
                body = json.loads(raw.decode("utf-8") or "{}")
            except json.JSONDecodeError:
                self.send_error(400, "invalid json")
                return

            message = (body.get("message") or "").strip()
            if not message:
                self.send_error(400, "empty message")
                return
            history = body.get("history") or []
            case_id = body.get("case_id")
            case_obj = None
            if case_id:
                cases = load_cases()
                case_obj = cases.get(case_id)

            result = chat_mod.chat(
                message=message,
                history=history,
                case=case_obj,
            )
            self._send_json(result)
            return

        self.send_error(404, "not found")


# --------------------------------------------------------------------------
# Entrypoint
# --------------------------------------------------------------------------

def main() -> None:
    port = int(os.environ.get("PORT", "8765"))
    server = ThreadingHTTPServer(("127.0.0.1", port), EngineHandler)
    chat_status = (
        f"chat: enabled (model={os.environ.get('CHAT_MODEL', chat_mod.DEFAULT_MODEL)})"
        if chat_mod.is_configured()
        else "chat: disabled (set ANTHROPIC_API_KEY to enable)"
    )
    sys.stderr.write(
        f"\n[engine] Lean Formalization Engine prototype\n"
        f"[engine] serving on http://localhost:{port}\n"
        f"[engine] cases file: {CASES_FILE}\n"
        f"[engine] {chat_status}\n"
        f"[engine] press Ctrl-C to stop\n\n"
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        sys.stderr.write("\n[engine] shutting down\n")
        server.server_close()


if __name__ == "__main__":
    main()
