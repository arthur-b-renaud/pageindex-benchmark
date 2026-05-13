"""Score cached retrievals and write results/metrics.json."""

from __future__ import annotations

import json
import sys

from rich.console import Console
from rich.table import Table

from src.config import RESULTS_DIR, RETRIEVAL_MODELS, TOP_KS
from src.data import corpus_dir, load_queries
from src.evaluate import aggregate, pages_to_char_span, resolve_pdf_path, score_query
from src.index import build_or_load_tree
from src.retrieve import node_page_range

console = Console()


def score_model(name: str) -> dict:
    in_path = RESULTS_DIR / f"retrieval_{name}.json"
    if not in_path.exists():
        console.print(f"[red]Missing {in_path}. Run scripts/02_run_retrieval.py first.[/]")
        return {}

    retrievals = json.loads(in_path.read_text())
    queries = {q.qid: q for q in load_queries()}
    croot = corpus_dir()

    per_query: list[dict] = []
    for qid, r in retrievals.items():
        q = queries.get(qid)
        if not q or not q.answers:
            continue
        pdf = resolve_pdf_path(croot, q.document)
        tree = build_or_load_tree(pdf)

        predicted_spans = []
        for nid in r["node_ids"]:
            pages = node_page_range(tree, nid)
            span = pages_to_char_span(str(pdf), pages)
            if span is not None:
                predicted_spans.append(span)
        truth_spans = [(a.start, a.end) for a in q.answers]

        p1, r1 = score_query(predicted_spans, truth_spans, 1)
        p4, r4 = score_query(predicted_spans, truth_spans, 4)
        per_query.append(
            {
                "qid": qid,
                "precision_at_1": p1,
                "precision_at_4": p4,
                "recall_at_1": r1,
                "recall_at_4": r4,
                "cost_usd": r["usage"].get("cost_usd", 0.0),
                "latency_s": r["usage"].get("latency_s", 0.0),
            }
        )

    return {"model": name, "per_query": per_query, "summary": aggregate(per_query)}


def main() -> int:
    out = {name: score_model(name) for name in RETRIEVAL_MODELS}
    (RESULTS_DIR / "metrics.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))

    table = Table(title=f"Precision@k / Recall@k (k in {list(TOP_KS)})")
    table.add_column("model")
    table.add_column("P@1", justify="right")
    table.add_column("P@4", justify="right")
    table.add_column("R@1", justify="right")
    table.add_column("R@4", justify="right")
    table.add_column("$/q", justify="right")
    table.add_column("p50 s", justify="right")
    for name, data in out.items():
        s = data.get("summary", {})
        table.add_row(
            name,
            f"{s.get('precision_at_1', 0):.3f}",
            f"{s.get('precision_at_4', 0):.3f}",
            f"{s.get('recall_at_1', 0):.3f}",
            f"{s.get('recall_at_4', 0):.3f}",
            f"{s.get('mean_cost_usd', 0):.4f}",
            f"{s.get('mean_latency_s', 0):.2f}",
        )
    console.print(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
