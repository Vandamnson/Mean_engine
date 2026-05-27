"""Logic-graph helpers.

For the prototype the YAML carries hand-written node/edge lists. Once a
real extractor is wired in, this module is where the conversion from
parsed objects/hypotheses/conclusion to graph nodes will live.

Node kinds are constrained so the UI can colour them consistently.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List

# Recognised node kinds. The UI maps each to a colour.
NODE_KINDS: List[str] = [
    "object",       # e.g. R : Type*, a : R, f : R →+* S
    "typeclass",    # e.g. [CommRing R]
    "hypothesis",   # e.g. h : a * b = 0
    "construction", # e.g. Polynomial R, Ideal R, Quotient R I
    "fact",         # mathlib lemma / instance the engine plans to invoke
    "conclusion",   # the goal of the theorem
    "import",       # mathlib import (rare; usually implicit)
]

# Style hints consumed by the front-end. Kept in Python so the back-end
# can optionally render the same graph offline.
KIND_STYLE: Dict[str, Dict[str, str]] = {
    "object":       {"color": "#6c8ebf", "shape": "box"},
    "typeclass":    {"color": "#9673a6", "shape": "ellipse"},
    "hypothesis":   {"color": "#82b366", "shape": "box"},
    "construction": {"color": "#d79b00", "shape": "diamond"},
    "fact":         {"color": "#b85450", "shape": "ellipse"},
    "conclusion":   {"color": "#e8a33d", "shape": "star"},
    "import":       {"color": "#999999", "shape": "dot"},
}


def style_for(kind: str) -> Dict[str, str]:
    """Return a colour/shape dict for a node kind, falling back to grey."""
    return KIND_STYLE.get(kind, {"color": "#bbbbbb", "shape": "box"})


def annotate(graph: Dict[str, Any]) -> Dict[str, Any]:
    """Attach style hints to every node in a graph dict."""
    nodes: Iterable[dict] = graph.get("nodes", [])
    edges: Iterable[dict] = graph.get("edges", [])
    out_nodes = []
    for n in nodes:
        kind = n.get("kind", "object")
        styled = dict(n)
        styled.setdefault("kind", kind)
        styled.update({"style": style_for(kind)})
        out_nodes.append(styled)
    return {"nodes": out_nodes, "edges": list(edges)}


def pipeline_graph(stages: list[tuple[str, str]]) -> Dict[str, Any]:
    """Static workflow graph: one node per pipeline stage, edges in sequence.

    The UI uses this so the workflow panel and logic panel share a
    rendering style.
    """
    nodes = [
        {
            "id": stage_id,
            "kind": "stage",
            "label": label,
            "style": {"color": "#cccccc", "shape": "box"},
        }
        for stage_id, label in stages
    ]
    edges = [
        {"from": stages[i][0], "to": stages[i + 1][0], "label": ""}
        for i in range(len(stages) - 1)
    ]
    return {"nodes": nodes, "edges": edges}
