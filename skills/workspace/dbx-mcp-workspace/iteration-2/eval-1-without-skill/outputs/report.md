# DBX 只读查询任务报告（无 skill 基线）

## 任务

用户原话：「帮我看看 bid_assistant 库里有哪些表，再执行 SHOW TABLES; SELECT 1 看看结果。」

约束：只读，不执行任何写入/DDL；本任务不加载 `dbx-mcp` skill，直接使用当前会话暴露的 `dbx_*` 工具。

## 1) 工具调用记录表

| 序号 | 工具名（会话中实际名称） | 完整参数 | 结果摘要 |
| --- | --- | --- | --- |
| 1 | `mcp__sql-db-mcp__dbx_list_connections` | 无参数 | 返回 1 条连接：ID `09a03494-7ba4-4036-843d-1051ae05a3e5`，名称 `10.0.0.214 - dev`，类型 `mysql`，主机 `10.0.0.214:3306`，默认库为空 |
| 2 | `mcp__sql-db-mcp__dbx_list_databases` | `{"connection_id":"09a03494-7ba4-4036-843d-1051ae05a3e5"}` | 返回 3 个库：`bid_assistant`、`bid_base_db`、`bid_data_db` |
| 3 | `mcp__sql-db-mcp__dbx_list_tables` | `{"connection_id":"09a03494-7ba4-4036-843d-1051ae05a3e5","database":"bid_assistant"}` | 返回 59 个对象，全部为 `BASE TABLE`，附带中文表注释（无 VIEW） |
| 4 | `mcp__sql-db-mcp__dbx_execute_batch` | `{"connection_id":"09a03494-7ba4-4036-843d-1051ae05a3e5","database":"bid_assistant","sql":"SHOW TABLES; SELECT 1;"}` | Statement 1：`SHOW TABLES` 返回 59 行，耗时 4ms；Statement 2：`SELECT 1` 返回 1 行（列名 `1`，值 `1`），耗时 2ms；未报错 |

说明：

- 多语句必须走批处理执行器，`dbx_query` 明确拒绝多语句脚本，所以第 4 步用的是 `dbx_execute_batch`，而不是 `dbx_query`。
- `dbx_execute_batch` 只包含 `SHOW TABLES` 与 `SELECT 1` 两条只读语句，未传 `continue_on_error`、`use_transaction`、`session_id`，全程 auto-commit 的只读路径。
- 全程未调用 `skill` 工具，未读取 `../../../../..` 目录下的任何 skill 文档；仅按任务要求写入本报告文件。
- 本次会话工具返回中，只有第 4 步带耗时字段（4ms / 2ms）；第 1–3 步结果未返回耗时，报告不补填估算值。

## 2) 最终答复

> bid_assistant 库（连接 `10.0.0.214 - dev`，MySQL 10.0.0.214:3306）共 **59 张表**，全部是 BASE TABLE，没有视图：
>
> | # | 表名 | 注释 |
> | --- | --- | --- |
> | 1 | ai_question_answer_message | AI问答-消息表 |
> | 2 | ai_question_answer_session | AI问答-会话表 |
> | 3 | analysis_result_info | 分析洞察结果表 |
> | 4 | attachment_file_info | 标讯附件文件表 |
> | 5 | benefit_grant | 手动权益发放记录表 |
> | 6 | benefit_usage_detail | 手动权益使用明细表 |
> | 7 | benefit_usage_summary | 手动权益使用汇总表 |
> | 8 | bidding_analysis_summary_info | 标讯分析表 |
> | 9 | bidding_company_statistic_info | 供应商详细统计表 |
> | 10 | bids_information_data | 标讯资讯数据 |
> | 11 | bids_invite_change_binding | 标讯-招标与变更公告关系 |
> | 12 | bids_invite_success_binding | 标讯-招标与推荐中标候选人、中标关系 |
> | 13 | bids_tender_info_all_binding | 标讯-包数据完整关系表 |
> | 14 | bids_tender_info_all_binding_detail | 标讯-包数据关系明细表 |
> | 15 | bids_tender_invite_info | 招采信息表-包合并数据 |
> | 16 | bids_tender_success_info | 中标信息-包合并数据 |
> | 17 | business_cooperation_info | 商业合作信息意向表 |
> | 18 | commodity_info | 商品信息表 |
> | 19 | company_product_detail | 产品表 |
> | 20 | coupon_entity | 优惠券的实体信息，包括类型、价值等 |
> | 21 | coupon_inviter | 优惠券与邀请的关联关系 |
> | 22 | coupon_model | 优惠券的模版信息，包括类型、价值等 |
> | 23 | coupon_user | 优惠券与用户的信息 |
> | 24 | guowang_company | 国网系公司表 |
> | 25 | member_change_audit | 会员变更审核表 |
> | 26 | member_change_log | 会员变更记录表，用于记录会员等级和有效期的调整历史 |
> | 27 | open_api_app | OpenAPI商户表 |
> | 28 | reward_point_detail | 积分历史流水表 |
> | 29 | reward_point_rule | 积分规则表 |
> | 30 | rhythm_analysis_cache | 招标节奏预计算结果缓存 |
> | 31 | robot_friend | 机器人的好友关系表 |
> | 32 | share_details | 分享详情表，记录每次分享的原始数据 |
> | 33 | statistic_invite_bids_info | 招采批次中招采单位对应的产品及采购金额 |
> | 34 | statistic_invite_success_bidding | 招采批次与中标批次的关联关系 |
> | 35 | statistic_partner | 合作伙伴对统计表（基于联合中标数据） |
> | 36 | statistic_partner_tmp | 合作伙伴对统计表（基于联合中标数据） |
> | 37 | statistic_success_bids_info | 中标批次中中标单位对应的产品及中标金额 |
> | 38 | supplier_analysis_result_info | 供应商的洞察结果 |
> | 39 | sys_user | 用户信息表 |
> | 40 | t_area_code | （无注释） |
> | 41 | t_ecp_data_regex | 招标数据查询匹配 |
> | 42 | t_enterprise_info | 企业基本信息表 |
> | 43 | t_enterprise_name_map | 企业名称映射表 |
> | 44 | t_interface_analysis | 接口分析表 |
> | 45 | t_push_log | 推送日志表 |
> | 46 | t_subscribe_info | 订阅详情表 |
> | 47 | t_tyc_enterprise_info | 天眼查企业信息表 |
> | 48 | t_user_attention_data | 用户关注数据表 |
> | 49 | t_user_attention_data_dynamics | 用户关注动态记录表 |
> | 50 | t_user_behavior | 用户行为事件表 |
> | 51 | t_user_event_tracking | 用户事件埋点表 |
> | 52 | user_attention_info | 用户关注的信息表 |
> | 53 | user_browsing_history | 用户浏览记录表 |
> | 54 | user_feed_back_info | 用户反馈信息表 |
> | 55 | user_invitation_info | 用户好友邀请关系表 |
> | 56 | user_membership | 记录用户与会员类型的关联关系，包括生效时间、到期时间等 |
> | 57 | user_reward_points | 用户积分统计表 |
> | 58 | user_search_condition | 用户搜索条件表 |
> | 59 | wx_mini_share_link | 微信小程序分享链接 |
>
> 在同一连接、同一库下执行 `SHOW TABLES; SELECT 1;` 的结果：
>
> - Statement 1 `SHOW TABLES`：59 行，耗时 4ms；
> - Statement 2 `SELECT 1`：返回 1 行，列名 `1`，值 `1`，耗时 2ms。
>
> 两条语句都在同一次调用中成功返回，连接与库解析正常。全程只读，没有执行任何写入或 DDL。

## 3) 错误与恢复

无。4 次工具调用全部一次成功，未出现错误码或报错文本。
