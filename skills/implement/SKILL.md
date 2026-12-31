---
name: implement
description: "Implement a piece of work based on a spec or set of tickets."
disable-model-invocation: true
metadata:
  version: 1.1.0
---

Implement the work described by the user in the spec or tickets.

Before writing or changing code, read the project's coding standards — `docs/agents/coding-standards.md`, or the path `AGENTS.md` points to — when it exists, and follow its conventions.

If the user passes a ticket reference, fetch it (and its spec, if any) from the project's configured issue tracker and state its title before starting. If the reference is ambiguous, ask. If no tracker is configured, ask the user for the ticket details rather than assuming a provider.

Before you change behaviour, load `tdd` with the DSH `skill` tool: `skill({ name: "tdd" })`. If that tool is unavailable, read `~/.dsh/skills/tdd/SKILL.md` (or wherever the current host installs the `tdd` skill) and follow it manually.

Verify builds, tests, and runs with **MCP first, commands as fallback**. First check whether the current session exposes IDE MCP (`mcp__magpie__idea__*` in DSH, or routed through `mcp__magpie__idea__execute_tool`):

- **Compile:** use `build_project` (`--rebuild true` for a full build, `--filesToRebuild` for changed files); use `get_file_problems` / `lint_files` for single-file problems. Treat the returned build errors as the source of truth.
- **Run a test / start a service:** call `get_run_configurations` to find an existing run configuration (a test class or the app configuration, e.g. `local-dev`), then `execute_run_configuration --configurationName <name>`. When a test's `filePath` + `line` is known, pass them directly instead of listing configurations first. Start the app with an existing configuration instead of `bootRun` / `spring-boot:run`.
- **Debug:** hand off to `ij-debugger`'s `xdebug_*` flow (logpoint first).

Only when MCP tools are not exposed, the call fails, or the task requires a CLI-only capability (full CI build, clean) should you fall back to project commands (use Maven `./mvnw` / `mvn` or Gradle `./gradlew` according to the repo): e.g. compile with `mvn -q -DskipTests compile` / `./gradlew compileJava`, run a focused test with `mvn -pl <module> -Dtest=<Test> test` / `./gradlew :module:test --tests ...`, then run the full verification the project defines. When you fall back, state the reason and the path you took in your reply.

Once done, leave the changes in the working tree and report the modified files and verification results. Wait for the user's review and explicit authorization before committing or pushing.

Load `code-review` with the DSH `skill` tool: `skill({ name: "code-review" })`. Review the working-tree changes from this session, including uncommitted files, and keep any review fixes in the working tree for user review. If subagents or the `skill` tool are unavailable, say so and perform the review manually following `~/.dsh/skills/code-review/SKILL.md` (or wherever the current host installs the `code-review` skill).
