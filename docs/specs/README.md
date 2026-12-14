# Implementation Specifications

Implementation specifications are organized by the sprint in which the work
begins. GitHub issue numbers provide the stable identity for each
specification.

```text
docs/specs/
└── sprint-N/
    └── GH-<issue number>-<short-description>.md
```

## Current folders

- [`sprint-0/`](sprint-0/) — repository scaffold.
  - [`scaffold`](sprint-0/scaffold.md) — repo layout, agent standards,
    security tooling, uv, CI and the tested skeleton
- [`sprint-1/`](sprint-1/) — the personal digest bot (scope of 2026-12-14). Create the GitHub issues in this order so the numbers match the file names.
  - [`GH-1`](sprint-1/GH-1-store-and-fetch.md) — schema, feed fetching, verbatim items with capped excerpts
  - [`GH-2`](sprint-1/GH-2-preferences.md) — preference profile (JSONB) and the LLM preference parser
  - [`GH-3`](sprint-1/GH-3-digest.md) — ranked daily digest to the owner, `/now`, purge
  - [`GH-4`](sprint-1/GH-4-bot-service.md) — owner-only webhook service and commands
  - [`GH-5`](sprint-1/GH-5-sources.md) — adding feeds with their terms recorded
  - [`GH-6`](sprint-1/GH-6-feedback.md) — thumbs feedback in ranking
  - [`GH-7`](sprint-1/GH-7-providers.md) — OpenAI, Gemini and OpenAI-compatible parsers
  - [`GH-8`](sprint-1/GH-8-vector-store.md) — `VectorStore` interface, Qdrant
    hybrid search (dense + BM25 + reranking), pgvector later
