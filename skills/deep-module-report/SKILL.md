---
name: deep-module-report
description: Scan a codebase for deepening opportunities, present them as a visual HTML report, then grill through whichever one you pick.
disable-model-invocation: true
metadata:
  version: 1.0.0
---

# Deep Module Report

Surface architectural friction and propose **deepening opportunities**: refactors that turn shallow modules into deep ones. The aim is testability and AI-navigability.

This command is _informed_ by the project's domain model and built on a shared design vocabulary:

- Load the `codebase-design` skill with the `skill` tool for the architecture vocabulary (**module**, **interface**, **depth**, **seam**, **adapter**, **leverage**, **locality**) and its principles (the deletion test, "the interface is the test surface", "one adapter = hypothetical seam, two = real"). Use these terms exactly in every suggestion, and in architectural prose don't drift into "component," "service," "API," or "boundary." (Java framework layer names are a separate matter; see "Java / Spring Boot notes" below.)
- The project's domain glossary gives names to good seams; ADRs record decisions this command should not re-litigate. If the project already has conventions for where these live (e.g. a glossary file and an ADR directory configured in `AGENTS.md` or `docs/agents/domain.md`), follow those; otherwise read `GLOSSARY.md` and `docs/adr/` when present.

## Process

### 1. Explore

**Scope before you scan: YAGNI.** Deepening a module pays off by making future changes to it easier, so put extra weight on the parts of the codebase that have recently changed. Decide *where* to look before you look:

- If the user named a direction (a module, a subsystem, a pain point), take it, and skip the inference below.
- Otherwise, walk back a good stretch of the commit history (`git log --oneline`) to find the codebase's hot spots, the files and areas that keep coming up, and let those paths pull your attention first. If the changes are scattered with no clear hot spot, widen the net.

Read the project's domain glossary and any ADRs in the area you're touching first (following the project's conventions; the defaults are `GLOSSARY.md` and `docs/adr/`).

Then walk the codebase with a fresh context window: if the host supports sub-agents, spawn one; otherwise do it sequentially in the current context and tell the user you're doing so. Don't follow rigid heuristics; explore organically and note where you experience friction:

- Where does understanding one concept require bouncing between many small modules?
- Where are modules **shallow**, with an interface nearly as complex as the implementation?
- Where have pure functions been extracted just for testability, but the real bugs hide in how they're called (no **locality**)?
- Where do tightly-coupled modules leak across their seams?
- Which parts of the codebase are untested, or hard to test through their current interface?

Apply the **deletion test** to anything you suspect is shallow: would deleting it concentrate complexity, or just move it? A "yes, concentrates" is the signal you want.

### 2. Present candidates as an HTML report

Write an HTML file to the OS temp directory so nothing lands in the repo. Resolve the temp dir from `$TMPDIR`, falling back to `/tmp` (or `%TEMP%` on Windows), and write to `<tmpdir>/architecture-review-<timestamp>.html` so each run gets a fresh file. If the host supports opening files, open it for the user; otherwise output the absolute path so they can open it themselves. Tell them the absolute path either way.

The report is a single HTML file. By default it uses **Tailwind via CDN** for layout and styling, and **Mermaid via CDN** for diagrams where a graph/flow/sequence reliably communicates the structure. Those CDN assets need network access, so the report is not fully self-contained: if the environment is offline (or the user wants an offline-safe artifact), fall back to a small inline stylesheet and hand-built HTML/SVG diagrams with no external scripts, and say which mode the report uses. Mix Mermaid with hand-crafted CSS/SVG visuals: use Mermaid when relationships are graph-shaped (call graphs, dependencies, sequences), and hand-built divs/SVG when you want something more editorial (mass diagrams, cross-sections, collapse animations). Each candidate gets a **before/after visualisation**. Be visual.

For each candidate, render a card with:

- **Files**: which files/modules are involved
- **Problem**: why the current architecture is causing friction
- **Solution**: plain English description of what would change
- **Benefits**: explained in terms of locality and leverage, and how tests would improve
- **Before / After diagram**: side-by-side, custom-drawn, illustrating the shallowness and the deepening
- **Recommendation strength**: one of `Strong`, `Worth exploring`, `Speculative`, rendered as a badge

End the report with a **Top recommendation** section: which candidate you'd tackle first and why.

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

## Java / Spring Boot notes

Deep module thinking applies to Java multi-module Maven/Gradle projects and Spring Boot applications, with a few adjustments:

- **Framework layer names are not the vocabulary being replaced.** `@Service`, `@Component`, `@Repository`, `@Controller`, `@RestController`, and `@Configuration` are Spring stereotypes and layer names. They do not conflict with the deep-module concept: a deep module can be a `@Service` with a small public interface hiding many collaborators. Keep those annotations and class names unless the refactor itself justifies changing them; don't rename `*Service`/`*Component` classes just to match the architecture prose.
- **Look for shallow Spring layers**: pass-through `@Service` classes that only delegate to a mapper/repository, controller-to-service DTO ping-pong, single-implementation interfaces that add no seam, and `common`/`util` modules that every module reaches into.
- **Multi-module boundaries**: check Maven/Gradle module dependencies, shared `api`/`common` modules, and Spring Boot starters; a deep module often cuts across several shallow modules or collapses an internal module into one package.
- **Seams and tests**: `@Transactional` boundaries, Spring events, and `@SpringBootTest` vs slice tests (`@WebMvcTest`, `@DataJpaTest`) are natural seams. Prefer testing through a module's public interface rather than mocking every internal collaborator.
