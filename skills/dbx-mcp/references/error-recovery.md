# DBX MCP 错误恢复参考

按错误码查原因和处理方式。原则：不要原样重试；先判断是参数问题、策略问题还是 SQL 问题。同一错误连续两次，回到 `dbx_list_connections` → `dbx_list_databases` 重新解析目标。错误码、文案与支持能力可能随版本、连接类型与权限配置变化，**一律以当前服务端实际返回为准**；遇到未列错误，读原始脱敏消息再处理，不要按旧表猜能力。

## 参数与目标

| 错误码 / 消息 | 常见原因 | 处理 |
|---|---|---|
| `CONNECTION_NOT_FOUND: Either connection_id or connection_name is required.` | 调用库级工具时没传连接 | 先调 `dbx_list_connections`，用返回的 `connection_id` |
| `DATABASE_OUT_OF_SCOPE: Database "" is not allowed by DBX MCP settings for this connection.` | 没传 `database`，或连接没有默认库 | 调 `dbx_list_databases(connection_id)`，把返回的库名传给 `database` |
| `DATABASE_OUT_OF_SCOPE: SQL references a database that is not allowed by DBX MCP settings for this connection.` | SQL 里出现 allowlist 外的库名；常见是 `information_schema`、`mysql`、其他业务库，或跨库 `db.table` | 元数据优先用 `dbx_list_tables` / `dbx_describe_table` / `dbx_search_schema` / `dbx_get_schema_context`；`SHOW TABLES` / `SHOW CREATE TABLE` 仅 MySQL，其他方言用项目约定且作用域允许的 catalog 查询，或请用户提供脱敏结构；只查当前允许库，不绕过作用域 |
| `DATABASE_EXECUTION_POLICY_OUT_OF_SCOPE` | 连接配置了单库执行权限，SQL 跨库 | 按库拆成多次调用，每次只查一个允许的库；优先只读或低风险方案，不推动提权 |
| `INVALID_ARGUMENTS` | 必填参数缺失或取值非法 | 读错误消息补齐参数；不要猜默认值 |
| `INVALID_DATABASE_SCOPE` / `MCP_SCOPE_INVALID` | 数据库范围或 scope 配置不合法 | 让用户在 DBX 设置 → MCP 检查连接/库范围 |
| `AMBIGUOUS_CONNECTION` | 同时给了 `connection_id` 和 `connection_name` 但指向不同连接 | 只保留一个，优先 `connection_id` |
| `CONNECTION_ALREADY_EXISTS` | 新增连接时名称重复 | 换名称或改用已有连接 |
| `PASSWORD_SAVE_DISABLED` | 连接配置禁止保存密码 | 让用户在 DBX 中调整连接设置 |

## 只读与查询工具

| 错误码 / 消息 | 常见原因 | 处理 |
|---|---|---|
| `READ_ONLY_QUERY_REJECTED: Exactly one SQL statement is allowed` | 用 `dbx_query` 跑了多条语句 | 单条只读语句按目标方言用 `dbx_query`；多条语句改用 `dbx_execute_batch` |
| `READ_ONLY_QUERY_REJECTED` / `READ_ONLY_QUERY_UNSUPPORTED` | `dbx_query` 收到写入、DDL、`EXPLAIN ANALYZE`、锁读等 | 只读单句按目标方言用 `dbx_query`；写入需先向用户确认、核验最小权限，再用 `dbx_execute_query`，不得绕过拒绝 |
| `QUERY_FORMAT_ERROR` | SQL 格式或方言不匹配 | 读消息修 SQL；不确定方言时先看连接类型 |
| `DBX_TOOL_ERROR: Server error: ...` | 数据库返回的语法错误、表不存在、权限不足等 | 读原始消息修 SQL；不要原样重试 |
| `QUERY_TIMEOUT` | 查询超过超时时间 | 缩小范围、加过滤条件或索引；必要时提高 `timeout_secs`（1–3600） |
| `SQL_BATCH_EMPTY` | `dbx_execute_batch` 收到空脚本 | 传入非空 SQL |
| `DBX_BATCH_UNSUPPORTED` | 当前连接类型不支持批处理（如 Salesforce） | 拆成单条调用 |
| `ROUTINE_SOURCE_ERROR` | 存储过程/函数源码为空或取不到 | 确认名称、类型和权限 |
| `SCHEMA_CONTEXT_ERROR` | `dbx_get_schema_context` 找不到匹配的表 | 用 `dbx_list_tables` 确认表名，再传 `tables` |

## 策略与安全

高危调用的正常路径是阻塞等待确认：调用发出后 DBX 弹窗，用户批准后同一调用直接返回执行结果，不需要重试。只有弹窗挂不到当前请求时才会返回排队提示并要求重试同一调用。标注 † 的消息取自 DBX 0.6.84 二进制字符串，未实测触发；其余条目也未在 DBX 0.6.84 上逐项复测，错误码、文案与支持能力可能随版本、连接类型和权限配置变化，一律以当前服务端实际返回为准。

安全红线：任何写入 / DDL 前先向用户说明目标、操作和影响范围并取得确认；优先只读或低风险方案，不推动提权、放宽保护或关闭审批；不得绕过确认、策略拒绝或工具范围限制。回复、日志与错误摘要不得输出密码、token、密钥、连接串等凭据或未脱敏的敏感数据。

| 错误码 / 消息 | 常见原因 | 处理 |
|---|---|---|
| `SQL_BLOCKED: High-risk SQL is disabled in DBX MCP settings.` | 高风险 SQL 被禁用 | 停止调用，改用只读或低风险方案；不要重试、换工具或推动提权 |
| `SQL_BLOCKED: High-risk SQL exceeds the effective MCP permission.`† | 权限级别不够（原文提示 DDL / TRUNCATE / 无有效条件的 UPDATE、DELETE 需要「完全访问」） | 停止调用，改用只读或低风险方案；不要重试、换工具或推动提权。写入 / DDL 确需执行时须由用户确认，并遵循最小权限与既有审批流程，不默认要求开放「完全访问」 |
| `SQL_BLOCKED: This high-risk call requires confirmation.` | 确认未完成：被拒绝、等待超时，或弹窗挂不到当前请求 | 告诉用户在 DBX 桌面端确认，然后重试同一调用；不要绕过 |
| `Queued high-risk SQL requires confirmation. Retry the call.`† | 弹窗未能附着到当前请求 | 用户确认后重试同一调用 |
| `SQL_BLOCKED: Approval expired or does not match this request.` | 确认过期或请求已变化 | 重新发起并让用户确认当前请求 |
| `PRODUCTION_DATABASE_READ_ONLY: SQL write targeting production scope is blocked.` | 生产库只读保护 | 停止写入；只做只读查询，不推动关闭或放宽生产保护 |
| `PRODUCTION_WRITE_BLOCKED` | 生产库写入被阻止 | 同上 |
| `CONNECTION_READ_ONLY` | 连接本身只读 | 保持只读查询，不推动修改连接只读设置来绕过审批 |
| `TOOL_OUT_OF_SCOPE` | 工具不在 MCP 白名单 | 不要重试或换工具绕过；改用已授权工具或只读方案，告知用户当前能力未开放 |
| `CONNECTION_OUT_OF_SCOPE` | 连接不在 MCP 允许范围 | 不要重试或换连接/工具绕过；改用已授权工具或只读方案，告知用户当前能力未开放 |
| `MCP_POLICY_UNAVAILABLE` | 策略暂时不可用 | 稍后重试一次；仍失败告诉用户 |
| `TRANSACTION_SQL_BLOCKED` | 事务会话里执行了不允许的语句（显式事务仅本地原生 MySQL） | 只读优先；写入须先向用户确认并核验最小权限。事务会话只用允许的单条语句；DDL、SET、USE、CALL、多语句等改用普通会话，不绕过限制 |

## 会话与事务

| 错误码 / 消息 | 常见原因 | 处理 |
|---|---|---|
| `SESSION_CONNECTION_MISMATCH` | `session_id` 绑定的连接与本次不同 | 用匹配的连接重开 session，或关闭旧 session |
| `SESSION_DATABASE_MISMATCH` | `session_id` 绑定的库与本次不同 | 用匹配的库重开 session，或关闭旧 session |
| `TRANSACTION_UNSUPPORTED` | 显式事务只支持本地原生 MySQL；PostgreSQL、Oracle、达梦或 SSH/代理连接不适用 | 改用普通查询或项目约定流程；仅当工具和当前后端明确支持时用 `dbx_execute_batch` 的 `use_transaction`，普通查询不保证原子性/可回滚 |
| `TRANSACTION_WITH_DDL_UNSUPPORTED` | MySQL 含 DDL 的批不能放进 `use_transaction` | 去掉 `use_transaction`，或把 DDL 拆成独立调用；实际支持范围以当前返回为准 |
| `TRANSACTION_WITH_CONTINUE_UNSUPPORTED` | `use_transaction` 与 `continue_on_error` 同用 | 二选一 |
| `TRANSACTION_WITH_SESSION_UNSUPPORTED` | `use_transaction` 与 `session_id` 同用 | 二选一 |
| `transaction_outcome=unknown` | 超时、断连或丢失 COMMIT 确认 | 不要重放语句或 COMMIT；告诉用户并关闭会话 |

## Redis / MongoDB / Salesforce

Redis 的 `db` 是命令级逻辑库编号参数，不是总原则中的关系型 `database`；连接定位与范围 / 权限校验仍照常适用，不用 `SELECT` 选库。

| 错误码 / 消息 | 常见原因 | 处理 |
|---|---|---|
| `REDIS_DATABASE_SELECTION_REQUIRED` | Redis 用 `SELECT` 选库 | 改用 `db` 参数传逻辑库编号（`db` 是 Redis 命令级参数，不是关系型 `database`） |
| `REDIS_COMMAND_BLOCKED` | Redis 命令被策略阻止 | 停止调用；改用只读或低风险方案，不推动提权，也不绕过策略 |
| `REDIS_COMMAND_ERROR` | Redis 命令执行失败 | 读消息修正命令或参数 |
| `SALESFORCE_DML_REQUIRES_CONFIRMATION` | 用查询工具做 Salesforce 写入 | 先向用户确认目标、内容和影响；改用 `dbx_salesforce_prepare_write` → 用户确认 → `dbx_salesforce_apply_write` |
| `SALESFORCE_DML_DISABLED` | 连接未开启允许 DML | 保持只读或改用低风险方案，不推动提权或放宽限制 |
| `SALESFORCE_DML_INVALID` | 写入内容不合法（如 upsert、批量） | 经用户确认后，每次只准备一条 insert/update/delete；不合法的写入不得执行 |
| `CONFIRM_TOKEN_INVALID` | 确认令牌过期、重放或与语句不匹配 | 重新 prepare，让用户确认当前摘要；不得复用旧令牌 |
