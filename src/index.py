"""Build and cache PageIndex trees per PDF.

Why a thin wrapper: PageIndex's public API changes; isolate the call here
so swaps to a pinned commit do not ripple through scripts.
"""

from __future__ import annotations

import json
from pathlib import Path

from src.config import CACHE_DIR, INDEX_MODEL


def tree_cache_path(pdf: Path) -> Path:
    return CACHE_DIR / "trees" / f"{pdf.stem}.json"


def build_or_load_tree(pdf: Path) -> dict:
    """Return the PageIndex tree for `pdf`, building once and caching forever."""
    cache = tree_cache_path(pdf)
    if cache.exists():
        return json.loads(cache.read_text())

    # Import lazily so the rest of the repo works without PageIndex installed.
    from pageindex import PageIndexClient  # type: ignore

    client = PageIndexClient(model=INDEX_MODEL)
    tree = client.build_tree(str(pdf))

    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(tree, ensure_ascii=False, indent=2))
    return tree
