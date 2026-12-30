---
name: setup-project-skills
description: "Configure this repo for the engineering skills: set up its issue tracker, triage label vocabulary, domain doc layout, and project-level prototype preferences. Run once before first use of the other engineering skills."
disable-model-invocation: true
---

# Setup Project Skills

Scaffold the per-repo configuration that the engineering skills assume:

- **Issue tracker**: where issues live — whatever convention the project already uses (GitHub, GitLab.com or self-hosted GitLab, Codeup, Jira, local markdown, ...)
- **Triage labels**: the strings used for the five canonical triage roles
- **Domain docs**: where `GLOSSARY.md` and ADRs live, and the consumer rules for reading them
- **Prototype preferences**: project-level preferences for the `prototype` skill, stored in `.agents/prototype-preferences.md`

In DSH, project conventions live in `AGENTS.md`, and other skills are loaded with the `skill` tool. This skill assumes no Claude-only slash commands; see **Host adaptation** in step 4 for what to do when a host lacks a capability.

This is a prompt-driven skill, not a deterministic script. Explore, present what you found, confirm with the user, then write.

## Process

### 1. Explore

Look at the current repo to understand its starting state. Read whatever exists; don't assume:

- `git remote -v` and `.git/config`: which host is this repo on? GitHub, GitLab (gitlab.com or a self-hosted/enterprise host), Codeup, or something else? There may also be no remote at all.
- `AGENTS.md` at the repo root: does it exist? Is there already an `## Agent skills` section, or a context pointer to `.agents/prototype-preferences.md`?
- `docs/agents/issue-tracker.md`: if it exists, it records the project's tracker convention (and, for a local tracker, the configured issues directory) — read it before proposing anything.
- `GLOSSARY.md` and `GLOSSARY-MAP.md` at the repo root, and the legacy `CONTEXT.md` / `CONTEXT-MAP.md`. If a legacy file exists and is a glossary of domain terms (not, say, the agent context file `AGENTS.md` links to), offer to `git mv` it to its `GLOSSARY` name and rewrite those names in `docs/agents/domain.md`.
- `docs/adr/` and any per-module `docs/adr/` directories (for example `src/*/docs/adr/` or `<module>/docs/adr/` in a multi-module Maven/Gradle repo)
- `docs/agents/`: does this skill's prior output already exist?
- The local-markdown issues directory: `.scratch/` is the default, but the project may already use another directory recorded in `docs/agents/issue-tracker.md`
- `.agents/prototype-preferences.md`: do project-level prototype preferences already exist?
- Is the `triage` skill installed? (a `triage` skill folder alongside this one, or `triage` in your available skills.) This decides whether Section B runs at all.
- [Bounded contexts](https://martinfowler.com/bliki/BoundedContext.html), in the DDD sense. Almost every repo has just one.

### 2. Present findings and ask

Summarise what's present and what's missing. Then take the sections in order. One section, one answer, then the next.

Lead each section with the recommended answer so the user can accept it in a word. Give a one-line explainer only when the choice genuinely branches; skip the section entirely when exploration already settled it (Section B when `triage` isn't installed, Section C when there's only one bounded context, Section D when `.agents/prototype-preferences.md` already exists).

**Section A: Issue tracker.**

> Explainer: The "issue tracker" is where issues live for this repo. Skills like `to-tickets`, `triage`, and `to-spec` read from and write to it. They follow whatever convention `docs/agents/issue-tracker.md` records (a CLI such as `gh`/`glab`, an enterprise tracker's web/API workflow, or a local markdown directory). Pick the place you actually track work for this repo; don't migrate trackers just for these skills.

Default posture: follow the project's existing tracker convention. If `git remote -v` points at GitHub or GitLab (including a self-hosted/enterprise GitLab) and the project has no documented convention yet, propose that and ask how work is tracked there (CLI, API, or manual web steps). Otherwise (or if the user prefers), offer:

- **Project's existing tracker** (GitLab.com or self-hosted/enterprise GitLab, Codeup, Jira, an internal system, ...): ask the user to describe the workflow in one paragraph — which tool/CLI/API/web page creates, reads, comments on, labels and closes an issue, and how blocking is expressed. The skill records it as freeform prose in `docs/agents/issue-tracker.md`.
- **GitHub**: issues live in the repo's GitHub Issues (uses the `gh` CLI)
- **GitLab**: issues live in the repo's GitLab Issues, on `gitlab.com` or a self-hosted host (uses the [`glab`](https://gitlab.com/gitlab-org/cli) CLI, or the GitLab API when `glab` isn't available)
- **Local markdown**: issues live as files in a configurable local directory, `.scratch/<feature>/` by default (good for solo projects or repos without a remote)

Record the choice in `docs/agents/issue-tracker.md`; for a local markdown tracker, also record the issues directory there if it isn't `.scratch/`. The GitHub and GitLab templates carry a "PRs as a request surface" flag, defaulted **off**. Leave it off: a user who wants external PRs in the triage queue can flip the flag in the file later.

A GitHub or GitLab tracker needs a reachable repo. When the user picks one and no `git remote` points at that host, get the repo URL from them and wire it up (`git init` if needed, `git remote add origin <url>`) before going further. Done when `gh repo view` / `glab repo view` (or the host's API with the project's configured credentials) prints the project from inside this directory; if it can't, stop and tell the user what's missing. For enterprise/intranet hosts, confirm the host is reachable and credentials are already configured; don't print or store credentials.

**Section B: Triage label vocabulary.** Skip this section entirely if the `triage` skill isn't installed (exploration told you), since an uninstalled skill needs no labels.

If it is installed, ask exactly one question:

> Do you want to keep the default triage labels? (recommended: **yes**; or map them to the project's existing labels/statuses if the tracker already has a convention)

The defaults are the five canonical roles, each label string equal to its name: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. On **yes**, write them as-is. Only if the user says no, usually because their tracker already uses other names or cannot create labels (e.g. `bug:triage` for `needs-triage`, a Jira status, or a custom field on an enterprise tracker), collect the overrides so `triage` applies existing labels instead of creating duplicates. Unknown mappings stay `TBD` in `docs/agents/triage-labels.md`; don't guess.

**Section C: Domain docs.** Default to **single-context** (one `GLOSSARY.md` + `docs/adr/` at the repo root). This fits almost every repo; write it without asking.

Offer **multi-context** (a root `GLOSSARY-MAP.md` pointing to per-context `GLOSSARY.md` files) only when exploration found several bounded contexts. Then confirm which layout they want.

**Section D: Prototype preferences.** The `prototype` skill reads `<repo>/.agents/prototype-preferences.md` before building a prototype, so throwaway prototypes match the project's visual style, layout and interaction, content tone and tech stack. If `.agents/prototype-preferences.md` already exists, do not overwrite it — show the user that it will be kept as-is. Otherwise write it from [prototype-preferences.md](./prototype-preferences.md), filling only what the user confirms; write `TBD` for anything uncertain (don't guess).

### 3. Confirm and edit

Show the user a draft of:

- The `## Agent skills` block to add to `AGENTS.md` (see step 4 for selection rules)
- The contents of `docs/agents/issue-tracker.md`, `docs/agents/domain.md`, and `docs/agents/triage-labels.md` (the last only when `triage` is installed)
- The contents of `.agents/prototype-preferences.md` (or note that the existing file will be left untouched)

Let them edit before writing.

### 4. Write

**Pick the file to edit:**

- Edit `AGENTS.md` at the repo root. It is the project convention entry point in DSH (and other AGENTS.md-aware hosts).
- If `AGENTS.md` does not exist, create it. If only a Claude Code instruction file exists instead, don't treat it as the entry point: tell the user DSH reads `AGENTS.md` and ask whether to create `AGENTS.md` (optionally pointing at the existing file).

If an `## Agent skills` block already exists in `AGENTS.md`, update its contents in-place rather than appending a duplicate. Don't overwrite user edits to the surrounding sections.

The block:

```markdown
## Agent skills

### Issue tracker

[one-line summary of where issues are tracked]. See `docs/agents/issue-tracker.md`.

### Triage labels

[one-line summary of the label vocabulary]. See `docs/agents/triage-labels.md`.

### Domain docs

[one-line summary of layout: "single-context" or "multi-context"]. See `docs/agents/domain.md`.

### Prototype preferences

Project-level preferences for the `prototype` skill live in `.agents/prototype-preferences.md`.
```

On GitLab, end the `### Issue tracker` summary with: "Write merge request (MR) descriptions with the `pr` skill."

Include the `### Triage labels` sub-block, and write `docs/agents/triage-labels.md`, only when `triage` is installed and Section B ran. When it isn't, both are omitted.

The `### Prototype preferences` line is a context pointer only: don't copy the template's sections into `AGENTS.md`.

When Section B ran on GitHub or GitLab, create each configured label the tracker lacks (`gh label create` / `glab label create`). On other trackers, tell the user which labels/statuses to create or map; don't try to create them yourself unless the project's documented workflow supports it.

Then write the docs files using the seed templates in this skill folder as a starting point:

- [issue-tracker-github.md](./issue-tracker-github.md): GitHub issue tracker
- [issue-tracker-gitlab.md](./issue-tracker-gitlab.md): GitLab issue tracker (gitlab.com or self-hosted)
- [issue-tracker-local.md](./issue-tracker-local.md): local-markdown issue tracker (configurable directory)
- [triage-labels.md](./triage-labels.md): label mapping (only if `triage` is installed)
- [domain.md](./domain.md): domain doc consumer rules + layout
- [prototype-preferences.md](./prototype-preferences.md): copy to `<repo>/.agents/prototype-preferences.md`; never overwrite an existing file

For other trackers (Jira, Codeup, an internal system, ...), write `docs/agents/issue-tracker.md` from scratch using the user's description; record the project's existing convention rather than forcing a new one.

**Host adaptation and fallback.** This skill and the skills that read its output must work without Claude-only features:

- **Loading other skills**: use the `skill` tool (pass the skill name). If the host has no `skill` tool, tell the user which skill to load or point them at its `SKILL.md` (DSH installs skills under `~/.dsh/skills/<name>/SKILL.md`).
- **Context operations**: DSH has no `/clear`, `/compact`, or `/handoff` slash commands. Where a flow asks for them, tell the user to start a new session, compress the current context, or write a handoff summary; only use a host command if the host actually supports one.
- **No sub-agents**: if the host cannot spawn sub-agents, run the work sequentially in the current session and tell the user it was done in one session (no fanned-out parallel work).
- **Anything the host can't do**: say which capability is missing and what was skipped or done manually; don't pretend it ran.

### 5. Done

Tell the user the setup is complete. Mention they can edit `docs/agents/*.md` and `.agents/prototype-preferences.md` directly later; the prototype preferences file was created from the template or left untouched if it already existed, and its `TBD` items can be filled in as they become known. Re-running this skill is only necessary if they want to switch issue trackers or restart from scratch.
