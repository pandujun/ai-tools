---
name: dbx-mcp
description: 通过 DBX MCP 查询数据库、查看表结构、执行 SQL 或做任何数据库操作时使用。只要用户提到 DBX、数据库连接、查数据、看表、表结构、字段、SQL、执行计划、事务、Redis、MongoDB，或当前会话暴露了 dbx_* 工具，就先加载本 skill；它给出连接/库解析、工具选择、错误恢复和写入确认的固定流程，避免每次新对话靠试错。
metadata:
  version: 1.1.1
---

# DBX MCP 操作规范

DBX MCP 的调用是「连接 + 库 + 工具」三层：服务端按连接 allowlist、数据库范围和 SQL 作用域逐次校验。空 `database`、直接查 `information_schema`、用只读工具跑多语句，都可能报错。先解析目标，再选工具，最后按实际错误恢复，能避免大部分试错。

**每次发库级调用前，按这四条过一遍参数**：

1. 参数里有 `connection_id` 吗？没有就先调 `dbx_list_connections`。
2. 关系型库级调用参数里有 `database` 吗？没有就先调 `dbx_list_databases`。`connection_id` 与 `database` 都显式写出来，别指望服务端从上下文里补。Redis 的命令级调用不套用这一条，见下方 `db` 例外。
3. 元数据优先用 `dbx_list_tables` / `dbx_describe_table` / `dbx_search_schema` / `dbx_get_schema_context`，不要直接查 `information_schema`（可能被 DBX 作用域拒绝）。
4. 用户给的是含多条语句的脚本吗？是就整条交给 `dbx_execute_batch`，别拆成多次单句调用。

**Redis 的 `db` 例外**：总原则中的 `database` 是关系型数据库名，不是 Redis 逻辑库编号。Redis 仍先用 `connection_id`（或完全匹配的 `connection_name`）定位连接；需要指定逻辑库时，用 `dbx_execute_redis_command` 等 Redis 命令工具的 `db` 参数传编号。不要执行 `SELECT` 选库，也不要把 `database` 或连接名填给 `db`；连接解析、范围和权限校验仍照常适用。

## 第一步：解析目标（每次新对话都做）

1. `dbx_list_connections`（无参数）→ 取 `connection_id`、名称、类型、默认库。优先用 `connection_id`，它稳定；`connection_name` 也可以，但必须与列表里的名称完全一致。
2. 关系型连接调用 `dbx_list_databases(connection_id)` → 取允许访问的库。**只使用返回列表里的库名**；没有列出的库不要尝试。
3. `dbx_list_connections` 的 `Database` 列只是连接的默认库，不能替代参数里的 `database`：该列为空（例如 `10.0.0.214 - dev`）时，不传 `database` 的库级调用一律报 `DATABASE_OUT_OF_SCOPE: Database ""`；该列非空时，部分工具会回退到默认库、部分不会。显式传 `database` 两种情况都成立，所以一律显式传。
4. 记住 `(connection_id, database)` 这一对，后续关系型库级工具都带上；Redis 使用同一 `connection_id`，逻辑库选择走 `db` 例外。

完成标准：关系型库级调用已拿到来自 `dbx_list_connections` 的 `connection_id` 和来自 `dbx_list_databases` 的 `database`；Redis 命令调用已拿到 `connection_id`，需要指定逻辑库时已明确 `db`。缺少必要目标信息时不要调用对应工具。

## 第二步：看结构（优先专用元数据工具，不直接查 information_schema）

DBX 的 SQL 作用域检查可能把 `information_schema` 当成「另一个库」，即使 `database` 参数正确，也可能报 `DATABASE_OUT_OF_SCOPE: SQL references a database that is not allowed...`。这是可能发生的拒绝，不是跨库通行证。优先用专用元数据工具；PostgreSQL、Oracle、达梦等非 MySQL 库不要把 `SHOW TABLES` / `SHOW CREATE TABLE` 当通用入口。

| 目的 | 工具 / 语句 | 必填参数与方言说明 |
|---|---|---|
| 列出表、视图或集合 | 优先 `dbx_list_tables`（按当前连接实际支持） | `connection_id`、`database` |
| 按关键词搜索表名、列名、注释 | `dbx_search_schema` | `connection_id`、`database`、`keyword` |
| 表结构：列、类型、主键、可空、默认值、注释 | 优先 `dbx_describe_table` | `connection_id`、`database`、`table` |
| 多表紧凑上下文 | `dbx_get_schema_context` | `connection_id`、`database`；可选 `tables`、`max_tables` |
| 建表语句 / 完整列定义 | 优先 `dbx_describe_table` / `dbx_get_schema_context`。**仅 MySQL** 可用 `dbx_query` 执行 `SHOW CREATE TABLE <table>`；PostgreSQL、Oracle、达梦等按项目约定使用允许的 catalog / DDL 导出查询，或请用户提供脱敏 DDL | `connection_id`、`database`；catalog 查询还须符合 DBX 作用域 |
| 表清单（SQL 方式） | **仅 MySQL** 可用 `dbx_query` 执行 `SHOW TABLES`；PostgreSQL、Oracle、达梦等没有通用 `SHOW TABLES`，优先 `dbx_list_tables`，SQL 方式仅用项目约定且作用域允许的 catalog 查询 | `connection_id`、`database`；catalog 查询还须符合 DBX 作用域 |
| 预估执行计划 | `dbx_explain_query` | `connection_id`、`database`、`sql` |

注意：

- PostgreSQL、Oracle、达梦等如需 catalog 查询，使用项目明确约定的查询（例如 PostgreSQL 的 `pg_catalog`，Oracle / 达梦的 `ALL_TABLES` / `ALL_TAB_COLUMNS` / `USER_TAB_COLUMNS` 等），并确认对象在当前 DBX 作用域和数据库账号可见范围内。`information_schema` 在不同方言中同样可能被 DBX 作用域拒绝，不能假定可查；被拒时停下，改用专用工具或请用户提供脱敏 DDL / 表清单。
- `dbx_get_schema_context` 不传 `tables` 时只返回截断的表清单；要完整清单用 `dbx_list_tables`，要某几张表用 `tables`。
- `dbx_search_schema` 返回 JSON（`matches`、`scanned_tables`、`table_count`、`truncated`）；`truncated=true` 时缩小 `keyword` 或改用 `dbx_list_tables`。
- MySQL 的 `SHOW CREATE TABLE` 长文本默认只显示前 200 字符，带 `[chars 0..200; next cell_char_offset=200]`；需要完整定义时传 `cell_char_offset` / `cell_char_limit`。其他方言不要把该输出格式或分页行为当通用保证。

## 第三步：选对查询工具

| 场景 | 工具 | 说明 |
|---|---|---|
| 单条只读 SQL（SELECT / WITH，或目标方言和 DBX 允许的 SHOW / DESC / EXPLAIN） | `dbx_query` | 只读；拒绝写入、DDL、多语句、`EXPLAIN ANALYZE`、锁读；语句语法按目标方言 |
| 单条 SQL，可能写入，或需要通用执行 | `dbx_execute_query` | 受 MCP 权限策略约束；默认 100 行，`max_rows` 1–1000 |
| 多条语句的脚本 | `dbx_execute_batch` | 按语句返回结果；可选 `continue_on_error`、`use_transaction` |
| 预估执行计划 | `dbx_explain_query` | 不执行原语句；`timeout_secs` 1–60 |
| 跨调用保持会话状态（USE / SET / 临时表；显式事务仅见下文 MySQL 限制） | `dbx_open_session` → `dbx_execute_query` 或 `dbx_execute_batch` 带 `session_id` → `dbx_close_session` | 会话绑定一个连接和库；空闲 30 分钟回收 |
| 在 DBX 桌面端打开表或展示结果 | `dbx_open_table` / `dbx_execute_and_show` | 只负责 UI 展示，不返回数据行；取数仍用上面的查询工具 |

### 多语句脚本整条交给 `dbx_execute_batch`

用户给的是一条含多个语句的 SQL（例如 MySQL 的 `SHOW TABLES; SELECT 1`，或目标方言的建表 + 插数据 + 校验）时，原样整条传给 `dbx_execute_batch`，不要为了迁就 `dbx_query` 把它拆成多次单句调用。拆开后每条都成功、结果看着也对，但脚本不再是一个执行单元：语句顺序、`use_transaction` 的原子性、session 里 `USE` 和临时表的状态都不再成立，「这些语句要一起跑」这个意图也被悄悄改掉了。只有连接类型不支持批处理（`DBX_BATCH_UNSUPPORTED`）时才退回逐条执行，并在回答里说明原因。

脚本自己就会返回结果时不要重复取数：例如在 MySQL 上 `SHOW TABLES` 已给出表清单，就不必再跑一遍 `dbx_list_tables`；`SHOW CREATE TABLE` 已给出建表语句，便不用再拼元数据。其他方言使用已成功返回的对应元数据结果，不套用 MySQL 的 `SHOW`。

关键区分：

- `dbx_query` 只接一条只读语句，收到多条会报 `READ_ONLY_QUERY_REJECTED: Exactly one SQL statement is allowed`。这个报错说明工具选错了，按上一节改成整条 `dbx_execute_batch`，不要拆句后重试。
- `dbx_execute_and_show` 只返回 `Query sent to DBX`，不要用它取数。
- `dbx_query` 和 `dbx_execute_query` 都支持 `max_rows`、`timeout_secs`、`cell_char_offset`、`cell_char_limit`；长文本分页读。
- 写入或 DDL 前先按全局约定向用户确认；优先只读或低风险方案，不要用只读工具尝试写入，也不要绕过 `SQL_BLOCKED` 或推动提权。

## 第四步：报错按错误码恢复

不要原样重试。先读错误码和实际返回，按下表处理；同一错误连续两次说明假设错了，回到第一步重新解析目标。完整错误码见 [references/error-recovery.md](references/error-recovery.md)。

**错误码来源与版本风险**：下表整理自本仓库既有的 DBX 工具返回 / 文档记录及 DBX 0.6.84 二进制字符串。标 † 的消息仅取自 0.6.84 二进制字符串，未实测触发；其余条目也未在 DBX 0.6.84 上逐项复测。错误码、文案、错误码对应的恢复路径和支持能力可能随版本、连接类型与权限配置变化，**一律以当前服务端实际返回为准**；遇到未列错误，读原始脱敏消息再处理，不要按旧表猜能力。

| 错误码 / 消息 | 含义 | 处理 |
|---|---|---|
| `CONNECTION_NOT_FOUND` | 没传 `connection_id` / `connection_name` | 调 `dbx_list_connections`，用返回的 ID |
| `DATABASE_OUT_OF_SCOPE: Database ""` | 没传 `database`，或连接没有默认库 | 传 `dbx_list_databases` 返回的库名 |
| `DATABASE_OUT_OF_SCOPE: SQL references a database...` | SQL 引用了 allowlist 外的库（常见：`information_schema`、跨库表名） | 去掉跨库引用；元数据优先专用工具；`SHOW` 仅 MySQL，其他方言用项目约定且作用域允许的 catalog 查询，或请用户提供脱敏结构；只查当前允许库，不绕过作用域 |
| `DATABASE_EXECUTION_POLICY_OUT_OF_SCOPE` | 配置了单库执行权限时跨库 SQL | 按库拆分调用 |
| `READ_ONLY_QUERY_REJECTED` / `READ_ONLY_QUERY_UNSUPPORTED` | `dbx_query` 收到写入、DDL、多语句或锁读 | 只读单句用 `dbx_query`；多语句用 `dbx_execute_batch`；写入需先向用户确认、核验最小权限，再用 `dbx_execute_query`，不得绕过拒绝 |
| `SQL_BLOCKED: High-risk SQL exceeds the effective MCP permission.`† | 权限级别不够（原文提示 DDL / TRUNCATE / 无有效条件的 UPDATE、DELETE 需要「完全访问」） | 停止调用，改用只读或低风险方案；不要重试、换工具或推动提权。写入 / DDL 确需执行时须由用户确认，并遵循最小权限与既有审批流程，不默认要求开放「完全访问」 |
| `SQL_BLOCKED` 其他文案 | 高风险被禁用、确认被拒或超时、确认过期 | 按 [references/error-recovery.md](references/error-recovery.md) 的具体文案处理；需要确认时让用户在 DBX 桌面端确认后重试同一调用 |
| `PRODUCTION_DATABASE_READ_ONLY` / `PRODUCTION_WRITE_BLOCKED` | 生产库保护 | 停止写入；只做只读查询，不推动关闭或放宽生产保护 |
| `CONNECTION_READ_ONLY` | 连接只读 | 保持只读查询，不推动修改连接只读设置来绕过审批 |
| `TOOL_OUT_OF_SCOPE` / `CONNECTION_OUT_OF_SCOPE` | 工具或连接不在 MCP 允许范围 | 不要重试或换连接/工具绕过；改用已授权工具或只读方案，告知用户当前能力未开放 |
| `QUERY_TIMEOUT` | 查询超时 | 缩小查询范围或加索引；或提高 `timeout_secs`（1–3600） |
| `DBX_TOOL_ERROR` | 服务端 SQL 错误（语法、表不存在等） | 读消息修 SQL；不要原样重试 |
| `INVALID_ARGUMENTS` | 参数缺失或非法 | 读消息补齐参数 |
| `SESSION_CONNECTION_MISMATCH` / `SESSION_DATABASE_MISMATCH` | session 绑定的连接或库与本次不一致 | 用匹配的目标重开 session，或关闭旧 session |
| `TRANSACTION_UNSUPPORTED` | 显式事务只支持本地原生 MySQL；PostgreSQL、Oracle、达梦或 SSH/代理连接不适用 | 改用普通查询或项目约定流程；仅当工具和当前后端明确支持时用 `dbx_execute_batch` 的 `use_transaction`，普通查询不保证原子性/可回滚 |
| `MCP_POLICY_UNAVAILABLE` | 策略暂时不可用 | 稍后重试一次；仍失败告诉用户 |

## 业务核对：MyBatis-Plus / Spring 场景

裸表查询绕过应用层插件和业务上下文。排查业务 bug 时，先对照项目配置、实际执行的脱敏 SQL / 日志与接口返回；下列机制都会让 DBX 裸表结果与业务接口不一致，**不能仅凭裸表数据判断业务 bug**：

- **逻辑删除**：`@TableLogic` 等会改写查询/更新，自动附加未删除条件；裸表会同时看到逻辑删除行，条数或存在性不同不一定是接口漏查/多查。
- **租户插件**：租户拦截器按当前租户上下文注入 `tenant_id` 等条件；先确认调用租户和上下文，别把裸表中的其他租户记录当作租户隔离失效。
- **分页 count**：分页插件会改写 `count` SQL，join、`DISTINCT`、`GROUP BY` 等还可能影响总数；接口 `total` 与裸表 `COUNT(*)` 有差异时，要核对改写后的 count SQL 和分页配置。
- **字段自动填充**：`MetaObjectHandler` 只在约定的 ORM 写入路径触发，数据库默认值也未必等价；裸表缺值或默认值不同，要先确认值由哪条写入链路生成，不能直接判定接口未填充。
- **乐观锁**：`@Version` / 乐观锁拦截器只在约定的更新路径追加版本条件；裸表更新绕过版本校验，或手工核对时漏看版本值，都会误判更新失败/覆盖问题。
- **多数据源路由**：`@DS`、动态数据源或 `AbstractRoutingDataSource` 按调用上下文路由，读写、嵌套调用或事务内可能指向不同库；先确认业务实际路由到的数据源，不能拿另一库的裸表当作接口数据。

结论：裸表只作定位线索。对照实际数据源、租户、事务上下文、应用插件、脱敏 SQL / 日志和可复现的接口结果，再判断是否为业务 bug。

## 写入与事务

- 任何 INSERT / UPDATE / DELETE / DDL / TRUNCATE、连接增删改、Nacos / Consul 写入、Redis 写命令，先向用户说明目标、SQL 或操作和影响范围，得到确认后再调用。
- **写库 / DDL 权限最小化**：优先只读查询、元数据工具、执行计划或由已有权限的人执行，只做当前任务确需的最小变更。写库和 DDL 不默认需要「完全访问」；不得推动用户提权、放宽生产保护或关闭审批来让调用通过。
- 高危调用会阻塞等待桌面确认：调用发出后 DBX 弹出确认框，用户批准后同一调用直接返回执行结果，不需要重试。发起前先告诉用户「马上会弹窗，请点确认」，并给足 `timeout_secs`，不要把等待当成卡死。
- 已在对话里向用户确认过的高危操作，DBX 弹窗还会再确认一次，这是预期行为，不是失败。
- 写入前确认当前 MCP 权限（只读 / 数据读写 / 完全访问，具体档位以实际产品为准）和连接是否只读；被 `SQL_BLOCKED`、`PRODUCTION_*`、`CONNECTION_READ_ONLY` 拒绝时停下，保留只读并改用低风险方案，不要换工具、连接或提权绕过。
- **显式事务仅支持本地原生 MySQL**：`dbx_open_session(enable_transactions=true)` → `dbx_begin_transaction` → `dbx_execute_query` 或 `dbx_execute_batch` 带 `session_id` → `dbx_commit_transaction` 或 `dbx_rollback_transaction` → `dbx_close_session`。PostgreSQL、Oracle、达梦及 SSH / 代理连接不要套用这套流程；需要原子批处理时，仅当工具和当前后端明确支持才使用 `dbx_execute_batch(... use_transaction=true)`，否则降级为普通查询或项目约定流程，并向用户说明普通调用不保证原子性 / 可回滚。`use_transaction` 不能和 `session_id`、`continue_on_error` 同用；MySQL 含 DDL 的批不能用 `use_transaction`；实际支持范围以当前返回为准。
- 显式事务结果不确定（超时、断连、`transaction_outcome=unknown`）时不要重放语句或 COMMIT；告诉用户并关闭会话。批处理事务返回结果不确定时同样不要重放。
- **输出脱敏**：不在回复、日志或示例中输出密码、token、密钥、连接串等凭据或未脱敏的敏感业务数据；只保留诊断必需的字段、错误码和脱敏摘要。

## 工具识别

- 在 DSH 中 DBX 工具可能以 `mcp_<hash>` 暴露，按工具描述里的 `dbx_*` 名称识别；不要因为名字不是 `mcp__dbx__*` 就认为没有 DBX 工具。
- 工具列表以当前会话实际暴露为准；缺少某个 `dbx_*` 工具，说明被 DBX 设置 → MCP 的能力或白名单关闭，不要用别的工具硬凑。

## 最小示例（只读）

```text
1. dbx_list_connections {}
   → 选 connection_id
2. dbx_list_databases {connection_id}
   → 选 database
3. dbx_list_tables {connection_id, database}
4. dbx_describe_table {connection_id, database, table}
5. dbx_query {connection_id, database, sql: "SELECT ... WHERE ...（按目标方言写只读 SQL）", max_rows: 20}
6. 多语句脚本整条走批处理：dbx_execute_batch {connection_id, database, sql: "SELECT 1; SELECT 2"}
```

每一步都带上第一步解析出的 `connection_id` 和第二步解析出的 `database`（Redis 例外：用 `db` 指定逻辑库编号，不套用 `database`）。
