# Python module

Read this when the project is Python (see the Language modules table in SKILL.md).

| Situation | Route |
| --- | --- |
| New feature or behaviour change in a Django / FastAPI / Flask / library repo | `design-grill` → `to-spec` → `to-tickets` → `implement` (driving `tdd` and `code-review`) |
| Build, test, lint, or runtime debugging in a Python repo | Use the project environment (`uv run`, `poetry run`, `pdm run`, activated venv): `pytest -q`, `ruff check .`, `mypy src`/`pyright`; IDE MCP (`build_project`, `get_run_configurations` → `execute_run_configuration`) is optional when the session exposes it and it works, otherwise CLI |
| Hard bug, flaky test, performance regression, or a branch that resists a first glance | `diagnosing-bugs`; use `pdb`/`breakpoint()`, `pytest --pdb`, `debugpy`, `py-spy`/`cProfile` from its language module (no `ij-debugger`, which is JVM-only) |
| Database, SQL, schema, or DBX MCP investigation | `dbx-mcp` when DBX MCP tools are available |
| Refactor / architecture deepening | `deep-module-report` → `codebase-design` → `tdd` / `code-review` |
| Domain terms, glossary, or ADR | `domain-modeling` |
| Large, foggy effort spanning several sessions | `wayfinder` if available; otherwise `design-grill` → `to-spec` → `to-tickets` in smaller slices |
| Retrospective or repeated mistakes | `retro` for the session; `lesson-capture` for the project's mistake ledger |
