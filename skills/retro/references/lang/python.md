# Python module

Read this when the project is Python (see the Language modules table in SKILL.md).

## Automated checks to inspect

- Manifests and lock files: `pyproject.toml` (`[tool.*]` sections, scripts), `requirements*.txt`, `uv.lock` / `poetry.lock` / `pdm.lock`, `setup.cfg`, `tox.ini`, `noxfile.py`, `.pre-commit-config.yaml`.
- Test gates: pytest configuration and markers, `pytest-cov` thresholds / `fail_under`, doctests if configured.
- Static analysis: ruff (`[tool.ruff]` rule sets), flake8, pylint, mypy / pyright strictness, bandit, `pip-audit`.
- Formatting: ruff format / black / isort checks.
- CI definitions: `.github/workflows`, `.gitlab-ci.yml`, `Jenkinsfile` — check that the local gates actually run there.

A check that already exists but sits unwired or silently broken is the finding, not a reason to reinvent it. Do not treat the absence of a local commit hook as a defect by itself; report a missing guardrail only when relevant failures have no effective automated gate. A mechanical rule belongs in the repo's linter/CI gate rather than a prose coding standard.
