---
title: "Code health"
area: quality
tags: [quality]
source: "code as of 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Code health

CodeScene project `Eidos` (id 88803), analysis read on 2026-12-12.

| Measure | On 12 Dec | Target |
|---|---|---|
| Average code health | 8.56 | 9.5 or more |
| Hotspot code health | 6.33 | 9 or more |
| New and moved files | not gated | 10 |
| A pull request | not gated | never lowers a file |

Worst hotspots:

| File | Health | Plan |
|---|---|---|
| `frontend-lite/js/pages.js` | 2.77 | deleted with `frontend-lite` |
| `src/backend/eidos/engine/docs/generator.py` | 3.36 | split when the documentation module moves |
| `frontend-lite/js/core.js` | 4.6 | deleted with `frontend-lite` |
| `frontend-lite/js/graph.js` | 5.3 | deleted with `frontend-lite` |
| `src/backend/eidos/reasoning/answer_builder.py` | 6.0 | split when the knowledge module moves |

The pull request gate is switched on after the module moves, because moved code counts as new code.
