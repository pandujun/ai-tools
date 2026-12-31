# Issue tracker: Local Markdown

Issues and specs for this repo live as markdown files in a configurable local directory. `docs/agents/issues/` is the default; if the project already uses another directory (for example `.scratch/` or `work/issues/`), record that directory in `docs/agents/issue-tracker.md` and use it wherever this file says `docs/agents/issues/`.

A `Detected at setup: ...` line under the title, when present, records evidence found while setting up this file — verify or correct it.

## Conventions

- One feature per directory: `docs/agents/issues/<feature-slug>/`
- The spec is `docs/agents/issues/<feature-slug>/spec.md`
- Implementation issues are one file per ticket at `docs/agents/issues/<feature-slug>/issues/<NN>-<slug>.md`, numbered from `01`, never a single combined tickets file
- Triage state is recorded as a `Status:` line near the top of each issue file (see `triage-labels.md` for the role strings)
- Comments and conversation history append to the bottom of the file under a `## Comments` heading

## When a skill says "publish to the issue tracker"

Create a new file under `docs/agents/issues/<feature-slug>/` (creating the directory if needed).

## When a skill says "fetch the relevant ticket"

Read the file at the referenced path. The user will normally pass the path or the issue number directly.

## Wayfinding operations

Used by the `wayfinder` skill when it is installed (not part of this repo's skill set; ignore this section if no `wayfinder` skill is available). The **map** is a file with one **child** file per ticket.

- **Map**: `docs/agents/issues/<effort>/map.md` (the Notes / Decisions-so-far / Fog body).
- **Child ticket**: `docs/agents/issues/<effort>/issues/NN-<slug>.md`, numbered from `01`, with the question in the body. A `Type:` line records the ticket type (`research`/`prototype`/`grilling`/`task`); a `Status:` line records `claimed`/`resolved`.
- **Blocking**: a `Blocked by: NN, NN` line near the top. A ticket is unblocked when every file it lists is `resolved`.
- **Frontier**: scan `docs/agents/issues/<effort>/issues/` for files that are open, unblocked, and unclaimed; first by number wins.
- **Claim**: set `Status: claimed` and save before any work.
- **Resolve**: append the answer under an `## Answer` heading, set `Status: resolved`, then add a context pointer (gist + link) under the `## Decisions so far` heading in `map.md`.
