# Java backend module

Read this when the project is Java (see the Language modules table in SKILL.md).

## Semantics HTML/JS cannot confirm

An HTML/JS demo cannot faithfully reproduce Java-specific behavior, so do not use a JS imitation to conclude these questions:

- `BigDecimal` scale and rounding (`setScale`, `RoundingMode`), arithmetic precision, and numeric serialization.
- JVM/date-time timezone behavior, including zone defaults, DST transitions, and conversion at boundaries.
- Spring transaction boundaries, proxy self-invocation, propagation, and rollback rules.
- Logical deletion through the project's persistence framework (for example MyBatis-Plus `@TableLogic` query rewriting and how deleted rows interact with uniqueness or joins).

Confirm these with a Java prototype or targeted tests against the real Java code and configuration. Prefer the actual project types and framework configuration; H2 or another substitute is enough only when its differences do not affect the question. This is the one case where verification code earns its place: tests against the real module or a Java prototype validate the conclusion, while the disposable shell itself still needs no test suite.

## Java backend path

Keep the smallest spike that can answer the question:

- **Pure Java `main` state machine** when you only need deterministic transitions, calculations, or an API shape. Put the core in a focused class/module near the real code (or an isolated, clearly named prototype directory when it should not sit inside a production module). Make actions explicit, print the visible state after each transition, and inject clock/zone/input where the answer depends on them. No framework or database. Run from an IDEA run configuration if the host supports it, or via the project's Java tooling (`./mvnw -q compile exec:java`, `./gradlew run`).
- **Minimal Spring Boot app + H2 in-memory database** when the question genuinely needs HTTP/controllers, dependency injection, serialization, persistence mapping, or transaction wiring. Use only the dependencies and configuration needed for the question, keep data in memory, and make the current state observable on a page, endpoint response, or console log after each action. If database-dialect behavior is part of the question, use a disposable Testcontainers instance (or equivalent isolated test database); H2 is not evidence for every production DB behavior. Never write to shared dev or production databases.
- **Backend-rendered UI variants** (see UI.md): use the project's server-rendered template/static frontend stack; if none exists, a minimal Spring Boot app may serve the variants instead of importing a frontend framework.

Start a Spring Boot prototype with the project's Maven `spring-boot:run` or Gradle `bootRun` (using its wrapper if present), or an IDEA run configuration when the host supports it. State the exact command or configuration and URL in the hand-off.
