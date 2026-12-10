# Architecture and extension points

This starter uses Python's standard library for retrieval, the terminal interface and Gemini REST calls. `pypdf` is the only collection dependency. No model is fine-tuned on GIKI documents.

## Collection and provenance

`sources/seeds.json` is the reviewed URL list. The collector fetches GIKI public sources and relevant linked PDFs within a bounded request budget. Each record has a stable URL-derived ID, requested/final URLs, download time, SHA-256, content type, edition/scope labels and extraction status. It does not log in to student systems. External Google Drive links are discoverable references, not silently ingested sources.

`data/raw/` contains snapshots; `data/text/` contains extracted text; `data/pages.jsonl` stores one PDF page or web page per record. PDF page numbers are one-based. Printed page numbers remain null until manually mapped. Low-text pages are flagged; OCR is not implemented. `scripts/audit_library.py` assigns verified scope/edition labels and exports `docs/coverage.md` plus the CSV source manifest.

`--resume` collects new seeds without replacing previously visited URLs, including prior failures. For a fresh snapshot, run without `--resume`; it rewrites the manifest and page index. Old raw files may remain on disk and are not indexed unless present in the new manifest. Review new failures and policy changes before publishing updated answers.

## Retrieval and generation

The bot filters by program level and optional faculty, excludes archives, deduplicates equal page text, and scores overlapping chunks with BM25-style term matching. A small vocabulary expands common spelling variants and Roman Urdu/English aliases. It is not a semantic multilingual embedding model. Short, unrelated terms can still retrieve weak matches; quality requires evaluation.

For known policy topics, companion pages preserve exceptions and edition conflicts. The generation request contains only the question, relevant excerpts and curator caveats. It sends no chat history. Gemini is instructed to abstain without evidence and use source IDs. The program validates that referenced IDs exist, then maps them to original links. Semantic entailment is not mechanically checked.

## Model and errors

The selected model must be on an explicit free-model allowlist. Temporary upstream errors or a missing model can fall back within that list; quota, authorization and malformed-request errors stop. The API key is sent in the `x-goog-api-key` header and is read only from the environment. API error bodies are suppressed because they can contain request details.

The allowlist reflects a dated provider pricing snapshot, not an account billing guarantee. No search-grounding or other paid tool is enabled. Review provider availability before changing the default or deploying.

## Adding an interface

Use `Library.search(question)` and `generate(question, results, scope)` behind a server endpoint. A public deployment needs server-side keys, input limits, per-user rate limiting, abuse handling, monitoring, semantic answer evaluation and a review workflow for source changes. The repository supplies terminal Q&A and `local_web.py`, a localhost browser server with static assets in `web/`. The browser sends questions to a same-origin endpoint and receives answers with source URLs. Raw source files and secrets are never served. This development server binds to loopback, restricts Host/Origin and payload size, and permits at most two concurrent generations; it is not a public production server. Do not expose the key or public raw-document directory through a browser bundle.
