---
name: design-grill
description: "追问式打磨方案或设计（relentless interview），适合 Java/Spring 与 Python 项目的架构决策、领域建模与多模块/多包改造设计；在仓库内进行，过程中同步把术语沉淀进 GLOSSARY.md、把难反转的决策记成 ADR。用户说「帮我打磨/grill 这个方案」「先别写代码，把设计聊清楚」「这个架构决策怎么看」或在仓库内做设计决策时手动加载；只想追问、不需要留文档或不在仓库内时直接用 grilling。"
disable-model-invocation: true
metadata:
  version: 1.2.0
---

# Design Grill

在仓库内把一个想法或设计追问到底，并把讨论结果落成文档：`GLOSSARY.md` 与 ADR。它是有状态的（stateful）：学到的东西留在仓库里，供后续 `to-spec`、`implement` 和未来的设计评审复用。只想要无状态的追问（不写任何文件，或当前不在仓库里），直接用 `grilling`。

## 1. 加载下层 skill

用 `skill` 工具依次加载：

- `skill({ name: "grilling" })`：一轮轮追问，把设计决策树问到底。
- `skill({ name: "domain-modeling" })`：在讨论过程中打磨领域模型，维护 `GLOSSARY.md` 与 ADR。

若宿主没有 `skill` 工具，或加载失败、找不到这两个 skill：直接读 `~/.dsh/skills/grilling/SKILL.md` 与 `~/.dsh/skills/domain-modeling/SKILL.md`（或宿主安装 skill 的位置）并按其中流程执行，同时告知用户走了本地文件兜底；两者都读不到时，告诉用户需要手动加载它们，不要声称已加载。

## 2. 追问：把设计决策树问到底

按 `grilling` 的节奏一轮轮跑：每轮问当前 frontier 上的全部问题，每题附上你的推荐答案，等用户回答后再进入下一轮。事实（读代码、查配置、看文档能确认的）由你负责查证，只有决策留给用户。

## 2.1 按语言读关注点清单

只读命中项目语言的模块（多语言仓库按本次设计涉及的部分选，不要两个都读）：

| 语言 | 判定信号 | 模块 |
| --- | --- | --- |
| Java | `pom.xml`、`build.gradle(.kts)`、`*.java` | [references/lang/java.md](references/lang/java.md) |
| Python | `pyproject.toml`、`requirements*.txt`、`setup.py`、`*.py` | [references/lang/python.md](references/lang/python.md) |

把模块里的关注点带进决策树（如 Java 的模块边界与依赖方向、事务边界、并发与幂等、接口兼容性与迁移路径、测试接缝；Python 的包边界与依赖方向、ORM 会话/事务边界、异步并发与阻塞调用、类型与接口约定、测试接缝）。项目在 `docs/agents/domain.md` 或 `AGENTS.md` 里约定了术语表 / ADR 的路径时，按项目约定落盘，不硬套默认路径。

## 3. 边聊边沉淀文档

讨论有结论时立刻写入，不要攒到最后——否则术语会漂、决策会忘：

- **术语成形或模糊** → 更新 `GLOSSARY.md`（文件不存在时按 `domain-modeling` 的格式懒创建）。
- **难反转的决策，或被否掉且有承载理由的方案** → 记录成 ADR（默认 `docs/adr/`，遵循项目约定）。
- 每次写入前按 `domain-modeling` 的纪律：先提议、展示拟写入内容，经用户确认后再写。

## 4. 结束与交付

当 `grilling` 的决策树没有未决问题（frontier 为空）、每项决策都有结论与落点后收尾，向用户给出简短决议摘要：定了什么、各自理由、写入或更新了哪些术语与 ADR，以及下一步建议——多会话需求走 `to-spec`，单会话改动直接 `implement`。
