---
name: diagnosing-bugs
description: Diagnosis loop for hard bugs and performance regressions. Use when the user says "diagnose"/"debug this", or reports something broken/throwing/failing/slow. Covers Java/Spring Boot services (Maven/Gradle, JUnit, Testcontainers, Actuator) alongside web apps.
metadata:
  version: 1.0.0
---

# Diagnosing Bugs

A discipline for hard bugs. Skip phases only when explicitly justified.

When exploring the codebase, read `GLOSSARY.md` (if it exists) to get a clear mental model of the relevant modules, and check ADRs in the area you're touching.

## Redact

This skill has you show commands, outputs and captured artifacts. **Redact every secret first**: write `<REDACTED>` in its place. Build loops against env vars, so the credential stays in the environment rather than in what you show. Captured artifacts carry auth headers: quote only the lines that carry the signal. Actuator responses, heap/thread dumps, JFR recordings and Testcontainers logs can carry credentials or personal data too — redact them before quoting.

If the redacted output is not enough to diagnose the bug, say so and ask the user.

## Phase 1: Build a feedback loop

**This is the skill.** Everything else is mechanical. If you have a **tight** pass/fail signal for the bug (one that goes red on _this_ bug), you will find the cause; bisection, hypothesis-testing, and instrumentation all just consume it. If you don't have one, no amount of staring at code will save you.

Spend disproportionate effort here. **Be aggressive. Be creative. Refuse to give up.**

### Ways to construct one, in roughly this order

1. **Failing test** at whatever seam reaches the bug: unit, integration, e2e. In a Java repo, prefer IDE MCP (`execute_run_configuration` with a test `filePath` + `line` or an existing configuration) to run one test instead of the world (see Java notes below).
2. **Curl / HTTP script** against a running dev server (start the server via an IDE MCP run configuration first when available). For Spring Boot, Actuator endpoints (`/actuator/health`, `/actuator/metrics/...`) are a ready-made target when they are exposed.
3. **CLI invocation** with a fixture input, diffing stdout against a known-good snapshot.
4. **Headless browser script** (Playwright / Puppeteer) that drives the UI and asserts on DOM/console/network.
5. **Replay a captured trace.** Save a real network request / payload / event log to disk; replay it through the code path in isolation.
6. **Throwaway harness.** Spin up a minimal subset of the system (one service, mocked deps) that exercises the bug code path with a single function call.
7. **Property / fuzz loop.** If the bug is "sometimes wrong output", run 1000 random inputs and look for the failure mode.
8. **Bisection harness.** If the bug appeared between two known states (commit, dataset, version), automate "boot at state X, check, repeat" so you can `git bisect run` it.
9. **Differential loop.** Run the same input through old-version vs new-version (or two configs) and diff outputs.
10. **HITL bash script.** Last resort. If a human must click, drive _them_ with `scripts/hitl-loop.template.sh` so the loop is still structured. Its prompts use `read -r -p`, which needs a foreground TTY: an agent running unattended cannot drive them. The template therefore falls back to a file handshake (steps written to a request file, answers read from a `KEY=VALUE` response file); when that is not possible either, print the steps for the user to run by hand. Captured output feeds back to you.

Build the right feedback loop, and the bug is 90% fixed.

### Java / Spring Boot feedback loops

**MCP first, commands as fallback.** In DSH, check whether IDE MCP is exposed (`mcp__magpie__idea__*`, or routed through `mcp__magpie__idea__execute_tool`):

- **Build and compile-error modules:** use `build_project` (scope with `--filesToRebuild`), and `get_file_problems` / `lint_files` for single-file static problems. The returned build errors are your feedback signal; don't run a full build first.
- **Run a single test / start a service:** call `get_run_configurations` to find an existing run configuration, then `execute_run_configuration --configurationName <name>`. When a test's `filePath` + `line` is known, pass them directly instead of listing configurations first. Start a Spring Boot service with its existing configuration (e.g. `local-dev`) rather than `bootRun` / `spring-boot:run` from the shell.
- **Runtime evidence:** use `ij-debugger`'s `xdebug_*` flow (logpoint first) instead of adding logging to source.
- **Fallback:** only when MCP is not exposed, the call fails, or the task needs a CLI-only feature (full CI build, clean, special docker flags for Testcontainers), fall back to the Maven/Gradle/curl commands below and say why in your reply.

Command details (fallback):

- **Run one test, not the whole build.** Maven: `mvn -pl <module> -Dtest=<Test> test` (or `-Dtest=<Test>#<method>`). Gradle: `./gradlew :module:test --tests '<fqcn>'`. Keep `-pl`/`:module` scoped so unrelated modules don't rebuild; run from the module directory if the reactor is still slow.
- **Read the machine-readable report, not the console tail.** When falling back to commands, Surefire writes `target/surefire-reports/TEST-*.xml` and `*.txt`; Failsafe writes `target/failsafe-reports/` for `*IT` integration tests; Gradle writes `build/test-results/test/`. Those paths are examples, not constants: a custom `buildDir`/`reporting` config moves them, so locate the report from the build output or the module's `pom.xml`/`build.gradle` instead of hard-coding a path.
- **Pick the narrowest Spring slice that still goes red.** `@WebMvcTest` (controller + MockMvc, no DB), `@DataJpaTest` (repository + DB), `@JsonTest`, then `@SpringBootTest` only when the bug needs the full context. A slice that is too narrow gives a green loop that misses the bug; a full-context test that takes minutes is not a loop.
- **Testcontainers for the DB/broker integration.** `@Testcontainers` with `@Container` (or `@ServiceConnection` on Spring Boot 3.1+) runs against a real dependency without mocking it. Reuse a static container across test methods and start it once per class. If Docker is not available in the agent environment, that is a reason to ask for access or move to a human-run loop — not to fake the dependency.
- **Actuator + curl as the e2e loop.** When the service runs (start it through an IDE MCP run configuration first when available): `curl -sS http://<base-url>/actuator/health`, `/actuator/metrics/<metric>` (e.g. `http.server.requests`), `/actuator/loggers/<logger>` (GET to read, POST `{"configuredLevel":"DEBUG"}` to raise a logger at runtime). Endpoints exist only if `management.endpoints.web.exposure.include` exposes them — read that config first. Use the app's real base URL and port (`server.port`, or `local.server.port` in tests); never hard-code a host or port.

### Tighten the loop

Treat the loop as a product. Once you have _a_ loop, **tighten** it:

- Can I make it faster? (Cache setup, skip unrelated init, narrow the test scope: one test class, one method, `-pl <module>` / `:module:test`.)
- Can I make the signal sharper? (Assert on the specific symptom, not "didn't crash".)
- Can I make it more deterministic? (Pin time, seed RNG, isolate filesystem, freeze network, reuse Testcontainers.)

A 30-second flaky loop is barely better than no loop; a 2-second deterministic one is tight, a debugging superpower.

### Non-deterministic bugs

The goal is not a clean repro but a **higher reproduction rate**. Loop the trigger 100×, parallelise, add stress, narrow timing windows, inject sleeps. A 50%-flake bug is debuggable; 1% is not, so keep raising the rate until it's debuggable.

### When you genuinely cannot build a loop

Stop and say so explicitly. List what you tried. Ask the user for: (a) access to whatever environment reproduces it (a staging instance, Docker for Testcontainers, a debugger attach), (b) a redacted captured artifact (HAR file, log dump, core dump, JFR recording, screen recording with timestamps), or (c) permission to add temporary production instrumentation. Do **not** proceed to hypothesise without a loop.

### Completion criterion: a tight loop that goes red

Phase 1 is done when the loop is **tight** and **red-capable**: you can name **one command** (a script path, a test invocation, a curl) that you have **already run at least once** (show the invocation and its output, redacted), and that is:

- [ ] **Red-capable**: it drives the actual bug code path and asserts the **user's exact symptom**, so it can go red on this bug and green once fixed. Not "runs without erroring"; it must be able to _catch this specific bug_.
- [ ] **Deterministic**: same verdict every run (flaky bugs: a pinned, high reproduction rate, per above).
- [ ] **Fast**: seconds, not minutes.
- [ ] **Agent-runnable**: you can run it unattended. A human step is allowed only through `scripts/hitl-loop.template.sh`, and then the agent must not block on an interactive prompt: it hands the printed steps to the user or uses the template's file handshake.

If you catch yourself reading code to build a theory before this command exists, **stop: jumping straight to a hypothesis is the exact failure this skill prevents.** No red-capable command, no Phase 2.

## Phase 2: Reproduce + minimise

Run the loop. Watch it go red as the bug appears.

Confirm:

- [ ] The loop produces the failure mode the **user** described, not a different failure that happens to be nearby. Wrong bug = wrong fix.
- [ ] The failure is reproducible across multiple runs (or, for non-deterministic bugs, reproducible at a high enough rate to debug against).
- [ ] You have captured the exact symptom (error message, wrong output, slow timing, the failing assertion from the Surefire/Failsafe report) so later phases can verify the fix actually addresses it.

### Minimise

Once it's red, shrink the repro to the **smallest scenario that still goes red**. Cut inputs, callers, config, data, and steps **one at a time**, re-running the loop after each cut, and keep only what's load-bearing for the failure.

Why bother: a minimal repro shrinks the hypothesis space in Phase 3 (fewer moving parts left to suspect) and becomes the clean regression test in Phase 5.

Done when **every remaining element is load-bearing**: removing any one of them makes the loop go green.

Do not proceed until you have reproduced **and** minimised.

## Phase 3: Hypothesise

Generate **3–5 ranked hypotheses** before testing any of them. Single-hypothesis generation anchors on the first plausible idea.

Each hypothesis must be **falsifiable**: state the prediction it makes.

> Format: "If <X> is the cause, then <changing Y> will make the bug disappear / <changing Z> will make it worse."

If you cannot state the prediction, the hypothesis is a vibe: discard or sharpen it.

**Show the ranked list to the user before testing.** They often have domain knowledge that re-ranks instantly ("we just deployed a change to #3"), or know hypotheses they've already ruled out. Cheap checkpoint, big time saver. Don't block on it; proceed with your ranking if the user is AFK.

## Phase 4: Instrument

Each probe must map to a specific prediction from Phase 3. **Change one variable at a time.**

Tool preference:

1. **Debugger / REPL inspection** if the env supports it. One breakpoint beats ten logs. For Java, use IntelliJ IDEA breakpoints and logpoints through the `ij-debugger` skill: attach to the running Spring Boot process or start it in debug mode, set a logpoint with suspend policy `NONE` to observe without stopping threads, and use stepping, stack, runtime values and expression evaluation for state. Do not fall back to `jshell` to reproduce a Spring container: jshell has no application context, bean wiring or auto-configuration, so it only covers isolated POJO logic.
2. **Targeted logs** at the boundaries that distinguish hypotheses. On a running Spring Boot service, `POST /actuator/loggers/<logger>` with `{"configuredLevel":"DEBUG"}` raises one logger at runtime without a restart; restore its previous level when done.
3. Never "log everything and grep".

**Tag every debug log** with a unique prefix, e.g. `[DEBUG-a4f2]`. Cleanup at the end becomes a single grep. Untagged logs survive; tagged logs die.

**Perf branch.** For performance regressions, logs are usually wrong. Instead: establish a baseline measurement (timing harness, profiler, query plan), then bisect. Measure first, fix second. Pick the layer that matches the symptom:

- **JFR**: `-XX:StartFlightRecording=filename=<file>.jfr,duration=<n>s,settings=profile` at JVM start, or `jcmd <pid> JFR.start` on a running process; inspect with `jfr summary`/`jfr print` or IDEA/JMC. Low overhead, good for CPU and allocation hotspots.
- **async-profiler**: `asprof -d <n> -f <out>.html <pid>` (events: `cpu`, `alloc`, `lock`); attach to a running JVM and read the flame graph.
- **Arthas**: `trace <Class> <method>` for call-path latency, `watch` for return values, `monitor` for call counts, `profiler` for flame graphs, `stack` for callers. Useful on a running Spring Boot service without a restart.
- **Micrometer / Actuator**: `curl -sS http://<base-url>/actuator/metrics/http.server.requests` (filter with `?tag=uri:...`), `jvm.gc.pause`, `jdbc.connections.*`, `executor.*`; compare percentiles before and after.
- **Database EXPLAIN**: if DBX MCP is available, use `dbx-mcp`'s `dbx_explain_query` first (it does not run the statement); only fall back to `EXPLAIN` / `EXPLAIN ANALYZE` in a SQL client when DBX tools are absent. Check estimated vs actual rows, index usage, and `Extra` (filesort, temporary). MySQL: `EXPLAIN FORMAT=JSON`; PostgreSQL: `EXPLAIN (ANALYZE, BUFFERS)`.
- For client-side regressions, the browser DevTools Performance panel remains an option; choose the layer that matches where the time goes.

## Phase 5: Fix + regression test

Write the regression test **before the fix**, but only if there is a **correct seam** for it.

A correct seam is one where the test exercises the **real bug pattern** as it occurs at the call site. If the only available seam is too shallow (single-caller test when the bug needs multiple callers, unit test that can't replicate the chain that triggered the bug), a regression test there gives false confidence.

**Seam agreement with `tdd`.** `tdd` requires test seams to be pre-agreed with the user before any test is written. The seam of a feedback loop that diagnosis has already validated (Phase 1: you ran it and watched it go red) counts as confirmed — no extra confirmation round is needed to turn the minimised repro into a failing regression test at that same seam. If the regression test would move to a different seam than the validated loop, confirm that seam with the user first per `tdd`; if no correct seam exists, record the gap instead of writing the test.

**If no correct seam exists, that itself is the finding.** Note it. The codebase architecture is preventing the bug from being locked down. Flag this for the next phase.

If a correct seam exists:

1. Turn the minimised repro into a failing test at that seam.
2. Watch it fail. If you forced the red by mutating code or a fixture, `diff` against a pristine copy to prove the mutation landed before you trust it.
3. Apply the fix.
4. Watch it pass.
5. Re-run the Phase 1 feedback loop against the original (un-minimised) scenario.

## Phase 6: Cleanup

Required before declaring done:

- [ ] Original repro no longer reproduces (re-run the Phase 1 loop)
- [ ] Regression test passes (or absence of seam is documented)
- [ ] All `[DEBUG-...]` instrumentation removed (`grep` the prefix); any logger level raised through Actuator is restored
- [ ] Throwaway prototypes are cleaned up only after the user confirms; otherwise keep them and state their paths in the final report
- [ ] The hypothesis that turned out correct is written into the final report / hand-off note, so the next debugger learns. Commit or open a PR only after the user confirms.
