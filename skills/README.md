# skills/

本目录是仓库的 **skill 源码目录**：一个子目录就是一个 skill，入口是 `SKILL.md`。当前共 21 个 skill，另有评测工作区（`*-workspace/`，不提交）。skill 正文语言无关，Java / Python 等栈相关的内容按语言拆到 `references/lang/<lang>.md` 按需加载。DSH 从 `~/.dsh/skills/<name>/` 加载 skill，本目录是唯一事实来源；用 `tools/pys/dsh_sync.py` 把这里的变更同步到 DSH，用 `tools/pys/skills.py` 管理由上游 GitHub 仓库拉取的 skill。仓库整体说明、工具脚本用法见根目录 [`README.md`](../README.md)。

## 目录布局

```
skills/
├── README.md                 本文件
├── <skill>/                  一个 skill 一个目录，目录名即 skill 名
│   ├── SKILL.md              入口：frontmatter（name、description、metadata.version…）+ 正文
│   ├── agents/openai.yaml    宿主适配配置（多数 skill 都有）
│   ├── <TOPIC>.md            同目录的主题文档，如 tdd/mocking.md、prototype/LOGIC.md
│   ├── references/           按需查阅的参考资料（如 dbx-mcp/references/）
│   │   └── lang/             语言模块：java.md / python.md，按项目语言只读命中的一份（见下文）
│   ├── scripts/              可执行脚本（如 lesson-capture/scripts/mistake_review.py）
│   ├── evals/evals.json      行为评测用例定义，进版本库
│   └── tests/                确定性单元测试（如 lesson-capture/tests/）
├── dbx-mcp-workspace/        该 skill 的评测运行产物与报告，不进版本库
└── setup-project-skills-workspace/
```

- 顶层只有两类条目：**skill 目录**（含 `SKILL.md`）和 **评测工作区** `<skill>-workspace/`。
- 评测工作区由 `.gitignore` 整体忽略（`/skills/*-workspace/`），里面常有嵌套 `.git` 与临时 fixture，不要提交，也不要在其下放长期资产；需要保留的结论写进对应 `benchmark.md` 或 issue。
- 不要在 `skills/` 下再建聚合目录（如 `skills/workspace/`），评测产物也不要放 `/tmp`。

## 使用链路

这些 skill 不是并列的一天一换，而是围绕一条「想法 → 交付」主链路协作；不确定当前处境该用哪个，先手动加载 `route-flow`，它按处境给出路由与缺失 skill 的替代建议。

```
① 前置（每个项目做一次）
   setup-project-skills
     └─ 配好 issue tracker、triage 标签、docs/agents/、编码规范、项目级原型偏好

② 主链路：想法 → 交付
   design-grill ──┬─ 有待验证的答案？──▶ prototype ──(交接摘要)──▶ 回到原链路
   （加载 grilling + domain-modeling）
                  │
                  ├─ 多会话需求 ──▶ to-spec ──▶ to-tickets ──▶ implement
                  └─ 单会话改动 ────────────────────────────▶ implement
                                                               │ 内部依次调用
                                                               ▼
                                             tdd（red → green）──▶ code-review（Standards + Spec）
                                                                        │
                                                                        ▼
                                                                      retro ──▶ lesson-capture
                                                                     （改环境）  （错题本固化）
```

| 环节 | 什么时候进入 | 触发方式 | 产出 / 交给下一步 |
| --- | --- | --- | --- |
| `setup-project-skills` | 新项目首次使用工程类 skill 前；配置变更时重跑 | 手动 | issue tracker、triage 标签、`docs/agents/`、编码规范、原型偏好；之后各 skill 直接读取 |
| `design-grill` | 有想法/方案，需要追问式打磨，边聊边定 ADR 与术语 | 手动 | 自动加载 `grilling`（追问）与 `domain-modeling`（写 `GLOSSARY.md`、ADR）；产出收敛后的方案，多会话需求进 `to-spec`，否则直接 `implement` |
| `prototype` | 某个问题只有跑起来才能回答（状态模型、业务逻辑、UI 效果） | 模型 | 一次性原型与结论，用交接摘要带回原对话；答案并入真实实现 |
| `to-spec` | 需求跨多个会话，需要一份可追踪的规格 | 手动 | 发到 issue tracker 的 spec，作为 `to-tickets` 的输入 |
| `to-tickets` | spec 已定，需要拆成可逐张交付的 tracer-bullet 工单 | 手动 | 带阻塞依赖的工单；逐张交给 `implement`（每张可新开会话） |
| `implement` | spec 或工单已就绪，开始写代码 | 手动 | 自动加载 `tdd` 与 `code-review`；按张驱动 `tdd`，收尾走 `code-review`，产出代码改动 |
| `tdd` | 要写具体行为测试优先，或 `implement` 每个切片内部 | 模型 | red → green 循环与回归测试；重构留给 `code-review` 阶段 |
| `code-review` | 改动完成、要审查分支/PR/工作区改动时 | 模型 | 两路审查报告（是否符合仓库规范 + 是否符合 spec） |
| `retro` | 一次交付或排障结束、回看会话时 | 手动 | 自动加载 `writing-for-agents`；产出对 agent 环境的改进建议（导航指针、检查、规范） |
| `lesson-capture` | 出现返工、事故、门禁失败或错误复发 | 模型 | 更新 `MISTAKES.md`，`seen ≥3` 的问题固化为规则/skill/全局约定 |

**旁路（按需进入主链路）**

```
代码库健康   deep-module-report ──▶ codebase-design ──▶ design-grill / tdd / code-review
             （加载 codebase-design；   （深模块词汇设计）    （带着候选或设计回到主链路）
              选中候选后加载 grilling + domain-modeling）

排障         diagnosing-bugs ──┬──▶ 修复 + 回归测试 ──▶ retro
             （先建立紧反馈循环） │
                               ├──▶ ij-debugger（需要 JVM 断点、求值、运行时证据）
                               └──▶ dbx-mcp（需要查库、看表结构、SQL / 执行计划）

词汇层       domain-modeling（领域术语、GLOSSARY.md、ADR）
             codebase-design（模块、接口、深度、接缝）
             grilling（追问原语；design-grill 与 deep-module-report 内部都会调用）
```

**读法要点**

- `setup-project-skills` 是前置，不是第一步任务：没配好 tracker 与文档布局，`to-spec` / `to-tickets` 会反过来要求先加载它。
- 步骤 1–3（`design-grill` → `to-spec` → `to-tickets`）尽量在一个连续上下文里完成；每张工单的 `implement` 可以新开会话，只带工单与 spec。
- 有些入口**不自带全部逻辑，而是加载下层的原语 skill 再编排**：`design-grill` → `grilling` + `domain-modeling`，`deep-module-report` → `codebase-design`（选中候选后再加 `grilling` + `domain-modeling`），`implement` → `tdd` + `code-review`，`retro` → `writing-for-agents`；`to-spec` / `to-tickets` 缺配置时会反过来要求先加载 `setup-project-skills`。这些依赖在「内部加载」列标出，正常由入口自动加载，通常不用手动再开；只有 `setup-project-skills` 是手动触发的，缺配置时需要用户先运行它。
- 单独要测某个行为或审某个分支时才直接加载 `tdd` / `code-review`；只想追问不想留文档时直接用 `grilling`。
- `route-flow` 里提到的 `wayfinder`、`triage`、`pr`、`implement-spec` 等不在本仓库，遇到时按它的替代建议走（如拆小切片走 `design-grill` → `to-spec` → `to-tickets`，或手动写 PR 描述并先跑 `code-review`）。

## 来源与维护方式

| 分类 | 数量 | 成员 | 怎么维护 |
| --- | --- | --- | --- |
| 锁文件管理的上游 skill | 2 | `skill-creator`、`writing-for-agents` | 由 `skills-lock.json` 锁 commit 与逐文件哈希；**不要直接改**，用 `skills.py update` 更新；不在 frontmatter 写版本号（会破坏哈希校验） |
| 本地化派生的上游 skill | 15 | 见下表「本地化」组 | 来自 `mattpocock/skills`，已改为 DSH + 语言模块（Java / Python）版并改名（`route-flow`、`design-grill`、`deep-module-report`、`setup-project-skills`）；**不在锁文件里**，直接按仓库内容维护，`skills.py remove/update` 不作用到它们 |
| 原样保存的上游 skill | 1 | `find-skills` | 来自 `vercel-labs/skills`，未本地化、不进锁文件，更新前需用户确认 |
| 本仓库自研 | 2 | `dbx-mcp`、`lesson-capture` | 直接在仓库内迭代，含评测与单元测试 |
| IDEA 插件随附 | 1 | `ij-debugger` | 由 IntelliJ 插件提供并本地保存，目录带 `.intellij-bundled-skill` 与 `OWNERSHIP`；版本由 `metadata.json` 管，不写进 frontmatter，不进锁文件 |

## Skill 清单

「触发」列：`模型` = description 可被模型自动匹配触发；`手动` = 带 `disable-model-invocation: true`，只在用户显式调用时运行。「内部加载」列：该 skill 运行时通过 `skill` 工具加载的下层 skill，`—` 表示不依赖其他 skill。版本取自 `SKILL.md` 的 `metadata.version`。

| Skill | 分组 | 版本 | 触发 | 内部加载 | 用途 |
| --- | --- | --- | --- | --- | --- |
| `code-review` | 本地化 | 1.3.0 | 模型 | — | 从固定点（commit/branch/tag/merge-base）起分 Standards 与 Spec 两路并行审查；语言模块提供 Java/Python 静态检查工具、验证路径与 smell 示例 |
| `codebase-design` | 本地化 | 1.1.1 | 模型 | — | 深模块设计的共享词汇：接口、接缝、可测试性；语言模块提供 Java/Spring 与 Python 的框架层、打包与测试接缝说明 |
| `dbx-mcp` | 自研 | 1.2.1 | 模型 | — | 通过 DBX MCP 查库、看表结构、执行 SQL 的固定流程、工具选择与错误恢复；ORM 业务核对按 Java/Python 语言模块 |
| `deep-module-report` | 本地化 | 1.3.0 | 手动 | `codebase-design`、`grilling`、`domain-modeling` | 扫描可深化的位置，产出可视化 HTML 报告，再对选中的候选追问式打磨；语言模块提供 Java/Spring Boot 与 Python 的扫描关注点 |
| `design-grill` | 本地化 | 1.2.0 | 手动 | `grilling`、`domain-modeling` | 追问式打磨方案与设计，同时产出 ADR 与术语表；DSH 下用 `skill` 工具加载 `grilling` 与 `domain-modeling`，关注点清单按语言模块加载 |
| `diagnosing-bugs` | 本地化 | 1.2.0 | 模型 | — | 疑难 bug 与性能回退的诊断循环；语言模块提供 Java/Spring Boot 与 Python 的反馈回路、调试/日志与性能工具，DBX `dbx_explain_query` 优先 |
| `domain-modeling` | 本地化 | 1.1.0 | 模型 | — | 建立与打磨领域模型，维护 GLOSSARY.md 与 ADR；语言模块提供 Java/Python 术语与命名示例 |
| `find-skills` | 上游原样 | 1.0.0 | 模型 | — | 发现、搜索并安装 agent skill（`npx skills`）；更新前须经用户确认 |
| `grilling` | 本地化 | 1.1.0 | 模型 | — | 就方案、决策或想法持续追问直到达成共识；语言模块提供 Java/Python 取证线索 |
| `ij-debugger` | 插件随附 | 1.0.11* | 模型 | — | 用 IDE MCP 做程序化调试：断点与 logpoint、暂停与逐步、表达式求值、断点清理纪律；补充 DSH 工具名前缀与 Java/Spring 运行时调试 |
| `implement` | 本地化 | 1.3.0 | 手动 | `tdd`、`code-review` | 按 spec 或工单实施；用 DSH `skill` 加载 `tdd`/`code-review`，验证规则按语言模块（Java：MCP 优先、命令兜底；Python：项目环境工具链） |
| `lesson-capture` | 自研 | 3.1.2 | 模型 | — | 任务收尾复盘，维护项目根 `MISTAKES.md` 错题本；`seen ≥3` 的问题经确认固化为规则 |
| `prototype` | 本地化 | 1.1.1 | 模型 | — | 为回答设计问题而写一次性原型；语言模块说明 HTML 无法确认的语义与项目语言（Java/Python）的原型路径 |
| `retro` | 本地化 | 1.1.0 | 手动 | `writing-for-agents` | 对一次编码会话做回顾；用 DSH `skill` 加载 `writing-for-agents`，自动检查清单按语言模块 |
| `route-flow` | 本地化 | 1.2.0 | 手动 | — | 按当前处境推荐该用哪个 skill 或流程（DSH 开发路由，Java/Python 路由表在语言模块） |
| `setup-project-skills` | 本地化 | 1.3.0 | 手动 | — | 为项目配置 issue tracker、triage 标签、domain docs、编码规范与项目级原型偏好；可重复运行并保留已有配置，探测 Java/Python/Node 工具链 |
| `skill-creator` | 锁文件 | — | 模型 | — | 新建与改进 skill，跑 eval 与 benchmark，优化 description 触发准确率；上游版本未本地化 |
| `tdd` | 本地化 | 1.3.0 | 模型 | — | 测试驱动开发：red → green 循环，重构留到审查；语言模块提供 Java（JUnit/AssertJ/Mockito）与 Python（pytest）测试栈与验证路径 |
| `to-spec` | 本地化 | 1.1.0 | 手动 | — | 把当前对话整理成 spec 并发到 issue tracker（不访谈，只综合既有内容）；语言模块提供 Java/Python 的实现与测试决策示例 |
| `to-tickets` | 本地化 | 1.1.0 | 手动 | — | 把计划或 spec 拆成带依赖的 tracer-bullet 工单；语言模块提供 Java module / Python package 的切片说明 |
| `writing-for-agents` | 锁文件 | — | 模型 | — | 写给 Agent 看的文档：skill、AGENTS.md、CLAUDE.md；上游版本未本地化 |

\* `ij-debugger` 的版本在 `skills/ij-debugger/metadata.json`。

## SKILL.md 约定

- frontmatter 至少包含 `name` 与 `description`；`name` 与目录名一致。
- `description` 写「什么时候用」而不是「是什么」：把触发场景、关键词与明显不该触发的边界写清楚，它决定 skill 能否被准确召回。中文 skill 用中文写，保持具体到可判定。
- 只在用户显式调用才运行的 skill 写 `disable-model-invocation: true`，并在正文说明手动触发约定，避免宿主不支持该字段时被误自动触发。
- `metadata.version` 用 semver：措辞修订递增 patch，行为或输出变化递增 minor，破坏性变更递增 major。
  例外：锁文件的 `skill-creator`、`writing-for-agents` 与插件随附的 `ij-debugger` 不写版本号。
- 正文保持精简，长材料拆到同目录主题文档或 `references/` 里，用指针按需加载。
- **语言模块**：语言相关的内容放 `references/lang/<lang>.md`（当前 `java.md`、`python.md`），`SKILL.md` 里保留语言无关的流程与一张判定表：

  | 语言 | 判定信号 | 模块 |
  | --- | --- | --- |
  | Java | `pom.xml`、`build.gradle(.kts)`、`*.java` | `references/lang/java.md` |
  | Python | `pyproject.toml`、`requirements*.txt`、`setup.py`、`*.py` | `references/lang/python.md` |

  规则：`SKILL.md` 明确「只读命中项目语言的那一份，不要两个都读」；多语言仓库按本次任务涉及的文件选；判定不了先问用户。新增语言时加 `<lang>.md` 并更新判定表与各 skill 的模块表。
- 验证类 skill 的语言模块统一写「**MCP 优先，命令兜底**」（Java 模块）：先走会话暴露的 IDE MCP（DSH 中为 `mcp__magpie__idea__*`），不可用或必须用命令行特性时才回退 `./mvnw` / `./gradlew` 并说明降级原因；Python 模块以项目声明的环境与工具链为主（`uv/poetry/pdm/venv`、`pytest`、`ruff`、`mypy/pyright`），会话暴露且可用时可选先用 IDE MCP。纯讨论或设计类 skill 不写验证这条。
- 目前带语言模块的 skill：`code-review`、`codebase-design`、`dbx-mcp`、`deep-module-report`、`design-grill`、`diagnosing-bugs`、`domain-modeling`、`grilling`、`implement`、`prototype`、`retro`、`route-flow`、`tdd`、`to-spec`、`to-tickets`。`ij-debugger` 仅面向 JVM；`setup-project-skills`（靠探测而非加载语言模块）、`lesson-capture`、`find-skills`、`skill-creator`、`writing-for-agents` 不建语言模块。
- 自研 skill 可在目录里放 `META.md` 记录 owner、复审周期与过期条件（见 `lesson-capture/META.md`）。

## 测试与评测

| 测什么 | 位置 | 进版本库 |
| --- | --- | --- |
| 行为评测用例（提示词、预期输出、断言） | `skills/<skill>/evals/evals.json` | 是 |
| 某次评测运行产物与报告 | `skills/<skill>-workspace/iteration-<N>/` | 否（已忽略） |
| 脚本 / 解析器 / CLI 的确定性单元测试 | `skills/<skill>/tests/` | 是 |

当前已有评测用例的 skill：`code-review`、`codebase-design`、`dbx-mcp`、`deep-module-report`、`design-grill`、`diagnosing-bugs`、`domain-modeling`、`grilling`、`implement`、`lesson-capture`、`prototype`、`retro`、`route-flow`、`setup-project-skills`、`tdd`、`to-spec`、`to-tickets`；有单元测试的：`lesson-capture`（`tests/test_mistake_review.py`）。除 `lesson-capture` 外的 16 个 skill 均有对应的 `skills/<skill>-workspace/` 工作区。

行为评测与单元测试不能互相替代：行为评测回答 skill 是否被正确触发并产出合格结果，单元测试只保证脚本逻辑正确。工作区内的 `<config>` 目录用 `with_skill` / `old_skill` / `without_skill`，`grade.py` 需可重跑并复现 `grading.json` 与基准结果。细则见仓库根 [`AGENTS.md`](../AGENTS.md)。

## 新增或修改 skill

- **自研新 skill**：在 `skills/<name>/` 下建 `SKILL.md`，补齐 frontmatter 与 `metadata.version: 1.0.0`；需要脚本就放 `scripts/`，需要评测就建 `evals/evals.json`。
- **改本地化 skill**：直接改对应目录，同步递增 `metadata.version`，改了行为就补或更新评测。
- **拉取上游 skill**（仓库根执行）：`/usr/bin/python3 tools/pys/skills.py add <repo> <name> [--ref ...] [--path ...]`，由锁文件记录来源与哈希；之后若需定制，先 `remove` 再改为仓库内维护。
- **改完同步到 DSH**（任意目录执行）：`/usr/bin/python3 tools/pys/dsh_sync.py`（先加 `--check` 预览）。

## 相关文件

- [`../README.md`](../README.md)：仓库总览、工具脚本与验证命令
- [`../AGENTS.md`](../AGENTS.md)：测试/评测位置、版本号与领域文档约定
- [`../GLOSSARY.md`](../GLOSSARY.md)：skill、source、ref、pinned commit 等术语
- [`../skills-lock.json`](../skills-lock.json)：受管理 skill 的来源、commit 与文件哈希
