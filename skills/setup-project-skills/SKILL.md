---
name: setup-project-skills
description: "Configure this repo for the engineering skills: set up its issue tracker, triage label vocabulary, domain doc layout, project coding standards, and (when the project builds prototypes) project-level prototype preferences. Run before first use; safe to re-run to update an existing setup without losing prior choices."
disable-model-invocation: true
---

# Setup Project Skills

Scaffold the per-repo configuration that the engineering skills assume:

- **Issue tracker**: where issues live — whatever convention the project already uses (GitHub, GitLab.com or self-hosted GitLab, Codeup, Jira, local markdown, ...)
- **Triage labels**: the strings used for the five canonical triage roles (`to-spec` / `to-tickets` rely on `ready-for-agent`; the `triage` skill uses the full set when installed)
- **Domain docs**: where `GLOSSARY.md` and ADRs live, and the consumer rules for reading them
- **Coding standards**: the project's own coding conventions (language/stack, structure, naming, error handling, testing, anti-patterns), recorded in `docs/agents/coding-standards.md` and pointed to from `AGENTS.md`, so new code follows the project's habits instead of drifting toward generic defaults
- **Prototype preferences** (optional): project-level preferences for the `prototype` skill. Not every project builds prototypes, so this file is only created when the user confirms they want it — the default is not to create it, and the `AGENTS.md` pointer is only added when the file exists. Stored wherever the repo keeps them (default `docs/agents/prototype-preferences.md`, decided with the user) and pointed to from `AGENTS.md`

In DSH, project conventions live in `AGENTS.md`, and other skills are loaded with the `skill` tool. This skill assumes no Claude-only slash commands; see **Host adaptation** in step 4 for what to do when a host lacks a capability.

This is a prompt-driven skill, not a deterministic script. Explore, present what you found, confirm with the user, then write.

## Process

### 1. Explore

Look at the current repo to understand its starting state. Read whatever exists; don't assume:

- `git remote -v` and `.git/config`: which host is this repo on? GitHub, GitLab (gitlab.com or a self-hosted/enterprise host), Codeup, or something else? There may also be no remote at all.
- `AGENTS.md` at the repo root: does it exist? Is there already an `## Agent skills` section (or a localized equivalent, e.g. `## Skill 配置`), or a pointer to the prototype-preferences file? If a pointer exists, record the path it names — that path is authoritative for this repo.
- `docs/agents/issue-tracker.md`: if it exists, it records the project's tracker convention (and, for a local tracker, the configured issues directory) — read it before proposing anything.
- `GLOSSARY.md` and `GLOSSARY-MAP.md` at the repo root, and the legacy `CONTEXT.md` / `CONTEXT-MAP.md`. If a legacy file exists and is a glossary of domain terms (not, say, the agent context file `AGENTS.md` links to), offer to `git mv` it to its `GLOSSARY` name and rewrite those names in `docs/agents/domain.md`.
- `docs/adr/` and any per-module `docs/adr/` directories (for example `src/*/docs/adr/` or `<module>/docs/adr/` in a multi-module Maven/Gradle repo)
- `docs/agents/`: does this skill's prior output already exist? In particular `docs/agents/coding-standards.md`: read it so a re-run can preserve the conventions already recorded instead of regenerating from the template.
- The local-markdown issues directory: `docs/agents/issues/` is the default, but the project may already use another directory recorded in `docs/agents/issue-tracker.md` (for example an older repo still using `.scratch/`)
- Prototype preferences: read the file `AGENTS.md` points to if any, else `docs/agents/prototype-preferences.md`, else the legacy `.agents/prototype-preferences.md`, and record their contents. If the legacy file is the only one, mark that it should be migrated. If the repo has its own location convention, note it so Section E can offer it. If none exists, that is normal: the file is optional and Section E asks whether the project needs it.
- **First run or re-run?** If any of this skill's prior output exists (`docs/agents/issue-tracker.md`, `docs/agents/domain.md`, `docs/agents/triage-labels.md`, `docs/agents/coding-standards.md`, prototype preferences, or an agent-skills block in `AGENTS.md`), treat this as a **re-run**: load the existing configuration as the baseline, keep every prior answer unless the user changes it, and only fill gaps or apply requested changes. Only when none of these exist is it a **first run**.
- Is the `triage` skill installed? (a `triage` skill folder alongside this one, or `triage` in your available skills.) This is optional: the triage label table is still needed because `to-spec` / `to-tickets` apply `ready-for-agent`.
- [Bounded contexts](https://martinfowler.com/bliki/BoundedContext.html), in the DDD sense. Almost every repo has just one.

### 2. Present findings and ask

Summarise what's present and what's missing. Then take the sections in order. One section, one answer, then the next.

Lead each section with the recommended answer so the user can accept it in a word. Give a one-line explainer only when the choice genuinely branches; skip the section entirely when exploration already settled it (Section C when there's only one bounded context; Section E on a re-run when no preferences file exists and the user did not ask for prototypes). Generic defaults (issue tracker from the repo, triage labels, domain docs, coding standards) are written without extra confirmation gates — the user should not have to approve boilerplate one item at a time. Only Section E, which decides whether an optional file gets created at all, asks its own yes/no question. On a re-run, lead with the existing value as the recommendation and only ask about things that are missing, inconsistent, or that the user asked to change; never re-ask settled questions just to reconfirm them.

**Section A: Issue tracker.**

> Explainer: The "issue tracker" is where issues live for this repo. Skills like `to-tickets`, `triage`, and `to-spec` read from and write to it. They follow whatever convention `docs/agents/issue-tracker.md` records (a CLI such as `gh`/`glab`, an enterprise tracker's web/API workflow, or a local markdown directory). Pick the place you actually track work for this repo; don't migrate trackers just for these skills.

Default posture: follow the project's existing tracker convention. If `git remote -v` points at GitHub or GitLab (including a self-hosted/enterprise GitLab) and the project has no documented convention yet, propose that and ask how work is tracked there (CLI, API, or manual web steps). Otherwise (or if the user prefers), offer:

- **Project's existing tracker** (GitLab.com or self-hosted/enterprise GitLab, Codeup, Jira, an internal system, ...): ask the user to describe the workflow in one paragraph — which tool/CLI/API/web page creates, reads, comments on, labels and closes an issue, and how blocking is expressed. The skill records it as freeform prose in `docs/agents/issue-tracker.md`.
- **GitHub**: issues live in the repo's GitHub Issues (uses the `gh` CLI)
- **GitLab**: issues live in the repo's GitLab Issues, on `gitlab.com` or a self-hosted host (uses the [`glab`](https://gitlab.com/gitlab-org/cli) CLI, or the GitLab API when `glab` isn't available)
- **Local markdown**: issues live as files in a configurable local directory, `docs/agents/issues/<feature>/` by default (good for solo projects or repos without a remote)

Record the choice in `docs/agents/issue-tracker.md`; for a local markdown tracker, also record the issues directory there if it isn't `docs/agents/issues/`. The GitHub and GitLab templates carry a "PRs as a request surface" flag, defaulted **off**. Leave it off: a user who wants external PRs in the triage queue can flip the flag in the file later.

A GitHub or GitLab tracker needs a reachable repo. When the user picks one and no `git remote` points at that host, get the repo URL from them and wire it up (`git init` if needed, `git remote add origin <url>`) before going further. Done when `gh repo view` / `glab repo view` (or the host's API with the project's configured credentials) prints the project from inside this directory; if it can't, stop and tell the user what's missing. For enterprise/intranet hosts, confirm the host is reachable and credentials are already configured; don't print or store credentials.

**Section B: Triage label vocabulary.** Always run this section: `to-spec` and `to-tickets` apply the `ready-for-agent` label, and an installed `triage` skill uses all five roles.

Ask exactly one question:

> Do you want to keep the default triage labels? (recommended: **yes**; or map them to the project's existing labels/statuses if the tracker already has a convention)

The defaults are the five canonical roles, each label string equal to its name: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. On **yes**, write them as-is. Only if the user says no, usually because their tracker already uses other names or cannot create labels (e.g. `bug:triage` for `needs-triage`, a Jira status, or a custom field on an enterprise tracker), collect the overrides so `triage` applies existing labels instead of creating duplicates. Unknown mappings stay `TBD` in `docs/agents/triage-labels.md`; don't guess.

**Section C: Domain docs.** Default to **single-context** (one `GLOSSARY.md` + `docs/adr/` at the repo root). This fits almost every repo; write it without asking.

Offer **multi-context** (a root `GLOSSARY-MAP.md` pointing to per-context `GLOSSARY.md` files) only when exploration found several bounded contexts. Then confirm which layout they want.

**Section D: Coding standards.** Default to creating `docs/agents/coding-standards.md` for every repo — write it without asking. It is the file agents read before writing code so new code follows this project's own conventions (language/stack, structure, naming, error handling, testing, anti-patterns) instead of drifting toward generic defaults; for a brand-new project it is the user's first place to record how they want code written.

- **First run (no `docs/agents/coding-standards.md` yet):** write it from [coding-standards.md](./coding-standards.md). Fill in only what the user has already told you in this session; leave everything else `TBD` (don't infer preferences from existing code and present them as decisions — if the user asks you to, suggest values explicitly and mark them as suggestions). Don't ask a separate question for this section; it is part of the default scaffold.
- **Re-run (file exists):** treat its current values as authoritative. Preserve every section the user does not explicitly ask to change, fill only `TBD` fields the user supplies, and show the diff before writing.
- Only skip the file if the user explicitly says they don't want a coding-standards file in this repo.

**Section E: Prototype preferences (optional).** The `prototype` skill reads the preferences file named by `AGENTS.md` before building a prototype, so throwaway prototypes match the project's visual style, layout and interaction, content tone and tech stack. Many projects never build prototypes, so this file is opt-in.

- **First run, no preferences file exists anywhere:** ask one yes/no question — 「这个项目会做原型吗？会的话我创建 `docs/agents/prototype-preferences.md` 并在 `AGENTS.md` 里记下指针；不做就跳过（推荐默认：不需要就不创建）。」 If the user says no (or doesn't want it now), do **not** create the file, do **not** write a `### Prototype preferences` pointer into `AGENTS.md`, and do not create a `.agents/` directory placeholder. They can run this skill again later when prototypes come up.
- **User says yes (or the repo already has a preferences file / `AGENTS.md` pointer):** settle **where** it lives: if `AGENTS.md` or the repo already points to a preferences file, keep that path; otherwise propose `docs/agents/prototype-preferences.md` as the default and ask the user if they prefer another location. Record the chosen path in `AGENTS.md` — the `prototype` skill follows that pointer, so the location is a project decision, not a fixed path.
  - **First time creating it:** write the chosen file from [prototype-preferences.md](./prototype-preferences.md), filling only what the user confirms; write `TBD` for anything uncertain (don't guess).
  - **Re-run (preferences already exist at the chosen path or a legacy `.agents/prototype-preferences.md`):** read the existing file first and treat its values as the baseline. Show the user what is already recorded, then ask only whether to (a) keep it as-is, (b) fill specific `TBD` fields, or (c) change specific entries. Preserve everything the user does not explicitly change; never regenerate the file from the template or blank out previous answers. Before writing, show the resulting diff.
  - **Legacy path:** if the preferences live only at `.agents/prototype-preferences.md`, offer to `git mv` the file to the chosen path and update the `AGENTS.md` pointer, keeping its contents intact.
- **Re-run, no preferences file and no pointer:** leave it absent unless the user asks to add prototype preferences in this run.

### 3. Confirm and edit

Show the user a draft of:

- The agent-skills block (`## Agent skills`, or its localized equivalent) to add to `AGENTS.md` (see step 4 for selection rules)
- The contents of `docs/agents/issue-tracker.md`, `docs/agents/domain.md`, `docs/agents/triage-labels.md`, and `docs/agents/coding-standards.md`
- Only when Section E created or touched it: the contents written to the prototype-preferences path chosen in Section E (on a re-run: the existing contents plus a diff of what would change, or note that it will be kept untouched). When the project skips prototype preferences, say so explicitly and that no pointer will be added.

Let them edit before writing.

### 4. Write

**Pick the file to edit:**

- Edit `AGENTS.md` at the repo root. It is the project convention entry point in DSH (and other AGENTS.md-aware hosts).
- If `AGENTS.md` does not exist, create it. If only a Claude Code instruction file exists instead, don't treat it as the entry point: tell the user DSH reads `AGENTS.md` and ask whether to create `AGENTS.md` (optionally pointing at the existing file).

If an agent-skills block already exists in `AGENTS.md` (for example an `## Agent skills` section, or a localized equivalent such as `## Skill 配置`), update its contents in-place rather than appending a duplicate. Don't overwrite user edits to the surrounding sections.

The block:

```markdown
## Agent skills

### Issue tracker

[one-line summary of where issues are tracked]. See `docs/agents/issue-tracker.md`.

### Triage labels

[one-line summary of the label vocabulary]. See `docs/agents/triage-labels.md`.

### Domain docs

[one-line summary of layout: "single-context" or "multi-context"]. See `docs/agents/domain.md`.

### Coding standards

[one-line summary of what the file records, e.g. "project coding conventions: stack, structure, naming, error handling, testing"]. See `docs/agents/coding-standards.md`.

### Prototype preferences

Project-level preferences for the `prototype` skill. See `<path chosen in Section E>`.
```

Replace `<path chosen in Section E>` with the actual path the user agreed to (default: `docs/agents/prototype-preferences.md`).

Omit the `### Prototype preferences` sub-block entirely when Section E did not create or find a preferences file (the user said the project doesn't build prototypes, or declined). The `prototype` skill follows that pointer, so a pointer to a non-existent file would mislead it. The `### Coding standards` sub-block is part of the default scaffold and always present, even when the file's sections are still `TBD`.

Keep the language and heading style the repo's `AGENTS.md` already uses: if it is written in Chinese (for example `## Skill 配置` with Chinese subheadings), write the block in Chinese and keep the same pointer paths. The pointers to `docs/agents/*.md` are what other skills rely on; exact heading wording is not.

On GitLab, end the `### Issue tracker` summary with: "Write merge request (MR) descriptions with the change evidence, before/after verification, and a one-way or two-way door call." (If the host has the `pr` skill installed, you may instead tell the agent to use it.)

Include the `### Triage labels` sub-block and write `docs/agents/triage-labels.md` as part of the setup.

The `### Prototype preferences` line is a context pointer only: don't copy the template's sections into `AGENTS.md`. The `### Coding standards` line is likewise a pointer only — the conventions themselves belong in `docs/agents/coding-standards.md`.

On GitHub or GitLab, create each configured label the tracker lacks (`gh label create` / `glab label create`). On other trackers, tell the user which labels/statuses to create or map; don't try to create them yourself unless the project's documented workflow supports it.

Then write the docs files using the seed templates in this skill folder as a starting point:

- [issue-tracker-github.md](./issue-tracker-github.md): GitHub issue tracker
- [issue-tracker-gitlab.md](./issue-tracker-gitlab.md): GitLab issue tracker (gitlab.com or self-hosted)
- [issue-tracker-local.md](./issue-tracker-local.md): local-markdown issue tracker (configurable directory)
- [triage-labels.md](./triage-labels.md): label mapping
- [domain.md](./domain.md): domain doc consumer rules + layout
- [coding-standards.md](./coding-standards.md): seed content for the project coding-standards file; write it to `docs/agents/coding-standards.md` on a first run, and on a re-run merge into the existing file preserving prior values
- [prototype-preferences.md](./prototype-preferences.md): seed content for the prototype-preferences file; only write it when the user opted in on a first run or the file already exists, and on a re-run merge into the existing file preserving prior values

For other trackers (Jira, Codeup, an internal system, ...), write `docs/agents/issue-tracker.md` from scratch using the user's description; record the project's existing convention rather than forcing a new one.

**Host adaptation and fallback.** This skill and the skills that read its output must work without Claude-only features:

- **Loading other skills**: use the `skill` tool (pass the skill name). If the host has no `skill` tool, tell the user which skill to load or point them at its `SKILL.md` (DSH installs skills under `~/.dsh/skills/<name>/SKILL.md`).
- **Context operations**: DSH has no `/clear`, `/compact`, or `/handoff` slash commands. Where a flow asks for them, tell the user to start a new session, compress the current context, or write a handoff summary; only use a host command if the host actually supports one.
- **No sub-agents**: if the host cannot spawn sub-agents, run the work sequentially in the current session and tell the user it was done in one session (no fanned-out parallel work).
- **Anything the host can't do**: say which capability is missing and what was skipped or done manually; don't pretend it ran.

### 5. Done

Tell the user the setup is complete. Mention they can edit `docs/agents/*.md` directly later — including `docs/agents/coding-standards.md`, whose `TBD` items can be filled in as conventions get decided. If the prototype-preferences file was created, mention the path recorded in `AGENTS.md` and that its `TBD` items can be filled in later; if it was skipped, mention they can run this skill again when the project starts building prototypes (the file is opt-in and won't be created until then). Re-running this skill reconciles the existing setup with the repo: it keeps prior choices unless the user changes them, fills gaps, and can switch the issue tracker, add prototype preferences, or migrate a legacy `.agents/prototype-preferences.md`.
