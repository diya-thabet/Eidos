---
title: "Product overview"
area: product
tags: [product]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Product overview

Eidos is a code intelligence platform. A user registers a Git repository; Eidos clones it, parses the source,
builds a graph of symbols and relationships, and answers questions about it. The core works without any language
model: everything is derived from the code. A model, when configured, adds prose.

## Who it is for

| User | What they need |
|---|---|
| Developer joining a codebase | ask questions, read generated docs, see diagrams |
| Reviewer | know which behaviour a change puts at risk and what it can break |
| Team lead | follow code health over time, set quality gates |
| CI pipeline | ingest, evaluate a gate, export SARIF or a software bill of materials |
| Administrator | users, roles, language model providers |

## What it does

| Capability | Detail |
|---|---|
| Parse | C#, Java, Python, TypeScript and TSX, Go, Rust, C, C++ |
| Explore | symbols, edges, call graphs, search, class and module diagrams, snapshot comparison |
| Explain | questions answered with file and line evidence, confidence and verification steps |
| Review | risk findings and blast radius for a unified diff |
| Document | nine document types, exported as Markdown, HTML, Docusaurus, Confluence or GitHub wiki |
| Measure | [66 health rules](../03-domain/catalogues/health-rules.md), complexity, coupling, clones, dead code, churn |
| Gate | [quality gates](../03-domain/scoring-and-gates.md) and test coverage uploads |
| Export | JSON, `.eidos` portable file, CSV, SARIF, Markdown, CycloneDX and SPDX |
| Administer | roles, teams, API keys, audit log, plans, language model providers |

## Principles

1. Every output cites files and lines.
2. No model is required.
3. The same API and output format for every language.
4. A snapshot is never changed by a later ingestion.
5. A review reports behaviour risks, not style.

## Editions

`EIDOS_EDITION` is `internal` (default) or `client`. In code it changes the log format and whether the quota
check would apply. It does **not** turn sign-in on or off: `EIDOS_AUTH_ENABLED` does. Quotas are not attached to
any route yet (see the [backlog](../07-management/backlog.md)).
