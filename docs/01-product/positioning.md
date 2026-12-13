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

## Four ideas approved by the owner, 2026-12-12

Documentation drift checks and code graphs for assistants already exist, as young tools
([DocPulse](https://github.com/YoniRaviv/DocPulse), [docrot](https://pypi.org/project/docrot/),
[code-review-graph](https://github.com/salaikyaw/code-review-graph)), so the line above is not enough on its own.

| Idea | What it is | Limit to state openly |
|---|---|---|
| **Truth checker** (flagship) | give it any text about a codebase; each structural claim is *proven* with file and line, *contradicted*, or *cannot verify* | judges structure (what exists, who calls what), not intent or behaviour |
| Architecture rules | one rules file for every language; the build fails and a diagram shows where | only as good as the call and import graph |
| Published accuracy | measured results on real open projects, misses included | needs a labelled set kept up to date |
| One-command report | shareable page and badge, no account, no server | |

Two web searches showed no tool doing the truth checker this way. That is not proof: research it properly before
building.

## Truth checker: research of 2026-12-13

One web search, results not tried out: several small open-source tools already check documentation against code,
among them [docproof](https://github.com/melbinjp/docproof),
[readme-lies](https://pypi.org/project/readme-lies/0.1.0/),
[doccheck](https://github.com/PrathameshKulkarni2k4/doccheck) and
[docverity](https://glama.ai/mcp/servers/deveshagarwal/docverity). So "nobody does this" is wrong. Where Eidos can
differ is a code graph across eight languages: methods of a class, and who calls whom.

First version (`eidos check`): paths, symbols and "A calls B" written in backticks. It does not read plain
sentences or fenced file trees, so it would not have caught the false file in the old README's tree.

Measurements of 2026-12-13, every "false" checked by hand.

| Set | Result | What it is worth |
|---|---|---|
| Eidos's own docs, while building it | 60 true, 0 false, 12 not verifiable | the checker was tuned on it |
| 12 public repositories it had not seen (those the download tests clone) | 28 false, **1 of them right** | the honest first number |
| The same 12 after fixing the three causes | 99 true, 1 false (right), 206 not verifiable | tuned on them now, not independent |

The three causes: upgrade guides naming removed functions, C system headers and library functions such as
`assert()`, and a file name pattern with a date in it. A fresh set of repositories is needed before quoting any
accuracy figure.

## Spreading it, approved by the owner, 2026-12-12

| Idea | What it is | Condition |
|---|---|---|
| Editor underlines | VS Code underlines a false sentence in a README or comment, proof on hover | needs the truth checker |
| AI honesty scoreboard | how often generated code documentation states false things | open method and data, fair to every tool, ours included |
| Paste-a-link website | report and map for any public repository | paid hosting and abuse limits; the owner approves the cost first |
| Fix real READMEs | small fixes offered to maintainers for proven errors | checked by a person, approved one by one, never mass posting |

Later: an open file format for verified claims, and a shareable picture of a repository's architecture.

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
