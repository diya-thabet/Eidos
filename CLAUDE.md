# Eidos: instructions for the agent

Use the `cranky-cto` skill. Before doing anything, read in order:

1. `docs/00-llm/llm_hands_off.md`: decisions, mistakes, current state, next steps. **Update it before ending a session.**
2. `docs/00-llm/llm_guidelines.md`: this project's rules and commands.
3. `docs/README.md`: map of the docs. Open only what the task needs.

Core rules:
- No code is done until it is tested, passes locally and runs in CI.
- Never break the product invariants in the guidelines.
- Never claim tests pass without running them.
- Merge only with `python tools/ci/merge_guard.py <pr>`.
- `python tools/docs/check_links.py` must report 0 broken links.
