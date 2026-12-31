---
name: deep-module-report
description: Scan a codebase for deepening opportunities, present them as a visual HTML report, then grill through whichever one you pick.
disable-model-invocation: true
metadata:
  version: 1.4.0
---

# Deep Module Report

Surface architectural friction and propose **deepening opportunities**: refactors that turn shallow modules into deep ones. The aim is testability and AI-navigability.

This command is _informed_ by the project's domain model and built on a shared design vocabulary:

- Load the `codebase-design` skill with the `skill` tool for the architecture vocabulary (**module**, **interface**, **depth**, **seam**, **adapter**, **leverage**, **locality**) and its principles (the deletion test, "the interface is the test surface", "one adapter = hypothetical seam, two = real"). Use these terms exactly in every suggestion, and in architectural prose don't drift into "component," "service," "API," or "boundary." (Framework layer names are a separate matter; see the language module below.)
- The project's domain glossary gives names to good seams; ADRs record decisions this command should not re-litigate. Find them in two steps **before scanning**:
  1. **Follow the project's own convention** — read `AGENTS.md` and `docs/agents/domain.md` (or the project's equivalent) first. If they name a glossary path, an ADR directory, or **alternate sources of domain concepts** (e.g. requirement/design docs under `docs/plan/...` when `GLOSSARY.md` and `docs/adr/` are not created yet), use those as the domain docs: read the ones covering the area you are scanning, and say in the report which sources you used.
  2. **Only if no convention exists**, fall back to `GLOSSARY.md` and `docs/adr/` when present.
  If the convention says the docs are not created yet and to continue without flagging it, follow that — do **not** announce "no GLOSSARY/ADR found" in the report or footer. If the convention names alternate docs, reading them is required, not optional.

## Language modules

Read only the module for the project's language before scanning — don't read both:

| Language | Detect by | Module |
| --- | --- | --- |
| Java | `pom.xml`, `build.gradle(.kts)`, `*.java` | [references/lang/java.md](references/lang/java.md) |
| Python | `pyproject.toml`, `requirements*.txt`, `setup.py`, `*.py` | [references/lang/python.md](references/lang/python.md) |

Each module lists that stack's framework-layer notes, shallow patterns to look for, module boundaries, and natural seams/tests. The process below is language-neutral.

## Process

### 1. Explore

**Scope and coverage: decide it and state it.** Deepening a module pays off by making future changes to it easier, so put extra weight on the parts of the codebase that have recently changed. Decide *where* to look before you look:

- If the user named a direction (a module, a subsystem, a pain point), take it, and skip the inference below.
- Otherwise, walk back a good stretch of the commit history (`git log --oneline`) to find the codebase's hot spots, the files and areas that keep coming up, and let those paths pull your attention first. If the changes are scattered with no clear hot spot, widen the net. List the hot files you used to pick the scope.
- **State the scope in the report header (and your reply)**: where the scope came from (user-named or hot-spot inference, with the hot files), which paths you covered, and which areas you skipped and why. On a large repo, narrow to a coherent area or say what you sampled — don't imply whole-repo coverage when you only looked at part of it. When a hot area has no candidate, one line saying it was checked and excluded is enough (see "considered but excluded").

Read the project's domain docs covering the area you're touching first, using the discovery steps at the top of this file.

Then walk the codebase with a fresh context window: if the host supports sub-agents, spawn one; otherwise do it sequentially in the current context and tell the user you're doing so. Don't follow rigid heuristics; explore organically and note where you experience friction:

- Where does understanding one concept require bouncing between many small modules?
- Where are modules **shallow**, with an interface nearly as complex as the implementation?
- Where have pure functions been extracted just for testability, but the real bugs hide in how they're called (no **locality**)?
- Where do tightly-coupled modules leak across their seams?
- Which parts of the codebase are untested, or hard to test through their current interface?

Apply the **deletion test** to anything you suspect is shallow: would deleting it concentrate complexity, or just move it? A "yes, concentrates" is the signal you want. Every candidate you keep must carry its one-line deletion-test result (concentrates / just moves / deletes cleanly).

**This is not a bug report.** Concrete defects you notice while scanning (a constant that contradicts an invariant, a branch that differs from its duplicates) are **side findings**: list them in a separate section marked "to verify", point to the file and line, and suggest routing them to `diagnosing-bugs` / `code-review`. They don't go into a candidate's Wins, don't raise a candidate's strength, and a refactor isn't claimed to fix them. Likewise, when a candidate proposes collapsing duplicate branches that have **drifted** into different behaviour, flag it explicitly in the card: *behaviour may change — confirm intent and current evidence before unifying*; don't present the drift as a straight cleanup.

Before you call something a defect or a drift, check it against the code, not against the comment or a diff glance:

- **Trace the value to its use sites — and the guard chain to its failure modes.** A constant whose comment claims an invariant may only be a candidate filter. If another mechanism (owner heartbeat, CAS, re-check) holds the actual safety, read that mechanism end to end, including what it does when its own dependency fails (empty `catch`, `null` fallback, expired key, timeout). Only write "outdated comment, no live risk" when the guard holds on every path; if a guard fails open into the harm (e.g. a Redis read error leaves `owner=null` and the CAS still flips a live task to failed), write "outdated comment + narrow-window risk", name the window, and keep the consequence.
- **Check history before saying "drifted."** Run `git log -S` / `git blame` on the differing branch: if it has been there since the construct was introduced and the return contract needs it, it is original behaviour, not drift — drop the drift claim and the behaviour-change callout. Reserve "drift" for divergence a later change introduced; if history is unavailable, write "possible drift — verify" instead of asserting it.

### 2. Present candidates as an HTML report

Write an HTML file to the OS temp directory so nothing lands in the repo. Resolve the temp dir from `$TMPDIR`, falling back to `/tmp` (or `%TEMP%` on Windows), and write to `<tmpdir>/architecture-review-<timestamp>.html` so each run gets a fresh file. If the host supports opening files, open it for the user; otherwise output the absolute path so they can open it themselves. Tell them the absolute path either way.

The report is a single HTML file. By default it uses **Tailwind via CDN** for layout and styling, and **Mermaid via CDN** for diagrams where a graph/flow/sequence reliably communicates the structure. Those CDN assets need network access, so the report is not fully self-contained: if the environment is offline (or the user wants an offline-safe artifact), fall back to a small inline stylesheet and hand-built HTML/SVG diagrams with no external scripts, and say which mode the report uses. Mix Mermaid with hand-crafted CSS/SVG visuals: use Mermaid when relationships are graph-shaped (call graphs, dependencies, sequences), and hand-built divs/SVG when you want something more editorial (mass diagrams, cross-sections, collapse animations). Each candidate gets a **before/after visualisation**. Be visual.

For each candidate, render a card with:

- **Files**: which files/modules are involved
- **Problem**: why the current architecture is causing friction
- **Solution**: plain English description of what would change
- **Deletion test**: one line — does removing it concentrate complexity or just move it?
- **Benefits**: explained in terms of locality and leverage, and how tests would improve
- **Before / After diagram**: side-by-side, custom-drawn, illustrating the shallowness and the deepening
- **Recommendation strength**: one of `Strong`, `Worth exploring`, `Speculative`, rendered as a badge
- **Behaviour-change risk** (when applicable): a callout when the candidate would unify drifted paths or otherwise change current behaviour — what changes, and what to confirm first

**Strength rubric**: use the same bar for every candidate — `Strong` = a clear shallow module with a clean seam, deletion test concentrates complexity, and a concrete testability win visible in the code you read; `Worth exploring` = the friction is real but the right seam or shape isn't obvious yet, or the payoff is smaller; `Speculative` = plausible direction without strong evidence in this scan. Don't hand out `Strong` on narrative alone.

**Wins are a quota-free list, not a pitch.** Write only the Wins that survive the gates below — one or two honest ones are better than six padded ones. A qualifier that changes the claim ("with mocked Redis", "once the TTL is confirmed") is part of the claim: keep it, and let the bullet run a little over six words rather than cutting it. If a card cannot show two verified Wins, demote its strength to `Worth exploring` or `Speculative` instead of rewording until it sounds `Strong`. The rubric sets the ceiling for a given card, not a badge you owe the reader.

**Verify before publishing.** Go back over every card before you rank anything or write the HTML. Fix or drop every claim that fails a gate; a claim that fails must not survive into the Top recommendation.

- **Count by enumerating occurrences.** For every "N copies / N cases / N lines / N call sites" number, list each occurrence with file:line and its actual shape — switch case, field plus constructor parameter/assignment, handler method, template method, method call — before writing the number. Count the lines the change actually removes or edits, fields and constructor assignments included, not just switch arms. When you count a named method or helper's call sites, grep that symbol repo-wide and account for every hit: never count only inside one file or the sites you already quoted, never let a per-file subtotal stand in for the total, and don't pass off the number of helper definitions as the number of call sites — both go in the list. When you say a lookup or rule appears N times, search the whole repo for that shape and state the full count and where the extra occurrences sit, even outside the card's files. Every set ("6 Lua blocks", "N tests", "N enum values") is backed by a list whose length equals the number you write. If a value set (enum, constant list) has values with no implementation, record that as a side finding.
- **Close the seam: account for every entry point into the code being absorbed.** Before writing "N decision points converge into one call" (or any consolidation claim), grep every public method of the class or module being absorbed and list every call site of each — including a direct call to a lower-level helper that bypasses the main helper (e.g. `gate.tryAcquire(...)` in one branch while the other branches call `gate.decide(...)`). The proposed interface either covers that entry point or the card says why it stays outside. Every file in the card's **Files** list must be a path the protocol actually passes through; a file that only calls a shared downstream dependency directly (e.g. `dispatcher.push(...)` with no gate) is not a decision point — put it in an "affected if the dependency changes" note, not in the judge → act evidence.
- **Test claims are an enumerated inventory, not an impression.** Before writing "all N tests mock X", "no test covers Y", or calling out test churn, find test classes by grepping the class and package name across the whole test tree (including tests named after callers), open each, and record what it covers and what it stubs/mocks. Separate tests that stub the seam to isolate a caller from tests of the seam itself (which stub the seam's own collaborators) — the latter do not count as "tests that mock the seam". Name every test class the statement covers.
- **Line citations are exact, single-construct, and re-opened.** Re-open every `file:line` range at both endpoints and confirm: the start line is the first line of the construct you named, the end line is its last line, and the range contains only that construct — no adjacent method swallowed (zombie cleanup ending before `destroy()`), no trailing block cut off (`6 段 Lua` range includes all six). The same kind of construct across files uses the same boundary convention (say whether the `switch`/method header is included). Enums and constants cite the exact lines of the values themselves.
- **Numbers and labels agree everywhere.** Derive each count once and reuse it in prose, diagram, Wins, callouts and Files. "5 段 Lua" in prose against "6 段" in the diagram, or "4 tests" in a callout against 5 in the test inventory, blocks publishing.
- **Wins must survive the After diagram.** A Win is what the code after the change still shows:
  - Don't claim deletion of names that are external contracts (scheduler job names, enum values, routes, RPC names) or that the After diagram keeps as stubs — say what remains ("14 handlers become 1-line stubs").
  - Before claiming "implementation absorbs dispatch / validation", check whether a base class or template method already does it (look for overrides in subclasses). If it already does, that Win is false — drop it.
  - Before any testability Win ("unit-testable without Spring", "no Feign", "pure unit test"), read the moved code's own collaborators: Spring-wrapped clients such as `RedisClient`, mappers, HTTP clients. If they stay inside the seam, the card's tag is `mock` and the Win says what still needs a stand-in, or is dropped. A dependency used only by a wrapper outside the moved code proves nothing either way.
- **Rank by verified payoff.** Pick the Top recommendation after these gates: the candidate with the most mechanically checkable payoff and least contract risk (byte-identical duplicates, no external contract change) beats the one with the grandest narrative. Recency chose where to look, not what wins: among byte-identical duplicates, rank the size and self-containedness of the protocol being consolidated (a whole lifecycle — script, TTL, renew/release — beats a four-line lookup), not which file the latest commit touched. If its Wins include anything you just demoted, fix the card or pick another. The Top recommendation says what stays after the change as well as what goes.
- **Second-source every load-bearing claim.** For each factual claim that decides a Win, a strength badge, a side finding or the ranking (a count, a "drifted" branch, a "no Spring" claim, a risk), point to the second place in the repo that confirms it — the full file, the enum, the call chain, the protection path, `git log -S`/`git blame`. A claim whose only evidence is the snippet where you first saw it is a pattern guess, not evidence: verify it or mark it "to verify" and keep it out of Wins and the ranking.

End the report with a **Top recommendation** section: which candidate you'd tackle first and why, plus which other candidates touch the same files or depend on it going first (e.g. both edit the same job class) so the order is explicit.

If you looked at a hot area and deliberately passed on it, add a short **Considered but excluded** list (1–3 items: area, why excluded). It makes the coverage claim checkable. Side findings are their own section as described under Explore.

**Use the project glossary's vocabulary for the domain, and the `codebase-design` skill's vocabulary for the architecture.** If the glossary defines "Order," talk about "the Order intake module," not "the FooBarHandler," and not "the Order service."

**ADR conflicts**: if a candidate contradicts an existing ADR, only surface it when the friction is real enough to warrant revisiting the ADR. Mark it clearly in the card (e.g. a warning callout: _"contradicts ADR-0007, but worth reopening because…"_). Don't list every theoretical refactor an ADR forbids.

See [HTML-REPORT.md](HTML-REPORT.md) for the full HTML scaffold, diagram patterns, and styling guidance.

Do NOT propose interfaces yet. After the file is written, ask the user: "Which of these would you like to explore?"

### 3. Grilling loop

Once the user picks a candidate, load the `grilling` and `domain-modeling` skills with the `skill` tool. Walk the decision tree with them: constraints, dependencies, the shape of the deepened module, what sits behind the seam, what tests survive.

Side effects happen inline as decisions crystallize:

- **Naming a deepened module after a concept not in the project glossary?** Add the term to the glossary (following the project's conventions; `GLOSSARY.md` by default). Create the file lazily if it doesn't exist.
- **Sharpening a fuzzy term during the conversation?** Update the glossary right there.
- **User rejects the candidate with a load-bearing reason?** Offer an ADR (in the project's ADR directory; `docs/adr/` by default), framed as: _"Want me to record this as an ADR so future architecture reviews don't re-suggest it?"_ Only offer when the reason would actually be needed by a future explorer to avoid re-suggesting the same thing; skip ephemeral reasons ("not worth it right now") and self-evident ones.
- **Want to explore alternative interfaces for the deepened module?** Load the `codebase-design` skill with the `skill` tool and use its design-it-twice pattern. If the host supports sub-agents, run its sub-agent passes in parallel; otherwise run them sequentially in the current context and tell the user.
