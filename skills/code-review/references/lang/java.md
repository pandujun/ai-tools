# Java module

Read this when the project is Java (see the Language modules table in SKILL.md).

## Static analysis and quality tooling

Check for Java static analysis and quality tooling configured in the project (Maven/Gradle plugins, config files), and note what is enforced. Common tools:

- **Checkstyle** — style rules and naming conventions
- **SpotBugs** — bug patterns and bad practices
- **PMD** — common programming flaws
- **Error Prone** — compile-time bug patterns (Google)
- **ArchUnit** — architectural/layering constraints as tests
- **JaCoCo** — code coverage thresholds
- **SonarQube** — code quality, duplications, security, maintainability

If a tool already enforces a rule, skip it in the smell baseline review.

## Verifying builds and static checks

**MCP first, commands as fallback.** In DSH, prefer the IDE MCP tools `build_project`, `get_file_problems`, and `lint_files` (exposed as `mcp__magpie__idea__*` or routed through `mcp__magpie__idea__execute_tool`). Run project commands (`./mvnw` / `./gradlew` / `mvn` / `gradle`, e.g. `mvn -q verify`, `./gradlew check`) only when MCP is unavailable or a CLI-only flag is needed, and say why you fell back.

## Smell examples (Java / Spring)

- **Feature Envy** — a service method that repeatedly calls `order.getCustomer().getAddress().getCity()` or reads many getters off a domain entity instead of delegating to that entity; common in service layers that "know too much" about an entity.
- **Data Clumps** — methods taking `(String street, String city, String zip)` or `(int year, int month, int day)`; bundle into an `Address` or `LocalDate` value object.
- **Primitive Obsession** — `String status` where an `enum OrderStatus` belongs; `long`/`BigDecimal` for money without a `Money` value object; raw `String` for validated IDs. Value objects and enums centralize invariants and prevent invalid states.
- **Repeated Switches** — `switch (order.getStatus())` repeated across multiple services; an enum with an abstract method or a strategy map replaces the cascade.
- **Message Chains** — `repository.findById(id).orElseThrow().getAddress().getCity()` or fluent builder chains that expose internal structure; wrap behind a single method on the first object (e.g. `order.customerCity()`).
