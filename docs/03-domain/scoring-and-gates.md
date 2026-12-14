---
title: "Scoring and gates"
area: domain
tags: [domain]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-14
---

# Scoring and gates

A snapshot has one health score. `POST .../health` reports it beside the findings, and `GET .../health-score`
breaks it down by category.

## The findings report (`POST .../health`)

The findings of every rule, and `category_scores`: for each rule category, the share of symbols without a finding.
The request can filter the findings and change thresholds. That changes what is listed, never the score, which is
always judged on every rule with its default threshold, plus the uploaded test coverage.

Default thresholds, all changeable per request:

| Setting | Default |
|---|---|
| `max_method_lines` | 30 |
| `max_class_lines` | 300 |
| `max_parameters` | 5 |
| `max_fan_out` / `max_fan_in` | 10 / 15 |
| `max_children` | 20 |
| `max_inheritance_depth` | 4 |
| `max_god_class_methods` | 15 |

The request can also pick `categories`, list `disabled_rules` and set `use_llm`.

## The score

A weighted sum of nine categories, each from 0 to 100.

| Category | Weight | Score |
|---|---|---|
| complexity | 20 | 100 - min(3 x average cyclomatic, 30) - min(maximum / 2, 20) - min(% long functions, 50) |
| design | 20 | 100 - 5 per error finding in every 100 functions |
| security | 15 | 100 - 15 per security finding |
| duplication | 10 | 100 - 10 per clone group in every 100 functions |
| dead code | 10 | 100 - 5 per unreachable function in every 100 |
| dependencies | 10 | 100 - 8 per dependency issue in every 10 dependencies |
| documentation | 5 | percentage of public symbols documented |
| naming | 5 | 100 - 3 per violation in every 100 functions |
| testing | 5 | 50 if tests exist, plus coverage / 2 |

Findings, dead functions, clone groups and the other counts come from running the rules on the stored snapshot
with the default thresholds. The same numbers feed quality gates, which compare the plain counts.

The score weighs counts against the size of the project, so that a large project is not worse than a small one for
having more of the same. Below 100 functions, or 10 dependencies, the counts are taken as they are. Security is never
weighed: one leaked password matters in a project of any size.

Grades: A from 90, B from 80, C from 70, D from 60, otherwise F. The same letters grade uploaded coverage.

## Quality gates

A gate passes when every configured check passes: `max_errors`, `max_warnings`, `max_findings`,
`max_avg_cyclomatic_complexity`, `max_max_cyclomatic_complexity`, `max_long_functions`, `max_clone_groups`,
`max_dead_functions`, `max_module_cycles`, `max_instability_violations`, `min_coverage_percent`, and
`blocked_rules` (rule ids that must have no finding). A gate with no check passes.

## Review risk score

| Factor | Points | At most |
|---|---|---|
| changed symbols | 4 each | 20 |
| impacted symbols | 3 each | 30 |
| findings | 5 each | 30 |
| high severity findings | 10 each | 20 |

Total capped at 100: low below 25, medium below 50, high below 70, critical from 70.

## Module coupling

| Metric | Formula |
|---|---|
| Ca, Ce | modules that depend on this one; modules it depends on |
| Instability | Ce / (Ca + Ce) |
| Abstractness | abstract types / types |
| Distance | absolute value of (abstractness + instability - 1) |
| Cohesion | edges inside the module / all its edges |

## Complexity

Cyclomatic (McCabe) counts decision points; cognitive also penalises nesting and recursion. Rules CX004 to
CX007 fire above 15 and 30 (cyclomatic) and 20 and 40 (cognitive). Clones are functions with the same syntax
shape; near clones are at least 60 % similar.
