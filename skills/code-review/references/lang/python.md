# Python module

Read this when the project is Python (see the Language modules table in SKILL.md).

## Static analysis and quality tooling

Check for the tooling configured in the project (`pyproject.toml` `[tool.*]` sections, `.pre-commit-config.yaml`, `tox.ini`, `setup.cfg`, CI workflows) and note what is enforced. Common tools:

- **Ruff** — lint and format (replaces flake8, isort, pyupgrade, parts of pylint)
- **Black** / **isort** / **flake8** / **pylint** — when the repo predates or prefers them
- **mypy** / **pyright** — static type checking, strictness per `[tool.mypy]` / `pyrightconfig.json`
- **pytest** + **pytest-cov** / **coverage.py** — tests and coverage thresholds
- **bandit** / **pip-audit** — security and dependency checks
- **pre-commit** — the wiring that runs the above locally
- **SonarQube** — code quality, duplications, security

If a tool already enforces a rule, skip it in the smell baseline review.

## Verifying checks

Use the project's own environment (`uv run`, `poetry run`, `pdm run`, or the activated venv):

```bash
ruff check . && ruff format --check .
mypy src            # or pyright
pytest -q           # focused: pytest tests/test_x.py::test_y -q
```

The commands above are the default. IDE MCP tools (`build_project`, `get_file_problems`, `lint_files`) may work for a Python project in IDEA/PyCharm: you may use them when the session exposes them and they work; otherwise run the commands above and say you used the CLI path.

## Smell examples (Python)

- **Feature Envy** — a service function that reaches through `order.customer.address.city` or reads many attributes off an entity instead of delegating to it; common in service layers that "know too much" about the model.
- **Data Clumps** — functions taking `(street, city, zip_code)` or `(year, month, day)`; bundle into a `@dataclass(frozen=True)` `Address` or a `datetime.date`.
- **Primitive Obsession** — `status: str` where an `OrderStatus(str, Enum)` belongs; `float` for money without a `Decimal`-backed `Money` value object; raw `str` for validated IDs (use a `NewType` or a value-object dataclass).
- **Repeated Switches** — `if status == "paid": ... elif status == "shipped": ...` repeated across services; use an `Enum` with methods, a dispatch dict, or a strategy object.
- **Message Chains** — `repo.find_by_id(id).address.city` or ORM relationship chains that expose internal structure; wrap behind one method/property on the first object (e.g. `order.customer_city()`).
