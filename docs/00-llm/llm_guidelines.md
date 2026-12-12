# Engineering rules: Eidos

The general way of working is the `cranky-cto` skill. This file holds what is specific to this project.
When rules conflict: the owner's words, then security and legal duties, then this file, then ADRs, then plans.

## Product invariants (breaking one is severity 1)

| # | Invariant | Practical rule |
|---|---|---|
| I-1 | <for example: tenant isolation> | <how it is enforced and tested> |

## Stack and module rules

<languages, versions, frameworks, allowed references between modules>

## Commands (keep exact)

```bash
<build>
<format check>
<unit and integration tests>
<frontend lint, type check, tests, build>
<regenerate generated files>
<run the app locally>
```

## Definition of Done

- [ ] Every acceptance criterion has a test; boundaries and unhappy paths covered
- [ ] Tests pass locally and appear in the CI run
- [ ] Coverage gate holds; analyzers and format clean
- [ ] Authorization and isolation tested for new endpoints
- [ ] Translations, accessibility and mobile checked
- [ ] Docs, tracker and hand-off updated; links check clean
