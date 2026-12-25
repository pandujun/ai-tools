# DBX MCP 错误恢复参考

按错误码查原因和处理方式。原则：不要原样重试；先判断是参数问题、策略问题还是 SQL 问题。同一错误连续两次，回到 `dbx_list_connections` → `dbx_list_databases` 重新解析目标。

## 参数与目标

| 错误码 / 消息 | 常见原因 | 处理 |
|---|---|---|
| `CONNECTION_NOT_FOUND: Either connection_id or connection_name is required.` | 调用库级工具时没传连接 | 先调 `dbx_list_connections`，用返回的 `connection_id` |
| `DATABASE_OUT_OF_SCOPE: Database "" is not allowed by DBX MCP settings for this connection.` | 没传 `database`，或连接没有默认库 | 调 `dbx_list_databases(connection_id)`，把返回的库名传给 `database` |
| `DATABASE_OUT_OF_SCOPE: SQL references a database that is not allowed by DBX MCP settings for this connection.` | SQL 里出现 allowlist 外的库名；常见是 `information_schema`、`mysql`、其他业务库，或跨库 `db.table` | 元数据改用 `dbx_list_tables` / `dbx_describe_table` / `dbx_search_schema` / `dbx_get_schema_context` 或 `SHOW TABLES` / `SHOW CREATE TABLE`；只查当前库 |
| `DATABASE_EXECUTION_POLICY_OUT_OF_SCOPE` | 连接配置了单库执行权限，SQL 跨库 | 按库拆成多次调用，每次只查一个允许的库 |
| `INVALID_ARGUMENTS` | 必填参数缺失或取值非法 | 读错误消息补齐参数；不要猜默认值 |
| `INVALID_DATABASE_SCOPE` / `MCP_SCOPE_INVALID` | 数据库范围或 scope 配置不合法 | 让用户在 DBX 设置 → MCP 检查连接/库范围 |
| `AMBIGUOUS_CONNECTION` | 同时给了 `connection_id` 和 `connection_name` 但指向不同连接 | 只保留一个，优先 `connection_id` |
| `CONNECTION_ALREADY_EXISTS` | 新增连接时名称重复 | 换名称或改用已有连接 |
| `PASSWORD_SAVE_DISABLED` | 连接配置禁止保存密码 | 让用户在 DBX 中调整连接设置 |

## 只读与查询工具

| 错误码 / 消息 | 常见原因 | 处理 |
|---|---|---|
| `READ_ONLY_QUERY_REJECTED: Exactly one SQL statement is allowed` | 用 `dbx_query` 跑了多条语句 | 单条只读语句用 `dbx_query`；多条语句改用 `dbx_execute_batch` |
| `READ_ONLY_QUERY_REJECTED` / `READ_ONLY_QUERY_UNSUPPORTED` | `dbx_query` 收到写入、DDL、`EXPLAIN ANALYZE`、锁读等 | 只读单句留在 `dbx_query`；写入用 `dbx_execute_query`（先确认权限）；计划用 `dbx_explain_query` |
| `QUERY_FORMAT_ERROR` | SQL 格式或方言不匹配 | 读消息修 SQL；不确定方言时先看连接类型 |
| `DBX_TOOL_ERROR: Server error: ...` | 数据库返回的语法错误、表不存在、权限不足等 | 读原始消息修 SQL；不要原样重试 |
| `QUERY_TIMEOUT` | 查询超过超时时间 | 缩小范围、加过滤条件或索引；必要时提高 `timeout_secs`（1–3600） |
| `SQL_BATCH_EMPTY` | `dbx_execute_batch` 收到空脚本 | 传入非空 SQL |
| `DBX_BATCH_UNSUPPORTED` | 当前连接类型不支持批处理（如 Salesforce） | 拆成单条调用 |
| `ROUTINE_SOURCE_ERROR` | 存储过程/函数源码为空或取不到 | 确认名称、类型和权限 |
| `SCHEMA_CONTEXT_ERROR` | `dbx_get_schema_context` 找不到匹配的表 | 用 `dbx_list_tables` 确认表名，再传 `tables` |

## 策略与安全

高危调用的正常路径是阻塞等待确认：调用发出后 DBX 弹窗，用户批准后同一调用直接返回执行结果，不需要重试。只有弹窗挂不到当前请求时才会返回排队提示并要求重试同一调用。标注 † 的消息取自 DBX 0.6.84 二进制字符串，未实测触发。

| 错误码 / 消息 | 常见原因 | 处理 |
|---|---|---|
| `SQL_BLOCKED: High-risk SQL is disabled in DBX MCP settings.` | 高风险 SQL 被禁用 | 不要重试；告诉用户在 DBX 设置 → MCP 调整权限或改用低风险写法 |
| `SQL_BLOCKED: High-risk SQL exceeds the effective MCP permission.`† | 权限级别不够：DDL / TRUNCATE / 无有效条件的 UPDATE、DELETE 需要「完全访问」 | 不要重试；让用户把目标库或连接的 MCP 权限提到「完全访问」 |
| `SQL_BLOCKED: This high-risk call requires confirmation.` | 确认未完成：被拒绝、等待超时，或弹窗挂不到当前请求 | 告诉用户在 DBX 桌面端确认，然后重试同一调用；不要绕过 |
| `Queued high-risk SQL requires confirmation. Retry the call.`† | 弹窗未能附着到当前请求 | 用户确认后重试同一调用 |
| `SQL_BLOCKED: Approval expired or does not match this request.` | 确认过期或请求已变化 | 重新发起并让用户确认当前请求 |
| `PRODUCTION_DATABASE_READ_ONLY: SQL write targeting production scope is blocked.` | 生产库只读保护 | 停止写入；只做只读查询或让用户调整生产保护 |
| `PRODUCTION_WRITE_BLOCKED` | 生产库写入被阻止 | 同上 |
| `CONNECTION_READ_ONLY` | 连接本身只读 | 只读查询；写入需用户改连接设置 |
| `TOOL_OUT_OF_SCOPE` | 工具不在 MCP 白名单 | 让用户在 DBX 设置 → MCP 的能力/白名单中开启 |
| `CONNECTION_OUT_OF_SCOPE` | 连接不在 MCP 允许范围 | 让用户在 DBX 设置 → MCP 的访问控制中放开 |
| `MCP_POLICY_UNAVAILABLE` | 策略暂时不可用 | 稍后重试一次；仍失败告诉用户 |
| `TRANSACTION_SQL_BLOCKED` | 事务会话里执行了不允许的语句 | 只用单条 SELECT/INSERT/UPDATE/DELETE/REPLACE；DDL、SET、USE、CALL、多语句等改用普通会话 |

## 会话与事务

| 错误码 / 消息 | 常见原因 | 处理 |
|---|---|---|
| `SESSION_CONNECTION_MISMATCH` | `session_id` 绑定的连接与本次不同 | 用匹配的连接重开 session，或关闭旧 session |
| `SESSION_DATABASE_MISMATCH` | `session_id` 绑定的库与本次不同 | 用匹配的库重开 session，或关闭旧 session |
| `TRANSACTION_UNSUPPORTED` | 显式事务只支持本地原生 MySQL | 改用普通查询，或 `dbx_execute_batch` 的 `use_transaction`（若当前后端支持） |
| `TRANSACTION_WITH_DDL_UNSUPPORTED` | MySQL 含 DDL 的批不能放进 `use_transaction` | 去掉 `use_transaction`，或把 DDL 拆成独立调用 |
| `TRANSACTION_WITH_CONTINUE_UNSUPPORTED` | `use_transaction` 与 `continue_on_error` 同用 | 二选一 |
| `TRANSACTION_WITH_SESSION_UNSUPPORTED` | `use_transaction` 与 `session_id` 同用 | 二选一 |
| `transaction_outcome=unknown` | 超时、断连或丢失 COMMIT 确认 | 不要重放语句或 COMMIT；告诉用户并关闭会话 |

## Redis / MongoDB / Salesforce

| 错误码 / 消息 | 常见原因 | 处理 |
|---|---|---|
| `REDIS_DATABASE_SELECTION_REQUIRED` | Redis 用 `SELECT` 选库 | 改用 `db` 参数传逻辑库编号 |
| `REDIS_COMMAND_BLOCKED` | Redis 命令被策略阻止 | 不要重试；让用户检查 MCP 权限或改用允许的命令 |
| `REDIS_COMMAND_ERROR` | Redis 命令执行失败 | 读消息修正命令或参数 |
| `SALESFORCE_DML_REQUIRES_CONFIRMATION` | 用查询工具做 Salesforce 写入 | 改用 `dbx_salesforce_prepare_write` → 用户确认 → `dbx_salesforce_apply_write` |
| `SALESFORCE_DML_DISABLED` | 连接未开启允许 DML | 让用户在 DBX 设置中开启，或只做只读 |
| `SALESFORCE_DML_INVALID` | 写入内容不合法（如 upsert、批量） | 每次只准备一条 insert/update/delete |
| `CONFIRM_TOKEN_INVALID` | 确认令牌过期、重放或与语句不匹配 | 重新 prepare，让用户确认当前摘要 |
