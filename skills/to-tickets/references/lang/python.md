# Python module

Read this when the project is Python (see the Language modules table in SKILL.md).

- A slice follows package boundaries: it cuts through every layer *inside* the package it touches (migration → model/repository → service → API/view → tests), not through every package in a monorepo.
- In a monorepo or workspace (`pyproject.toml` workspace members, `packages/*`), one slice usually touches one package plus its declared dependents; a shared-schema or shared-library change should land provider and consumer edits in the same slice, or be sequenced with blocking edges.
- Django migrations and Alembic revisions belong to the slice that changes the schema; don't split a migration from the model and repository change that depend on it.
- Tests are per-package pytest suites; a slice's acceptance criterion names the behaviour visible through the package's public API, not the internal module layout.
