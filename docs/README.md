# Eidos documentation

| Where do I find | Folder |
|---|---|
| Agent memory and rules | [00-llm/llm_hands_off.md](00-llm/llm_hands_off.md), [00-llm/llm_guidelines.md](00-llm/llm_guidelines.md) |
| Business, personas, pricing | [01-product](01-product/README.md) |
| Architecture and stack | [02-architecture](02-architecture/README.md) |
| Business rules and formulas | [03-domain](03-domain/README.md) |
| Phases, stories, test cases | [04-phases](04-phases/README.md) |
| Testing and quality | [05-quality](05-quality/README.md) |
| Operations and runbooks | [06-operations](06-operations/README.md) |
| What is waiting on the owner | [07-management/still_wanted_from_team.md](07-management/still_wanted_from_team.md) |
| User help | [08-user-help](08-user-help/README.md) |
| Decisions | [adr](adr/README.md) |

One topic per file, kebab-case, in its area folder, with front matter. Split past about 600 lines.

Generated pages (API, data model, health rules, settings) are rebuilt with
`python tools/docs/gen_reference.py`.

## Older documents

`archive/` keeps them unchanged. They are not maintained and several claims in them are no longer true. Their
content now lives here:

| Archived | Now in |
|---|---|
| SYSTEM_OVERVIEW, USER_GUIDE, HOW_TO_USE, QUICKSTART | product, user help, API reference |
| ARCHITECTURE, PHASE3 to PHASE7, MULTI_LANGUAGE_PARSERS, LLM_PROVIDER_API | architecture |
| AUTHENTICATION, LOCAL_AUTH_GUIDE, PERMISSIONS, PHASE8, HARDENING | security, roles and permissions |
| CODE_HEALTH | health rules, scoring and gates |
| BACKEND_RUN_MODES, DEMO_MODE, DOCKER_GUIDE, KUBERNETES | operations |
| DEVELOPER_GUIDE, TESTING, LLM_HANDOFF | analysis pipeline, testing, hand-off |
| PHASE10 files, execution, improvement, roadmap, frontend and UI plans | build history, backlog, business model |
