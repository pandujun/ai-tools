# Python module

Read this when the project is Python (see the Language modules table in SKILL.md).

Deep-module thinking applies to Python packages, Django apps, FastAPI/Flask services and monorepo workspace members, with a few adjustments:

- **Framework layer names are not the vocabulary being replaced.** Django views/models/serializers/forms, FastAPI routers/dependencies, Flask blueprints are layer names, not synonyms for shallow module. Keep them when naming real classes/functions; don't rename framework components just to satisfy the architecture prose.
- **Look for shallow Python layers**: pass-through service functions that only call a repository/ORM queryset, serializer↔DTO ping-pong, `utils.py` / `helpers.py` / `common.py` modules every package imports, single-file "services" whose functions each wrap one ORM call, and `__init__.py` re-export barrels that hide where behaviour lives.
- **Package boundaries**: check `src/` layout, `pyproject.toml` packaging/workspace members, Django app boundaries (`INSTALLED_APPS`), and shared internal packages; a deep module often collapses several shallow modules into one package or one module.
- **Seams and tests**: function/constructor parameters, FastAPI dependencies, Django app boundaries, SQLAlchemy `Session`/unit-of-work scope and transaction boundaries (`transaction.atomic`) are natural seams. Prefer testing through the package's public API with pytest; if a test must monkeypatch an internal import path to exercise behaviour, the seam is misplaced.
- **Keep framework annotations out of the prose**: a Django view or a FastAPI router function can be a deep module; judge it by its interface, not by being a framework entry point.
