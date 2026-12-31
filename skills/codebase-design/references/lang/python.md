# Python module

Read this when the project is Python (see the Language modules table in SKILL.md).

## Framework- and packaging-layer notes

- **A package is a module at the right scale.** A Python package with a small public surface (`__all__`, a handful of functions/classes in `__init__.py`) behind which classes, submodules and helpers live is a deep module. A single file of thin wrapper functions over an ORM or HTTP client is shallow — same deletion test applies.
- **Interfaces are structural, not only abstract.** A `typing.Protocol` or an implicit duck-typed interface is a real interface; an `ABC`/`Protocol` with one implementation and no variation across the seam adds ceremony without depth. Add the Protocol/ABC when a second adapter or a test fake actually crosses the seam.
- **Avoid `utils.py` / `helpers.py` / `common.py`.** Those are shallow modules every caller reaches into; they defeat locality. Fold behaviour behind the module that owns the concept.
- **Framework layer names are not the vocabulary being replaced.** Django views/models/serializers, FastAPI routers/dependencies, Flask blueprints are layer names; a view or router function can be deep or shallow — judge by its interface. Don't rename framework components just to match architecture prose.
- **Seams in Python**: constructor/function parameters, module-level dependency injected via a factory, Django app boundaries, FastAPI dependencies, SQLAlchemy session/unit-of-work scope. Patch points (monkeypatch) are not seams — if a test must patch an internal import path to exercise behaviour, the seam is in the wrong place.
- **Packaging boundaries**: `src/<package>/` layout, `pyproject.toml` packages, workspace members in a monorepo, separate installable packages — the same "shared common package every package imports" smell as Java's `common` module.

## Testability idioms (Python)

```python
# Testable: dependency injected as a parameter
def process_order(order: Order, gateway: PaymentGateway) -> Receipt:
    return gateway.charge(order)

# Hard to test: dependency constructed inside
def process_order(order: Order) -> Receipt:
    gateway = StripeGateway(os.environ["STRIPE_KEY"])
    return gateway.charge(order)
```

```python
# Testable: returns the result
def calculate_discount(cart: Cart) -> Discount:
    return Discount(cart.total * Decimal("0.1"))

# Hard to test: mutates the caller's state in place
def apply_discount(cart: Cart) -> None:
    cart.total -= calculate_discount(cart).amount
```
