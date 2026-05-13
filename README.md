# PageIndex vs Vector RAG on LegalBench-RAG

Vectorless RAG benchmark on structured legal documents. Does structure beat similarity?

![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)
![Reproducible](https://img.shields.io/badge/reproducible-yes-brightgreen.svg)
[![Upstream: PageIndex](https://img.shields.io/badge/upstream-VectifyAI%2FPageIndex-black.svg)](https://github.com/VectifyAI/PageIndex)

## TL;DR

- We run [PageIndex](https://github.com/VectifyAI/PageIndex) on the `privacy_qa` subset of LegalBench-RAG-mini.
- We compare two retrieval models (Claude Opus 4.7, Claude Haiku 4.5) against the published vector-RAG baselines from arXiv:2408.10343.
- Read the headline table below. Reproduce in three commands.

## Headline result

| Method     | Retrieval model            | Precision@1 | Precision@4 | Recall@1 | Recall@4 | Cost $/query | Latency p50 |
|------------|----------------------------|-------------|-------------|----------|----------|--------------|-------------|
| PageIndex  | claude-opus-4-7            | TBD         | TBD         | TBD      | TBD      | TBD          | TBD         |
| PageIndex  | claude-haiku-4-5           | TBD         | TBD         | TBD      | TBD      | TBD          | TBD         |
| Vector RAG | best from paper (Table 4)  | TBD         | TBD         | TBD      | TBD      | n/a          | n/a         |
| Vector RAG | OpenAI embeddings baseline | TBD         | TBD         | TBD      | TBD      | n/a          | n/a         |

Numbers fill in after the first full run. Methodology is fully described below and the pipeline is reproducible from a single `make` command.

## Why this matters

- Similarity is not relevance. On structured documents, the right chunk is the one whose parent header and sibling table make it interpretable, not the one whose embedding is closest.
- Tree retrieval returns a citation path. For finance, law, and compliance, that path is a precondition of production use, not a bonus.
- A smaller model with structural reasoning can rival a larger model with vectors. If true, this changes the economics of long-document RAG.

## How PageIndex works in 30 seconds

PageIndex builds a hierarchical tree from a document's structure: sections, subsections, page ranges, the whole table of contents made machine-readable. At query time, an LLM walks the tree, expanding promising branches and pruning the rest, and returns the leaf most likely to contain the answer. No chunks, no embeddings, no vector store. Upstream: https://github.com/VectifyAI/PageIndex.

## Methodology in 60 seconds

- Dataset: LegalBench-RAG-mini, `privacy_qa` subset, ~194 queries with character-level ground truth spans.
- Retrieval: PageIndex tree navigation, top-k = 1 and 4.
- Retrieval models via OpenRouter: `anthropic/claude-opus-4-7`, `anthropic/claude-haiku-4-5`.
- Indexing model held constant: `anthropic/claude-haiku-4-5`. Isolates retrieval as the variable.
- Vector baselines: not re-run. Cited from arXiv:2408.10343 Table 4.
- Metric: predicted spans converted from PageIndex nodes to char ranges via `pymupdf`, then scored with IoU > 0.5 against ground truth, producing Precision@k and Recall@k.

## Setup

```bash
make setup          # install deps via uv, copy .env.example
# edit .env to set OPENROUTER_API_KEY
make data           # fetch LegalBench-RAG-mini privacy_qa subset
```

## Reproduce

```bash
make index          # build PageIndex tree per PDF, cache to results/
make retrieve       # run both models, cache responses
make evaluate       # compute Precision@k, Recall@k, cost, latency
```

Cost ceiling for one full Opus run on `privacy_qa` is a few tens of USD. Haiku is roughly an order of magnitude cheaper. Open `notebooks/results.ipynb` for charts and qualitative examples; it runs from cached results in under 30 seconds.

## Repo structure

```
pageindex-benchmark/
├── src/                # logic: llm, data, index, retrieve, evaluate
├── scripts/            # orchestration: build, retrieve, evaluate
├── notebooks/          # results.ipynb, runs from cache
├── data/               # downloaded corpus (git-ignored)
├── results/            # cached trees, retrievals, metrics
├── CLAUDE.md           # constraints for Claude Code sessions
├── README.md           # this file
└── pyproject.toml
```

## Limitations

- Single sub-corpus (`privacy_qa`). The full claim needs `contract_nli` and `maud` too. PRs welcome; extending is a one-line change in `src/config.py`.
- Single dataset. LegalBench-RAG is one benchmark, not the world. Cross-dataset agreement is the next question.
- No statistical significance testing on n=194. The deltas need to be large to be trusted. Bootstrapped confidence intervals are a useful PR.

## Contributing

- Add a corpus: one line in `src/config.py` and a download step in `scripts/01_build_indices.py`.
- Add a retrieval model: one entry in the OpenRouter model registry in `src/config.py`. The harness picks it up automatically.

Issues and pull requests are welcome. If you find a bug in the eval harness, open an issue with a reproducer before sending a fix.

## Citations

```bibtex
@article{pipitone2024legalbench,
  title  = {LegalBench-RAG: A Benchmark for Retrieval-Augmented Generation in the Legal Domain},
  author = {Pipitone, Nicholas and Alami, Ghita Houir},
  journal= {arXiv preprint arXiv:2408.10343},
  year   = {2024}
}

@software{pageindex2025,
  title  = {PageIndex: Reasoning-based RAG for Long Documents},
  author = {VectifyAI},
  year   = {2025},
  url    = {https://github.com/VectifyAI/PageIndex}
}
```

## License

MIT.

## Acknowledgements

- [VectifyAI](https://github.com/VectifyAI) for PageIndex.
- [ZeroEntropy](https://github.com/zeroentropy-cc/legalbenchrag) for LegalBench-RAG.
- [adorosario/pageindex-rag-benchmark](https://github.com/adorosario/pageindex-rag-benchmark) for the prior-art benchmark scaffold that informed this repo.
