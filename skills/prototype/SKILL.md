---
name: prototype
description: Build a throwaway prototype to answer a design question. Use when the user wants to sanity-check whether a state model or logic feels right, or explore what a UI should look like.
metadata:
  version: 1.1.1
---

# Prototype

A prototype is **disposable code that answers a question**. The question and the project's stack decide the shape.

## Read project preferences first

Before choosing a branch or writing prototype code, find and read the project-level preferences. Do not assume a fixed path: resolve it from the repo's own conventions first.

- Read `AGENTS.md` at the repo root (and any agent docs it points to) and look for the prototype-preferences section or pointer, for example a `### Prototype preferences` section saying "See `docs/agents/prototype-preferences.md`". If it points to a file, read that file.
- If `AGENTS.md` has no pointer, use `docs/agents/prototype-preferences.md` when it exists, then the legacy `.agents/prototype-preferences.md`.
- If several exist, prefer the one named by `AGENTS.md`.

Apply the preferences to the prototype: visual style, layout and interaction, content tone, tech stack, and anti-examples. If a section is `TBD`, ask the user when they are reachable or state the assumption at the top of the prototype.

If no preferences file exists, use global preferences or sensible defaults. Do not require or create the file just for a prototype. One-off requirements do not modify preferences. Before changing the file for a stable preference, get the user's confirmation.

## Language modules

Read only the module for the project's language — don't read both:

| Language | Detect by | Module |
| --- | --- | --- |
| Java | `pom.xml`, `build.gradle(.kts)`, `*.java` | [references/lang/java.md](references/lang/java.md) |
| Python | `pyproject.toml`, `requirements*.txt`, `setup.py`, `*.py` | [references/lang/python.md](references/lang/python.md) |

The module covers when the HTML/JS demo is not trustworthy for that language, the project-language prototype runner paths, and how to start them.

## Pick a branch

Identify which question is being answered, using the user's prompt, the surrounding code, or by asking if the user is around:

- **"Does this logic / state model feel right?"** → read [LOGIC.md](LOGIC.md).
- **"What should this look like?"** → read [UI.md](UI.md).

The two branches produce very different artifacts, so getting this wrong wastes the whole prototype. If the question is genuinely ambiguous and the user isn't reachable, default to whichever branch better matches the surrounding code (a backend module → logic; a page or component → UI) and state the assumption at the top of the prototype.

## Rules that apply to both

1. **Throwaway from day one, and clearly marked as such.** Locate the prototype code close to where it will actually be used (next to the module or page it's prototyping for) so context is obvious, but name it so a casual reader can see it's a prototype, not production. For throwaway UI routes, obey whatever routing convention the project already uses; don't invent a new top-level structure.
2. **Trivial to run in the project's stack.** Choose the existing runner or a saved run configuration instead of introducing new tooling. Frontend UIs use the project's package manager/task runner, e.g. `pnpm <name>`, `python <path>`, or `bun <path>` as applicable. A logic demo can be a single HTML file opened directly, or a small runner in the project's language — the language module above lists the Java and Python paths. Report how to start it so the user does not have to work it out.
3. **No persistence by default.** State lives in memory. Persistence is the thing the prototype is _checking_, not something it should depend on. If the question explicitly involves a database, use an isolated disposable store (an in-memory database, a throwaway container, or a local scratch file with a clear "PROTOTYPE, wipe me" name). Never point a prototype at shared dev or production data.
4. **Skip the polish.** No tests for the disposable prototype itself, no error handling beyond what makes it _runnable_, no abstractions. The point is to learn something fast. Language semantics that an HTML/JS demo cannot faithfully confirm (numeric precision, time zones, ORM/transaction behaviour, async runtime) are verified in the project's own language — see the language module above and [LOGIC.md](LOGIC.md).
5. **Surface the state.** After every action (logic) or on every variant switch (UI), print or render the full relevant state so the user can see what changed.
6. **Capture the answer, keep commits optional.** Fold the validated decision into the real code when taking it forward. By default, keep the prototype uncommitted in the workspace and report its path, how to run it, and the answer it produced. Do not commit or push on your own. Commit to a temporary branch or isolated workspace only after the user explicitly agrees (push still needs its own approval). Even then, recording the verdict or a pointer in the implementation issue/commit is optional, not a completion requirement. The main branch keeps only the validated decision.
7. **Clean up only after confirmation.** Keep the prototype files until the user confirms deletion or cleanup; otherwise leave them in place and report their paths. If the user consents to commit and cleanup, keep the retained source on the agreed branch/workspace before removing the working copy.
