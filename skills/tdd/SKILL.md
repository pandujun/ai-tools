---
name: tdd
description: Test-driven development with a red → green loop; refactoring is handled separately in review. Use when the user wants to build features or fix bugs test-first, mentions "red-green-refactor", or wants integration tests.
metadata:
  version: 1.1.0
---

# Test-Driven Development

TDD is the red → green loop. This skill is the reference that makes that loop produce tests worth keeping: what a good test is, where tests go, the anti-patterns, and the rules of the loop. Every section applies on every cycle: consult them before and during the loop, not after. Refactoring happens separately in the review stage, not inside the red → green cycle.

When exploring the codebase, read `GLOSSARY.md` (if it exists) so test names and interface vocabulary match the project's domain language, and respect ADRs in the area you're touching. Also read the project's coding standards — `docs/agents/coding-standards.md`, or the path `AGENTS.md` points to — when it exists, and follow its naming and Testing conventions.

## What a good test is

Tests verify behavior through public interfaces, not implementation details. Code can change entirely; tests shouldn't. A good test reads like a specification: "user can checkout with valid cart" tells you exactly what capability exists, and it survives refactors because it doesn't care about internal structure.

For Java projects, use the project's existing versions and dependencies as the source of truth. A common stack is JUnit 5 with AssertJ assertions and Mockito at external boundaries. Spring Boot Test provides `@WebMvcTest` for web slices, `@SpringBootTest` for cross-layer integration, and `@MybatisTest`/a MyBatis test slice when the corresponding starter and version provide one. Use Testcontainers or a real database for Mapper/XML SQL and persistence contracts, not H2 as a MySQL substitute.

See [tests.md](tests.md) for Java examples, stack details, and the verification path (MCP first, commands as fallback), and [mocking.md](mocking.md) for mocking guidelines.

## Verifying the loop: MCP first, commands as fallback

When running the red/green loop in a Java project, prefer IDE MCP over shell commands. In DSH the tools are exposed as `mcp__magpie__idea__*` (or routed through `mcp__magpie__idea__execute_tool`):

- Compile with `build_project` (`--rebuild true` for a full build, `--filesToRebuild` for changed files); check single files with `get_file_problems` / `lint_files`.
- Run a test or an app through `get_run_configurations` → `execute_run_configuration --configurationName <name>`; when the test's `filePath` + `line` is known, call `execute_run_configuration` with those directly. Start services with an existing run configuration instead of `bootRun` / `spring-boot:run`.
- Debug runtime state through `ij-debugger` (`xdebug_*`, logpoint first).

Fall back to `./mvnw` / `mvn` or `./gradlew` only when MCP tools are not exposed, the call fails, or the task needs a CLI-only capability (CI build, clean, specific profile/flags). Say which path was used and why it fell back.

## Seams: where tests go

A **seam** is the public boundary you test at: the interface where you observe behavior without reaching inside. Tests live at seams, never against internals.

**Agree seams before writing tests.** Record each proposed seam under test with one line on what it catches and what it misses, then confirm it with the user. Ask first when the seam is unclear or the change crosses module boundaries. When the boundary is clear and stays inside one module, record it as an assumed seam and proceed without an extra confirmation round. A feedback-loop seam already run and verified in a diagnostic flow counts as confirmed; reuse it for the regression test without asking again.

You can't test everything, so agreeing the seams up front is how testing effort lands on the critical paths and complex logic instead of every edge case. Ask: "What's the public interface, and which seams should we test?"

When the shape of that interface is itself in question (how deep the module is, where the seam belongs, what the interface should expose), invoke the DSH `skill` tool: `skill({ name: "codebase-design" })`. It loads the shared source of the module, interface, depth, seam, adapter, leverage and locality terms; it is a reference to consult, not a session to run.

## Anti-patterns

- **Implementation-coupled**: mocks internal collaborators, tests private methods, or uses a database query instead of the public result to verify Service behavior. The tell: the test breaks when you refactor but behavior hasn't changed. Persistence contracts are the exception: Mapper/XML SQL and logical-delete, tenant, optimistic-lock, and unique-constraint rules may assert database state on Testcontainers/real databases; don't use those queries to replace Service behavior tests.
- **Tautological**: the assertion recomputes the expected value the way the code does (`assertThat(add(a, b)).isEqualTo(a + b)`, a snapshot derived by hand the same way, a constant asserted equal to itself), so it passes by construction and can never disagree with the code. Expected values must come from an independent source of truth: a known-good literal, a worked example, the spec.
- **Mock drift**: a boundary mock returns, raises or writes something the real dependency never would, so the test passes against behaviour that doesn't exist. Take the mock's behaviour from an independent source of truth too: a recorded response, the dependency's docs or types, a contract test.
- **Horizontal slicing**: writing all tests first, then all implementation. Bulk tests verify _imagined_ behavior: you test the _shape_ of things rather than user-facing behavior, the tests go insensitive to real changes, and you commit to test structure before understanding the implementation. Work in **vertical slices** instead: one test → one implementation → repeat, each test a **tracer bullet** that responds to what the last cycle taught you.

## Rules of the loop

- **Red before green.** Write the failing test first, then only enough code to pass it. Don't anticipate future tests or add speculative features.
- **One slice at a time.** One seam, one test, one minimal implementation per cycle.
- **Refactoring is not part of the loop.** Finish the red → green slice first, then do refactoring separately in the review stage. To run this repository's two-axis review on the result, load `code-review` with the DSH `skill` tool: `skill({ name: "code-review" })`.
