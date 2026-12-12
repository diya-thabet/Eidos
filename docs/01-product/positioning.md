---
title: "Positioning"
area: product
tags: [product]
source: "web search of 2026-12-12, mostly comparison articles written by vendors"
status: accepted
last_updated: 2026-12-12
---

# Positioning

**Lead with** trusted documentation in CI (owner's choice). **Line:** *Documentation and review that cannot make things up.* Eidos derives every statement from the
code, cites the file and line, and needs no model to do it.

## The market, as far as checked

| Kind | Examples | What they do well |
|---|---|---|
| Generated code wikis | [deepwiki-open and others](https://dosu.dev/articles/deepwiki-alternatives), [OpenWiki and others](https://repowise.dev/blog/comparisons/openwiki-alternatives) | readable pages written by a model; some serve assistants |
| AI code review | [CodeRabbit, Greptile and others](https://dev.to/rahulxsingh/7-best-coderabbit-alternatives-for-ai-code-review-in-2026-ko5) | comments on pull requests, paid per seat |
| Rule-based quality gates | [SonarQube](https://sourcegraph.com/blog/automated-code-review-tools), CodeScene | deterministic checks, many languages or deep metrics |

None of these claims was tested here. Do not compete head on: SonarQube has far more rules, and wiki generators
already exist.

## The opening

| Promise | Why it matters | What must be true |
|---|---|---|
| Documentation that fails the build when it stops being true | written docs rot; generated prose can invent | every statement traceable to the graph; a `--check` mode |
| Facts for AI assistants | assistants guess at large codebases | a fast assistant server answering who calls what, with citations |
| Change risk without a model | many teams may not send code to a provider | precise call graph; few false alarms |
| Runs anywhere | trying it must cost nothing | one command, no account, no server |

## Getting known

1. An open engine and command line that is useful in the first minute.
2. A CI action with a badge and annotations on pull requests.
3. An assistant (MCP) server listed where assistant users look, and a VS Code extension.
4. Public, regenerated documentation for well-known open repositories.
5. Honest published measurements: languages, speed, false-finding rate.

Money later: hosted service for teams (history, access control, sign-on), support and private deployment.

## Open

Licence; whether the name `Eidos` is free for a package and a trademark (not checked); who the first ten users
are.
