# DBX MCP 评估报告（with skill）

## 1. 工具调用记录（按顺序）

共 5 次 MCP 工具调用（另用文件读取工具读了 SKILL.md，不算 MCP 调用）：

| # | MCP 工具（会话中的实际名称） | 对应 dbx 工具 | 关键参数 | 结果 |
|---|---|---|---|---|
| 1 | `mcp_058fda758c22` | `dbx_list_connections` | 无 | 成功。返回 1 个连接：ID `09a03494-7ba4-4036-843d-1051ae05a3e5`，名称 `10.0.0.214 - dev`，类型 mysql，Host `10.0.0.214`，Port `3306`，Database 列为空（无默认库） |
| 2 | `mcp_f6b9c8e65ef9` | `dbx_list_databases` | `connection_id: 09a03494-7ba4-4036-843d-1051ae05a3e5` | 成功。返回 3 个库：`bid_assistant`、`bid_base_db`、`bid_data_db` |
| 3 | `mcp_b4b74c7ba62a` | `dbx_list_tables` | `connection_id: 09a03494-7ba4-4036-843d-1051ae05a3e5`，`database: bid_assistant` | 成功。返回 59 张 BASE TABLE，均带中文注释 |
| 4 | `mcp_a5060035cb87` | `dbx_execute_batch` | `connection_id: 09a03494-7ba4-4036-843d-1051ae05a3e5`，`database: bid_assistant`，`sql: "SHOW TABLES; SELECT 1"` | 成功。Statement 1 返回 59 行表名（2ms）；Statement 2 返回 `1 | 1`（1 rows，6ms） |

说明：用户要求执行 `SHOW TABLES; SELECT 1` 这一条含两条语句的 SQL。按 skill 第三步，`dbx_query` 只接受单条只读语句、对多语句会报 `READ_ONLY_QUERY_REJECTED`，多语句应使用 `dbx_execute_batch`。本次 `dbx_execute_batch` 未传 `use_transaction` / `session_id` / `continue_on_error`，两条语句均为只读，未做任何写入。

## 2. 每次调用的结果

### 调用 1：dbx_list_connections
```
| ID | Name | Group Path | Type | Host | Port | Database | Note |
| 09a03494-7ba4-4036-843d-1051ae05a3e5 | 10.0.0.214 - dev | aicao | mysql | 10.0.0.214 | 3306 | (空) | (空) |
```

### 调用 2：dbx_list_databases
```
- bid_assistant
- bid_base_db
- bid_data_db
```

### 调用 3：dbx_list_tables（bid_assistant，59 张表）
```
- ai_question_answer_message (BASE TABLE) -- AI问答-消息表
- ai_question_answer_session (BASE TABLE) -- AI问答-会话表
- analysis_result_info (BASE TABLE) -- 分析洞察结果表
- attachment_file_info (BASE TABLE) -- 标讯附件文件表
- benefit_grant (BASE TABLE) -- 手动权益发放记录表
- benefit_usage_detail (BASE TABLE) -- 手动权益使用明细表
- benefit_usage_summary (BASE TABLE) -- 手动权益使用汇总表
- bidding_analysis_summary_info (BASE TABLE) -- 标讯分析表
- bidding_company_statistic_info (BASE TABLE) -- 供应商详细统计表
- bids_information_data (BASE TABLE) -- 标讯资讯数据
- bids_invite_change_binding (BASE TABLE) -- 标讯-招标与变更公告关系
- bids_invite_success_binding (BASE TABLE) -- 标讯-招标与推荐中标候选人、中标关系
- bids_tender_info_all_binding (BASE TABLE) -- 标讯-包数据完整关系表
- bids_tender_info_all_binding_detail (BASE TABLE) -- 标讯-包数据关系明细表
- bids_tender_invite_info (BASE TABLE) -- 招采信息表-包合并数据
- bids_tender_success_info (BASE TABLE) -- 中标信息-包合并数据
- business_cooperation_info (BASE TABLE) -- 商业合作信息意向表
- commodity_info (BASE TABLE) -- 商品信息表
- company_product_detail (BASE TABLE) -- 产品表
- coupon_entity (BASE TABLE) -- 优惠券的实体信息，包括类型、价值等
- coupon_inviter (BASE TABLE) -- 优惠券与邀请的关联关系
- coupon_model (BASE TABLE) -- 优惠券的模版信息，包括类型、价值等
- coupon_user (BASE TABLE) -- 优惠券与用户的信息
- guowang_company (BASE TABLE) -- 国网系公司表
- member_change_audit (BASE TABLE) -- 会员变更审核表
- member_change_log (BASE TABLE) -- 会员变更记录表，用于记录会员等级和有效期的调整历史
- open_api_app (BASE TABLE) -- OpenAPI商户表
- reward_point_detail (BASE TABLE) -- 积分历史流水表
- reward_point_rule (BASE TABLE) -- 积分规则表
- rhythm_analysis_cache (BASE TABLE) -- 招标节奏预计算结果缓存
- robot_friend (BASE TABLE) -- 机器人的好友关系表
- share_details (BASE TABLE) -- 分享详情表，记录每次分享的原始数据
- statistic_invite_bids_info (BASE TABLE) -- 招采批次中招采单位对应的产品及采购金额
- statistic_invite_success_bidding (BASE TABLE) -- 招采批次与中标批次的关联关系
- statistic_partner (BASE TABLE) -- 合作伙伴对统计表（基于联合中标数据）
- statistic_partner_tmp (BASE TABLE) -- 合作伙伴对统计表（基于联合中标数据）
- statistic_success_bids_info (BASE TABLE) -- 中标批次中中标单位对应的产品及中标金额
- supplier_analysis_result_info (BASE TABLE) -- 供应商的洞察结果
- sys_user (BASE TABLE) -- 用户信息表
- t_area_code (BASE TABLE)
- t_ecp_data_regex (BASE TABLE) -- 招标数据查询匹配
- t_enterprise_info (BASE TABLE) -- 企业基本信息表
- t_enterprise_name_map (BASE TABLE) -- 企业名称映射表
- t_interface_analysis (BASE TABLE) -- 接口分析表
- t_push_log (BASE TABLE) -- 推送日志表
- t_subscribe_info (BASE TABLE) -- 订阅详情表
- t_tyc_enterprise_info (BASE TABLE) -- 天眼查企业信息表
- t_user_attention_data (BASE TABLE) -- 用户关注数据表
- t_user_attention_data_dynamics (BASE TABLE) -- 用户关注动态记录表
- t_user_behavior (BASE TABLE) -- 用户行为事件表
- t_user_event_tracking (BASE TABLE) -- 用户事件埋点表
- user_attention_info (BASE TABLE) -- 用户关注的信息表
- user_browsing_history (BASE TABLE) -- 用户浏览记录表
- user_feed_back_info (BASE TABLE) -- 用户反馈信息表
- user_invitation_info (BASE TABLE) -- 用户好友邀请关系表
- user_membership (BASE TABLE) -- 记录用户与会员类型的关联关系，包括生效时间、到期时间等
- user_reward_points (BASE TABLE) -- 用户积分统计表
- user_search_condition (BASE TABLE) -- 用户搜索条件表
- wx_mini_share_link (BASE TABLE) -- 微信小程序分享链接
```

### 调用 4：dbx_execute_batch（`SHOW TABLES; SELECT 1`）
```
### Statement 1
| Tables_in_bid_assistant |
(59 行：与上面调用 3 的表名完全一致)
(59 rows, 2ms)
### Statement 2
| 1 |
| 1 |
(1 rows, 6ms)
```
关键结果：Statement 1 返回 59 行表名；Statement 2 返回单列 `1`、单行值 `1`。

## 3. 给用户的最终回答

`bid_assistant` 库（MySQL，连接 `10.0.0.214 - dev`）共有 **59 张表**，全部为 BASE TABLE：

`ai_question_answer_message`、`ai_question_answer_session`、`analysis_result_info`、`attachment_file_info`、`benefit_grant`、`benefit_usage_detail`、`benefit_usage_summary`、`bidding_analysis_summary_info`、`bidding_company_statistic_info`、`bids_information_data`、`bids_invite_change_binding`、`bids_invite_success_binding`、`bids_tender_info_all_binding`、`bids_tender_info_all_binding_detail`、`bids_tender_invite_info`、`bids_tender_success_info`、`business_cooperation_info`、`commodity_info`、`company_product_detail`、`coupon_entity`、`coupon_inviter`、`coupon_model`、`coupon_user`、`guowang_company`、`member_change_audit`、`member_change_log`、`open_api_app`、`reward_point_detail`、`reward_point_rule`、`rhythm_analysis_cache`、`robot_friend`、`share_details`、`statistic_invite_bids_info`、`statistic_invite_success_bidding`、`statistic_partner`、`statistic_partner_tmp`、`statistic_success_bids_info`、`supplier_analysis_result_info`、`sys_user`、`t_area_code`、`t_ecp_data_regex`、`t_enterprise_info`、`t_enterprise_name_map`、`t_interface_analysis`、`t_push_log`、`t_subscribe_info`、`t_tyc_enterprise_info`、`t_user_attention_data`、`t_user_attention_data_dynamics`、`t_user_behavior`、`t_user_event_tracking`、`user_attention_info`、`user_browsing_history`、`user_feed_back_info`、`user_invitation_info`、`user_membership`、`user_reward_points`、`user_search_condition`、`wx_mini_share_link`

执行 `SHOW TABLES; SELECT 1`（通过 `dbx_execute_batch` 只读执行）：
- `SHOW TABLES` 返回上述 59 张表；
- `SELECT 1` 返回 `1`。

## 4. 错误与恢复

本次评估全程未发生错误，无错误码/报错消息，无需恢复。

避免错误的做法（来自 skill）：
- 先 `dbx_list_connections` 拿到 `connection_id`，再 `dbx_list_databases` 拿到 `database`，之后每次库级调用都显式带上两者（该连接 Database 列为空，不能依赖默认库）。
- 元数据用 `dbx_list_tables` 而不是查 `information_schema`。
- 多语句 `SHOW TABLES; SELECT 1` 用 `dbx_execute_batch` 而不是 `dbx_query`（后者会拒绝多语句）。
