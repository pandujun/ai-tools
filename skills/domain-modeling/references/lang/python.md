# Python 领域术语模块

按仓库语言为 Python 时读本文件（见 SKILL.md 的语言模块表）。

## 领域术语示例

以下条目可直接作为 Python 项目的起草模板，按实际项目调整：

```md
## 核心术语

**订单（Order）**：
客户提交购买请求后形成的聚合（`Order` 实体），也是订单上下文内的一致性边界。
_Avoid_: OrderModel、OrderSchema、OrderDTO（同一概念混用多种后缀）

**订单状态（OrderStatus）**：
**订单**生命周期中的状态，统一由 `OrderStatus(str, Enum)` 表达，如 `CREATED`、`PAID`、`SHIPPED`、`CANCELLED`。
_Avoid_: 字符串 `"PAID"` / `"paid"`、整数状态码 1/2/3、裸露的 `Literal["paid", ...]` 散落各处

**金额（Money）**：
由金额数值与币种组成的不可变值对象（`@dataclass(frozen=True)`），按值比较，没有独立标识。
_Avoid_: `float` 金额、把 `amount` 与 `currency` 分开传参、用 `Decimal` 但不带币种

**客户（Customer）**：
拥有唯一标识的实体，可以下多个**订单**。
_Avoid_: Client、Buyer、Account、CustomerSchema（指代同一领域概念时）

**库存预留（InventoryReservation）**：
协调**订单**与仓储库存的领域服务（普通模块/函数即可，不强制 class），在下单时预留库存并返回结果。
_Avoid_: InventoryHelper、StockManager、把该逻辑塞进 view/router

**订单仓储（OrderRepository）**：
**订单**聚合的仓储接口（`typing.Protocol` 或抽象基类），负责聚合的读取与保存；ORM 实现属于基础设施层。
_Avoid_: OrderDAO、直接传 SQLAlchemy Query、在 service 里拼 SQL
```

## 命名与类型统一

- **模型后缀统一**：同一个领域概念只保留一个规范名。项目按分层角色约定一套命名（例如领域对象用普通 `@dataclass` / 实体类，ORM 持久化模型用 `*Model` 如 Django/SQLAlchemy model，传输/校验结构用 `*Schema` 如 Pydantic，接口契约用 `*Port`/`*Protocol`），并保持一致；被淘汰或混用的命名写进 `_Avoid_`，不要把 `OrderModel`、`OrderSchema`、`OrderDTO` 当作同义术语交替使用。
- **状态用 Enum，不用裸字符串**：状态、类型等有限取值统一用 `Enum`（推荐 `str, Enum` 以便序列化），不用魔法字符串或魔法数字；枚举值也是领域词汇，应在术语表里统一。
- **值对象用冻结 dataclass**：金额、地址、ID 等用 `@dataclass(frozen=True)` 或 `NamedTuple`，避免用裸 `float`/`str` 或 `dict` 传递。
- **ID 用 `NewType` 或小类型**：`OrderId = NewType("OrderId", str)` 或值对象，避免不同实体 ID 混用 `str`。
- **类型标注是接口的一部分**：公开函数/方法的参数与返回类型标注应写清楚（`Protocol`、`TypedDict`、`dataclass`），类型别名和协议属于领域模型的一部分。
- 术语表只定义领域概念；仓库/ORM 的实现细节不属于术语表。
