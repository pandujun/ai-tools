# Python module

Read this when the project is Python (see the Language modules table in SKILL.md).

This spec format fits Python services: a new FastAPI/Flask route or Django view, a service behaviour change, a background task, a data migration, or a bug ticket that needs an agreed contract before coding.

Implementation Decisions can name routers/views, Pydantic schemas, SQLAlchemy models and repositories, Django models/managers, session/transaction boundaries, and migrations (Alembic / Django migrations) in language-neutral terms (module and interface names, not file paths); Testing Decisions can point at pytest tests (service-level unit tests, `TestClient` / Django test client API tests, repository contract tests against a real database via Testcontainers-python or docker compose) as prior art. Keep the template itself language-agnostic.
