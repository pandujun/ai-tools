# Java 领域术语模块

按仓库语言为 Java 时读本文件（见 SKILL.md 的语言模块表）。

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

## Java 命名统一

- **DO/VO/DTO/BO/Entity/PO 后缀统一**：同一个领域概念只保留一个规范名。项目按分层角色约定一套后缀（例如领域实体统一用 `Entity` 或 `DO`，持久化对象用 `PO`，传输对象用 `DTO`，展示对象用 `VO`，业务对象用 `BO`），并保持一致；被淘汰或混用的命名写进 `_Avoid_`，不要把 `OrderDO`、`OrderVO`、`OrderEntity`、`OrderPO` 当作同义术语交替使用。
- **状态枚举 vs 魔法字符串**：状态、类型等有限取值统一用枚举（如 `OrderStatus`）表达，不用魔法字符串或魔法数字；枚举值也是领域词汇，应在术语表里统一。
- 术语表只定义领域概念；`Repository` 等接口的职责属于领域模型，具体 Mapper/DAO 实现细节不属于术语表。
