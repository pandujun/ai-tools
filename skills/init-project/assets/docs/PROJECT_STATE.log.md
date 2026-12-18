# 会话日志（append-only）

每完成一次有产出的会话追加一行，不修改历史行。格式固定，便于 grep 与人工 retro。

## 格式

`YYYY-MM-DD | <会话摘要，一句话> | 下一步：<一句话或“无”>`

## 日志

- {{DATE}} | 初始化 v0.1 骨架（init-project {{SKILL_VERSION}}，mode={{MODE}}） | 下一步：填 TODO(owner)

## 约束

- 只追加，不删不改。
- 不写凭据、真实用户数据、内部口令。
- 超过 300 行时，把 6 个月前的段落归档到 `docs/archive/`，在归档文件头注明区间。
