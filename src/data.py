"""Load LegalBench-RAG queries and corpus from disk.

Why on-disk only: data fetch lives in `scripts/00_fetch_data.py`. This
module assumes files are already present under data/raw/ and just parses.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from src.config import CORPUS, RAW_DIR


@dataclass(frozen=True)
class Span:
    """Character-level ground truth span inside a single PDF."""

    document: str
    start: int
    end: int
    text: str


@dataclass(frozen=True)
class Query:
    """One benchmark query with its ground truth spans."""

    qid: str
    question: str
    document: str
    answers: tuple[Span, ...]


def queries_path() -> Path:
    return RAW_DIR / "benchmarks" / f"{CORPUS}.json"


def corpus_dir() -> Path:
    return RAW_DIR / "corpus" / CORPUS


def load_queries() -> list[Query]:
    """Parse LegalBench-RAG queries for the configured sub-corpus."""
    qpath = queries_path()
    if not qpath.exists():
        raise FileNotFoundError(
            f"{qpath} not found. Run `make data` to fetch LegalBench-RAG-mini."
        )
    raw = json.loads(qpath.read_text())
    items = raw.get("tests", raw) if isinstance(raw, dict) else raw

    out: list[Query] = []
    for i, q in enumerate(items):
        snippets = q.get("snippets", [])
        spans = tuple(
            Span(
                document=s["file_path"],
                start=int(s["span"][0]),
                end=int(s["span"][1]),
                text=s.get("answer", ""),
            )
            for s in snippets
        )
        doc = spans[0].document if spans else q.get("file_path", "")
        out.append(
            Query(
                qid=str(q.get("query_id", i)),
                question=q["query"],
                document=doc,
                answers=spans,
            )
        )
    return out


def list_documents() -> list[Path]:
    """Return the PDF paths referenced by the configured corpus."""
    return sorted(corpus_dir().rglob("*.pdf"))
