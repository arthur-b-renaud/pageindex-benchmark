"""Fetch LegalBench-RAG-mini and the corresponding corpus.

The upstream layout: queries live in a JSON per sub-corpus under
`benchmarks/`, PDFs live under `corpus/<sub_corpus>/`.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from rich.console import Console

from src.config import CORPUS, LEGALBENCH_REPO, RAW_DIR

console = Console()


def main() -> int:
    target = RAW_DIR / "legalbenchrag"
    if not target.exists():
        console.print(f"[bold]Cloning {LEGALBENCH_REPO}[/] into {target}")
        subprocess.run(
            ["git", "clone", "--depth", "1", LEGALBENCH_REPO, str(target)], check=True
        )
    else:
        console.print(f"[dim]{target} already present; skipping clone.[/]")

    # Symlink benchmarks/ and corpus/<sub_corpus>/ into a stable location.
    bench_src = target / "benchmarks" / f"{CORPUS}.json"
    corp_src = target / "corpus" / CORPUS
    if not bench_src.exists():
        console.print(f"[red]Missing {bench_src}. Check the upstream repo layout.[/]")
        return 1
    if not corp_src.exists():
        console.print(f"[red]Missing {corp_src}. PDFs may need a separate download step.[/]")
        return 1

    (RAW_DIR / "benchmarks").mkdir(exist_ok=True)
    (RAW_DIR / "corpus").mkdir(exist_ok=True)
    bench_dst = RAW_DIR / "benchmarks" / f"{CORPUS}.json"
    corp_dst = RAW_DIR / "corpus" / CORPUS
    if not bench_dst.exists():
        bench_dst.symlink_to(bench_src.resolve())
    if not corp_dst.exists():
        corp_dst.symlink_to(corp_src.resolve())

    n_pdfs = len(list(corp_dst.rglob("*.pdf")))
    console.print(f"[green]Ready:[/] {CORPUS} with {n_pdfs} PDFs and queries at {bench_dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
