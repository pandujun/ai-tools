---
name: implement
description: "Implement a piece of work based on a spec or set of tickets."
disable-model-invocation: true
---

Implement the work described by the user in the spec or tickets.

If the user passes a ticket reference, fetch it (and its spec, if any) from the project's configured issue tracker and state its title before starting. If the reference is ambiguous, ask. If no tracker is configured, ask the user for the ticket details rather than assuming a provider.

Before you change behaviour, load `tdd` with the DSH `skill` tool: `skill({ name: "tdd" })`. If that tool is unavailable, read `skills/tdd/SKILL.md` and follow it manually.

Use the project's build conventions for Java compilation and tests. Prefer the Gradle Wrapper when it is present. Compile regularly with `mvn -q -DskipTests compile` or `./gradlew compileJava`; run a focused test with `mvn -pl <module> -Dtest=<Test> test` or `./gradlew :module:test --tests ...`, then run the full suite with `mvn test` or `./gradlew test` once at the end. Follow project-specific build or test commands when they differ.

Once done, leave the changes in the working tree and report the modified files and verification results. Wait for the user's review and explicit authorization before committing or pushing.

Load `code-review` with the DSH `skill` tool: `skill({ name: "code-review" })`. Review the working-tree changes from this session, including uncommitted files, and keep any review fixes in the working tree for user review. If subagents or the `skill` tool are unavailable, say so and perform the review manually following `skills/code-review/SKILL.md`.
