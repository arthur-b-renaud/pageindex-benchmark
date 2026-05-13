# CLAUDE.md

Guidance for Claude Code sessions in this repo. Read once per session and follow on every edit.

## Intent

Benchmark PageIndex (vectorless, tree-based RAG) against the published vector-RAG baselines on the `privacy_qa` subset of LegalBench-RAG-mini.

- Primary hypothesis: PageIndex beats vector RAG on Precision@1 because it navigates document structure, not similarity.
- Secondary hypothesis: Haiku 4.5 + PageIndex stays competitive with Opus 4.7 + PageIndex, because the work happens in the tree, not the parameters.

## Scope lock

In scope: one sub-corpus (`privacy_qa`), two retrieval models, indexing model held constant, no async, no UI, no rerun of vector baselines. Extending to `contract_nli` or `maud` is a one-line change in `src/config.py`. Do not expand scope without an explicit ask.

## Code constraints

- Each `src/*.py` under 150 lines, target under 100.
- Full type annotations on public functions.
- Pure functions by default. Classes only when state persists across calls.
- No factories, no DI containers, no abstract base classes for a single impl.
- Docstrings explain why, not what.
- Scripts orchestrate, `src/` holds logic.
- Cache trees and retrieval outputs to disk. Reruns must be free.
- Sequential only. No async, no retries.
- Stdlib first. Deps in `pyproject.toml` are the closed set. Adding one requires an explicit ask.

## OpenRouter convention

One client, one entry point in `src/llm.py`:

```python
def complete(model: str, messages: list[dict], **kwargs) -> tuple[str, dict]:
    """Returns (response_text, usage_dict). Usage includes prompt/completion tokens and USD cost."""
```

- Uses the `openai` SDK with `base_url="https://openrouter.ai/api/v1"`.
- PageIndex calls LiteLLM internally. Route LiteLLM through OpenRouter via env vars. Reuse `OPENROUTER_API_KEY`.
- Pinned models in `src/config.py`:
  - Frontier retrieval: `anthropic/claude-opus-4-7`
  - Light retrieval: `anthropic/claude-haiku-4-5`
  - Indexing (constant): `anthropic/claude-haiku-4-5`

Haiku 4.5 keeps confounders inside one model family. Swapping in Qwen or Mistral is a different post.

## Evaluation rule

Ground truth is character-level spans in the PDF text. PageIndex returns nodes with page ranges. The harness in `src/evaluate.py` converts predicted nodes to char spans via `pymupdf` page offsets, then scores:

- Precision@k = (predicted spans with IoU > 0.5 to any GT span) / k
- Recall@k = (GT spans covered by any predicted span with IoU > 0.5) / |GT|

Changing the threshold or the formula requires updating the README and the notebook in the same commit.

## Data and licensing

- LegalBench-RAG: MIT, https://github.com/zeroentropy-cc/legalbenchrag, arXiv:2408.10343. Cite Table 4 for vector baselines. Do not re-run them.
- PageIndex: MIT, https://github.com/VectifyAI/PageIndex. Install from source, pin the commit in `pyproject.toml`.

## Cache policy

Never auto-delete `results/` or `data/cache/`. They cost real dollars to regenerate. A script that invalidates cache must require `--force` and print a warning first.

## Public prose style

Applies to `README.md`, notebook markdown, and any text shipped publicly.

- Plain markdown.
- No em dashes.
- No excessive bolding.
- No marketing voice.
- Short sentences. Numbers over adjectives.
- Code blocks and tables over prose where possible.
