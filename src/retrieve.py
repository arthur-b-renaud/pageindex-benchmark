"""Tree navigation via an LLM.

Why a flat node list rather than the raw tree: the LLM picks node IDs; the
caller resolves IDs back to page ranges. Keeps the prompt small and the
output strict JSON.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from src.llm import complete

SYSTEM_PROMPT = (
    "You navigate a hierarchical document index to find the section that answers "
    "a user question. You are given a flat list of nodes with id, title, and "
    "page_range. Return only the top-{k} node ids most likely to contain the answer. "
    "Output strict JSON: {\"node_ids\": [\"...\", \"...\"]}."
)


@dataclass(frozen=True)
class Prediction:
    node_ids: tuple[str, ...]
    usage: dict


def _flatten(tree: dict, out: list[dict] | None = None) -> list[dict]:
    out = [] if out is None else out
    nid = tree.get("node_id") or tree.get("id") or f"n{len(out)}"
    out.append(
        {
            "id": nid,
            "title": tree.get("title", "")[:200],
            "page_range": tree.get("page_range") or tree.get("pages") or [],
        }
    )
    for child in tree.get("children", []) or tree.get("nodes", []) or []:
        _flatten(child, out)
    return out


def retrieve(model: str, tree: dict, question: str, k: int) -> Prediction:
    """Pick the top-k node ids from `tree` that answer `question` using `model`."""
    nodes = _flatten(tree)
    user = json.dumps(
        {"question": question, "k": k, "nodes": nodes}, ensure_ascii=False
    )
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT.format(k=k)},
        {"role": "user", "content": user},
    ]
    text, usage = complete(model, messages, temperature=0.0, response_format={"type": "json_object"})

    try:
        ids = json.loads(text).get("node_ids", [])
    except json.JSONDecodeError:
        ids = []
    ids = [str(i) for i in ids][:k]
    return Prediction(node_ids=tuple(ids), usage=usage)


def node_page_range(tree: dict, node_id: str) -> list[int]:
    """Look up a node's page range by id. Returns [] if not found."""
    for n in _flatten(tree):
        if n["id"] == node_id:
            pages = n["page_range"]
            if isinstance(pages, list) and len(pages) == 2:
                return list(range(int(pages[0]), int(pages[1]) + 1))
            if isinstance(pages, list):
                return [int(p) for p in pages]
    return []
