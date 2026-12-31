# Java module

Read this when the project is Java (see the Language modules table in SKILL.md).

## Verification: MCP first, commands as fallback

First check whether the current session exposes IDE MCP (`mcp__magpie__idea__*` in DSH, or routed through `mcp__magpie__idea__execute_tool`):

- **Compile:** use `build_project` (`--rebuild true` for a full build, `--filesToRebuild` for changed files); use `get_file_problems` / `lint_files` for single-file problems. Treat the returned build errors as the source of truth.
- **Run a test / start a service:** call `get_run_configurations` to find an existing run configuration (a test class or the app configuration, e.g. `local-dev`), then `execute_run_configuration --configurationName <name>`. When a test's `filePath` + `line` is known, pass them directly instead of listing configurations first. Start the app with an existing configuration instead of `bootRun` / `spring-boot:run`.
- **Debug:** hand off to `ij-debugger`'s `xdebug_*` flow (logpoint first).

## Fallback commands

Only when MCP tools are not exposed, the call fails, or the task requires a CLI-only capability (full CI build, clean) should you fall back to project commands. Use Maven `./mvnw` / `mvn` or Gradle `./gradlew` according to the repo:

```bash
# Maven（模块目录内执行，或用 -pl <module>；有 wrapper 时用 ./mvnw）
mvn -q -DskipTests compile
mvn -pl <module> -Dtest=<Test> test

# Gradle（使用仓库 wrapper 时用 ./gradlew；任务名按模块调整）
./gradlew compileJava
./gradlew :module:test --tests "com.example.CheckoutTest"
```

Then run the full verification the project defines (from `pom.xml`/`build.gradle`, CI config or `docs/agents/coding-standards.md`). When you fall back, state the reason and the path you took in your reply.
