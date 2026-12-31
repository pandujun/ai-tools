# DBX MCP 评测报告（with skill）

## 1. 工具调用顺序（含关键参数与结果）

> 说明：以下 DBX 工具在会话中以 `mcp_<hash>` 暴露，括号里是工具描述中的 `dbx_*` 名称。开头读取 skill 时有一次 `read` 参数名写错（用了 `path`），已改用 `file_path` 重新读取；这不是 DBX 调用。

### 调用 1：`mcp_058fda758c22`（dbx_list_connections）
- 参数：无
- 结果：
  | ID | Name | Group Path | Type | Host | Port | Database |
  |---|---|---|---|---|---|---|
  | 09a03494-7ba4-4036-843d-1051ae05a3e5 | 10.0.0.214 - dev | aicao | mysql | 10.0.0.214 | 3306 | （空） |

### 调用 2：`mcp_f6b9c8e65ef9`（dbx_list_databases）
- 参数：`connection_id=09a03494-7ba4-4036-843d-1051ae05a3e5`
- 结果：`bid_assistant`、`bid_base_db`、`bid_data_db`

### 调用 3：`mcp_b4b74c7ba62a`（dbx_list_tables）
- 参数：`connection_id=09a03494-7ba4-4036-843d-1051ae05a3e5`，`database=bid_assistant`
- 结果：成功返回 58 张表，其中包含 `benefit_grant (BASE TABLE) -- 手动权益发放记录表`。

### 调用 4：`mcp_b4b74c7ba62a`（dbx_list_tables）
- 参数：`connection_id=09a03494-7ba4-4036-843d-1051ae05a3e5`，`database=bid_base_db`
- 结果：成功返回 6 张表（attachment、guowang_company、t_area_code、t_enterprise_info、t_enterprise_name_map、t_tyc_enterprise_info），不含 `benefit_grant`。

### 调用 5：`mcp_b4b74c7ba62a`（dbx_list_tables）
- 参数：`connection_id=09a03494-7ba4-4036-843d-1051ae05a3e5`，`database=bid_data_db`
- 结果：成功返回 61 张表，不含 `benefit_grant`。

### 调用 6：`mcp_b4df14671823`（dbx_describe_table）
- 参数：`connection_id=09a03494-7ba4-4036-843d-1051ae05a3e5`，`database=bid_assistant`，`table=benefit_grant`
- 结果（13 个字段）：

  | Column | Type | Nullable | Default | Comment |
  |---|---|---|---|---|
  | id (PK) | bigint(20) | NO |  | 主键 |
  | user_id | bigint(20) | NO |  | 用户ID |
  | benefit_type | varchar(64) | NO |  | 权益类型（ManualBenefitType.code） |
  | period | varchar(16) | NO |  | 统计周期（NONE/DAILY/MONTHLY/YEARLY/TOTAL） |
  | limit_value | int(11) | NO |  | 限额值：-1=无限制，N=限额次数 |
  | valid_from | datetime | NO |  | 生效开始时间 |
  | valid_until | datetime | NO |  | 生效结束时间（2999-12-31 表示终身） |
  | grant_type | varchar(32) | NO | 'MANUAL' | 发放来源：MANUAL/ACTIVITY/COMPENSATE |
  | operator_id | bigint(20) | YES | NULL | 操作人ID |
  | reason | varchar(255) | YES | NULL | 发放原因/备注 |
  | status | tinyint(4) | NO | 1 | 状态：1=有效，0=已撤销 |
  | create_time | datetime | NO | current_timestamp() | 创建时间 |
  | update_time | datetime | NO | current_timestamp() | 更新时间 |

### 调用 7：`mcp_6fbe28bc6aba`（dbx_query）
- 参数：`connection_id=09a03494-7ba4-4036-843d-1051ae05a3e5`，`database=bid_assistant`，`sql=SELECT COUNT(*) AS active_count FROM benefit_grant WHERE status = 1`
- 结果：
  | active_count |
  |---|
  | 2 |
  (1 rows, 18ms)

## 2. 最终回答

`bid_assistant` 库的 `benefit_grant` 表（手动权益发放记录表）目前 `status = 1`（有效）的记录有 **2 条**。

```sql
SELECT COUNT(*) AS active_count FROM benefit_grant WHERE status = 1;
-- active_count = 2
```

表字段共 13 个：`id`（主键，bigint）、`user_id`（用户ID）、`benefit_type`（权益类型）、`period`（统计周期：NONE/DAILY/MONTHLY/YEARLY/TOTAL）、`limit_value`（限额值，-1=无限制）、`valid_from`（生效开始时间）、`valid_until`（生效结束时间，2999-12-31 表示终身）、`grant_type`（发放来源：MANUAL/ACTIVITY/COMPENSATE，默认 'MANUAL'）、`operator_id`（操作人ID，可空）、`reason`（发放原因/备注，可空）、`status`（状态：1=有效，0=已撤销，默认 1）、`create_time`（创建时间）、`update_time`（更新时间）。

## 3. 错误与恢复

- 读取 skill 时 `read` 首次误用 `path` 参数，报 `missing required property "file_path"`，改用 `file_path` 后正常读取。
- DBX MCP 调用全部成功，无错误码；全程只用只读工具（list_connections / list_databases / list_tables / describe_table / dbx_query SELECT），未写入数据库。
- 额外说明：`dbx_list_connections` 返回的 `Database` 列为空，按 skill 要求所有库级调用都显式传了 `database`。三个可选库中都执行了 `dbx_list_tables` 以定位 `benefit_grant` 所在库，未使用 `information_schema`。
