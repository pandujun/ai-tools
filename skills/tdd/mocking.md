# When to Mock

Mock at **system boundaries** only, and prefer a real object, fake, or test database when that gives a tighter and more trustworthy test:

- External APIs (payment, email, etc.)
- Databases (sometimes — prefer a real database for SQL and persistence contracts)
- Time/randomness (prefer injecting a clock or a seeded random source over patching static calls)
- File system (sometimes)

Don't mock:

- Internal collaborators or private methods in your own classes/modules
- Persistence/ORM queries when the test is meant to verify the database contract
- Collaborator call counts or order when the observable result is what matters

## Designing for Mockability

At system boundaries, design interfaces that are easy to replace:

**1. Accept dependencies, don't create them.** Pass external clients in through the constructor or function parameters rather than building them inside the method; otherwise the test has to patch a module global.

**2. Prefer SDK-style interfaces over generic fetchers.** Specific operations (one function per external call) are easy to fake and easy to read in a test; one generic `execute(request)` shape pushes endpoint branching into every fake.

**3. Inject time and randomness.** A clock/callable parameter or seeded source beats patching a global.

**4. Keep doubles honest.** Take the mock's behaviour from an independent source of truth — the dependency's docs/types, a recorded response, a contract test — so the fake never returns or raises something the real dependency wouldn't.

Language-specific doubles, dependency-injection idioms, and time/database examples live in [references/lang/java.md](references/lang/java.md) and [references/lang/python.md](references/lang/python.md).
