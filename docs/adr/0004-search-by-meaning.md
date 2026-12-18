---
title: "ADR 0004: search by meaning"
area: adr
tags: [adr, search]
status: proposed
date: 2026-12-18
---

# ADR 0004: search by meaning

## Context

Search matches names and words. A question such as "Where is the job queue?" finds nothing named that, and Ask
answered about database migrations. On 2026-12-17 two models were tried on 20 questions about this repository
(pass mark set first: 11 correct in the first five): words-only search 5 to 7, `bge-small` 10, the code model
`jinaai/jina-embeddings-v2-base-code` 11 with exact names listed first. The numbers are in the
[backlog](../07-management/backlog.md).

## Decision

- **Where the vectors live:** PostgreSQL with the `vector` extension (the compose image already has it), in a new table
  `symbol_embeddings`: one row per symbol and model, deleted with its snapshot. Vectors travel as text, so no new
  Python package is needed for the database.
- **No approximate index.** A snapshot holds thousands of symbols; an exact scan filtered by snapshot is fast and
  never loses a result. Revisit when a snapshot passes about 100,000 symbols.
- **What is embedded:** exactly what was measured: the words of the name, the words of the qualified name and the
  first 20 lines of the source, at most 1,500 characters; test code left out. It is built from the database
  (`symbols.source_code`), so no clone is needed and the work can happen after the analysis.
- **When:** after the analysis, as a separate step in the worker, a batch at a time. The analysis is finished and
  usable first. A batch is committed on its own, so a restart loses at most one batch and a new analysis is never
  held up for more than one.
- **Order of results:** a symbol whose name is the query first, then by meaning. Only this order reached the pass mark.
- **Off by default** (`EIDOS_SEMANTIC_SEARCH`). It needs the optional `semantic` extra (`fastembed`, which runs the
  model on the CPU without PyTorch) and downloads the model (about 640 MB, Apache-2.0 licence) on first use. The
  Docker image installs the extra and the compose file turns it on; an offline install runs without it.
- **Honest states:** the search answers `unavailable`, `preparing` (with how many are done) or `ready`. It never falls
  back to word search while calling it meaning search.

## Consequences

- A full analysis of a large repository needs about 17 more minutes of CPU on a laptop, in the background.
- The API process loads the model once, on the first question (a few seconds and some memory).
- The `vector` extension must be creatable by the migration's database user.
- Changing the model re-embeds each snapshot; old vectors are removed.
- Accuracy is what was measured: 11 of 20, so a third of plain-language questions still miss. Say so in the product.
