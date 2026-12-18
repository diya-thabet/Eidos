---
title: "Backlog"
area: management
tags: [management]
source: "code as of 2026-12-12 and the archived plans"
status: live
last_updated: 2026-12-12
---

# Backlog

In order. One pull request each. The wider plan: [redesign plan](../04-phases/redesign-plan.md).

## Now

Phases are in the [redesign plan](../04-phases/redesign-plan.md). The
[front-end refactoring](../04-phases/front-end-refactoring/README.md) is finished (2026-12-17). Next in line:

- **Search by meaning**: built (2026-12-18), off by default, see its section below. Next: put it in front of
  the owner's own repositories and measure it on questions that were not used for tuning.
- **Repeated findings.** `DS001`, `AR001` and `MC005` report the same dependency cycle three ways (83 findings of
  this kind on `click`). Keep one. The cycles also rest on calls matched by name, so some may not exist.
- **Calls on an object** are resolved only when the receiver names a module or type, or one method could be meant.
  Resolving from the object's type would find more.
- **Test functions count as dead code.** Nothing in the code calls them: 159 of the 488 reported on this
  repository are tests, which lowers its score.
- **The score's points per finding** were chosen for plain counts and not recalibrated for rates.
- **Score history keeps old numbers**: `/health-history` serves stored rows, so a snapshot not asked for since
  2026-12-14 still shows the score of an older formula.
- **The score is computed on every request**, running all rules and clone detection; nothing is cached.
- **Questions without a model often miss the point**: "Who calls redirect_to_provider?" got a general description,
  not the callers (2026-12-17).
- **The web app cannot choose a model provider** for questions, reviews or documents; it uses the default.
- **The graph page reads the graph in pages of 1,000** (about 40 requests on a large repository) and draws every
  circle. A very large repository needs one endpoint that returns a ready, limited graph.
  The code map no longer has this limit (one circle per file); the other graph views still do.
- **A provider's connection test fetches whatever address an administrator enters** and returns part of the answer.
  Deployments that must not let administrators reach the internal network need an allow list.
- **Kubernetes has no web app**: `deploy/kubernetes/` runs the API (with a migration step) and its services, and
  nothing in CI applies these files.
- **Health comparison:** snapshots analysed before 2026-12-17 have no stored findings; analyse them again.
- **Code health below 9** (local CodeScene scores, 2026-12-16): the parsers, `answer_builder.py`,
  `llm_providers.py`, and the diagram and blame endpoints.
- **Document generators take 5 to 7 arguments**, which CodeScene counts against them.
- **"Has tests" is a substring match**: any path with those four letters, "latest" included, counts.
- **Export leaves out dependencies and git history**, so an imported snapshot reports neither.
- **Gate evaluation** runs every rule and clone detection on each call, with no cache.
- **Built-in names outside Python.** `malloc()` in C or `setTimeout()` in TypeScript still resolves to the only
  definition of that name in another file.
- **`eidos review --diff`** does not follow removed or renamed symbols: a patch names no earlier version.
- **Review is noisy.** Every line with `await` is flagged as concurrency risk, and the score reaches 100 on an
  ordinary refactor.
- **Frontend changelog claims eight hooks that were never committed** (`use-search.ts` and others in <!-- eidos: ignore -->
  `src/frontend/docs/CHANGELOG.md`). Found by `eidos check` on 2026-12-13.
- **Measure `eidos check` again** on repositories not used so far, before quoting an accuracy figure.
- **A real cycle.** `engine.rules.code_health` and the rule modules import each other.
- **Weak answers.** "Who calls escape?" is classified as a general question and answered with a generic summary.

1. `eidos check` in CI on this repository, and measured on other projects' documentation.
2. Speed on large repositories: health scoring and snapshot import.
3. CodeScene pull request gate, then the remaining hotspots.

## Security

- Review which roles may use the model endpoints.
- Strengthen account verification.
- Turn sign-in on in the Kubernetes sample.
- Restrict which hosts the branch listing may contact.
- Run the input sanitizer before questions and diffs reach a model.
- Record repository and settings changes in the audit log.
- Server-side logout.
- Replace `require_repo_access`, unused by routes, with the functions in `eidos/auth/access.py`.

- A worker whose machine vanishes keeps its lock until PostgreSQL's TCP keepalive gives up: set keepalives.
- `/metrics` no longer counts analyses: they happen in the worker. Count them from the database.

## Search by meaning: built, off by default

[ADR 0004](../adr/0004-search-by-meaning.md). Switch on with `EIDOS_SEMANTIC_SEARCH=true` and the `semantic` extra;
the compose file reads it from `deploy/.env`. The vectors are made by the worker after an analysis (a batch at a
time, only while no analysis is waiting) and live in `symbol_embeddings`. The symbols screen has "Find by meaning";
`GET .../search/meaning` says `unavailable`, `preparing` (how far) or `ready`; Ask uses it for questions that name
no symbol.

Measured on 2026-12-17 with 20 questions on this repository, pass mark set first: 11. The product code
(`tools/eval/search_by_meaning.py`) gives the same on 2026-12-18 (2,058 non-test symbols):

| Search | Correct in the first five | Time to embed |
|---|---|---|
| Today's search | 5 | none |
| Words split into parts, any may match | 7 | none |
| `BAAI/bge-small-en-v1.5` | 10 | 2 minutes |
| `jinaai/jina-embeddings-v2-base-code`, exact names first (the product) | 11, all 5 exact names kept | 5 to 6 minutes for 2,000 symbols |

It passes only just: 8 of 13 plain-language questions still miss. A large repository needs much longer (about
10 seconds per 64 symbols on this laptop; the owner's 2,608-file repository has about 10,000 symbols to embed).

Not done: an index for very large snapshots (an exact scan is used), a progress line on the report screen, embedding
module and file summaries, and measuring on questions that were not used to choose the text that is embedded.

## Built but not connected

To be replaced: placeholder summaries and hash embeddings.

## Ideas from the old plans, not started

Billing; organisations with SSO; CI step that comments on pull requests; editor
extensions; scheduled analysis; outgoing notifications.
