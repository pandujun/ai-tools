# HTML Report Format

The architectural review is rendered as a single HTML file in the OS temp directory. By default it uses Tailwind and Mermaid from CDNs; those assets require network access, so the report is not fully self-contained. Mermaid handles graph-shaped diagrams reliably; hand-built divs and inline SVG handle the more editorial visuals (mass diagrams, cross-sections). Mix the two: don't lean on Mermaid for everything, it'll start to look generic.

## Offline fallback

When the environment is offline, or the user wants an offline-safe report, use the fallback scaffold below instead of the CDN scaffold: a small inline stylesheet plus hand-built HTML/SVG diagrams, with no external scripts. Say in the report (or in your message) which mode was used. The diagram patterns below still apply; Mermaid blocks become hand-built SVG/div diagrams in offline mode.

## Scaffold (CDN mode, requires network)

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <title>Architecture review for {{repo name}}</title>
    <script src="https://cdn.tailwindcss.com"></script>
    <script type="module">
      import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs";
      mermaid.initialize({ startOnLoad: true, theme: "neutral" });
    </script>
    <style>
      /* small custom layer for things Tailwind doesn't cover cleanly:
         dashed seam lines, hand-drawn-feeling arrow heads, etc. */
      .seam { stroke-dasharray: 4 4; }
      .leak { stroke: #dc2626; }
      .deep { background: linear-gradient(135deg, #0f172a, #1e293b); }
    </style>
  </head>
  <body class="bg-stone-50 text-slate-900 font-sans">
    <main class="max-w-5xl mx-auto px-6 py-12 space-y-12">
      <header>...</header>
      <section id="candidates" class="space-y-10">...</section>
      <section id="top-recommendation">...</section>
    </main>
  </body>
</html>
```

## Scaffold (offline mode, no network)

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <title>Architecture review for {{repo name}}</title>
    <style>
      :root { --bg:#fafaf9; --ink:#0f172a; --muted:#64748b; --line:#e2e8f0; --leak:#dc2626; --warn:#b45309; --ok:#059669; }
      body { margin:0; background:var(--bg); color:var(--ink); font-family:system-ui,sans-serif; }
      main { max-width:64rem; margin:0 auto; padding:3rem 1.5rem; }
      .card { border:1px solid var(--line); border-radius:.5rem; background:#fff; padding:1rem; }
      .seam { stroke-dasharray:4 4; }
      .leak { stroke:var(--leak); }
      .deep { background:linear-gradient(135deg,#0f172a,#1e293b); color:#fff; }
    </style>
  </head>
  <body>
    <main>
      <header>...</header>
      <section id="candidates">...</section>
      <section id="top-recommendation">...</section>
    </main>
  </body>
</html>
```

## Header

Repo name, date, and a compact **scope block**: where the scope came from (user-named vs hot-spot inference, with the hot files), the paths covered, and what was skipped and why. If domain docs came from a convention or alternate source (e.g. `docs/agents/domain.md` pointing at `docs/plan/...`), say which sources were used; if the convention says the docs don't exist yet and to continue silently, leave it out rather than writing "no GLOSSARY/ADR found". Anything that affects how the report should be read belongs in the header, not the footer.

Then a compact legend: solid box = module, dashed line = seam, red arrow = leakage, thick dark box = deep module — and an entry for every badge label the report actually uses. No introduction paragraph. Straight into the candidates.

## Candidate card

The diagrams carry the weight. Prose is sparse, plain, and uses the glossary terms (from the `codebase-design` skill) without ceremony.

Each candidate is one `<article>`:

- **Title**: short, names the deepening (e.g. "Collapse the Order intake pipeline").
- **Badge row**: recommendation strength (`Strong` = emerald, `Worth exploring` = amber, `Speculative` = slate), plus a tag for the dependency category.
- **Files**: monospaced list, `font-mono text-sm` (CDN mode) or `font-family:monospace;font-size:.875rem` (offline mode).
- **Before / After diagram**: the centrepiece. Two columns, side by side. See patterns below.
- **Problem**: one sentence. What hurts.
- **Solution**: one sentence. What changes.
- **Deletion test**: one line — does deleting the module concentrate complexity, just move it, or delete cleanly?
- **Wins**: bullets, ≤6 words each, at most 6 bullets — write only the ones that survive verification; one or two is fine, and a qualifier that changes the claim ("with mocked Redis") stays even if the bullet runs long. e.g. "Tests hit one interface", "Pricing logic stops leaking", "Delete 4 shallow wrappers". Each bullet must be visible in the After diagram and true of the code after the change: no deleting names that are external contracts (job names, enum values, routes), no "absorbs dispatch" when a base class already dispatches, and no "no Spring / no mocks" when the moved code still calls a Redis client, mapper or HTTP client.
- **Behaviour-change callout** (if applicable): amber box when the candidate would unify drifted paths or change current behaviour — state what changes and what must be confirmed first.
- **ADR callout** (if applicable): one line in an amber-tinted box.

**Strength rubric** (same bar for every card): `Strong` = clear shallow module, clean seam, deletion test shows complexity concentrating, and a concrete testability win visible in the code; `Worth exploring` = friction is real but the seam or shape isn't settled, or the payoff is smaller; `Speculative` = plausible direction, weak evidence in this scan. Strengths are about the architecture, never about a side finding.

**Dependency category tags** — pick the one that describes what sits behind the seam, not the one that sounds best:

| Tag | Meaning |
| --- | --- |
| `in-process` | Pure logic or in-process collaborators; tests call the interface directly with no stand-in. Use only when no external system (DB, cache, queue, HTTP) is behind the seam. |
| `local-substitutable` | An external dependency has a local stand-in that faithfully reproduces the behaviour under test (in-memory DB, temp filesystem, fake clock). |
| `ports & adapters` | A real external boundary with at least two adapters (e.g. production client + test fake), so the seam is justified. |
| `mock` | No faithful local substitute; tests must mock the dependency. Say why a stand-in isn't available. |

If none of these clearly fits, omit the tag rather than defaulting every card to `in-process`. A card that touches Redis, a queue, or an HTTP client is not `in-process` unless you explain why the seam isolates that away — and if the moved code still calls a Spring-wrapped client or mapper, the tag is `mock` and the Wins must not claim "no Spring" or "pure unit test".

No paragraphs of explanation. If the diagram needs a paragraph to be understood, redraw the diagram.

## Side findings

Defects noticed during the scan that are **not** architectural candidates belong in their own short section, each marked **to verify** with file and line: a constant that contradicts an invariant, a branch that drifted from its duplicates, an obvious logic slip. One or two lines each, with a suggested next skill (`diagnosing-bugs`, `code-review`). They never appear in a candidate's Wins and never raise its strength; a refactor that happens to touch the same file is not claimed to fix them. If you downgrade a finding to an outdated comment, state that the guard holds on every path including its exception/`null` paths; otherwise keep it as "outdated comment + narrow-window risk" and name the window.

## Considered but excluded

Optional, 1–3 items: a hot area or shallow-looking module you looked at and passed on, with a one-line reason ("test-only adapter, not on a call path"). Makes the scope claim checkable.

## Diagram patterns

Pick the pattern that fits the candidate. Mix them. Don't make every diagram look the same. Variety is part of the point.

### Mermaid graph (the workhorse for dependencies / call flow)

Use a Mermaid `flowchart` or `graph` when the point is "X calls Y calls Z, and look at the mess." Wrap it in a Tailwind-styled card so it doesn't feel parachuted in. Style with classDef to colour leakage edges red and the deep module dark. Sequence diagrams work well for "before: 6 round-trips; after: 1." In offline mode, draw the same graph as hand-built boxes-and-arrows SVG.

```html
<div class="rounded-lg border border-slate-200 bg-white p-4">
  <pre class="mermaid">
    flowchart LR
      A[OrderHandler] --> B[OrderValidator]
      B --> C[OrderRepo]
      C -.leak.-> D[PricingClient]
      classDef leak stroke:#dc2626,stroke-width:2px;
      class C,D leak
  </pre>
</div>
```

### Hand-built boxes-and-arrows (when Mermaid's layout fights you)

Modules as `<div>`s with borders and labels. Arrows as inline SVG `<line>` or `<path>` elements positioned absolutely over a relative container. Reach for this when you want the "after" diagram to feel like one thick-bordered deep module with greyed-out internals, since Mermaid won't render that with the right weight. This pattern works in both CDN and offline mode.

### Cross-section (good for layered shallowness)

Stack horizontal bands (`h-12 border-l-4` in CDN mode; equivalent inline styles offline) to show layers a call passes through. Before: 6 thin layers each doing nothing. After: 1 thick band labelled with the consolidated responsibility.

### Mass diagram (good for "interface as wide as implementation")

Two rectangles per module: one for interface surface area, one for implementation. Before: interface rectangle is nearly as tall as the implementation rectangle (shallow). After: interface rectangle is short, implementation rectangle is tall (deep).

### Call-graph collapse

Before: a tree of function calls rendered as nested boxes. After: the same tree collapsed into one box, with the now-internal calls shown faded inside it.

## Style guidance

- Lean editorial, not corporate-dashboard. Generous whitespace. Serif optional for headings (`font-serif` works well with stone/slate).
- Colour sparingly: one accent (emerald or indigo) plus red for leakage and amber for warnings.
- Keep diagrams ~320px tall so before/after sits comfortably side by side without scrolling. Leave at least ~16px of padding between diagram text and the SVG `viewBox` edge so nothing clips or looks cramped on narrow screens.
- Use `text-xs uppercase tracking-wider` (or equivalent inline styles) for module labels inside diagrams, so they read as schematic, not as UI.
- In CDN mode the only scripts are the Tailwind CDN and the Mermaid ESM import; in offline mode there are no scripts at all. Either way the report is otherwise static: no app code, no interactivity beyond Mermaid's own rendering (CDN mode only).

## Self-check before writing

Read your own draft and verify:

- **Numbers and copy match the code**: counts of files, cases, branches, injections, call sites, Lua blocks, tests, and phrases like "add one class" match what's in the diagrams and prose; no "3 copies" in the diagram vs 4 in the text or "5 段 Lua" in prose vs 6 in the diagram. Every count was produced by enumerating occurrences with file:line and shape (switch case / field + constructor / handler / template method / method call); fields and constructor assignments are included; call-site counts of a named method come from a repo-wide symbol grep, not one file's subtotal; every set's list length equals its number; repo-wide counts state the search pattern and name the occurrences outside the card.
- **Seam closure**: every call site of every public method on the code being absorbed is listed; direct calls that bypass the main helper (`tryAcquire` beside `decide`) are covered by the interface or explicitly out of scope; every file in Files passes through the seam, and files that only touch a shared downstream dependency are labeled as affected-by, not as decision points.
- **Test claims are inventoried**: test classes were found by class and package across the whole test tree (including caller-named tests), each was opened, and the statement says what it tests and what it mocks; tests of the seam itself are not counted as "tests that mock the seam".
- **Line citations are exact**: each range was re-opened at both endpoints, covers exactly one named construct (no adjacent method such as `destroy()`, no cut-off last Lua block), uses the same boundary convention across files; enum values and constants cite their exact lines.
- **Second-source claims**: every load-bearing number, drift claim, risk or testability claim cites the second place that confirms it (full file, enum, call chain, protection path, `git log -S` / `git blame`); a claim backed only by the snippet where it was first noticed is marked "to verify" and kept out of Wins and the ranking.
- **Wins survive the After diagram**: no bullet deletes an external-contract name or a handler/entry the After diagram keeps as a stub; "absorbs dispatch" is not claimed when a base class already delegates; testability bullets match the dependency tag (`mock` when mocks remain) and none claim "no Spring" / "no Feign" when the moved code still calls those clients.
- **Side findings and drift claims are verified**: each constant was traced to its use sites (only a candidate filter, heartbeat/CAS holds safety — and the guard's own exception/`null` paths were read; a fail-open guard keeps the narrow-window risk, not "no live risk"); each "drifted" branch was checked with `git log -S` / `git blame` (present since introduction / contract-required → not drift, no behaviour-change callout).
- **Top recommendation matches verified Wins**: it names the candidate whose payoff is mechanically checkable and lowest risk, restates what stays after the change, and contains no claim demoted in this check.
- **Every badge and tag is defined** in the legend or the tag table, and no card defaults to `in-process` without justification.
- **Wins** are ≤6 bullets, each ≤6 words, and contain no side-finding claims ("fixes the timeout mismatch").
- **Diagrams** have safe margins on all four sides, no text extends past the `viewBox`, and labels fit their boxes.
- **Header** carries scope and domain-doc notes; the footer is not the only place a reader learns the report's limits.

## Top recommendation section

One larger card. Candidate name, one sentence on why, anchor link to its card. Add one line when the order matters: which other candidates share files with it or depend on it going first.

## Tone

Plain English, concise, but the architectural nouns and verbs come straight from the `codebase-design` skill. Concision is not an excuse to drift.

**Use exactly:** module, interface, implementation, depth, deep, shallow, seam, adapter, leverage, locality.

**Never substitute in architectural prose:** component, service, unit (for module) · API, signature (for interface) · boundary (for seam) · layer, wrapper (for module, when you mean module). Framework layer names (e.g. Java's `@Service`, `@Component`, `@Repository`, `@Controller` or Django views/serializers) are stereotypes, not architecture prose: keep them when naming real classes, and don't rename them just to satisfy this list; see the language module.

**Phrasings that fit the style:**

- "Order intake module is shallow: interface nearly matches the implementation."
- "Pricing leaks across the seam."
- "Deepen: one interface, one place to test."
- "Two adapters justify the seam: HTTP in prod, in-memory in tests."

**Wins bullets** name the gain in glossary terms: *"locality: bugs concentrate in one module"*, *"leverage: one interface, N call sites"*, *"interface shrinks; implementation absorbs the wrappers"*. Don't write *"easier to maintain"* or *"cleaner code"*, because those terms aren't in the glossary and don't earn their place.

No hedging, no throat-clearing, no "it's worth noting that…". If a sentence could be a bullet, make it a bullet. If a bullet could be cut, cut it. If a term isn't in the `codebase-design` glossary, reach for one that is before inventing a new one.

"No hedging" means no filler, not no conditions: a qualifier that changes the claim ("with mocked Redis", "to verify", "once the TTL is confirmed") is evidence, not hedging — keep it in the card and never trade it away for a shorter bullet or a stronger badge. A card may carry fewer than six Wins, and `Worth exploring` is a complete answer; nothing in the template is a quota to fill.
