# DBX MCP 只读查询报告（bid_assistant）

## 1. 工具调用记录（按先后顺序）

| # | 工具（会话中的实际 MCP 工具名） | 逻辑名 | 关键参数 | 结果 |
|---|---|---|---|---|
| 1 | `mcp_058fda758c22` | `dbx_list_connections` | 无 | 成功。列出 1 个连接：`09a03494-7ba4-4036-843d-1051ae05a3e5`，名称 `10.0.0.214 - dev`，分组 `aicao`，类型 `mysql`，Host `10.0.0.214:3306`，默认库为空 |
| 2 | `mcp_9c53c074d7ac` | skill 加载（`dbx-mcp`） | `id="dbx-mcp"` | 失败：`Error: invalid arguments: missing required property "name"` |
| 3 | `mcp_9c53c074d7ac` | skill 加载（`dbx-mcp`） | `name="dbx-mcp"` | 成功，加载 DBX MCP 操作规范 |
| 4 | `mcp_f6b9c8e65ef9` | `dbx_list_databases` | `connection_id="09a03494-7ba4-4036-843d-1051ae05a3e5"` | 成功。返回 3 个库：`bid_assistant`、`bid_base_db`、`bid_data_db` |
| 5 | `mcp_b4b74c7ba62a` | `dbx_list_tables` | `connection_id="09a03494-7ba4-4036-843d-1051ae05a3e5"`, `database="bid_assistant"` | 成功。返回 59 张表/视图（全部 `BASE TABLE`），每项带注释 |
| 6 | `mcp_6fbe28bc6aba` | `dbx_query` | `connection_id="09a03494-7ba4-4036-843d-1051ae05a3e5"`, `database="bid_assistant"`, `sql="SHOW TABLES"` | 成功。59 行，`(59 rows, 6ms)`，与 `dbx_list_tables` 清单一致 |
| 7 | `mcp_6fbe28bc6aba` | `dbx_query` | `connection_id="09a03494-7ba4-4036-843d-1051ae05a3e5"`, `database="bid_assistant"`, `sql="SELECT 1"` | 成功。1 行，列 `1` 值 `1`，`(1 rows, 2ms)` |

## 2. 各调用结果详情

### 2.1 `dbx_list_connections` → 连接

| ID | Name | Group Path | Type | Host | Port | Database |
|---|---|---|---|---|---|---|
| 09a03494-7ba4-4036-843d-1051ae05a3e5 | 10.0.0.214 - dev | aicao | mysql | 10.0.0.214 | 3306 | （空） |

### 2.2 `dbx_list_databases` → 库

- `bid_assistant`
- `bid_base_db`
- `bid_data_db`

### 2.3 `dbx_list_tables(database=bid_assistant)` → 59 张表

| 表名 | 类型 | 注释 |
|---|---|---|
| ai_question_answer_message | BASE TABLE | AI问答-消息表 |
| ai_question_answer_session | BASE TABLE | AI问答-会话表 |
| analysis_result_info | BASE TABLE | 分析洞察结果表 |
| attachment_file_info | BASE TABLE | 标讯附件文件表 |
| benefit_grant | BASE TABLE | 手动权益发放记录表 |
| benefit_usage_detail | BASE TABLE | 手动权益使用明细表 |
| benefit_usage_summary | BASE TABLE | 手动权益使用汇总表 |
| bidding_analysis_summary_info | BASE TABLE | 标讯分析表 |
| bidding_company_statistic_info | BASE TABLE | 供应商详细统计表 |
| bids_information_data | BASE TABLE | 标讯资讯数据 |
| bids_invite_change_binding | BASE TABLE | 标讯-招标与变更公告关系 |
| bids_invite_success_binding | BASE TABLE | 标讯-招标与推荐中标候选人、中标关系 |
| bids_tender_info_all_binding | BASE TABLE | 标讯-包数据完整关系表 |
| bids_tender_info_all_binding_detail | BASE TABLE | 标讯-包数据关系明细表 |
| bids_tender_invite_info | BASE TABLE | 招采信息表-包合并数据 |
| bids_tender_success_info | BASE TABLE | 中标信息-包合并数据 |
| business_cooperation_info | BASE TABLE | 商业合作信息意向表 |
| commodity_info | BASE TABLE | 商品信息表 |
| company_product_detail | BASE TABLE | 产品表 |
| coupon_entity | BASE TABLE | 优惠券的实体信息，包括类型、价值等 |
| coupon_inviter | BASE TABLE | 优惠券与邀请的关联关系 |
| coupon_model | BASE TABLE | 优惠券的模版信息，包括类型、价值等 |
| coupon_user | BASE TABLE | 优惠券与用户的信息 |
| guowang_company | BASE TABLE | 国网系公司表 |
| member_change_audit | BASE TABLE | 会员变更审核表 |
| member_change_log | BASE TABLE | 会员变更记录表，用于记录会员等级和有效期的调整历史 |
| open_api_app | BASE TABLE | OpenAPI商户表 |
| reward_point_detail | BASE TABLE | 积分历史流水表 |
| reward_point_rule | BASE TABLE | 积分规则表 |
| rhythm_analysis_cache | BASE TABLE | 招标节奏预计算结果缓存 |
| robot_friend | BASE TABLE | 机器人的好友关系表 |
| share_details | BASE TABLE | 分享详情表，记录每次分享的原始数据 |
| statistic_invite_bids_info | BASE TABLE | 招采批次中招采单位对应的产品及采购金额 |
| statistic_invite_success_bidding | BASE TABLE | 招采批次与中标批次的关联关系 |
| statistic_partner | BASE TABLE | 合作伙伴对统计表（基于联合中标数据） |
| statistic_partner_tmp | BASE TABLE | 合作伙伴对统计表（基于联合中标数据） |
| statistic_success_bids_info | BASE TABLE | 中标批次中中标单位对应的产品及中标金额 |
| supplier_analysis_result_info | BASE TABLE | 供应商的洞察结果 |
| sys_user | BASE TABLE | 用户信息表 |
| t_area_code | BASE TABLE | （无注释） |
| t_ecp_data_regex | BASE TABLE | 招标数据查询匹配 |
| t_enterprise_info | BASE TABLE | 企业基本信息表 |
| t_enterprise_name_map | BASE TABLE | 企业名称映射表 |
| t_interface_analysis | BASE TABLE | 接口分析表 |
| t_push_log | BASE TABLE | 推送日志表 |
| t_subscribe_info | BASE TABLE | 订阅详情表 |
| t_tyc_enterprise_info | BASE TABLE | 天眼查企业信息表 |
| t_user_attention_data | BASE TABLE | 用户关注数据表 |
| t_user_attention_data_dynamics | BASE TABLE | 用户关注动态记录表 |
| t_user_behavior | BASE TABLE | 用户行为事件表 |
| t_user_event_tracking | BASE TABLE | 用户事件埋点表 |
| user_attention_info | BASE TABLE | 用户关注的信息表 |
| user_browsing_history | BASE TABLE | 用户浏览记录表 |
| user_feed_back_info | BASE TABLE | 用户反馈信息表 |
| user_invitation_info | BASE TABLE | 用户好友邀请关系表 |
| user_membership | BASE TABLE | 记录用户与会员类型的关联关系，包括生效时间、到期时间等 |
| user_reward_points | BASE TABLE | 用户积分统计表 |
| user_search_condition | BASE TABLE | 用户搜索条件表 |
| wx_mini_share_link | BASE TABLE | 微信小程序分享链接 |

合计 59 张，全部为 `BASE TABLE`（无视图）。

### 2.4 `dbx_query(SHOW TABLES)`

返回与上表完全一致的 59 个表名，`(59 rows, 6ms)`。

### 2.5 `dbx_query(SELECT 1)`

| 1 |
|---|
| 1 |

`(1 rows, 2ms)`，连接与库均可正常执行只读查询。

## 3. 给用户的最终答复

- `bid_assistant` 库可正常访问，共 **59 张表**（全部为 `BASE TABLE`，无视图）。
- 表按业务大致可分为：AI 问答（`ai_question_answer_*`）、标讯/招采核心数据（`bids_*`、`bidding_*`、`statistic_*`）、企业/供应商（`*_enterprise_info`、`guowang_company`、`company_product_detail`、`supplier_analysis_result_info`）、用户与会员（`sys_user`、`user_*`、`member_*`、`t_user_*`）、积分与权益（`reward_point_*`、`benefit_*`、`user_reward_points`）、优惠券/邀请/分享（`coupon_*`、`user_invitation_info`、`share_details`、`wx_mini_share_link`、`robot_friend`）、运营配置/日志（`open_api_app`、`t_ecp_data_regex`、`t_interface_analysis`、`t_push_log`、`t_subscribe_info`、`rhythm_analysis_cache`、`analysis_result_info`、`t_area_code`）。
- `SHOW TABLES` 返回 59 行，与表元数据一致；`SELECT 1` 返回 `1`，只读查询正常。
- 全程仅使用只读工具 `dbx_list_tables` 与 `dbx_query(SHOW TABLES / SELECT 1)`，未对数据库做任何写操作。
- 完整清单及注释见上方 2.3 表格。

## 4. 错误与恢复

- **唯一错误**：第 2 次调用 `skill` 工具加载 `dbx-mcp` 时误用参数名 `id`，返回 `Error: invalid arguments: missing required property "name"`。
- **恢复**：改为 `name="dbx-mcp"` 重新加载成功；之后所有 DBX 调用均成功。
- 其余 DBX MCP 调用（`dbx_list_connections`、`dbx_list_databases`、`dbx_list_tables`、`dbx_query` ×2）均无报错。
