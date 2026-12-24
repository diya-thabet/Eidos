---
title: "Analysis pipeline"
area: architecture
tags: [architecture]
source: "archive, checked against the code on 2026-12-12"
status: live
last_updated: 2026-12-13
---

# Analysis pipeline

## Ingestion

1. Clone to `EIDOS_REPOS_DATA_DIR/{repo}/{snapshot}`: shallow unless a commit is asked for. A private
   repository's token is added to the URL for the clone.
2. Scan: skip folders that tools fill (`SKIP_DIRS` in `engine/files.py`, virtual environments, folders with a
   `CACHEDIR.TAG`, NuGet's `packages`), empty files
   and files over 1 MB; reject paths that leave the repository; hash each file with SHA-256.
3. Parse, using several processes when there are more than 20 files.
4. Build the graph and store symbols and edges.
5. Read dependency manifests, then `git blame` (a failure here does not fail the run).
6. Write summaries.
7. Delete the clone (`EIDOS_DELETE_CLONES_AFTER_INDEXING`).

Repository code is read, never executed. A snapshot is `pending`, `running`, `completed` or `failed`.

## Running again

Every run analyses the whole repository. Runs that re-parsed only changed files and copied the rest were removed
on 2026-12-13: the copies lost the measurements, kept deleted files and missed calls between old and new code.

## Parsers

Each implements `LanguageParser` (`language_id`, `parse_file`) and is registered in `parser_registry.py`; the C#
parser is wrapped by an adapter because it came first. A missing grammar disables that language only.

| Language | Extensions | Symbols |
|---|---|---|
| C# | `.cs`, `.csx` | classes, interfaces, structs, enums, records, delegates, methods, constructors, properties, fields |
| Java | `.java` | classes, interfaces, enums, records, annotations, methods, constructors, fields |
| Python | `.py`, `.pyi` | classes, functions, methods, properties, decorators |
| TypeScript, TSX | `.ts`, `.tsx` | classes, interfaces, enums, type aliases, methods, functions, arrow functions |
| Go | `.go` | structs, interfaces, functions, methods with receiver, fields |
| Rust | `.rs` | structs, traits, enums, impl methods, fields, modules |
| C | `.c`, `.h` | structs, enums, functions, typedefs, fields |
| C++ | `.cpp`, `.cc`, `.cxx`, `.hpp`, `.hxx` | classes, structs, namespaces, templates, methods, free functions |

`.h` files are read as C. Kotlin is not supported, although older documents list it.

## Graph

Edges are `calls`, `contains`, `inherits`, `implements` and `imports`. Entry points are detected (controllers,
`Main`, start-up classes, background workers) and drive dead code detection. Modules follow namespaces, or
folders when there is none.

## Dependency manifests

`requirements.txt`, `pyproject.toml`, `setup.cfg`, `package.json`, `pom.xml`, `build.gradle`, `go.mod`,
`Cargo.toml`, `.csproj`, `vcpkg.json`, `CMakeLists.txt`.

## Adding a language

1. Add the grammar to `src/backend/pyproject.toml`.
2. Write `eidos/engine/languages/<language>_parser.py`.
3. Register it in `parser_registry.py`.
4. Map the extensions in `eidos/engine/files.py`.
5. Add `tests/test_<language>_parser.py`.

## Adding a health rule

Write a `HealthRule` subclass in `eidos/engine/rules/health_rules/`, add it to the rule list in `code_health.py`,
test it, then run `python tools/docs/gen_reference.py`.
