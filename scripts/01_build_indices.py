"""Build PageIndex trees for every PDF in the configured corpus."""

from __future__ import annotations

import sys

from rich.console import Console
from rich.progress import track

from src.data import list_documents
from src.index import build_or_load_tree, tree_cache_path

console = Console()


def main() -> int:
    pdfs = list_documents()
    if not pdfs:
        console.print("[red]No PDFs found. Run `make data` first.[/]")
        return 1

    console.print(f"[bold]Building PageIndex trees for {len(pdfs)} PDFs[/]")
    for pdf in track(pdfs, description="Indexing"):
        cache = tree_cache_path(pdf)
        if cache.exists():
            continue
        build_or_load_tree(pdf)

    console.print(f"[green]Done.[/] Trees cached under data/cache/trees/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
