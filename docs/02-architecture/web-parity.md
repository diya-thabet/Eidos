# Web app parity

What the old page (`frontend-lite`) does. The new app (`src/frontend`) must do each, proven by a test, before
`frontend-lite` is deleted. Security decisions: [ADR 0003](../adr/0003-web-app-security.md).

| Job | Done | Proven by |
|---|---|---|
| Sign in and sign up with a password, sign out | yes | `sign-in-form.test.tsx`, `e2e/security.spec.ts` |
| Work with sign-in switched off | yes | `parity.test.tsx` |
| Sign in with GitHub or Google | yes | `oauth.test.ts`, `e2e/security.spec.ts` (against a stand-in provider) |
| Light and dark theme | yes | `parity.test.tsx`, `e2e/security.spec.ts` |
| List, add and delete repositories | yes | `repositories.test.tsx` |
| Pick the branch from the remote's list | yes | `parity.test.tsx` |
| Start an analysis and follow its progress | yes | `repositories.test.tsx` |
| Overview of the latest analysis | yes | `repository-report.test.tsx`, `e2e/security.spec.ts` |
| Risk radar and trends over time | yes | `risk.test.ts`, `insight.test.tsx`, `e2e/security.spec.ts` |
| Snapshots: list, compare, delete | yes | `snapshot-list.test.tsx`, `e2e/security.spec.ts` |
| Browse files and read code | yes | `browse.test.tsx`, `e2e/security.spec.ts` |
| Symbols with their code and callers | yes | `browse.test.tsx`, `e2e/security.spec.ts` |
| Code health with finding counts | yes | `repository-report.test.tsx`, `e2e/security.spec.ts` |
| Graph: views, search, heat, path between two symbols | yes | `graph-screen.test.tsx`, `graph.test.ts`, `e2e/security.spec.ts` |
| Dead code | yes | `analysis-screen.test.tsx` |
| Coupling | yes | `analysis-screen.test.tsx` |
| Dependencies | yes | `analysis-screen.test.tsx` |
| Duplicated code | yes | `analysis-screen.test.tsx` |
| Circular calls | yes | `analysis-screen.test.tsx` |
| Hotspots and contributors | yes | `analysis-screen.test.tsx` |
| Ask a question about the code | yes | `assist.test.tsx`, `e2e/security.spec.ts` |
| Review a change | yes | `assist.test.tsx`, `e2e/security.spec.ts` |
| Generate and read documents | yes | `assist.test.tsx`, `e2e/security.spec.ts` |
| Model providers: list, add, test, default, delete | yes | `insight.test.tsx`, `e2e/security.spec.ts` |
| Model providers: edit, send a test prompt | yes | `insight.test.tsx`, `e2e/security.spec.ts` |

The graph page differs from the old one on purpose:

- Circles are zoomed by clicking a group, not by dragging or the mouse wheel.
- The old page's PNG download and Mermaid text are not offered; the API still gives Mermaid at `/diagram`.
- Only d3-hierarchy (ISC) is used, to place the circles; the page draws them as SVG.

Every row is done. `frontend-lite` can be deleted. GitHub and Google sign-in have not been tried with real
accounts: that needs an OAuth app registered by whoever runs the installation.
