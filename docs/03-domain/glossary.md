---
title: "Glossary"
area: domain
tags: [domain]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Glossary

| Word | Meaning |
|---|---|
| Repository | a registered Git repository |
| Snapshot | one analysis of a repository at one commit |
| Symbol | a named code element: class, method, function, interface and so on |
| Fully qualified name (`fq_name`) | a symbol's full name, such as `Shop.Orders.OrderService.Place` |
| Edge | a relationship between symbols: calls, contains, inherits, implements, imports |
| Module | a namespace, or a folder when a language has none |
| Entry point | where execution starts: a controller action, `Main`, a worker |
| Summary | derived description of a symbol, file or module |
| Finding | one violation of a health rule |
| Health score | 0 to 100, see [scoring](scoring-and-gates.md) |
| Quality gate | thresholds a snapshot must meet |
| Hotspot | code that changes often and is complex |
| Bus factor | how few people know a piece of code |
| Blast radius | symbols that call, directly or indirectly, what a change touches |
| Portable file (`.eidos`) | a compressed export of a snapshot that another server can import |
