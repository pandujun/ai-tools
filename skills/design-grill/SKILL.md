---
name: design-grill
description: A relentless interview to sharpen a plan or design, which also creates docs (ADR's and glossary) as we go.
disable-model-invocation: true
metadata:
  version: 1.0.0
---

# Design Grill

追问式设计访谈，适合 Java 设计、领域建模（domain modeling）与架构决策场景。

在 DSH 中，用 `skill` 工具依次加载 `grilling` 与 `domain-modeling`：

- `skill` with `grilling`：负责一轮轮追问，把设计决策树问到底。
- `skill` with `domain-modeling`：负责在讨论过程中同步沉淀 `GLOSSARY.md` 与 ADR。

若当前环境没有 `skill` 工具，提示用户手动加载这两个 skill（DSH 下位于 `~/.dsh/skills/<name>/SKILL.md`），不要声称已加载。
