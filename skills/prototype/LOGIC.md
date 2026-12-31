# Logic Prototype

Drive a state model through real cases and watch it change. Use this when the question is about **business logic, state transitions, or data shape**: the kind of thing that looks reasonable on paper but only feels wrong once you push it through real cases. The default quick artifact is a single, self-contained HTML file (a **shareable demo**) with buttons; a JVM/backend question uses the Java path below instead. Do not force every logic prototype into HTML/JS.

Because it's one file with nothing to install, you can hand it to a non-developer (a designer, a PM, a domain expert) and let them feel the model for themselves. So it speaks their language, not the code's.

## When this is the right shape

- "I'm not sure if this state machine handles the edge case where X then Y."
- "Does this data model actually let me represent the case where..."
- "I want to feel out what the API should look like before writing it."
- Anything where someone wants to **press buttons and watch state change**.
- "Does this Java calculation round/scale correctly, or does this transaction roll back at the right boundary?"

If the question is "what should this look like," this is the wrong branch. Use [UI.md](UI.md).

## Semantics HTML/JS cannot confirm

An HTML/JS demo is excellent for exploring states, transitions, and plain data shapes. It cannot faithfully reproduce Java-specific behavior, so do not use a JS imitation to conclude these questions:

- `BigDecimal` scale and rounding (`setScale`, `RoundingMode`), arithmetic precision, and numeric serialization.
- JVM/date-time timezone behavior, including zone defaults, DST transitions, and conversion at boundaries.
- Spring transaction boundaries, proxy self-invocation, propagation, and rollback rules.
- Logical deletion through the project's persistence framework (for example MyBatis-Plus `@TableLogic` query rewriting and how deleted rows interact with uniqueness or joins).

Confirm these with a Java prototype or targeted tests against the real Java code and configuration. Prefer the actual project types and framework configuration; H2 or another substitute is enough only when its differences do not affect the question. This is the one case where verification code earns its place: tests against the real module or a Java prototype validate the conclusion, while the disposable shell itself still needs no test suite.

## Process

### 1. State the question and read preferences

Find and read the project's prototype preferences first (resolved as described in [SKILL.md](SKILL.md): the file `AGENTS.md` points to, otherwise `docs/agents/prototype-preferences.md`, otherwise legacy `.agents/prototype-preferences.md`) and apply its visual style, layout/interaction, content tone, tech stack, and anti-examples. If none exists, use global preferences or defaults; do not create it for a one-off prototype. Do not write one-off requirements back. Stable preference changes need user confirmation.

Before writing code, write down what state model and what question you're prototyping. One paragraph, at the top of the demo (in a visible intro, not just a comment; for a console demo, print it on startup). A logic prototype that answers the wrong question is pure waste, so make the question explicit so it can be checked later, whether the user is watching now or returning to it AFK.

### 2. Isolate the logic in a portable module

Put the actual logic (the bit that's answering the question) in a small, pure module that could be lifted out and dropped into the real codebase later. In the HTML demo it lives in one `<script>` block; in Java it is a plain class or package with no Spring or persistence dependency when the question does not require them. The page, console runner, or framework shell around it is disposable; the logic isn't.

The right shape depends on the question:

- **A pure reducer**: `(state, action) => state`. Good when actions are discrete events and state is a single value.
- **A state machine**: explicit states and transitions. Good when "which actions are even legal right now" is part of the question.
- **A small set of pure functions** over a plain data type. Good when there's no implicit current state, just transformations.
- **A class or module with a clear method surface** when the logic genuinely owns ongoing internal state.

Pick whichever shape best fits the question being asked, *not* whichever is easiest to wire to a page. Keep it pure and free of presentation concerns: no DOM, no `document`, no button handlers, and no controller/HTTP wiring inside it. The HTML page, Java `main`, or Spring Boot controller calls into it; nothing flows the other direction. This is what makes the prototype useful past its own lifetime: once the question's answered, the validated reducer / machine / function set/class lifts into the real module on its own.

### 3A. Shareable HTML path (default for a plain state demo)

One file, plain HTML/CSS/JS: no framework, no bundler, no server, everything inline so it opens by double-click and survives being emailed around. Anyone should be able to run it by opening it.

Write it for a non-developer. Every label is in **domain language**, not code: buttons and state read like the business, not the reducer. Explain in plain words what's happening.

Lay it out with a clean hierarchy, top to bottom:

1. **Title and one-line explanation** of what this demo lets you explore (the question from step 1).
2. **Current state**: the full relevant state, rendered as a readable panel (labelled fields, not a raw JSON dump), re-rendered after every click so the change is visible. Where it helps a non-developer follow, call out what just changed.
3. **Free-play buttons**: one button per action, always available, so anyone can poke at the model in any order. Each click dispatches its action and re-renders the state.
4. **Guided walkthroughs**: a set of **scenarios**, one per tab. Each tab holds a short plain-language description of the scenario (the situation it sets up and what to watch for) and underneath it, the ordered **buttons to press** for that scenario. Each step is a real button: clicking it performs that action and moves to the next step. Starting a walkthrough resets to a known initial state so the scenario runs the same way every time.

Choose scenarios that demonstrate the awkward cases, the ones hard to reason about on paper: the happy path, a tricky edge case, an attempt at something that should be illegal.

Keep it beautiful but restrained: clean typography, generous spacing, one accent colour. No animations, no gimmicks: nothing that competes with the state and the buttons.

### 3B. Java backend path

Use this path when the project preferences point to Java, the prototype belongs in a Java backend, or the question depends on the Java semantics listed above. Keep the smallest spike that can answer the question:

- **Pure Java `main` state machine** when you only need deterministic transitions, calculations, or an API shape. Put the core in a focused class/module near the real code (or an isolated, clearly named prototype directory when it should not sit inside a production module). Make actions explicit, print the visible state after each transition, and inject clock/zone/input where the answer depends on them. No framework or database. Run from an IDEA run configuration if the host supports it, or via the project's Java tooling.
- **Minimal Spring Boot app + H2 in-memory database** when the question genuinely needs HTTP/controllers, dependency injection, serialization, persistence mapping, or transaction wiring. Use only the dependencies and configuration needed for the question, keep data in memory, and make the current state observable on a page, endpoint response, or console log after each action. If database-dialect behavior is part of the question, use a disposable Testcontainers instance (or equivalent isolated test database); H2 is not evidence for every production DB behavior. Never write to shared dev or production databases.

Start a Spring Boot prototype with the project's Maven `spring-boot:run` or Gradle `bootRun` (using its wrapper if present), or an IDEA run configuration when the host supports it. State the exact command or configuration and URL in the hand-off.

Both Java variants remain one-off: no persistent state after the run, no framework polish, and no test suite on the prototype. The part worth keeping is the validated logic or the evidence about real Java behavior; absorb that conclusion into the real module/tests and treat the wiring as disposable.

### 4. Hand it over

Give the user the artifact path and how to run it. For HTML, send the file or open it; for Java, provide the main class and command/run configuration or the Spring Boot URL and actions to try. They'll work through the walkthroughs and free-play whenever they get to it; the interesting moments are when they say "wait, that shouldn't be possible" or "huh, I assumed X would be different"; those are the bugs in the _idea_, which is the whole point. If they want new actions or a new scenario, add them. Prototypes evolve.

### 5. Capture the answer and the prototype

Once the prototype has answered its question, record the answer (the verdict and the question it settled) in the normal work record. Fold the validated reducer / machine / function set/class into the real module; that is the decision absorbed. Then follow the [SKILL](SKILL.md) capture and cleanup rules: by default leave the prototype uncommitted in the workspace and report its path; commits require explicit user agreement and verdict/pointer records remain optional. Retain the HTML shell or Java spike files unless the user confirms cleanup; if you do commit with consent, keep them on the agreed temporary branch or isolated workspace.

## Anti-patterns

- **Don't add tests to the disposable prototype.** If trustworthy behavior needs tests, put focused tests on the real module or use a Java verification spike; don't grow a test suite around the throwaway shell.
- **Don't wire it to shared data.** Use in-memory state unless the question is specifically about persistence; even then use an isolated disposable store, never shared dev or production.
- **Don't generalise.** No "what if we wanted to support X later." The prototype answers one question.
- **Don't blur logic and presentation together.** If the core references the DOM, button handlers, or Spring HTTP types, it's no longer liftable. Keep the page or runner as a thin shell over a pure module.
- **Don't force the wrong stack.** For a plain state question that needs no server, a single HTML file stays easiest to share; a framework or bundler defeats that. For a Java backend question, however, reach for the smallest Java path instead of translating JVM semantics into JS.
- **Don't ship the prototype shell or spike app into production.** The demo is optimised for learning by hand. The validated logic behind it is the bit worth keeping.
