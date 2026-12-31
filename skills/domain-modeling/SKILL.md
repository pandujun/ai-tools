---
name: domain-modeling
description: 构建并打磨项目领域模型。用于讨论代码库术语、编写或编辑 GLOSSARY.md、记录或编辑 ADR。
metadata:
  version: 1.1.0
---

# Domain Modeling（领域建模）

在设计过程中主动构建并打磨项目的领域模型。这是一项*主动*的纪律：质疑术语、构造边界场景，并在术语或决策成形时**先提议、展示拟写入内容，经用户确认后再写入**术语表和 ADR。（仅仅为了查词汇而*阅读* `GLOSSARY.md` 不属于本 skill：那是任何 skill 都能做的一行习惯。本 skill 用于修改模型，而不只是消费模型。）

## 文件结构

路径规则：**优先项目约定目录**（以 `AGENTS.md`、`docs/agents/domain.md` 或项目文档指定的位置为准），**否则使用以下默认路径**。

默认按**单 module = 单 context** 处理：单 module/单包的工程（Maven/Gradle module、Python package）默认在 module / package 根放一份 `GLOSSARY.md`。

```
/
├── GLOSSARY.md
├── docs/
│   └── adr/
│       ├── 0001-event-sourced-orders.md
│       └── 0002-postgres-for-write-model.md
└── <module-root>/
```

多 module / 多包的工程（每个 Maven/Gradle module 或 Python package 一个 context），或单 module 内确有多个限界上下文时，启用 `GLOSSARY-MAP.md` 多上下文：根目录放 `GLOSSARY-MAP.md` 和系统级 ADR，每个 context 在各自 module / package 或约定目录下放 `GLOSSARY.md` 和上下文级 ADR：

```
/
├── GLOSSARY-MAP.md
├── docs/
│   └── adr/                          ← 系统级决策
└── <module-root>/
    ├── ordering/
    │   ├── GLOSSARY.md
    │   └── docs/adr/                 ← 上下文级决策
    └── billing/
        ├── GLOSSARY.md
        └── docs/adr/
```

惰性创建文件：只在确实有内容要写时才创建。`GLOSSARY.md` 不存在时，在第一个术语被用户确认后提议创建；`docs/adr/` 不存在时，在第一条 ADR 被用户确认后创建。创建前先说明拟创建的位置和内容。

## 语言模块

写术语或 ADR 前按仓库语言读对应模块，只读命中语言的模块（多语言仓库按本次改动涉及的文件选）：

| 语言 | 判定信号 | 模块 |
| --- | --- | --- |
| Java | `pom.xml`、`build.gradle(.kts)`、`*.java` | [references/lang/java.md](references/lang/java.md) |
| Python | `pyproject.toml`、`requirements*.txt`、`setup.py`、`*.py` | [references/lang/python.md](references/lang/python.md) |

模块里是该技术栈的领域术语起草示例、命名后缀/类型选择约定与常见误用（如 Java 的 DO/VO/DTO 后缀混用、Python 的字符串状态与 Pydantic/ORM 模型混用）。术语表的结构、写入纪律与 ADR 门槛与语言无关。

## 会话中

### 对照术语表提出冲突

当用户使用的术语与 `GLOSSARY.md` 中已有用语冲突时，立即指出："你的术语表把『取消』定义为 X，但你似乎指的是 Y。到底是哪一个？"

### 收窄模糊用语

当用户使用模糊或过载的词时，提议精确的规范术语。例如："你说的『账户』是指 **Customer** 还是 **User**？这是两个不同的概念。"又比如："你说的『订单状态』是指 `OrderStatus` 枚举，还是代码里散落的魔法字符串？"同时检查 DO/VO/DTO/BO/Entity/PO 等后缀是否被当作同一概念的同义词混用。

### 限定通用名词

当通用名词（action、event、status、type）在同一个上下文中可能表示两种含义时，用拥有它的概念来**限定**：用 **Message Action**，而不是 **Action**。跨上下文时可以不加限定：上下文本身已经完成了**限定**。

### 讨论具体场景

讨论领域关系时，用具体场景做压力测试。构造能探测边界情况的场景，迫使用户说清概念之间的边界。

### 与代码交叉核对

当用户说明某件事如何运作时，检查代码是否一致。发现矛盾就提出来："你的代码取消整个 Order，但你刚说可以部分取消。哪一个是对的？"

### 先提议，确认后更新 GLOSSARY.md

当术语被澄清时，先向用户展示拟新增或修改的条目（术语、定义、`_Avoid_`），等用户确认后再写入 `GLOSSARY.md`。不要攒到最后批量处理，也不要未经确认直接改文件。格式见 [GLOSSARY-FORMAT.md](./GLOSSARY-FORMAT.md)；语言相关的领域术语、命名与状态表达示例见 [references/lang/java.md](references/lang/java.md) 与 [references/lang/python.md](references/lang/python.md)（只读项目语言对应的那份）。

`GLOSSARY.md` 不应包含任何实现细节。不要把 `GLOSSARY.md` 当作规格说明、草稿纸或实现决策仓库。它只是术语表。

### 谨慎提议 ADR

只在以下三条全部满足时才提议创建 ADR：

1. **难以回退**：以后改变主意的代价很大
2. **缺少背景会令人困惑**：未来的读者会问"为什么当时要这样做？"
3. **是真实权衡的结果**：确实存在其他方案，而你因为具体原因选择了其中一个

缺少任何一条就跳过 ADR。满足时先展示拟新增的 ADR（标题、背景、决策、原因），经用户确认后再写入。格式见 [ADR-FORMAT.md](./ADR-FORMAT.md)。决策变更时，把旧 ADR 标记为 superseded 或合并，**不物理删除旧 ADR**。
