# GLOSSARY.md Format

## Structure

```md
# {Context Name}

{One or two sentence description of what this context is and why it exists.}

## Language

**Order**:
{A one or two sentence description of the term}
_Avoid_: Purchase, transaction

**Invoice**:
A request for payment for an **Order**, sent to its **Customer** after delivery.
_Avoid_: Bill, payment request

**Customer**:
A person or organization that places an **Order**.
_Avoid_: Client, buyer, account
```

## Rules

- **Be opinionated.** When multiple words exist for the same concept, pick the best one and list the others under `_Avoid_`（同义术语、混用的命名后缀、魔法字符串都可以继续放在 `_Avoid_`）。
- **Keep definitions tight.** One or two sentences max. Define what it IS, not what it does.
- **Bold other glossary terms inside a definition.** When a definition mentions another term, write it as `**Order**`, and let the sentence around it say how the two relate.
- **Only include terms specific to this project's context.** General programming concepts (timeouts, error types, utility patterns) don't belong even if the project uses them extensively. Before adding a term, ask: is this a concept unique to this context, or a general programming concept? Only the former belongs.
- **Group terms under subheadings** when natural clusters emerge. If all terms belong to a single cohesive area, a flat list is fine.

## 语言相关的示例

语言特定的领域术语起草示例、命名约定与常见误用不放在本文件：按项目语言读 [references/lang/java.md](references/lang/java.md)（聚合、值对象、状态枚举、DO/VO/DTO 后缀统一）或 [references/lang/python.md](references/lang/python.md)（dataclass 值对象、Enum 状态、NewType、ORM/模型命名）。上面这些结构规则与语言无关。

## Single vs multi-context repos

路径规则：**优先项目约定目录**（如 `AGENTS.md` 或项目文档指定的位置），否则使用以下默认路径。

**单 module = 单 context（默认）：** 一个 module 一份 `GLOSSARY.md`，放在 module 根目录（或项目约定目录）。

**多个 context：** 多 module / 多包的工程（每个 Maven/Gradle module 或 Python package 一个 context），或单 module 内确有多个限界上下文时，启用 `GLOSSARY-MAP.md`（放在项目根或约定目录），列出各 context 的位置及关系：

```md
# Glossary Map

## Contexts

- [Ordering](<module-root>/ordering/GLOSSARY.md): receives and tracks customer orders
- [Billing](<module-root>/billing/GLOSSARY.md): generates invoices and processes payments
- [Fulfillment](<module-root>/fulfillment/GLOSSARY.md): manages warehouse picking and shipping

## Relationships

- **Ordering → Fulfillment**: Ordering emits `OrderPlaced` events; Fulfillment consumes them to start picking
- **Fulfillment → Billing**: Fulfillment emits `ShipmentDispatched` events; Billing consumes them to generate invoices
- **Ordering ↔ Billing**: Shared types for `CustomerId` and `Money`
```

本 skill 按以下顺序推断适用结构：

- 优先查看项目约定目录中的路径说明
- 如果存在 `GLOSSARY-MAP.md`，读取它找到各 context
- 如果只有一份根 `GLOSSARY.md`，按单 context 处理
- 如果都不存在，在第一个术语被用户确认后，按「单 module = 单 context」提议创建根 `GLOSSARY.md`（或项目约定位置）

存在多个 context 时，推断当前话题属于哪一个；不清楚就问。
