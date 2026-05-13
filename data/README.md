# Data

LegalBench-RAG-mini is fetched from the canonical ZeroEntropy repo via `make data`. Raw files live under `data/raw/` and are git-ignored.

## What `make data` does

1. Clones https://github.com/zeroentropy-cc/legalbenchrag into `data/raw/legalbenchrag/`.
2. Symlinks the configured sub-corpus into stable paths:
   - Queries: `data/raw/benchmarks/<corpus>.json`
   - PDFs: `data/raw/corpus/<corpus>/`

## If the upstream layout changes

Edit `scripts/00_fetch_data.py` to match the new paths. The rest of the pipeline reads exclusively through `src/data.py`, so updates stay localized.

## Manual fallback

```bash
git clone --depth 1 https://github.com/zeroentropy-cc/legalbenchrag data/raw/legalbenchrag
ln -s ../legalbenchrag/benchmarks/privacy_qa.json data/raw/benchmarks/privacy_qa.json
ln -s ../legalbenchrag/corpus/privacy_qa data/raw/corpus/privacy_qa
```

## License

LegalBench-RAG is released under the MIT License. See the upstream repo for the full text and citation requirements.
