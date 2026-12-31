# Setup summary — eval-2-legacy-custom

## Changed / created files (in repo)
- `docs/design/prototype-preferences.md` — created by `git mv` from `.agents/prototype-preferences.md`; content preserved byte-for-byte (visual style / layout / tone / tech stack / anti-examples unchanged, no template sections or metadata added).
- `AGENTS.md` — appended a single `## Agent skills` block (existing `# Legacy Demo` and `## Coding notes` untouched). Its `### Prototype preferences` pointer points to the new path `docs/design/prototype-preferences.md`, so the prototype skill can find it.
- `docs/agents/issue-tracker.md` — from the local-markdown template; issues live in `.scratch/<feature>/`, default directory kept.
- `docs/agents/triage-labels.md` — default five label strings (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`).
- `docs/agents/domain.md` — single-context layout (root `GLOSSARY.md` + `docs/adr/`), template copied as-is.

## Decisions / assumptions
- Repo has no git remote, so local-markdown tracker was used (per task).
- One bounded context; single-context domain layout written without asking.
- Triage labels were written per the task's default instruction (no label overrides, no tracker labels created — local markdown records state in the `Status:` line).
- No `GLOSSARY.md`, `docs/adr/`, or `docs/agents/` existed before; the skill's "create lazily" rule applies to glossary/ADR, so they were not created.
- The empty `.agents/` directory could not be removed (filesystem/ sandbox denied `rmdir`); it contains no files.
- No commit or push performed (per instruction).
