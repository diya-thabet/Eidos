---
title: "Build history"
area: phases
tags: [phases]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Build history

From the old plans and hand-off. "Built" means code and tests exist, not that every part is connected: gaps are
in the [backlog](../07-management/backlog.md).

| Step | Built |
|---|---|
| 0 to 2 | project skeleton, repository ingestion, C# parser, symbol graph |
| 3 | summaries and indexing |
| 4 | questions and answers |
| 5 | pull request review |
| 6 | generated documentation |
| 7 | evaluation and guardrails |
| 8 | sign-in, ownership, encrypted tokens |
| 10 | middleware, pagination, search, comparison, export, webhooks, diagrams, trends |
| Languages | Java, Python, TypeScript, Go, Rust, C, C++ |
| Metrics | complexity, dependencies, git blame, dead code, clones, coupling |
| Platform | coverage, quality gates, audit log, key scopes, call cycles, tags, bulk actions, health score, SBOM, incremental health |
| Access | role scopes, repository levels, teams, permission cache |
| Documentation engine | more types, diagrams, five output formats |
| Models | provider registry, model listing, direct chat |
| 2026-12-12 | green build, merge guard, access control closed, this documentation |

## Real repository checks

The old hand-off records each parser being tried on public repositories (for example `pallets/click`,
`ardalis/GuardClauses`, `charmbracelet/bubbletea`, `fmtlib/fmt`) with symbols, edges, health and export round
trips working. These were not repeated now.
