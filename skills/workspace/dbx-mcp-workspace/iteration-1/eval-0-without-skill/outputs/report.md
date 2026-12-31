# DBX 查询报告：benefit_grant

## 1. 工具调用记录（按顺序）

1. `mcp_058fda758c22`（无参数）— 列出 DBX 连接
   - 结果：1 个连接 `10.0.0.214 - dev`，id `09a03494-7ba4-4036-843d-1051ae05a3e5`，类型 mysql，无默认库
2. `mcp_f6b9c8e65ef9` `{connection_id: "09a03494-7ba4-4036-843d-1051ae05a3e5"}`
   - 结果：数据库 `bid_assistant`、`bid_base_db`、`bid_data_db`
3. `mcp_afd909565492` `{connection_id: "09a03494-7ba4-4036-843d-1051ae05a3e5", keyword: "benefit_grant", limit: 30}`（未传 database）
   - 错误：`Error [DATABASE_OUT_OF_SCOPE]: Database "" is not allowed by DBX MCP settings for this connection.`
4. `mcp_afd909565492` `{connection_id: "09a03494-7ba4-4036-843d-1051ae05a3e5", database: "bid_assistant", keyword: "benefit_grant", limit: 30}`
   - 结果：命中 1 张表 `benefit_grant`（hit: table_name），注释「手动权益发放记录表」，扫描 59 张表
5. `mcp_afd909565492` `{connection_id: "09a03494-7ba4-4036-843d-1051ae05a3e5", database: "bid_base_db", keyword: "benefit_grant", limit: 30}`
   - 结果：无命中，扫描 6 张表
6. `mcp_afd909565492` `{connection_id: "09a03494-7ba4-4036-843d-1051ae05a3e5", database: "bid_data_db", keyword: "benefit_grant", limit: 30}`
   - 结果：无命中，扫描 65 张表
7. `mcp_b4df14671823` `{connection_id: "09a03494-7ba4-4036-843d-1051ae05a3e5", database: "bid_assistant", table: "benefit_grant"}`
   - 结果：13 列（见下）
8. `mcp_6fbe28bc6aba` `{connection_id: "09a03494-7ba4-4036-843d-1051ae05a3e5", database: "bid_assistant", sql: "SELECT COUNT(*) AS total, SUM(CASE WHEN status = 1 THEN 1 ELSE 0 END) AS status_1 FROM benefit_grant"}`
   - 结果：total=4，status_1=2（1 rows, 131ms）
9. `mcp_6fbe28bc6aba` `{connection_id: "09a03494-7ba4-4036-843d-1051ae05a3e5", database: "bid_assistant", sql: "SELECT status, COUNT(*) AS cnt FROM benefit_grant GROUP BY status ORDER BY status"}`
   - 结果：status=0 → 2 条；status=1 → 2 条（2 rows, 14ms）

## 2. benefit_grant 字段（bid_assistant）

| Column | Type | Nullable | Default | Comment |
| --- | --- | --- | --- | --- |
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

（共 13 个字段。）

## 3. 最终回答

dev 库中 `benefit_grant` 位于 `bid_assistant` 库。当前该表总共 **4 条**记录，其中 `status=1` 的有 **2 条**（另外 2 条为 `status=0`）。只做了只读 SELECT，未写入数据库。

## 4. 错误与恢复

发生 1 次数据库相关错误：步骤 3 调用 `mcp_afd909565492` 时未传 `database`，连接无默认库，报 `DATABASE_OUT_OF_SCOPE: Database "" is not allowed by DBX MCP settings for this connection`。恢复方式：先用 `mcp_f6b9c8e65ef9` 列出可用库，再逐个传入 `database` 重试，在 `bid_assistant` 中定位到表。另有一次写本报告的调用因漏传 `file_path` 参数失败，补参后重试成功。
