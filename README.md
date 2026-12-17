<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/eidos-logo-reversed.svg">
    <img src="docs/assets/brand/eidos-logo.svg" alt="Eidos, developed by Althabet" width="220">
  </picture>
</p>

<h1 align="center">Eidos</h1>

<p align="center"><strong>Facts about your codebase, taken from the code itself.</strong></p>

<p align="center">Developed by Althabet (ثابت).</p>

<p align="center">
  <a href="https://github.com/diya-thabet/Eidos/actions/workflows/ci.yml"><img
    src="https://github.com/diya-thabet/Eidos/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"></a>
</p>

Eidos reads a Git repository, builds a graph of what exists and what calls what, and reports on it: health,
complexity, dead code, dependencies, documentation and change risk. The analysis needs no language model, so your
code can stay on your own machine. A model can be added for prose.

> **Early and moving fast.** Eidos is being rebuilt, so the API can still change. No licence has been chosen yet.

## What it does today

| | |
|---|---|
| **Languages** | C#, Java, Python, TypeScript, Go, Rust, C, C++ |
| **Explore** | symbols, call graph, search, class and module diagrams, differences between two versions |
| **Measure** | [66 health rules](docs/03-domain/catalogues/health-rules.md), a 0 to 100 score, complexity, coupling, clones, dead code, churn |
| **Protect** | risk findings for a diff, quality gates, coverage tracking |
| **Document** | module, flow and API pages generated from the graph |
| **Export** | SARIF, Markdown, CSV, JSON, a portable `.eidos` file, CycloneDX and SPDX |

The call graph is built from source without compiling it, so some calls are unresolved or attributed to the wrong
symbol. Check a finding before acting on it.

## Quick start

You need Python 3.11 or newer and Git.

```bash
git clone https://github.com/diya-thabet/Eidos.git
cd Eidos/src/backend
python -m venv .venv
.venv\Scripts\activate          # Linux and macOS: source .venv/bin/activate
pip install -e ".[dev]"
```

### Check a folder, no server needed

```bash
eidos analyze path/to/project          # summary and the worst findings
eidos analyze path/to/project --json   # everything, for a pipeline
```

It exits successfully whatever it finds, so it does not fail a build yet.

### Write documentation and review a change

```bash
eidos docs                          # pages written from the code, under eidos-docs/
eidos review                        # what your uncommitted work puts at risk, and who may break
eidos review --base origin/main     # the same for a whole branch
```

In CI, fetch the history first (`fetch-depth: 0` in GitHub Actions). `--fail-on <level>` makes the command fail,
but the risk score is still crude: an ordinary refactor can score "critical".

### Check that the documentation is true

```bash
eidos check                                  # every Markdown file under this folder
eidos check . --exclude "docs/archive/*"     # leave some out
```

It reads what you put in backticks: files, symbols and calls (`` `Cart.add()` calls `Cart.total()` ``). It reports
**false** when a file is not in the repository, or a name that should be your own appears nowhere in it, and the
command then fails, naming the line. Anything it cannot settle is counted as not verifiable: other people's
libraries, inherited methods, system headers, calls the graph does not show. Fenced examples, changelogs and
upgrade guides are skipped, and `<!-- eidos: ignore -->` silences a line. It is new: expect some wrong reports, and
see the [measurements](docs/01-product/positioning.md).

### Run the server

The server keeps history and answers over HTTP. It needs PostgreSQL, which Docker Compose provides:

```bash
docker compose -f ../../deploy/docker-compose.yml up -d postgres
alembic upgrade head
uvicorn eidos.main:app
python -m eidos.worker        # in a second terminal: it runs the analyses
```

Or start everything in containers, with the web interface on <http://localhost:3000>, after putting a long random
`EIDOS_SECRET_KEY` in `src/backend/.env`:

```bash
docker compose -f deploy/docker-compose.yml --profile client up -d --build   # from the repository's root
```

Sign-in is off by default. Keep the server on your own machine until you have
[turned it on](docs/06-operations/run-locally.md). The interactive API is at <http://localhost:8000/docs>:

```bash
curl -X POST localhost:8000/repos -H "Content-Type: application/json" \
  -d '{"name":"markupsafe","url":"https://github.com/pallets/markupsafe","default_branch":"main"}'

curl -X POST localhost:8000/repos/<repo>/ingest      # <repo> is the id returned above
curl localhost:8000/repos/<repo>/status              # wait for "completed", note the snapshot id

curl localhost:8000/repos/<repo>/snapshots/<snapshot>/overview
curl localhost:8000/repos/<repo>/snapshots/<snapshot>/health-score
curl localhost:8000/repos/<repo>/snapshots/<snapshot>/export/sarif
```

## Where it is going

Planned, not built yet:

- **A stronger truth checker**: claims written in plain sentences, not only in backticks.
- **Architecture rules** that fail the build on a forbidden dependency.
- A CI action, a VS Code extension and an assistant (MCP) server.

The order and the reasons are in the [redesign plan](docs/04-phases/redesign-plan.md).

## Repository

```text
src/backend/     the server and the analysis (Python)
src/frontend/    the web interface (Next.js)
deploy/          Docker Compose and Kubernetes
docs/            start at docs/README.md
tools/           CI and documentation scripts
```

## Develop

Tests run on their own throwaway PostgreSQL:

```bash
docker compose -f deploy/docker-compose.test.yml up -d
cd src/backend
pytest
```

Some tests clone public repositories; `pytest -m "not downloads"` leaves them out. See
[testing](docs/05-quality/testing.md).

## Documentation

[Overview](docs/01-product/overview.md) ·
[Architecture](docs/02-architecture/overview.md) ·
[API](docs/02-architecture/api-reference.md) ·
[Configuration](docs/06-operations/configuration.md) ·
[Docker](docs/06-operations/docker.md) ·
[Kubernetes](docs/06-operations/kubernetes.md) ·
[All docs](docs/README.md)
