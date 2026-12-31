# Python module

Read this when the project is Python (see the Language modules table in SKILL.md). Use the environment the project declares (`uv run`, `poetry run`, `pdm run`, or the activated venv) — don't create a new virtualenv to debug.

## Feedback loops

- **One failing test, not the suite**: `pytest tests/test_pricing.py::test_discount_rounding -q`; use `-x` to stop on the first failure, `--lf` to rerun the last failures, `-s` when a print/log is part of the signal, `-p no:cacheprovider` if a stale cache interferes. Read the short test summary / traceback rather than only the console tail.
- **Curl / HTTP script**: start the dev server with its existing command (`uvicorn app:app --port ...`, `flask run`, `manage.py runserver`, or a saved run configuration) and `curl -sS http://<base-url>/...`; use the app's configured port, never a hard-coded host.
- **Module entry point**: `python -m app.cli ...` or a small script calling the failing function with a fixture input; diff stdout against a known-good snapshot.
- **Test client**: `TestClient` / `APIClient` / `pytest-django`'s `client` fixture gives an in-process request loop without starting a server.
- **Test database**: Testcontainers-python, the project's docker-compose test service, or a disposable database instance — not SQLite standing in for Postgres/MySQL and not a mocked session. If Docker isn't available, ask for access or move to a human-run loop instead of faking the dependency.
- **Headless browser / trace replay / harness / fuzz / bisection / differential loops**: the language-neutral recipes in SKILL.md apply unchanged.

## Runtime evidence

- **Debugger / REPL**: `breakpoint()` / `pdb`, `pytest --pdb` (or `--pdbcls`), and `debugpy` for remote attach. One breakpoint beats ten logs; for running servers `debugpy --listen ...` or an IDE attach configuration works when available.
- **Targeted logs**: `logging.getLogger(__name__)` calls at the boundaries that distinguish hypotheses; `PYTHONFAULTHANDLER=1` prints a traceback on segfault; `-W error` surfaces deprecation warnings that may be the bug.
- **Import-time problems**: `python -X importtime -c "import app"` shows slow or circular imports.

## Performance branch

Measure first, fix second: establish a baseline, then bisect.

- **py-spy**: `py-spy top --pid <pid>` for a live view; `py-spy dump --pid <pid>` for current stacks; `py-spy record -o profile.svg --pid <pid>` (or `-- python script.py`) for a flame graph. Works without restarting the process.
- **cProfile / pstats**: `python -m cProfile -o out.prof -m app.cli`; inspect with `python -c "import pstats; pstats.Stats('out.prof').sort_stats('cumtime').print_stats(20)"`.
- **pyinstrument**: `pyinstrument --renderer text -m app.cli` for a readable call-tree summary.
- **tracemalloc**: snapshot and compare allocations for memory regressions.
- **Framework telemetry**: Django Debug Toolbar / `django-prometheus`, FastAPI middleware timings, `time.perf_counter()` around the suspect boundary — compare before and after.
- **Database EXPLAIN**: same as SKILL.md — DBX `dbx_explain_query` first when available, otherwise `EXPLAIN (ANALYZE, BUFFERS)` / `EXPLAIN FORMAT=JSON`.
