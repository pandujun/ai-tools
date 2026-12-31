# Java module

Read this when the project is Java (see the Language modules table in SKILL.md).

| Situation | Route |
| --- | --- |
| New feature or behaviour change in a Spring Boot / multi-module Maven or Gradle repo | `design-grill` → `to-spec` → `to-tickets` → `implement` (driving `tdd` and `code-review`) |
| Build, test, start service, or runtime debugging in a Java repo | **IDE MCP first** (DSH exposes `mcp__magpie__idea__*`): compile `build_project` (`--rebuild true` for a full rebuild), single-file check `get_file_problems` / `lint_files`, run `get_run_configurations` → `execute_run_configuration`, runtime debugging `ij-debugger` (`xdebug_*`); fall back to `./mvnw` / `./gradlew` / `mvn` / `gradle` only when MCP tools are unavailable, fail, or a CLI-only feature is required — and say why you fell back |
| Hard bug, flaky test, performance regression, or a branch that resists a first glance | `diagnosing-bugs`; add `ij-debugger` when you need JVM breakpoints, logpoints, stepping, or runtime values |
| Database, SQL, schema, or DBX MCP investigation | `dbx-mcp` when DBX MCP tools are available |
| Refactor / architecture deepening | `deep-module-report` → `codebase-design` → `tdd` / `code-review` |
| Domain terms, glossary, or ADR | `domain-modeling` |
| Large, foggy effort spanning several sessions | `wayfinder` if available; otherwise `design-grill` → `to-spec` → `to-tickets` in smaller slices |
| Retrospective or repeated mistakes | `retro` for the session; `lesson-capture` for the project's mistake ledger |

## Build / verify / debug fallback

Maven (use `./mvnw` when present): `mvn -q -DskipTests compile`, `mvn -pl <module> -Dtest=<Test> test`, `mvn -q verify`.
Gradle (use `./gradlew` when present): `./gradlew compileJava`, `./gradlew :module:test --tests '<fqcn>'`, `./gradlew check`.
Runtime debugging: `ij-debugger` (`xdebug_*`, logpoint first); JFR/async-profiler/Arthas for performance.
