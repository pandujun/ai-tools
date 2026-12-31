---
name: setup-project-skills
description: "Configure this repo for the engineering skills: set up its issue tracker, triage label vocabulary, domain doc layout, project coding standards, and (when the project builds prototypes) project-level prototype preferences. Run before first use; safe to re-run to update an existing setup without losing prior choices."
disable-model-invocation: true
metadata:
  version: 1.3.0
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

- `git remote -v` and `.git/config`: which host is this repo on? GitHub, GitLab (gitlab.com or a self-hosted/enterprise host), Codeup, or something else? There may also be no remote at all. Note the remote host and repo slug — they are detected facts for `docs/agents/issue-tracker.md`.
- `AGENTS.md` at the repo root: does it exist? Is there already an `## Agent skills` section (or a localized equivalent, e.g. `## Skill 配置`), or a pointer to the prototype-preferences file? If a pointer exists, record the path it names — that path is authoritative for this repo.
- `docs/agents/issue-tracker.md`: if it exists, it records the project's tracker convention (and, for a local tracker, the configured issues directory) — read it before proposing anything.
- **Existing local issue trees**, even when `docs/agents/issue-tracker.md` does not exist: look for markdown issue directories outside `docs/agents/` (for example `docs/issues/`, `work/issues/`, `.scratch/`) that contain `<feature>/spec.md` or `issues/<NN>-<slug>.md` files. If found, that directory is the project's existing convention and replaces the default `docs/agents/issues/` in Section A. While there, collect every `Status:` value used in those issue files — that is the status vocabulary already in use for Section B.
- `GLOSSARY.md` and `GLOSSARY-MAP.md` at the repo root, and the legacy `CONTEXT.md` / `CONTEXT-MAP.md`. If a legacy file exists and is a glossary of domain terms (not, say, the agent context file `AGENTS.md` links to), offer to `git mv` it to its `GLOSSARY` name and rewrite those names in `docs/agents/domain.md`.
- `docs/adr/` and any per-module/per-package `docs/adr/` directories (for example `src/*/docs/adr/`, `<module>/docs/adr/` in a multi-module Maven/Gradle repo, or `<package>/docs/adr/` in a Python monorepo). Record which of these files/directories exist (and how many ADRs) — Section C writes those detected paths and module roots into the generated files.
- **Existing label vocabulary**: when the tracker is GitHub or GitLab and the CLI is available and authenticated, list labels read-only (`gh label list --json name --limit 200` / `glab label list`); for other trackers, peek at the repo's label/status config files if it has any (`.github/labels.yml`, `.github/labeler.yml`, ...). Never create or edit labels during exploration — just record what already exists for Section B.
- `docs/agents/`: does this skill's prior output already exist? In particular `docs/agents/coding-standards.md`: read it so a re-run can preserve the conventions already recorded instead of regenerating from the template.
- The local-markdown issues directory: `docs/agents/issues/` is the default, but the project may already use another directory recorded in `docs/agents/issue-tracker.md` (for example an older repo still using `.scratch/`)
- Prototype preferences: read the file `AGENTS.md` points to if any, else `docs/agents/prototype-preferences.md`, else the legacy `.agents/prototype-preferences.md`, and record their contents. If the legacy file is the only one, mark that it should be migrated. If the repo has its own location convention, note it so Section E can offer it. If none exists, that is normal: the file is optional and Section E asks whether the project needs it.
- **First run or re-run?** If any of this skill's prior output exists (`docs/agents/issue-tracker.md`, `docs/agents/domain.md`, `docs/agents/triage-labels.md`, `docs/agents/coding-standards.md`, prototype preferences, or an agent-skills block in `AGENTS.md`), treat this as a **re-run**: load the existing configuration as the baseline, keep every prior answer unless the user changes it, and only fill gaps or apply requested changes. Existing files stay byte-identical unless their content actually changes: on a re-run, don't add or rewrite `Detected at setup:` lines when the facts they record are unchanged. Only when none of these exist is it a **first run**.
- Is the `triage` skill installed? (a `triage` skill folder alongside this one, or `triage` in your available skills.) This is optional: the triage label table is still needed because `to-spec` / `to-tickets` apply `ready-for-agent`.
- [Bounded contexts](https://martinfowler.com/bliki/BoundedContext.html), in the DDD sense. Almost every repo has just one.

### 2. Present findings and ask

Summarise what's present and what's missing. Then take the sections in order. One section, one answer, then the next.

Lead each section with the recommended answer so the user can accept it in a word. Give a one-line explainer only when the choice genuinely branches; skip the section entirely when exploration already settled it (Section C when there's only one bounded context; Section E on a re-run when no preferences file exists and the user did not ask for prototypes). Generic defaults (issue tracker from the repo, triage labels, domain docs, coding standards) are written without extra confirmation gates — the user should not have to approve boilerplate one item at a time. Only Section E, which decides whether an optional file gets created at all, asks its own yes/no question. On a re-run, lead with the existing value as the recommendation and only ask about things that are missing, inconsistent, or that the user asked to change; never re-ask settled questions just to reconfirm them.

**Template structure mismatch (check before touching any existing file).** Compare the section structure of each existing `docs/agents/*.md` file and the prototype-preferences file with its seed template. A file that merely lacks a few sections, has extra sections, or uses localized headings is fine — keep it, fill missing sections from the template, preserve everything else. But when the structure is completely incompatible (freeform prose with none of the template's section headings, sections renamed beyond recognition, or an unrelated layout), don't merge template content into it silently. Ask one question with two options:

- **Keep as-is** — don't modify the file; only write the files that are missing, and leave the `AGENTS.md` pointer as it is.
- **Restructure to the template** — write the template layout, and fill every item the original content clearly speaks to: map passages from the original onto the matching template entries (e.g. naming rules → `Naming and code style`, review or pre-commit test steps → `Testing` → `Gates`, banned practices → `Anti-patterns`), tagging each filled value with `(restructured from original file)`. Leave items the original says nothing about as `TBD` (detected facts still go in with their evidence as usual); never invent a rule the original doesn't state. Then append the original file content verbatim at the end under a `## Original content (preserved)` heading so nothing from the original is lost.

Recommend restructuring, since the consuming skills expect the template's section headings; suggest keeping as-is only when the user says the existing layout is intentional. Show the diff before writing. Once the user has chosen for a file, remember that choice: on a re-run, apply the recorded structure without asking again unless the file's structure changed.

**Section A: Issue tracker.**

> Explainer: The "issue tracker" is where issues live for this repo. Skills like `to-tickets`, `triage`, and `to-spec` read from and write to it. They follow whatever convention `docs/agents/issue-tracker.md` records (a CLI such as `gh`/`glab`, an enterprise tracker's web/API workflow, or a local markdown directory). Pick the place you actually track work for this repo; don't migrate trackers just for these skills.

Default posture: follow the project's existing tracker convention. If `git remote -v` points at GitHub or GitLab (including a self-hosted/enterprise GitLab) and the project has no documented convention yet, propose that and ask how work is tracked there (CLI, API, or manual web steps). Otherwise (or if the user prefers), offer:

- **Project's existing tracker** (GitLab.com or self-hosted/enterprise GitLab, Codeup, Jira, an internal system, ...): ask the user to describe the workflow in one paragraph — which tool/CLI/API/web page creates, reads, comments on, labels and closes an issue, and how blocking is expressed. The skill records it as freeform prose in `docs/agents/issue-tracker.md`.
- **GitHub**: issues live in the repo's GitHub Issues (uses the `gh` CLI)
- **GitLab**: issues live in the repo's GitLab Issues, on `gitlab.com` or a self-hosted host (uses the [`glab`](https://gitlab.com/gitlab-org/cli) CLI, or the GitLab API when `glab` isn't available)
- **Local markdown**: issues live as files in a configurable local directory, `docs/agents/issues/<feature>/` by default (good for solo projects or repos without a remote)

Record the choice in `docs/agents/issue-tracker.md`; for a local markdown tracker, also record the issues directory there if it isn't `docs/agents/issues/`. The GitHub and GitLab templates carry a "PRs as a request surface" flag, defaulted **off**. Leave it off: a user who wants external PRs in the triage queue can flip the flag in the file later.

**Detected facts go into the file too.** When exploration found an existing issue tree (spec/ticket files under `docs/issues/`, `work/issues/`, `.scratch/`, ...), use that directory as the detected default instead of `docs/agents/issues/` and substitute it for every `docs/agents/issues` path in the local template, so the written file matches where issues actually live. Put one short `Detected at setup: ...` line under the title of `docs/agents/issue-tracker.md`, for example `Detected at setup: existing local issue tree at docs/issues/ (spec.md + issues/NN-*.md); git remote: none.` or, for a hosted tracker, `Detected at setup: git remote github.com/acme/app; gh CLI available.` This line is the evidence marker for values that came from exploration rather than from a choice; keep it updated on re-runs when the facts change.

A GitHub or GitLab tracker needs a reachable repo. When the user picks one and no `git remote` points at that host, get the repo URL from them and wire it up (`git init` if needed, `git remote add origin <url>`) before going further. Done when `gh repo view` / `glab repo view` (or the host's API with the project's configured credentials) prints the project from inside this directory; if it can't, stop and tell the user what's missing. For enterprise/intranet hosts, confirm the host is reachable and credentials are already configured; don't print or store credentials.

**Section B: Triage label vocabulary.** Always run this section: `to-spec` and `to-tickets` apply the `ready-for-agent` label, and an installed `triage` skill uses all five roles.

Ask exactly one question:

> Do you want to keep the default triage labels? (recommended: **yes**; or map them to the project's existing labels/statuses if the tracker already has a convention)

The defaults are the five canonical roles, each label string equal to its name: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. On **yes**, write them as-is. Only if the user says no, usually because their tracker already uses other names or cannot create labels (e.g. `bug:triage` for `needs-triage`, a Jira status, or a custom field on an enterprise tracker), collect the overrides so `triage` applies existing labels instead of creating duplicates. Unknown mappings stay `TBD` in `docs/agents/triage-labels.md`; don't guess.

**Use detected labels in the question.** Before asking, bring in what exploration found: labels from `gh label list` / `glab label list`, `Status:` values in existing local issue files, or label config files in the repo. Show it as evidence in the question itself — e.g. "existing issue files already use `needs-triage` and `ready-for-agent` as `Status:` values (detected from `docs/issues/`); keep the five default labels? (recommended: yes)". When the existing vocabulary is just the defaults, recommend keeping them. When the tracker already uses different names, propose a mapping as a **suggestion** for the user to confirm; never silently remap, and leave any role you cannot map confidently as `TBD`. When writing `docs/agents/triage-labels.md`, if detection found existing labels or statuses, add one line under the table: `Detected existing labels/statuses: \`needs-triage\`, \`ready-for-agent\` (detected from issue files under docs/issues/).` Keep the table itself as the vocabulary skills should use.

**Section C: Domain docs.** Default to **single-context** (one `GLOSSARY.md` + `docs/adr/` at the repo root). This fits almost every repo; write it without asking.

Offer **multi-context** (a root `GLOSSARY-MAP.md` pointing to per-context `GLOSSARY.md` files) only when exploration found several bounded contexts. Then confirm which layout they want.

**Record the detected paths.** The layout choice is a decision; which files actually exist is a fact. Put one `Detected at setup: ...` line under the title of `docs/agents/domain.md` listing what exploration saw — e.g. `Detected at setup: single-context; GLOSSARY.md exists; docs/adr/ has 3 ADRs; no per-module ADR directories.` (or `GLOSSARY-MAP.md exists; contexts: modules/ordering, modules/billing; per-module ADRs under modules/*/docs/adr/`). In multi-context repos, replace the generic `<module-root>` in the template's file tree with the detected module root(s) (e.g. `modules/`), and in the AGENTS.md summary line use the detected paths, e.g. `single-context (`GLOSSARY.md`, `docs/adr/`)` or `multi-context (`GLOSSARY-MAP.md` → 3 contexts)`. The file's consumer rules stay as written; only the repo-specific paths are filled in.

**Section D: Coding standards.** Default to creating `docs/agents/coding-standards.md` for every repo — write it without asking. It is the file agents read before writing code so new code follows this project's own conventions (language/stack, structure, naming, error handling, testing, anti-patterns) instead of drifting toward generic defaults; for a brand-new project it is the user's first place to record how they want code written.

- **Detect the facts before writing (first run and re-run).** Read the repo's manifests and layout first — `pom.xml` / `build.gradle*` / `package.json` / `pyproject.toml` / `go.mod`, the top-level directory tree, existing test directories, CI config, `README` — and fill the fact-shaped entries from what you actually find:
  - `Language and stack` — language, framework, build tool, runtime version
  - `Project structure and layering` — keep the three item labels (`Top-level directories`, `Responsibilities`, `Dependency direction`) and fill each from the layout: the top-level directories, what each one is for, and which way dependencies point (e.g. controller → service → repository)
  - `Testing` → `How to run` (only when the manifest, CI config or README makes the command unambiguous) and `Where tests live`
  - `Dependencies and tooling` — package manager, linter/formatter, build and test scripts
  - Detect the tooling the stack actually configures: Java repos — Maven wrapper (`mvnw`/`gradlew`), JUnit/Testcontainers, Checkstyle/SpotBugs/ArchUnit, Spring Boot version; Python repos — the runner/lock file (`uv.lock`, `poetry.lock`, `requirements*.txt`), `pytest` config, `ruff`/`flake8`/`black`, `mypy`/`pyright`; Node repos — package manager and scripts. Record only what the manifests/config files actually configure.
  Append the evidence after each detected value, for example `Java 21 + Spring Boot 3 (detected from pom.xml)`, `Python 3.12 + FastAPI + pytest + ruff (detected from pyproject.toml)`, or `src/main/java (detected from directory layout)`. If nothing in the repo supports an entry, write `TBD` — never guess a stack.
- **Preferences stay `TBD`.** `Naming and code style`, `Error handling and logging`, `Test layers and seams`, `Test data and fixtures`, `Gates`, `Anti-patterns` are judgement calls: don't turn "the existing code happens to do X" into a project rule. Fill a preference entry only when the user states it (if they ask you to suggest values, mark them as suggestions). Don't ask a separate question for this section; it is part of the default scaffold.
- **First run (no `docs/agents/coding-standards.md` yet):** write it from [coding-standards.md](./coding-standards.md) using the detected facts above; everything neither detected nor stated stays `TBD`.
- The `Testing` section is a fixed checklist — `How to run`, `Where tests live`, `Test layers and seams`, `Test data and fixtures`, `Gates` — one `TBD` line each. Keep all five item labels; don't collapse them back into a single `TBD` line. Testing conventions belong in this file: don't create a separate testing doc unless the user asks for one or the project's test setup outgrows a single section (multi-module matrices, CI-only setup steps).
- **Fill the Metadata block when writing:** set `Last updated` to the date the file is written (`YYYY-MM-DD`); leave `Owner` as `TBD` unless the user states who owns it (don't infer ownership from `git config`). On a re-run, bump `Last updated` only when the file actually changes.
- **Re-run (file exists):** treat its current values as authoritative. Preserve every section the user does not explicitly ask to change. Run detection again only for entries that are still exactly `TBD` — never overwrite a value the owner edited, detected or not — and fill fields the user supplies in this session. Show the diff before writing.
- Only skip the file if the user explicitly says they don't want a coding-standards file in this repo.

**Section E: Prototype preferences (optional).** The `prototype` skill reads the preferences file named by `AGENTS.md` before building a prototype, so throwaway prototypes match the project's visual style, layout and interaction, content tone and tech stack. Many projects never build prototypes, so this file is opt-in.

- **First run, no preferences file exists anywhere:** ask one yes/no question — 「这个项目会做原型吗？会的话我创建 `docs/agents/prototype-preferences.md` 并在 `AGENTS.md` 里记下指针；不做就跳过（推荐默认：不需要就不创建）。」 If the user says no (or doesn't want it now), do **not** create the file, do **not** write a `### Prototype preferences` pointer into `AGENTS.md`, and do not create a `.agents/` directory placeholder. They can run this skill again later when prototypes come up.
- **User says yes (or the repo already has a preferences file / `AGENTS.md` pointer):** settle **where** it lives: if `AGENTS.md` or the repo already points to a preferences file, keep that path; otherwise propose `docs/agents/prototype-preferences.md` as the default and ask the user if they prefer another location. Record the chosen path in `AGENTS.md` — the `prototype` skill follows that pointer, so the location is a project decision, not a fixed path.
  - **First time creating it:** write the chosen file from [prototype-preferences.md](./prototype-preferences.md), filling only what the user confirms; write `TBD` for anything uncertain (don't guess). Two kinds of entries can be detected instead of asked: `Tech stack` — when the repo has an unambiguous stack (manifest dependencies, a frontend framework/UI library, a design-token or theme config), write it with the evidence suffix, e.g. `React 18 + Vite + Tailwind (detected from package.json)`, unless the user stated a different preference; and Metadata → `Last updated` (the write date, `YYYY-MM-DD`), with `Owner` left `TBD` unless stated. `Visual style`, `Layout and interaction`, `Content tone`, and `Anti-examples` stay `TBD` unless the user states them — don't infer taste from existing code.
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

[one-line summary of where issues are tracked]. Read `docs/agents/issue-tracker.md` before creating or updating issues.

### Triage labels

[one-line summary of the label vocabulary]. Read `docs/agents/triage-labels.md` before labelling or triaging issues.

### Domain docs

[one-line summary of layout: "single-context" or "multi-context"]. Read `docs/agents/domain.md` before reading or writing domain docs (glossary, ADRs).

### Coding standards

[one-line summary of what the file records, e.g. "project coding conventions: stack, structure, naming, error handling, testing"]. Read `docs/agents/coding-standards.md` before writing or changing code, and follow its conventions.

### Prototype preferences

Project-level preferences for the `prototype` skill. Read `<path chosen in Section E>` before building a prototype.
```

Replace `<path chosen in Section E>` with the actual path the user agreed to (default: `docs/agents/prototype-preferences.md`).

**Phrase every pointer as an instruction, not a signpost.** Start the sentence with `Read <path> before ...` (with the real path in backticks, e.g. "Read `docs/agents/coding-standards.md` before writing or changing code"), or the repo language's equivalent (e.g. 「写或改代码前先读 `docs/agents/coding-standards.md`，并按其约定执行」). `AGENTS.md` is auto-loaded, but the files it points to are not; an imperative sentence gets a model to open them even when no engineering skill is loaded, while a bare "See ..." is easy to skip. The block still only points at the files — never copy their content into `AGENTS.md`.

Omit the `### Prototype preferences` sub-block entirely when Section E did not create or find a preferences file (the user said the project doesn't build prototypes, or declined). The `prototype` skill follows that pointer, so a pointer to a non-existent file would mislead it. The `### Coding standards` sub-block is part of the default scaffold and always present, even when the file's sections are still `TBD`.

Keep the language and heading style the repo's `AGENTS.md` already uses: if it is written in Chinese (for example `## Skill 配置` with Chinese subheadings), write the block in Chinese with Chinese imperative pointers (e.g. 「读 `docs/agents/coding-standards.md`，写代码前先按其约定执行」) and keep the same pointer paths. The pointers to `docs/agents/*.md` are what other skills rely on; exact heading wording is not.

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

