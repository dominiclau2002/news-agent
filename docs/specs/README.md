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
- [`sprint-1/`](sprint-1/) — first working digest, then the bot. Create the
  GitHub issues in this order so the numbers match the file names.
  - [`GH-1`](sprint-1/GH-1-store-and-fetch.md) — database schema and feed
    fetching into `articles`
  - [`GH-2`](sprint-1/GH-2-summarise.md) — `Summarizer` interface, Claude
    adapter, cached topic digests
  - [`GH-3`](sprint-1/GH-3-digest-to-owner.md) — scheduled digest to the
    admins
  - [`GH-4`](sprint-1/GH-4-bot-service.md) — webhook service, registration,
    topic selection
  - [`GH-5`](sprint-1/GH-5-source-moderation.md) — feed suggestions, admin
    approval, mute/prefer
  - [`GH-6`](sprint-1/GH-6-schedules.md) — daily delivery to every user and `/now`
  - [`GH-7`](sprint-1/GH-7-feedback-and-providers.md) — feedback buttons,
    OpenAI and Gemini adapters
  - [`GH-8`](sprint-1/GH-8-vector-store.md) — `VectorStore` interface, Qdrant
    hybrid search (dense + BM25 + reranking), pgvector later
