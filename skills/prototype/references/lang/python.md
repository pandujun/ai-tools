# Python module

Read this when the project is Python (see the Language modules table in SKILL.md).

## Semantics HTML/JS cannot confirm

An HTML/JS demo cannot faithfully reproduce Python-specific behavior, so do not use a JS imitation to conclude these questions:

- `decimal.Decimal` precision, rounding mode (`ROUND_HALF_UP` vs Python's default `ROUND_HALF_EVEN`) and `quantize` scale; float vs Decimal serialization.
- `datetime` / `zoneinfo` behaviour: naive vs aware datetimes, DST transitions, boundary conversion and serialization.
- Transaction boundaries: Django `transaction.atomic` (`ATOMIC_REQUESTS`), SQLAlchemy `Session` commit/rollback and identity-map behaviour; `select_for_update` row locks.
- ORM/query behaviour: lazy loading, `prefetch_related`, cascade delete, soft-delete managers and how deleted rows interact with uniqueness constraints.
- Async scheduling: how `asyncio` tasks are created/cancelled and where blocking calls block the event loop.

Confirm these with a Python prototype or targeted tests against the real code and configuration (the project's settings module, real database engine). SQLite or a fake session is enough only when its differences do not affect the question. This is the one case where verification code earns its place: tests against the real module or a Python spike validate the conclusion, while the disposable shell itself still needs no test suite.

## Python backend path

Keep the smallest spike that can answer the question:

- **Pure `python -m` / script state machine** when you only need deterministic transitions, calculations, or an API shape. Put the core in a focused module/package near the real code (or an isolated, clearly named prototype directory when it should not sit inside a production package). Make actions explicit, print the visible state after each transition, and inject time/zone/input where the answer depends on them. No framework or database. Run with the project's environment: `uv run python -m prototype.discount`, `poetry run python ...`, or the activated venv's `python`.
- **Minimal web app** (FastAPI + `uvicorn`, Flask `flask run`, or a single Django view / `manage.py runserver`) when the question genuinely needs HTTP, dependency injection, serialization, request/response mapping, or transaction wiring. Use only the dependencies and configuration needed for the question, keep data in an in-memory store or a disposable SQLite file, and make the current state observable on a page, endpoint response, or console log after each action. If database-dialect or locking behaviour is part of the question, use a disposable Postgres/MySQL container (Testcontainers-python or docker compose) instead of SQLite. Never write to shared dev or production databases.
- **Backend-rendered UI variants** (see UI.md): use the project's server-rendered templates (Django templates, Jinja2 with Flask/FastAPI); if none exists, a minimal app in the project's framework may serve the variants instead of importing a frontend framework.

State the exact command and URL (`uvicorn app:app --port ...`, `flask --app app run`, `python manage.py runserver 0:8000`, or `uv run python -m ...`) in the hand-off.
