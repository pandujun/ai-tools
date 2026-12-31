---
name: implement
description: "Implement a piece of work based on a spec or set of tickets."
disable-model-invocation: true
metadata:
  version: 1.2.0
---

Implement the work described by the user in the spec or tickets.

Before writing or changing code, read the project's coding standards — `docs/agents/coding-standards.md`, or the path `AGENTS.md` points to — when it exists, and follow its conventions.

If the user passes a ticket reference, fetch it (and its spec, if any) from the project's configured issue tracker and state its title before starting. If the reference is ambiguous, ask. If no tracker is configured, ask the user for the ticket details rather than assuming a provider.

Before you change behaviour, load `tdd` with the DSH `skill` tool: `skill({ name: "tdd" })`. If that tool is unavailable, read `~/.dsh/skills/tdd/SKILL.md` (or wherever the current host installs the `tdd` skill) and follow it manually.

## Language modules

Read only the module for the project's language — don't read both:

| Language | Detect by | Module |
| --- | --- | --- |
| Java | `pom.xml`, `build.gradle(.kts)`, `*.java` | [references/lang/java.md](references/lang/java.md) |
| Python | `pyproject.toml`, `requirements*.txt`, `setup.py`, `*.py` | [references/lang/python.md](references/lang/python.md) |

Verification keeps one rule in every language: **use the session's IDE MCP tools first when they cover the task; fall back to project commands when MCP is unavailable, fails, or the task needs a CLI-only capability — and say why you fell back.** Each module lists that stack's tools, compile/test commands, and full-verification path.

Once done, leave the changes in the working tree and report the modified files and verification results. Wait for the user's review and explicit authorization before committing or pushing.

Load `code-review` with the DSH `skill` tool: `skill({ name: "code-review" })`. Review the working-tree changes from this session, including uncommitted files, and keep any review fixes in the working tree for user review. If subagents or the `skill` tool are unavailable, say so and perform the review manually following `~/.dsh/skills/code-review/SKILL.md` (or wherever the current host installs the `code-review` skill).
