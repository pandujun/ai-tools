# Java module

Read this when the project is Java (see the Language modules table in SKILL.md).

- A slice follows Maven/Gradle module boundaries: it cuts through every layer *inside* the module(s) it touches (schema/migration → Mapper → Service → Controller → tests), not through every module in the reactor.
- Shared `api`/`common` modules and Spring Boot starters are not slices by themselves; a slice that changes a shared contract should land the provider and consumer changes in the same slice, or sequence them with blocking edges.
- Prefactoring that makes the slice easier (extracting an interface, moving a helper into a deep module) is its own ticket with no blockers.
