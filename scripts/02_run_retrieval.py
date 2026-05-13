"""Run retrieval for both models across all queries. Cache per-model JSON."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from rich.console import Console
from rich.progress import track

from src.config import CORPUS, RESULTS_DIR, RETRIEVAL_MODELS, TOP_KS
from src.data import corpus_dir, load_queries
from src.evaluate import resolve_pdf_path
from src.index import build_or_load_tree
from src.retrieve import retrieve

console = Console()
MAX_K = max(TOP_KS)


def run_for_model(name: str, model: str) -> Path:
    out_path = RESULTS_DIR / f"retrieval_{name}.json"
    cached = json.loads(out_path.read_text()) if out_path.exists() else {}

    queries = load_queries()
    croot = corpus_dir()
    console.print(f"[bold]{name}[/] ({model}) on {len(queries)} queries")

    for q in track(queries, description=name):
        if q.qid in cached:
            continue
        pdf = resolve_pdf_path(croot, q.document)
        tree = build_or_load_tree(pdf)
        pred = retrieve(model, tree, q.question, k=MAX_K)
        cached[q.qid] = {
            "qid": q.qid,
            "document": str(pdf.relative_to(croot)) if pdf.is_relative_to(croot) else q.document,
            "question": q.question,
            "node_ids": list(pred.node_ids),
            "usage": pred.usage,
        }
        # Write incrementally so an interruption does not lose work.
        out_path.write_text(json.dumps(cached, ensure_ascii=False, indent=2))

    console.print(f"[green]Wrote {out_path}[/]")
    return out_path


def main() -> int:
    for name, model in RETRIEVAL_MODELS.items():
        run_for_model(name, model)
    return 0


if __name__ == "__main__":
    sys.exit(main())
