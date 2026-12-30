# ADR Format

ADR 放在 `docs/adr/`（**优先项目约定目录，否则默认此路径**），按顺序编号：`0001-slug.md`、`0002-slug.md` 等。

在第一条 ADR 获得用户确认后才惰性创建 ADR 目录：先展示拟新增的 ADR 内容，用户确认后再创建目录并写入文件。

## Template

```md
# {Short title of the decision}

Status: Accepted

{1-3 sentences: what's the context, what did we decide, and why.}
```

就这些。ADR 可以只有一段。价值在于记录*确实*做过这个决策以及*为什么*，而不是填满各个章节。`Status` 行默认为 `Accepted`；被取代时改为 `Status: Superseded by ADR-XXXX`。

## Optional sections

Only include these when they add genuine value. Most ADRs won't need them.

- **Considered Options**: only when the rejected alternatives are worth remembering
- **Consequences**: only when non-obvious downstream effects need to be called out

## When a decision changes

代码表达*应用做什么*，并且始终是这方面的真相来源；ADR 补充*为什么*。当代码已经偏离某条 ADR 时，先提议并展示新的 ADR，用户确认后写入新 ADR，并在其 Considered Options 中列出旧做法（"我们曾这样做，后来放弃，因为……"）。同时把旧 ADR 标记为 `Status: Superseded by ADR-XXXX`；若新旧内容高度重叠，可把旧 ADR 的有效信息合并进新 ADR，并在旧 ADR 标注合并去向。**不物理删除旧 ADR**，历史由旧文件本身保留。不再满足下方门槛的旧 ADR 也不删除，有替代决策时同样标记 superseded 或合并。

## Numbering

扫描 ADR 目录（项目约定目录或默认 `docs/adr/`）中已有的最大编号并加一。

## When to offer an ADR

以下三条必须全部满足：

1. **Hard to reverse**: the cost of changing your mind later is meaningful
2. **Surprising without context**: a future reader will look at the code and wonder "why on earth did they do it this way?"
3. **The result of a real trade-off**: there were genuine alternatives and you picked one for specific reasons

如果决策容易回退，就跳过：你以后直接改回来即可。如果不令人意外，就没人会问为什么。如果没有真实备选方案，除了"我们做了显而易见的事"之外没有什么可记录。

### What qualifies

- **架构形态。** "我们使用 monorepo。""写模型是 event-sourced，读模型投影到 Postgres。"
- **上下文之间的集成模式。** "Ordering 和 Billing 通过领域事件通信，而不是同步 HTTP。"
- **带锁定效应的技术选型。** 数据库、消息总线、认证提供方、部署目标。不是每个库都记：只记那些替换代价以季度计的。
- **边界与范围决策。** "客户数据归 Customer 上下文所有；其他上下文只通过 ID 引用。"明确说"不"和明确说"是"同样有价值。
- **刻意偏离常规路径。** "我们用原生 SQL 而不是 ORM，因为 X。"合理读者会默认相反做法的地方都值得记。这能阻止下一位工程师去"修复"一个有意为之的选择。例如"状态统一使用 `OrderStatus` 枚举而不是魔法字符串，因为状态会跨模块流转且需要持久化约束"。
- **代码中看不到的约束。** "因为合规要求不能用 AWS。""因为合作方 API 合同，响应时间必须低于 200ms。"
- **被拒方案的理由并不显然时。** 如果你考虑过 GraphQL，因为微妙的原因选择了 REST，就记下来；否则半年后又会有人提议 GraphQL。
