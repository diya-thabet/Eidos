---
title: "Redesign plan"
area: phases
tags: [phases, architecture]
source: "code review of 2026-12-12"
status: proposed
last_updated: 2026-12-12
---

# Redesign plan

**Goal:** one code-intelligence engine that a developer can run in a terminal, a pipeline, an AI assistant or a
web app, built to a standard that can be sold. Why it should exist: [positioning](../01-product/positioning.md).
The target shape: [target architecture](../02-architecture/target-architecture.md).

## How "from scratch" is meant here

Every folder and boundary is redesigned, and weak parts are replaced or deleted. The code moves step by step,
with the existing tests passing after each step. It is **not** an empty folder rewritten from memory: the
parsers and rules carry nine languages of behaviour that a rewrite would lose and take a long time to regain.

## What the review found

| Finding | Effect |
|---|---|
| The Next.js app is mostly a mock-up: pages show fixed text, sign-in points to routes that do not exist | the only working interface is `frontend-lite` |
| Its API types no longer match the server (`answer` for `answer_text`, lists where pages are returned) | it would break even once connected |
| The database migration does not run; tables are created by a silent fallback | no safe upgrade of a real database |
| SQLite, in-memory and demo modes are wired through the code | what is tested is not what runs |
| Analysis reads database models; the base layer imports the top | the engine cannot be used on its own |
| Routes hold the queries and the business rules | behaviour cannot be reused by a command line or an assistant |
| Ingestion runs inside the web process; limits and counters are per process | a restart loses work; two workers disagree |
| Quotas, Redis, Qdrant, model summaries: present but not connected | cost and confusion with no value |
| Text embeddings are hashes | search by meaning does not work |
| Parser helpers are copied across eight parsers; five files have poor code health | every change is made many times |
| Calls are matched by name, and some rules judge by name only | false findings, which destroy trust |
| The container runs as root; dependencies are not locked; CI checks little | not ready for production |
| No licence file in a public repository | nobody may legally use it |

## Phases

One pull request per step. A phase is done only when its exit check passes.

| # | Phase | Steps | Exit check |
|---|---|---|---|
| 0 | Safety net | format; pin versions; secret and dependency scans; link check; true coverage figure; record the API contract | CI fails on a style, security or contract change |
| 1 | New layout | move to `src/backend` and `src/frontend`; rename the package `app` to `eidos`; `deploy/` for containers | same tests pass from the new paths |
| 2 | Real database | PostgreSQL only; new migration baseline; test that migrations match the models; delete SQLite and demo modes | an empty server reaches the current schema by migration alone |
| 3 | Engine and command line | pull parsers, graph, rules, documentation and review into `eidos.engine` with no database or web imports; shared parser base; `eidos analyze`, `eidos docs`, `eidos review` | the command line analyses a repository with no server; an import test guards the boundary |
| 4 | Server | feature modules; job queue and worker; `/api/v1`; vector search in PostgreSQL; real embeddings; delete unused features | restarting loses no job; two API instances behave as one |
| 5 | Integrations | GitHub Action; SARIF annotations; documentation drift check; assistant (MCP) server; published package and image | a fresh repository gets results from a few lines of pipeline configuration |
| 6 | Web | new pages on a client generated from the API; one sign-in; accessibility and browser tests; then delete `frontend-lite` | every job `frontend-lite` does is done, and tested end to end |
| 7 | Launch | licence, installation in one command, documentation site, load test, monitoring, public examples | a stranger installs it and gets value in ten minutes |

The command line comes before the web on purpose: it is the smallest complete product, it proves the engine is
independent, and it is what people can try and share.

## Rules during the redesign

- No step changes behaviour and structure at once.
- A file that is touched leaves with code health at least as good, and new files score 10.
- A feature is deleted with its tests and its documentation, and the decision is recorded.
- New features wait until phase 4 is done.

## Waiting on the owner

1. Is the step-by-step reading of "from scratch" right?
2. PostgreSQL only, dropping MySQL, Oracle, SQL Server and SQLite?
3. Delete quotas, plans and usage metering until there is something to sell?
4. Licence: permissive (Apache 2.0) or protective (AGPL with a commercial option)?
