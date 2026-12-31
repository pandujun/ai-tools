# Java / Spring Boot module

Read this when the project is Java (see the Language modules table in SKILL.md).

## Feedback loops: MCP first, commands as fallback

**MCP first, commands as fallback.** In DSH, check whether IDE MCP is exposed (`mcp__magpie__idea__*`, or routed through `mcp__magpie__idea__execute_tool`):

- **Build and compile-error modules:** use `build_project` (scope with `--filesToRebuild`), and `get_file_problems` / `lint_files` for single-file static problems. The returned build errors are your feedback signal; don't run a full build first.
- **Run a single test / start a service:** call `get_run_configurations` to find an existing run configuration, then `execute_run_configuration --configurationName <name>`. When a test's `filePath` + `line` is known, pass them directly instead of listing configurations first. Start a Spring Boot service with its existing configuration (e.g. `local-dev`) rather than `bootRun` / `spring-boot:run` from the shell.
- **Runtime evidence:** use `ij-debugger`'s `xdebug_*` flow (logpoint first) instead of adding logging to source.
- **Fallback:** only when MCP is not exposed, the call fails, or the task needs a CLI-only feature (full CI build, clean, special docker flags for Testcontainers), fall back to the Maven/Gradle/curl commands below and say why in your reply.

## Command details (fallback)

- **Run one test, not the whole build.** Maven: `mvn -pl <module> -Dtest=<Test> test` (or `-Dtest=<Test>#<method>`). Gradle: `./gradlew :module:test --tests '<fqcn>'`. Keep `-pl`/`:module` scoped so unrelated modules don't rebuild; run from the module directory if the reactor is still slow.
- **Read the machine-readable report, not the console tail.** When falling back to commands, Surefire writes `target/surefire-reports/TEST-*.xml` and `*.txt`; Failsafe writes `target/failsafe-reports/` for `*IT` integration tests; Gradle writes `build/test-results/test/`. Those paths are examples, not constants: a custom `buildDir`/`reporting` config moves them, so locate the report from the build output or the module's `pom.xml`/`build.gradle` instead of hard-coding a path.
- **Pick the narrowest Spring slice that still goes red.** `@WebMvcTest` (controller + MockMvc, no DB), `@DataJpaTest` (repository + DB), `@JsonTest`, then `@SpringBootTest` only when the bug needs the full context. A slice that is too narrow gives a green loop that misses the bug; a full-context test that takes minutes is not a loop.
- **Testcontainers for the DB/broker integration.** `@Testcontainers` with `@Container` (or `@ServiceConnection` on Spring Boot 3.1+) runs against a real dependency without mocking it. Reuse a static container across test methods and start it once per class. If Docker is not available in the agent environment, that is a reason to ask for access or move to a human-run loop — not to fake the dependency.
- **Actuator + curl as the e2e loop.** When the service runs (start it through an IDE MCP run configuration first when available): `curl -sS http://<base-url>/actuator/health`, `/actuator/metrics/<metric>` (e.g. `http.server.requests`), `/actuator/loggers/<logger>` (GET to read, POST `{"configuredLevel":"DEBUG"}` to raise a logger at runtime). Endpoints exist only if `management.endpoints.web.exposure.include` exposes them — read that config first. Use the app's real base URL and port (`server.port`, or `local.server.port` in tests); never hard-code a host or port.

## Runtime evidence

- **Debugger**: IntelliJ IDEA breakpoints and logpoints through the `ij-debugger` skill: attach to the running Spring Boot process or start it in debug mode, set a logpoint with suspend policy `NONE` to observe without stopping threads, and use stepping, stack, runtime values and expression evaluation for state. Do not fall back to `jshell` to reproduce a Spring container: jshell has no application context, bean wiring or auto-configuration, so it only covers isolated POJO logic.
- **Logger level at runtime**: `POST /actuator/loggers/<logger>` with `{"configuredLevel":"DEBUG"}`; restore its previous level when done.

## Performance branch

- **JFR**: `-XX:StartFlightRecording=filename=<file>.jfr,duration=<n>s,settings=profile` at JVM start, or `jcmd <pid> JFR.start` on a running process; inspect with `jfr summary`/`jfr print` or IDEA/JMC. Low overhead, good for CPU and allocation hotspots.
- **async-profiler**: `asprof -d <n> -f <out>.html <pid>` (events: `cpu`, `alloc`, `lock`); attach to a running JVM and read the flame graph.
- **Arthas**: `trace <Class> <method>` for call-path latency, `watch` for return values, `monitor` for call counts, `profiler` for flame graphs, `stack` for callers. Useful on a running Spring Boot service without a restart.
- **Micrometer / Actuator**: `curl -sS http://<base-url>/actuator/metrics/http.server.requests` (filter with `?tag=uri:...`), `jvm.gc.pause`, `jdbc.connections.*`, `executor.*`; compare percentiles before and after.
