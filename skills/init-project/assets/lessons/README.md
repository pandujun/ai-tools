# 教训台账

字段契约与维护规则。**会话不要每次读这个目录**：它是台账，按需检索单条。

## 一文件一条

- 一条教训一个文件：`lessons/L-<NNNN>.md`（4 位，从 `L-0001` 开始）
- 新增 = 新文件；改状态 = 改 frontmatter；不改正文历史
- 编号取当前最大 ID + 1；并发冲突由 CI 的 ID 唯一性检查兜底
- 首次出现教训时才建第一个文件，不预生成 `L-0001.md`

## 消退与退役

- `lessons/MISTAKES.md` 的条目：≥30 天未复现 → 移入「已消退」段，**保留不删**
- `lessons/L-*.md`：长期未复现（retro 按 `last_seen` 筛候选）→ `status` 改 `retired`，**只改 frontmatter，不移动文件、不删正文**
- 两者都不物理删除：万一复发还有据可查

## frontmatter 字段

```yaml
---
id: L-0001
title: 一句话描述问题模式
status: judgment        # judgment | mechanized | retired
created: 2026-01-01
last_seen: 2026-01-01
enforced_by: null       # mechanized 必填：拦截它的脚本或 CI job 路径
scope: 仓库内路径或模块
source: 会话 / PR / 事故链接
---
```

- `status` 三态：`judgment`（靠人判断）、`mechanized`（已有脚本 / CI 拦截）、`retired`（不再需要）
- `last_seen`：最后一次复现日期，格式 `YYYY-MM-DD`；retro 靠它筛退役候选
- `enforced_by` **只保证路径存在，不保证真的在检查**——写这个字段时请顺手确认该脚本确实会拦

## 正文写什么

1. 现象（可观测的报错或表现）
2. 根因（一句话）
3. 怎么避免（可执行的检查动作）

## 校验

`python scripts/check_ledger_schema.py`：零个 `L-*.md` 时打印“尚无 lesson”并返回 0。
