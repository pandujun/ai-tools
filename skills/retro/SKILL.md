---
name: retro
description: "Conduct a retrospective on a coding session when the user explicitly requests one."
disable-model-invocation: true
metadata:
  version: 1.1.0
---

The user has asked for a **retrospective**. You are suggesting improvements to the coding agent's **environment** to improve future runs.

`disable-model-invocation: true` marks this as a user-invoked skill in hosts that support the field. If DSH does not support it, follow this skill's `description` and manual-trigger convention: run it only when the user explicitly requests a retrospective, never automatically.

## Language modules

Read only the module for the project's language — don't read both:

| Language | Detect by | Module |
| --- | --- | --- |
| Java | `pom.xml`, `build.gradle(.kts)`, `*.java` | [references/lang/java.md](references/lang/java.md) |
| Python | `pyproject.toml`, `requirements*.txt`, `setup.py`, `*.py` | [references/lang/python.md](references/lang/python.md) |

## Steps

1. Call the `skill` tool with `name: "writing-for-agents"` to load the meta-skill's style guide for steering files.

2. Read the primary sources for the session the user specifies. If the user doesn't specify a session, analyze the current session context. For a historical session, ask the user for an exported transcript or log path, or use a host-provided session-history capability when available; do not assume local session logs exist or are searchable.

3. Look for candidates for improvement in these categories.

- **Navigation**: how easy was it for the agent to find the right files? Are there hidden dependencies between files? Would a **navigation pointer** make it easier? _Use when_ the session took a long time to find a piece of information.
- **Automated checks**: are there automated checks that could catch errors the agent made? Inspect the repo's own checks and wiring first — the language manifest, the wrapper/lock files, and CI definitions (`.github/workflows`, `.gitlab-ci.yml`, `Jenkinsfile`). The language module lists what to look for (tests, lint, typecheck, coverage, build gates). A check that already exists but sits unwired or silently broken is the finding, not a reason to reinvent it. Do not treat the absence of a local commit hook as a defect by itself. Report a missing guardrail only when relevant failures have no effective automated gate. _Use when_ the agent made a mistake an automated check could have caught, or the repo has no effective guardrail at all.
- **Coding standards**: should the reviewer (an independent review subagent when the host supports one, otherwise the single agent's self-review pass) be given a new rule to enforce? Should an existing rule be removed or clarified? Classify the violation first: a **mechanical** one (a fixed syntactic pattern, a banned API, an import shape, a file-location rule) gets a deterministic check, full stop: a custom rule in the repo's own linter or build toolchain, a new CI gate, or a commit hook, whichever the repo's language and existing guardrail make cheapest. Default to building the check over writing the rule. Reserve `CODING_STANDARDS.md` for genuine **judgement calls** (cross-file consistency, "matches the surrounding style," anything no guardrail could ever substitute for). _Use when_ review failed to catch a mistake.
- **Global AGENTS.md**: are there any steering instructions that should be moved to coding standards (or automated checks) instead? _Use when_ the AGENTS.md file is particularly large - in the repo OR the user's global scope.
- **Tool economy**: did the agent make expensive tool calls that could be streamlined? Is there any custom tooling (CLI's, MCP's) that is particularly token-inefficient? _Use when_ the agent made an expensive tool call.
- **No-ops**: look for instructions in steering files that don't modify the agent's behavior. _Use when_ the steering files are large and unwieldy.
- **Information access**: look for opportunities to increase the agent's access to information. Teeing dev server logs, readonly access to third-party services. _Use when_ a crucial piece of information was not available to the agent.

4. Present these candidates to the user, in order of severity, for confirmation. Do not automatically modify git hooks, CI workflows, build files, or linter configuration; when a guardrail already exists, propose strengthening it rather than adding a duplicate.

## Reference

### Implementation and review

If the host supports an independent review subagent, use one. The implementation agent has the most **context pressure**: it is responsible for exploration, writing code, and debugging failures. The review agent has less context pressure because it receives a diff and can focus on review without exploration, coding, or debugging. This is why coding standards belong with review rather than adding to the implementation agent's context load.

If the host does not support an independent review subagent, use a single-agent self-review pass after implementation: inspect the final diff and check results against the applicable coding standards and automated gates, then report findings to the user. Treat self-review as an explicit, separate pass rather than assuming implementation already covered it.

### Files

You have access to several files in the repo:

- `AGENTS.md`: this file is pushed to the context window of any agent working in this repo. It should be used incredibly sparingly, usually only for **navigation pointers** to other files.
- `CODING_STANDARDS.md`: this file is read during review, not implementation. Add **navigation pointers** to docs folders if the standards file gets more than 1,000 lines long.
- Docs: use docs as references files, pointed to by other files. Look for existing docs before writing new ones.
- Skills: use skills for docs (since their description goes into the agent's context window), or for user-invoked commands. Follow the advice in the `writing-for-agents` meta-skill loaded with the `skill` tool.
