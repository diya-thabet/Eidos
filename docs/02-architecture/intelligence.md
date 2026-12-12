---
title: "Summaries, questions, review, documentation and guardrails"
area: architecture
tags: [architecture]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Summaries, questions, review, documentation and guardrails

## Summaries and indexing

Facts are derived from the graph for each symbol, file and module: purpose, inputs, outputs, side effects
(guessed from callee names), risks (fan-in or fan-out of 5 or more, 50 lines or more), citations and confidence.
Model-written summaries are a placeholder that falls back to these facts. Embeddings are a hash of the text
unless an API key is passed, so vector search is **not semantic** by default, and the vectors live in memory.

## Questions

| Type | Example | What is retrieved |
|---|---|---|
| architecture | How is the system structured? | module summaries |
| flow | What happens when `CreateOrder` is called? | outgoing calls |
| component | What does `UserService` do? | the symbol and its neighbours |
| impact | What breaks if I change `GetById`? | incoming calls, up to 3 steps |
| general | anything else | vector search |

The target symbol comes from the request, or from backticks, dotted names or PascalCase in the question. The
answer carries evidence, confidence and a verification list, with or without a model.

## Pull request review

`POST .../review` with a unified diff. Changed lines are mapped to symbols; eight detectors look for removed
validation, removed null checks, removed error handling, changed conditions, new side effects, changed returns,
concurrency and security-sensitive code. Callers are followed up to 3 steps (at most 50 symbols). Scoring is in
[scoring and gates](../03-domain/scoring-and-gates.md).

## Documentation

| Type | Content |
|---|---|
| `readme`, `architecture` | the whole codebase |
| `module` | one namespace |
| `flow` | the call trace from an entry point |
| `runbook` | entry points, configuration, known risks |
| `api_reference`, `onboarding` | public interface; getting started |
| `changelog` | difference between two snapshots |
| `dependency_map` | internal and external dependencies |

Diagrams are Mermaid. Generating again adds new versions. A model only rewrites what was derived.

## Guardrails

`POST .../evaluate` scores generated documents and reviews: invented symbols, missing citations, stale content,
coverage. A sanitizer can find prompt injection and personal data. **Only the output check inside evaluation
uses it**: questions and diffs reach the model unfiltered.
