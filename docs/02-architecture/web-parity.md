# Web app parity

What the old page (`frontend-lite`) does. The new app (`src/frontend`) must do each, proven by a test, before
`frontend-lite` is deleted. Security decisions: [ADR 0003](../adr/0003-web-app-security.md).

| Job | Done | Proven by |
|---|---|---|
| Sign in and sign up with a password, sign out | yes | `sign-in-form.test.tsx`, `e2e/security.spec.ts` |
| Work with sign-in switched off | no | |
| Sign in with GitHub or Google | no | |
| Light and dark theme | no | |
| List, add and delete repositories | yes | `repositories.test.tsx` |
| Pick the branch from the remote's list (the new form takes it as text) | no | |
| Start an analysis and follow its progress | yes | `repositories.test.tsx` |
| Overview of the latest analysis | yes | `repository-report.test.tsx`, `e2e/security.spec.ts` |
| Risk radar and trends over time | no | |
| Snapshots: list, compare, delete | yes | `snapshot-list.test.tsx`, `e2e/security.spec.ts` |
| Browse files and read code | yes | `browse.test.tsx`, `e2e/security.spec.ts` |
| Symbols with their code and callers | yes | `browse.test.tsx`, `e2e/security.spec.ts` |
| Code health with finding counts | yes | `repository-report.test.tsx`, `e2e/security.spec.ts` |
| Graph: views, search, heat, path between two symbols | no | |
| Dead code | no | |
| Coupling | no | |
| Dependencies | no | |
| Duplicated code | no | |
| Circular calls | no | |
| Hotspots and contributors | no | |
| Ask a question about the code | no | |
| Review a change | no | |
| Generate and read documents | no | |
| Model providers (administration) | no | |
