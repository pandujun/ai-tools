# Python testing module

Read this when the project is Python (see the Language modules table in SKILL.md). It follows the same red → green rules; only the stack details change. Take versions from `pyproject.toml`, `requirements*.txt` or the lock file — don't add a runner or library the project doesn't use.

## Test stack

- **pytest** is the default runner: plain `assert`, fixtures for setup, `pytest.raises` for errors, `pytest.mark.parametrize` for table-driven cases. Use `unittest.TestCase` only when the repo already does.
- **Fakes over mocks at boundaries**: `unittest.mock.patch` / `MagicMock` (or `mocker.patch`) only at system boundaries (HTTP clients, clock, email). Prefer a small fake class (e.g. an in-memory repository) for persistence-facing seams. Never patch a private helper or assert `call_count` on an internal collaborator.
- **Time and randomness**: pass an explicit timestamp / inject a clock callable; use `freezegun` / `time-machine` only if the project already depends on them. Seed `random` (`random.Random(seed)`) instead of patching the module.
- **Persistence contracts**: test against a real database (Testcontainers-python, a disposable Postgres container, or the project's docker-compose test service), not SQLite standing in for Postgres/MySQL and not a mocked session. Assert the persisted row for logical delete, tenant isolation, optimistic locking and unique constraints.
- **Async**: test `async def` code as async (pytest-asyncio / anyio per project config) with `await` on real coroutines, not nested mocks.

## Good and Bad Tests (Python)

```python
# GOOD: tests observable behaviour through the public API
def test_user_can_checkout_with_valid_cart():
    cart = Cart()
    cart.add(Product("book", Decimal("15.00")))

    result = checkout(cart, PaymentMethod.CARD)

    assert result.status is CheckoutStatus.CONFIRMED


# BAD: asserts on internal collaborator calls
def test_checkout_calls_pricing_service_calculate(mocker):
    pricing = mocker.Mock()
    pricing.calculate.return_value = Decimal("15.00")
    service = CheckoutService(pricing)

    service.checkout(cart, PaymentMethod.CARD)

    pricing.calculate.assert_called_once_with(cart)
```

```python
# BAD: service behaviour is inferred from database state
def test_create_user_saves_to_database(db):
    user_service.create("Alice")

    count = db.execute("SELECT COUNT(*) FROM users WHERE name = ?", ("Alice",)).fetchone()[0]
    assert count == 1

# GOOD: verifies the service's observable behaviour through its interface
def test_create_user_makes_user_retrievable():
    created = user_service.create("Alice")
    assert user_service.get(created.id).name == "Alice"
```

**Persistence contracts are the exception.** Service behaviour tests assert through the service interface. For repository queries and rules only the database can prove — logical deletion, tenant isolation, optimistic locking, unique constraints — assert database state on a real database and keep the production dialect and schema under test.

```python
# GOOD: a repository contract verifies the persisted row on a real database
def test_delete_by_id_marks_row_deleted(db):
    db.execute(
        "INSERT INTO orders (id, deleted, tenant_id, version) VALUES (?, 0, ?, 0)",
        (1, "tenant-a"),
    )

    order_repository.delete_by_id(1)

    deleted = db.execute(
        "SELECT deleted FROM orders WHERE id = ? AND tenant_id = ?", (1, "tenant-a")
    ).fetchone()[0]
    assert deleted == 1
```

**Tautological tests**: expected values must come from an independent source of truth, not be recomputed like the code.

```python
# BAD: expected value recomputed the same way as the implementation
expected = sum(item.price for item in items)
assert calculate_total(items) == expected

# GOOD: expected value is an independent literal
items = [LineItem(Decimal("10.00")), LineItem(Decimal("5.00"))]
assert calculate_total(items) == Decimal("15.00")
```

## Money, time, and database notes

- **Money**: use `decimal.Decimal` built from strings (`Decimal("0.10")`), never `float`. Rounding mode and scale (`quantize`) are part of the contract; assert exact `Decimal` equality (or `pytest.approx` only for deliberate float comparisons).
- **Time**: don't call `datetime.now()` / `date.today()` inline in business code — inject a clock callable or an aware `datetime` and use `zoneinfo.ZoneInfo`; tests pass a fixed value instead of monkeypatching `datetime`.
- **Transactions**: Django `transaction.atomic` / `ATOMIC_REQUESTS`, SQLAlchemy `Session` scope and commit boundaries are real seams. A test wrapped in a rolled-back transaction cannot prove commit behaviour; use `django_db(transaction=True)` or an explicit commit assertion when the boundary is the question.
- **Fixtures**: use `tmp_path` for the filesystem, `monkeypatch` for env vars, and factory fixtures (`factory_boy` / `polyfactory` or small builders) over large module-scope setup. Avoid autouse fixtures that hide state a test depends on.
- **Date/version pinning**: pin third-party calls to a known-good recorded response or schema fixture rather than returning arbitrary values.

## Verification path

Use the project's own environment — take the runner from `pyproject.toml` / lock files (`uv`, `poetry`, `pdm`, or an activated virtualenv). Do not create a new virtualenv or install packages the project doesn't declare.

- One test: `uv run pytest tests/test_pricing.py::test_checkout_with_valid_cart -q` (or `poetry run pytest ...`, `python -m pytest ...`).
- A file or the suite: `pytest tests/test_pricing.py -q` / `pytest -q`; `pytest --lf -q` reruns the last failures first.
- Read the failure report (`-q` summary or `-rf`) rather than only the console tail.

The project commands above are the default. IDE MCP tools (`build_project`, `get_run_configurations` → `execute_run_configuration`) may cover a Python project in IDEA/PyCharm: you may use them when the session exposes them and they work (an existing run configuration is often faster); otherwise run the commands above and say you used the CLI path.
