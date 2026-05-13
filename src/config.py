"""Central config.

One file to change to swap models, point at a new sub-corpus, or tune the
eval. Importing config has no side effects beyond loading dotenv.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Paths. Resolved relative to the repo root so scripts can run from anywhere.
ROOT: Path = Path(__file__).resolve().parents[1]
DATA_DIR: Path = ROOT / "data"
RAW_DIR: Path = DATA_DIR / "raw"
CACHE_DIR: Path = DATA_DIR / "cache"
RESULTS_DIR: Path = ROOT / "results"

for _p in (RAW_DIR, CACHE_DIR, RESULTS_DIR):
    _p.mkdir(parents=True, exist_ok=True)

# Sub-corpus under test. Extend by changing this single line.
CORPUS: str = "privacy_qa"

# Models pinned via env with safe defaults. Keep all three Anthropic to
# neutralise confounders unrelated to model size.
FRONTIER_MODEL: str = os.getenv("PAGEINDEX_FRONTIER_MODEL") or "anthropic/claude-opus-4-7"
LIGHT_MODEL: str = os.getenv("PAGEINDEX_LIGHT_MODEL") or "anthropic/claude-haiku-4-5"
INDEX_MODEL: str = os.getenv("PAGEINDEX_INDEX_MODEL") or "anthropic/claude-haiku-4-5"

RETRIEVAL_MODELS: dict[str, str] = {
    "opus": FRONTIER_MODEL,
    "haiku": LIGHT_MODEL,
}

# OpenRouter routing. PageIndex internals (LiteLLM) honor OPENAI_API_BASE.
OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
OPENROUTER_API_KEY: str | None = os.getenv("OPENROUTER_API_KEY")

# Eval. Threshold change requires updating README + notebook in same commit.
IOU_THRESHOLD: float = 0.5
TOP_KS: tuple[int, ...] = (1, 4)

# Dataset source. ZeroEntropy hosts the canonical LegalBench-RAG release.
LEGALBENCH_REPO: str = "https://github.com/zeroentropy-cc/legalbenchrag"
