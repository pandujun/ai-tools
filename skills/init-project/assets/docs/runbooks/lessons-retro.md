# 教训 retro（人工）

定期人工过一遍 `lessons/` 与已提升规则，决定退役、机械化、提升。**指标公式固定，不要临场改口径。**

## 什么时候做

- 每 2 周或每新增 10 条 lesson 一次，取先到者
- 发版前必做一次

## 步骤

1. 记录期初口径（期初 = 本轮开始前一刻）
2. 按 `last_seen` 筛出最近 90 天未复现的条目作为 `retired` 候选；确认后只改 frontmatter 的 `status: retired`，**不移动文件**
3. 扫描已提升规则中 `since` 超过 180 天的条目，逐条确认是否仍成立
4. 把满足“≥3 次且无法机械化”的模式提升为 `AGENTS.md` 里的硬规则，带 `since` 与 `source`
5. 结论记入 `docs/DECISIONS.md`

## 三个指标（公式写死）

- **新增 lesson 数** = 本期新建的 `lessons/L-*.md` 文件数
- **复现率** = 本期 `last_seen` 被更新的旧条目数 ÷ 期初非 retired 条目总数
  - 期初条目总数 < 10 时不解读复现率，只定性描述
- **机械化转化率** = 本期 `status` 从 `judgment` 变为 `mechanized` 的条目数 ÷ 期初 `judgment` 条目总数

## 输出

在 `docs/PROJECT_STATE.log.md` 记一行，写明三个指标数值与本期退役条目编号。

## 附录：变更记录

- {{DATE}}：初始化 retro 流程（init-project {{SKILL_VERSION}}）
