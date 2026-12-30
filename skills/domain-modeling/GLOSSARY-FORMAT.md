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

## Java 领域术语示例

以下条目可直接作为 Java 项目的起草模板，按实际项目调整：

```md
## 核心术语

**订单限界上下文（Ordering Context）**：
负责**订单**创建、变更与状态流转的**限界上下文**，维护订单及其**聚合**的一致性边界。
_Avoid_: 订单模块、OrderModule（指代业务边界时）

**订单（Order）**：
客户提交购买请求后形成的**聚合**，也是订单限界上下文内的一致性边界。
_Avoid_: OrderDO、OrderVO、OrderEntity、OrderPO（同一概念混用多种后缀）

**订单状态（OrderStatus）**：
**订单**生命周期中的状态，统一由 `OrderStatus` 枚举表达，如 `CREATED`、`PAID`、`SHIPPED`、`CANCELLED`。
_Avoid_: 魔法字符串 `"PAID"`、`"paid"`、int 状态码 1/2/3

**金额（Money）**：
由金额数值与币种组成的**值对象**，按值比较，没有独立标识。
_Avoid_: 裸 `long`/`double` 金额、把 amount 与 currency 分开传递

**客户（Customer）**：
拥有唯一标识的**实体**，可以下多个**订单**。
_Avoid_: Client、Buyer、Account、CustomerDTO、UserVO（指代同一领域概念时）

**库存预留（InventoryReservation）**：
协调**订单**与**仓储**库存的**领域服务**，在下单时预留库存并返回结果。
_Avoid_: InventoryHelper、StockManager、把该逻辑塞进 Controller

**订单仓储（OrderRepository）**：
**订单聚合**的**仓储**接口，负责聚合的读取与保存；实现属于基础设施层。
_Avoid_: OrderDao、OrderMapper（作为领域概念名）、在应用服务中直接拼 SQL
```

### Java 命名统一

- **DO/VO/DTO/BO/Entity/PO 后缀统一**：同一个领域概念只保留一个规范名。项目按分层角色约定一套后缀（例如领域实体统一用 `Entity` 或 `DO`，持久化对象用 `PO`，传输对象用 `DTO`，展示对象用 `VO`，业务对象用 `BO`），并保持一致；被淘汰或混用的命名写进 `_Avoid_`，不要把 `OrderDO`、`OrderVO`、`OrderEntity`、`OrderPO` 当作同义术语交替使用。
- **状态枚举 vs 魔法字符串**：状态、类型等有限取值统一用枚举（如 `OrderStatus`）表达，不用魔法字符串或魔法数字；枚举值也是领域词汇，应在术语表里统一。
- 术语表只定义领域概念；`Repository` 等接口的职责属于领域模型，具体 Mapper/DAO 实现细节不属于术语表。

## Single vs multi-context repos

路径规则：**优先项目约定目录**（如 `AGENTS.md` 或项目文档指定的位置），否则使用以下默认路径。

**单 module = 单 context（默认）：** 一个 module 一份 `GLOSSARY.md`，放在 module 根目录（或项目约定目录）。

**多个 context：** 多 module 的 Maven/Gradle 工程（每个 module 一个 context），或单 module 内确有多个限界上下文时，启用 `GLOSSARY-MAP.md`（放在项目根或约定目录），列出各 context 的位置及关系：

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
