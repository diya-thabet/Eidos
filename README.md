# Eidos — Code Intelligence Platform

# Eidos — Code Intelligence Platform

Analyzes any codebase across **8 languages**, auto-generates documentation with citations, detects code health issues with **66 rules**, computes complexity / coupling / clone metrics, and reviews PRs for logic and behavior risks.

**Supported languages:** C#, Java, Python, TypeScript, Go, Rust, C, C++

## Quick Start

```bash
# 1. Start PostgreSQL
docker compose -f deploy/docker-compose.yml up -d postgres

# 2. Install the backend and create the tables
cd src/backend
pip install -e ".[dev]"
alembic upgrade head

# 3. Run the API
uvicorn eidos.main:app --reload

# 4. Run the tests (they use their own throwaway database)
docker compose -f ../../deploy/docker-compose.test.yml up -d
pytest
```

## Key Capabilities

| Capability | Description |
|-----------|-------------|
| **Multi-language parsing** | 9 tree-sitter parsers extract classes, methods, calls, inheritance |
| **Code health** | 66 rules: complexity, SOLID, clean code, coupling, dead code, clones |
| **Complexity metrics** | Cyclomatic + cognitive complexity per function |
| **Dependency scanning** | 7 ecosystems: PyPI, npm, Maven, Crates.io, Go, NuGet, CMake |
| **Git blame / churn** | Hotspot detection, bus factor, stale code, author analytics |
| **Dead code detection** | BFS from entry points to find unreachable symbols and modules |
| **Clone detection** | AST structural fingerprinting for exact and near-clone detection |
| **Module coupling** | Martin's package metrics: Ca, Ce, instability, abstractness, cohesion |
| **PR review** | Diff parsing, heuristic risk detection, blast radius analysis |
| **Auto documentation** | Generate module, flow, and API docs from code graph |
| **Q&A engine** | Ask natural language questions about the codebase |
| **Export** | JSON, .eidos, CSV/ZIP, SARIF (GitHub Code Scanning), Markdown report |

## API Endpoints (123)

### Configuration

| Env Var | Default | Description |
|---------|---------|-------------|
| `EIDOS_DATABASE_URL` | `postgresql+asyncpg://...` | Database connection URL |

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Liveness check |
| GET | `/health/ready` | Readiness check (DB) |
| GET | `/repos` | List all repos |
| POST | `/repos` | Register a repo |
| PATCH | `/repos/{id}` | Update repo settings |
| DELETE | `/repos/{id}` | Delete repo + all data |
| POST | `/repos/{id}/ingest` | Trigger clone + analysis |
| GET | `/repos/{id}/status` | Snapshots with status |
| GET | `/repos/{id}/snapshots` | List snapshots (paginated) |
| GET | `/repos/{id}/snapshots/{sid}` | Snapshot detail with files |
| DELETE | `/repos/{id}/snapshots/{sid}` | Delete a snapshot |
| GET | `/repos/{id}/snapshots/{sid}/symbols` | List symbols (filter by kind, file) |
| GET | `/repos/{id}/snapshots/{sid}/symbols/{fq}` | Symbol detail |
| GET | `/repos/{id}/snapshots/{sid}/symbols/{fq}/callers` | Who calls this function |
| PATCH | `/repos/{id}/snapshots/{sid}/symbols/{fq}/notes` | Add/update symbol annotation |
| GET | `/repos/{id}/snapshots/{sid}/symbols/{fq}/notes` | Get symbol annotations |
| GET | `/repos/{id}/snapshots/{sid}/edges` | List edges (filter by type) |
| GET | `/repos/{id}/snapshots/{sid}/graph/{fq}` | Call graph neighborhood |
| GET | `/repos/{id}/snapshots/{sid}/files` | List files (filter by language) |
| GET | `/repos/{id}/snapshots/{sid}/overview` | Analysis summary |
| GET | `/repos/{id}/snapshots/{sid}/health` | Run 66 health rules |
| POST | `/repos/{id}/snapshots/{sid}/health/llm` | LLM-enhanced health analysis |
| GET | `/repos/{id}/snapshots/{sid}/diagrams/class` | Mermaid class diagram |
| GET | `/repos/{id}/snapshots/{sid}/diagrams/module` | Mermaid module diagram |
| GET | `/repos/{id}/snapshots/{sid}/dependencies` | Dependency list |
| GET | `/repos/{id}/snapshots/{sid}/dead-code` | Dead code detection (BFS) |
| GET | `/repos/{id}/snapshots/{sid}/clones` | Clone detection (AST fingerprint) |
| GET | `/repos/{id}/snapshots/{sid}/coupling` | Module coupling & cohesion metrics |
| GET | `/repos/{id}/snapshots/{sid}/call-cycles` | Function call cycle detection (Tarjan SCC) |
| POST | `/repos/{id}/snapshots/{sid}/tags` | Add tag to snapshot |
| DELETE | `/repos/{id}/snapshots/{sid}/tags/{tag}` | Remove tag |
| GET | `/repos/{id}/snapshots/{sid}/tags` | List snapshot tags |
| GET | `/repos/{id}/snapshots/by-tag/{tag}` | Find snapshots by tag |
| GET | `/repos/tags/stats` | Global tag usage stats |
| POST | `/repos/{id}/snapshots/bulk-delete` | Bulk delete snapshots |
| POST | `/repos/{id}/snapshots/bulk-tag` | Bulk tag snapshots |
| DELETE | `/repos/{id}/snapshots/older-than/{days}` | Delete old snapshots |
| POST | `/repos/bulk-delete` | Bulk delete repos |
| GET | `/repos/{id}/snapshots/{sid}/health-score` | Get/compute health score (0-100) |
| GET | `/repos/{id}/health-history` | Health score trend across snapshots |
| GET | `/repos/{id}/snapshots/{sid}/export/sbom` | SBOM export (CycloneDX/SPDX) |
| POST | `/repos/{id}/snapshots/{sid}/health/findings` | Persist health findings |
| GET | `/repos/{id}/snapshots/{sid}/health/findings` | List persisted findings (filterable) |
| GET | `/repos/{id}/snapshots/{sid}/health/diff/{prev}` | Health findings diff between snapshots |
| POST | `/repos/{id}/permissions` | Grant user access to repo |
| GET | `/repos/{id}/permissions` | List repo permissions |
| DELETE | `/repos/{id}/permissions/{user_id}` | Revoke user access |
| POST | `/teams` | Create a team |
| GET | `/teams` | List my teams |
| GET | `/teams/{id}` | Team details |
| PATCH | `/teams/{id}` | Update team |
| DELETE | `/teams/{id}` | Delete team |
| GET | `/teams/{id}/members` | List team members |
| POST | `/teams/{id}/members` | Add team member |
| DELETE | `/teams/{id}/members/{uid}` | Remove team member |
| POST | `/teams/{id}/repos` | Grant team repo access |
| GET | `/teams/{id}/repos` | List team repo access |
| GET | `/repos/{id}/snapshots/{sid}/contributors` | Git blame contributors |
| GET | `/repos/{id}/snapshots/{sid}/hotspots` | Churn × complexity hotspots |
| POST | `/repos/{id}/snapshots/{sid}/coverage` | Upload pytest-cov JSON report |
| GET | `/repos/{id}/snapshots/{sid}/coverage` | Get coverage report (file-level) |
| DELETE | `/repos/{id}/snapshots/{sid}/coverage` | Delete coverage report |
| GET | `/repos/{id}/coverage/history` | Coverage history across snapshots |
| POST | `/repos/{id}/quality-gates` | Create quality gate |
| GET | `/repos/{id}/quality-gates` | List quality gates |
| GET | `/repos/{id}/quality-gates/{gid}` | Get gate details |
| PATCH | `/repos/{id}/quality-gates/{gid}` | Update gate |
| DELETE | `/repos/{id}/quality-gates/{gid}` | Delete gate |
| POST | `/repos/{id}/snapshots/{sid}/evaluate-gate/{gid}` | Evaluate snapshot against gate |
| GET | `/admin/audit-log` | Query audit events (filters, pagination) |
| GET | `/admin/audit-log/export` | Export audit log as CSV |
| GET | `/admin/audit-log/stats` | Audit statistics |
| DELETE | `/admin/audit-log/purge` | Purge old events |
| GET | `/repos/{id}/snapshots/{sid}/summaries` | List summaries |
| GET | `/repos/{id}/snapshots/{sid}/summaries/{type}/{id}` | Get specific summary |
| POST | `/repos/{id}/snapshots/{sid}/ask` | Ask a question (Q&A engine) |
| POST | `/repos/{id}/snapshots/{sid}/classify` | Classify a question |
| POST | `/repos/{id}/snapshots/{sid}/review` | Review a PR diff |
| GET | `/repos/{id}/snapshots/{sid}/reviews` | List past reviews |
| POST | `/repos/{id}/snapshots/{sid}/docs` | Generate documentation |
| GET | `/repos/{id}/snapshots/{sid}/docs` | List generated docs |
| GET | `/repos/{id}/snapshots/{sid}/docs/{doc_id}` | Get a specific doc |
| POST | `/repos/{id}/snapshots/{sid}/evaluate` | Run evaluation & guardrails |
| GET | `/repos/{id}/snapshots/{sid}/evaluations` | List past evaluations |
| GET | `/repos/{id}/snapshots/{sid}/search` | Full-text search |
| GET | `/repos/{id}/snapshots/{sid}/fulltext` | PostgreSQL full-text search |
| GET | `/repos/{id}/snapshots/{sid}/diff/{other}` | Compare two snapshots |
| GET | `/repos/{id}/snapshots/{sid}/export` | Export as JSON |
| GET | `/repos/{id}/snapshots/{sid}/export/csv` | Export as CSV (ZIP) |
| GET | `/repos/{id}/snapshots/{sid}/export/sarif` | Export as SARIF 2.1.0 |
| GET | `/repos/{id}/snapshots/{sid}/export/markdown` | Export as Markdown report |
| GET | `/repos/{id}/snapshots/{sid}/portable` | Export as .eidos (gzip) |
| POST | `/repos/{id}/import` | Import a .eidos file |
| GET | `/repos/{id}/health/trend` | Health score trend |
| GET | `/auth/login` | GitHub OAuth flow |
| GET | `/auth/callback` | GitHub OAuth callback |
| GET | `/auth/google/login` | Google OAuth flow |
| GET | `/auth/google/callback` | Google OAuth callback |
| GET | `/auth/me` | Current user info |
| POST | `/auth/logout` | Logout |
| POST | `/auth/api-keys` | Create API key |
| GET | `/auth/api-keys` | List API keys |
| DELETE | `/auth/api-keys/{id}` | Revoke API key |
| GET | `/auth/api-keys/scopes` | List available scopes |
| POST | `/webhooks/github` | GitHub push webhook |
| POST | `/webhooks/gitlab` | GitLab push webhook |
| POST | `/webhooks/push` | Generic push webhook |
| GET | `/metrics` | Prometheus metrics |
| GET | `/admin/users` | List users (admin) |
| GET | `/admin/users/{id}` | User detail (admin) |
| PUT | `/admin/users/{id}/role` | Change user role |
| GET | `/admin/plans` | List plans |
| POST | `/admin/plans` | Create plan |
| PUT | `/admin/plans/{id}` | Update plan |
| GET | `/admin/stats` | Platform statistics |

## Project Structure

```
src/backend/
  eidos/
    api/
      repos.py           # Repo CRUD + snapshot endpoints + file list + callers + notes
      analysis.py         # Symbols, edges, graph, overview, health, diagrams
      search.py           # Full-text search, snapshot diff, JSON export
      indexing.py          # Summary listing + retrieval
      reasoning.py         # Q&A ask + classify
      reviews.py          # PR review + list
      docgen.py           # Doc generation + list + get
      blame.py            # Git contributors + hotspots
      dead_code.py        # Dead code detection endpoint
      clones.py           # Clone detection endpoint
      coupling.py         # Module coupling metrics endpoint
      deps.py             # Dependency list endpoint
      exports.py          # CSV/ZIP, SARIF, Markdown export
      coverage.py         # pytest-cov upload, get, history
      quality_gates.py    # Quality gate CRUD + evaluate
      audit.py            # Audit log query, export, stats, purge
      call_cycles.py      # Function call cycle detection endpoint
      health_score.py     # Health score compute + history endpoints
      incremental_health.py # Persist findings, list, diff endpoints
      sbom.py             # SBOM export (CycloneDX/SPDX) endpoint
      bulk.py             # Bulk delete/tag operations
      tags.py             # Snapshot tagging & search
      diagrams.py         # Mermaid class and module diagrams
      trends.py           # Health score trend tracking
      portable.py         # Portable .eidos export/import
      webhooks.py         # GitHub/GitLab/generic push webhooks
      auth.py             # OAuth (GitHub, Google), API keys, JWT
      admin.py            # User/plan management, platform stats
      metrics.py          # Prometheus /metrics endpoint
      evaluations.py      # Guardrails evaluation
      dependencies.py     # Shared FastAPI dependencies
    core/
      config.py           # Settings via pydantic-settings
      ingestion.py        # Git clone, file scanning, hashing
      tasks.py            # Background ingestion orchestrator
      middleware.py       # CORS, request ID, logging, rate limiting
      incremental.py      # Incremental analysis (only changed files)
      retry.py            # Retry with exponential backoff
      retention.py        # Clone cleanup after ingestion
    analysis/
      models.py           # Data classes (SymbolInfo, EdgeInfo, etc.)
      pipeline.py         # Analysis orchestrator + DB persistence
      graph_builder.py    # Call graph + module graph construction
      entry_points.py     # Controller, Main, Startup detection
      code_health.py      # Health check orchestrator (66 rules)
      complexity.py       # Cyclomatic + cognitive complexity (tree-sitter)
      dead_code.py        # BFS reachability dead code detection
      clone_detection.py  # AST structural fingerprinting
      coupling.py         # Module coupling & cohesion (Martin metrics)
      coverage_parser.py   # Parses pytest-cov JSON output
      gate_evaluator.py    # Quality gate evaluation logic
      call_cycles.py       # Tarjan's SCC for function cycle detection
      health_score.py      # Weighted 0-100 score with 9 categories
      incremental_health.py # Fingerprint-based finding persistence & diff
      blame.py            # Git blame extraction
      dependency_parser.py # 7-ecosystem dependency scanner
      csharp_parser.py    # C# parser
      java_parser.py      # Java parser
      python_parser.py    # Python parser
      typescript_parser.py # TypeScript parser
      go_parser.py        # Go parser
      rust_parser.py      # Rust parser
      c_parser.py         # C parser
      cpp_parser.py       # C++ parser
      kotlin_parser.py    # Kotlin parser
      parser_registry.py  # Language -> parser registry
      health_rules/       # 66 rules across 13 category modules
        clean_code.py     # 8 rules (long method, empty method, etc.)
        solid.py          # 5 rules (god class, DIP, ISP, etc.)
        complexity.py     # 6 rules (fan-in/out, CBO, LCOM)
        design.py         # 10 rules (circular deps, dead code, etc.)
        naming.py         # 4 rules (short names, boolean names, etc.)
        security.py       # 3 rules (hardcoded secrets, SQL injection)
        best_practices.py # 3 rules (large files, deep nesting)
        documentation.py  # 1 rule (missing docs)
        blame.py          # 4 rules (hotspot, stale, bus factor, churn)
        dead_code.py      # 4 rules (unreachable func/class/module/import)
        clones.py         # 3 rules (exact clone, near clone, cluster)
        coupling.py       # 5 rules (instability, cohesion, zones, cycles)
        dependencies.py   # 10 rules (outdated, missing lock, CVE, etc.)
    exports/
      generators.py       # CSV/ZIP, SARIF 2.1.0, Markdown report generators
      sbom.py             # CycloneDX 1.5 + SPDX 2.3 SBOM generators
    indexing/
      summary_schema.py   # Summary data classes
      facts_extractor.py  # Deterministic facts from code graph
      summarizer.py       # LLM interface + stub
      embedder.py         # Embedding generation
      vector_store.py     # Vector DB abstraction
      indexer.py          # Indexing pipeline orchestrator
    reasoning/
      models.py           # Question, Answer, Evidence
      llm_client.py       # Universal LLM client
      question_router.py  # Question classification
      retriever.py        # Hybrid retrieval (vector + graph)
      answer_builder.py   # Answer generation
    reviews/
      models.py           # DiffHunk, ChangedSymbol, ReviewFinding
      diff_parser.py      # Unified diff parser
      heuristics.py       # 8 behavioural risk detectors
      impact_analyzer.py  # Call-graph blast radius
      reviewer.py         # Review pipeline orchestrator
    docgen/
      models.py           # DocSection, Citation, GeneratedDocument
      templates.py        # Section templates per document type
      generator.py        # Doc generation from graph + summaries
      renderer.py         # Markdown rendering with citations
      orchestrator.py     # Doc generation pipeline
    guardrails/
      runner.py           # Evaluation framework
    auth/
      crypto.py           # Encryption, API key hashing
      dependencies.py     # JWT + API key authentication
    storage/
      database.py         # SQLAlchemy async engine + session
      models.py           # DB models (Repo, Snapshot, File, Symbol, Edge, etc.)
      schemas.py          # Pydantic response schemas
  tests/                  # 2,119 tests (see docs/05-quality/testing.md)
  alembic/                # Database migrations
  Dockerfile              # Production container image
deploy/
  docker-compose.yml      # Postgres + Redis + Qdrant
  kubernetes/
    namespace.yaml        # Kubernetes namespace
    configmap.yaml        # Non-secret config
    secrets.yaml          # API keys, passwords
    infrastructure.yaml   # Postgres, Redis, Qdrant deployments
    api.yaml              # Eidos API deployment
    deploy-local.sh       # One-command deployment
docs/                     # docs/README.md is the map
src/frontend/             # Next.js frontend (in development)
```

## Stats

| Metric | Value |
|--------|-------|
| Total lines of code | 56,752 |
| Application code | 136 files / 27,799 lines |
| Test code | 97 files / 28,953 lines |
| Tests (CI-verified) | 2,384 |
| API endpoints | 104 |
| Language parsers | 9 |
| Code health rules | 66 |
| Export formats | 7 (JSON, .eidos, CSV/ZIP, SARIF, Markdown, CycloneDX, SPDX) |
| Coverage tracking | pytest-cov, line+branch |
| Quality gates | Configurable per-repo CI/CD gates |
| Audit log | Full mutation trail, CSV export, stats |
| Test-to-code ratio | 1.07:1 |

## Documentation

See [`docs/`](docs/) for full documentation including architecture, API reference, deployment guides, and developer guides.
