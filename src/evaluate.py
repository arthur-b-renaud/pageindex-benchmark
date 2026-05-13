"""Span IoU scoring against LegalBench-RAG ground truth.

Ground truth is character offsets in the raw PDF text. Predictions are
PageIndex nodes with page ranges. We translate page ranges into char
spans using pymupdf's page-by-page text, then compute IoU.
"""

from __future__ import annotations

import statistics
from functools import lru_cache
from pathlib import Path

import fitz  # type: ignore  # pymupdf

from src.config import IOU_THRESHOLD


@lru_cache(maxsize=256)
def _page_offsets(pdf_path: str) -> tuple[tuple[int, int], ...]:
    """Cumulative character offsets per page in the PDF text concatenation."""
    doc = fitz.open(pdf_path)
    offsets: list[tuple[int, int]] = []
    cursor = 0
    for page in doc:
        text = page.get_text()
        start, end = cursor, cursor + len(text)
        offsets.append((start, end))
        cursor = end
    doc.close()
    return tuple(offsets)


def pages_to_char_span(pdf_path: str, pages: list[int]) -> tuple[int, int] | None:
    """Map a 1-indexed page list to a (start_char, end_char) range."""
    if not pages:
        return None
    offsets = _page_offsets(pdf_path)
    idxs = [p - 1 for p in pages if 0 < p <= len(offsets)]
    if not idxs:
        return None
    return offsets[min(idxs)][0], offsets[max(idxs)][1]


def iou(a: tuple[int, int], b: tuple[int, int]) -> float:
    inter = max(0, min(a[1], b[1]) - max(a[0], b[0]))
    union = max(a[1], b[1]) - min(a[0], b[0])
    return inter / union if union > 0 else 0.0


def score_query(
    predicted_spans: list[tuple[int, int]],
    truth_spans: list[tuple[int, int]],
    k: int,
) -> tuple[float, float]:
    """Return (Precision@k, Recall@k) for one query."""
    hits_pred = sum(
        1 for ps in predicted_spans[:k] if any(iou(ps, ts) > IOU_THRESHOLD for ts in truth_spans)
    )
    hits_truth = sum(
        1 for ts in truth_spans if any(iou(ps, ts) > IOU_THRESHOLD for ps in predicted_spans[:k])
    )
    precision = hits_pred / k if k else 0.0
    recall = hits_truth / len(truth_spans) if truth_spans else 0.0
    return precision, recall


def aggregate(per_query: list[dict]) -> dict:
    """Roll per-query metrics into headline numbers."""
    def mean(key: str) -> float:
        vals = [q[key] for q in per_query if key in q]
        return statistics.mean(vals) if vals else 0.0

    return {
        "n": len(per_query),
        "precision_at_1": mean("precision_at_1"),
        "precision_at_4": mean("precision_at_4"),
        "recall_at_1": mean("recall_at_1"),
        "recall_at_4": mean("recall_at_4"),
        "mean_cost_usd": mean("cost_usd"),
        "mean_latency_s": mean("latency_s"),
    }


def resolve_pdf_path(corpus_root: Path, document: str) -> Path:
    """LegalBench file_path strings are relative; resolve them against the corpus root."""
    p = (corpus_root / document).resolve()
    if p.exists():
        return p
    matches = list(corpus_root.rglob(Path(document).name))
    return matches[0] if matches else p
