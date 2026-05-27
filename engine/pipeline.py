"""Pipeline stages for the Lean Formalization Engine prototype.

Each stage is a pure function that takes the current `state` (a dict
that accumulates as the pipeline progresses) and returns a `StageEvent`
describing what happened: which stage, the payload it produced, and any
human-readable note.

For the prototype, stage outputs are sourced from the seed YAML rather
than computed by an LLM or by Lean. This keeps the architecture honest
to the project plan (every stage is replaceable) while letting the UI
demo a complete end-to-end run.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Callable, Dict, Iterable, List


# Ordered pipeline. Each entry: (stage_id, human_label).
PIPELINE: List[tuple[str, str]] = [
    ("parse_informal",     "Parse informal statement"),
    ("build_logic_graph",  "Build logic graph"),
    ("generate_statement", "Generate Lean statement"),
    ("generate_proof",     "Generate proof candidate"),
    ("compile",            "Run Lean compiler"),
    ("classify",           "Classify result"),
    ("diagnose",           "Mathematician-friendly diagnostic"),
]


@dataclass
class StageEvent:
    """One stage's contribution to the run trace."""
    stage: str
    label: str
    payload: Dict[str, Any] = field(default_factory=dict)
    note: str = ""

    def to_json(self) -> Dict[str, Any]:
        return asdict(self)


# --------------------------------------------------------------------------
# Stage implementations
# --------------------------------------------------------------------------
# Each stage receives the seed `case` (loaded from YAML) plus the running
# `state` and returns a StageEvent. The state dict is accumulated across
# stages so later stages can reference earlier outputs.
# --------------------------------------------------------------------------


def parse_informal(case: dict, state: dict) -> StageEvent:
    """Extract the mathematical objects, hypotheses, and conclusion."""
    payload = {
        "informal":          case["informal"],
        "extracted_objects": case.get("extracted_objects", []),
        "typeclasses":       case.get("typeclasses", []),
        "hypotheses":        case.get("hypotheses", []),
        "conclusion":        case.get("conclusion", {}),
    }
    state["parsed"] = payload
    obj_n = len(payload["extracted_objects"])
    hyp_n = len(payload["hypotheses"])
    note = f"Found {obj_n} object(s) and {hyp_n} hypothesis(es); conclusion identified."
    return StageEvent("parse_informal", "Parse informal statement", payload, note)


def build_logic_graph(case: dict, state: dict) -> StageEvent:
    """Lift the parsed objects into a node/edge graph for the UI."""
    graph = case.get("logic_graph", {"nodes": [], "edges": []})
    state["logic_graph"] = graph
    n = len(graph.get("nodes", []))
    e = len(graph.get("edges", []))
    note = f"Logic graph has {n} nodes and {e} edges."
    return StageEvent("build_logic_graph", "Build logic graph", graph, note)


def generate_statement(case: dict, state: dict) -> StageEvent:
    """Emit the candidate Lean theorem statement."""
    payload = {
        "lean_file":         case.get("lean_file"),
        "imports":           case.get("imports", []),
        "needed_facts":      case.get("needed_facts", []),
        "generated_statement": case["generated_statement"],
    }
    state["statement"] = payload
    note = f"Statement targets `{payload['lean_file']}`; needs {len(payload['needed_facts'])} mathlib fact(s)."
    return StageEvent("generate_statement", "Generate Lean statement", payload, note)


def generate_proof(case: dict, state: dict) -> StageEvent:
    """Emit the candidate proof term / tactic block."""
    payload = {"generated_proof": case["generated_proof"]}
    state["proof"] = payload
    body = (case["generated_proof"] or "").strip()
    if not body or "sorry" in body:
        note = "Proof body is empty or contains `sorry` — statement-only run."
    else:
        note = f"Proof candidate: `{body.splitlines()[0][:80]}`"
    return StageEvent("generate_proof", "Generate proof candidate", payload, note)


def compile_stage(case: dict, state: dict) -> StageEvent:
    """Mock the Lean compile step. A real implementation would shell out
    to `lake env lean` and capture stderr."""
    output = case.get("compiler_output", "") or ""
    payload = {
        "compiler_output": output,
        "exit_code":       0 if not output.strip() else 0,  # mocked, no real failures yet
        "lean_file":       case.get("lean_file"),
    }
    state["compile"] = payload
    if output.strip():
        note = "Lean produced output (hint or warning) — see compile panel."
    else:
        note = "Lean accepted the file silently."
    return StageEvent("compile", "Run Lean compiler", payload, note)


def classify(case: dict, state: dict) -> StageEvent:
    """Bucket the outcome into one of the project's error categories."""
    payload = {
        "error_category": case.get("error_category"),
        "status":         case.get("status", "UNKNOWN"),
    }
    state["classification"] = payload
    if payload["error_category"]:
        note = f"Classified as `{payload['error_category']}` (status {payload['status']})."
    else:
        note = f"No errors. Status `{payload['status']}`."
    return StageEvent("classify", "Classify result", payload, note)


def diagnose(case: dict, state: dict) -> StageEvent:
    """Produce a human-readable explanation aimed at a mathematician."""
    payload = {
        "diagnostic": case.get("diagnostic", "").strip(),
        "next_step":  case.get("next_step", "").strip(),
        "status":     case.get("status", "UNKNOWN"),
    }
    state["diagnosis"] = payload
    note = "Diagnostic ready."
    return StageEvent("diagnose", "Mathematician-friendly diagnostic", payload, note)


STAGE_FUNCS: Dict[str, Callable[[dict, dict], StageEvent]] = {
    "parse_informal":     parse_informal,
    "build_logic_graph":  build_logic_graph,
    "generate_statement": generate_statement,
    "generate_proof":     generate_proof,
    "compile":            compile_stage,
    "classify":           classify,
    "diagnose":           diagnose,
}


def run_pipeline(case: dict) -> Iterable[StageEvent]:
    """Yield a StageEvent for each pipeline stage, in order."""
    state: dict = {}
    for stage_id, _ in PIPELINE:
        fn = STAGE_FUNCS[stage_id]
        yield fn(case, state)
