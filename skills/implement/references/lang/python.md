# Python module

Read this when the project is Python (see the Language modules table in SKILL.md).

## Verification

Use the environment the project declares — never create a fresh virtualenv or install undeclared packages:

- Runner from `pyproject.toml` / lock files: `uv run ...`, `poetry run ...`, `pdm run ...`, or `python -m ...` with the already-activated env.
- Lint / format: `ruff check .` (or `flake8` / `pylint` if configured), `ruff format --check .` / `black --check .`.
- Type check when the project type-checks: `mypy src` or `pyright`.
- Tests: `pytest -q`; a focused test: `uv run pytest tests/test_pricing.py::test_checkout_with_valid_cart -q`; last failures: `pytest --lf -q`.
- Full verification the project defines (from `pyproject.toml` scripts, `Makefile`, `tox.ini` / `noxfile.py`, CI config or `docs/agents/coding-standards.md`).

## IDE MCP

The project commands above are the default. If the session exposes IDE MCP tools (`build_project`, `get_run_configurations` → `execute_run_configuration`) and they work for this Python project, using an existing run configuration is optional and fine; otherwise run the commands above and say you used the CLI path.
