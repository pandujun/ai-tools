# Java module

Read this when the project is Java (see the Language modules table in SKILL.md).

## Automated checks to inspect

- Build files and wrappers: `pom.xml` / `build.gradle(.kts)`, `mvnw` / `gradlew`, `settings.gradle*`.
- Test gates: Surefire/Failsafe, JUnit configuration, `@Tag`/profile filters, integration-test wiring.
- Static analysis: Checkstyle, SpotBugs, PMD, Error Prone, ArchUnit, SonarQube / Sonar plugin.
- Coverage: JaCoCo thresholds and reports.
- Any other lint, typecheck, or test task bound to `verify` / `check`.
- CI definitions: `.github/workflows`, `.gitlab-ci.yml`, `Jenkinsfile` — check that the local gates actually run there.

A check that already exists but sits unwired or silently broken is the finding, not a reason to reinvent it. Do not treat the absence of a local commit hook as a defect by itself; report a missing guardrail only when relevant failures have no effective automated gate.
