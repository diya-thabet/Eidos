---
title: "Architecture"
area: architecture
tags: [architecture]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Architecture

| File | Purpose |
|---|---|
| [target-architecture.md](target-architecture.md) | The structure being built |
| [overview.md](overview.md) | The parts, and the known weaknesses |
| [system-architecture.md](system-architecture.md) | Diagram, startup, request path, background work |
| [technology-stack.md](technology-stack.md) | What is used, and what is configured but unused |
| [analysis-pipeline.md](analysis-pipeline.md) | Ingestion, parsers, graph |
| [intelligence.md](intelligence.md) | Summaries, questions, review, documentation, guardrails |
| [llm-providers.md](llm-providers.md) | Language model configuration |
| [security.md](security.md) | Sign-in, secrets, limits, webhooks |
| [web-parity.md](web-parity.md) | What the new web app must do before the old page is deleted |
| [data-model.md](data-model.md) | Tables and columns (generated) |
| [api-reference.md](api-reference.md) | Every endpoint and who may call it (generated) |

Target structure: [ADR 0001](../adr/0001-backend-feature-modules.md).
