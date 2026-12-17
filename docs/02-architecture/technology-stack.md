---
title: "Technology stack"
area: architecture
tags: [architecture]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-12
---

# Technology stack

| Area | Choice |
|---|---|
| Language | Python 3.11 or newer |
| API | FastAPI, Uvicorn, Pydantic 2 |
| Database | PostgreSQL 17 with pgvector, SQLAlchemy 2 (async), asyncpg |
| Migrations | Alembic |
| Parsing | tree-sitter with one grammar per language |
| Git | GitPython |
| Security | PyJWT, `cryptography` (Fernet), bcrypt or PBKDF2 |
| Model client | any OpenAI compatible `/chat/completions` |
| Frontend | Next.js 16, React 19, TypeScript, Tailwind, d3-hierarchy; Vitest and Playwright |
| Checks | pytest, ruff, mypy, GitHub Actions |

## Why tree-sitter

It parses broken code instead of failing, needs no language runtime on the server, and works the same way for
every language. The price: no type resolution, so a call is matched by name and one name can match several
methods.

## Why chunk by symbol

A method or class has a name, a place and edges, so an answer can cite it. Fixed-size text chunks cannot.

## Configured but not used

| Item | State |
|---|---|
| Redis (`EIDOS_REDIS_URL`) | started by Compose; no code connects to it |
| Qdrant (`EIDOS_QDRANT_URL`) | a `QdrantVectorStore` class exists; indexing always uses the in-memory store |
| `EIDOS_OPENAI_API_KEY` | read and set by the Kubernetes files; the model client uses `EIDOS_LLM_API_KEY` |
| `bcrypt` | not a declared dependency, so a clean install hashes passwords with PBKDF2 |
