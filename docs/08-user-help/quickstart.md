---
title: "Quickstart"
area: help
tags: [help]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Quickstart

[Start the server](../06-operations/run-locally.md) with sign-in off, then:

```bash
# 1. register a repository
curl -X POST http://localhost:8000/repos -H "Content-Type: application/json" \
  -d '{"name":"demo","url":"https://github.com/pallets/markupsafe","default_branch":"main"}'

# 2. analyse it (use the id from step 1)
curl -X POST http://localhost:8000/repos/<repo>/ingest

# 3. wait for "completed" and note the snapshot id
curl http://localhost:8000/repos/<repo>/status

# 4. look
curl http://localhost:8000/repos/<repo>/snapshots/<snapshot>/overview
curl -X POST http://localhost:8000/repos/<repo>/snapshots/<snapshot>/ask \
  -H "Content-Type: application/json" -d '{"question":"How is the code structured?"}'
```

A private repository takes `git_token` (a personal access token) and `git_provider` (`github`, `gitlab`,
`azure_devops`, `bitbucket` or `other`). With sign-in on, add `-H "X-API-Key: <key>"`.
