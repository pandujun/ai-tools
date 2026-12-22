# 错题本

每次任务首尾自查发现的问题记这里。seen 按天计，不按次数计。
规则字段必须可判定（附命令或路径），写不出判定方式的先进「观察段」。
固化后的教训写进 AGENTS.md，本文件只留一行索引。

## 未消退

### M-002 探测 GitHub API 不先带 token，把匿名限额耗光
- 规则：任何对 `api.github.com` 的脚本或手工探测，先取 `gh auth token` 并带 `Authorization: Bearer`；开工前跑 `curl -s -H "Authorization: Bearer $(gh auth token)" https://api.github.com/rate_limit` 确认 `resources.core.remaining` 足够本次请求数。匿名限额仅 60/小时，耗尽后同一 IP 下所有后续调用（包括用户自己跑的脚本）都 403
- 原因：本轮为验证 GitHub/Gitee 各端点连续探测数十次，全部走匿名限额，把 60/小时打满；随后用户执行 `skills.py add ...` 直接报「GitHub API 限额已用尽」，需改用 `GITHUB_TOKEN` 重跑
- 证据：2026-12-22 匿名 `remaining=0`、`used=60`、`reset 14:20`；带 `gh auth token` 时 `limit=5000 remaining=4996`
- seen：2026-12-22

### M-001 CI 工作流引用了不进版本库的骨架文件
- 规则：CI 工作流里每条 `python scripts/<x>.py` 引用的脚本，`git ls-files scripts/<x>.py` 必须有输出、且 `git check-ignore -q scripts/<x>.py` 退出码非 0；任一不满足即 runner 上无此文件，`guard` job 必红（exit 2）
- 原因：init-project 的 `--gitignore ignore` 模式把骨架生成物逐条写进 `.git/info/exclude`（本仓库第 29–32 行排除了 4 个门禁脚本），但同一模式下生成的 CI 仍引用这些脚本；`self_check()` 只查脚本在磁盘上存在，不查是否被排除，`audit_ignored()` 的关键文件清单也不含 `scripts/*.py`
- 证据：2026-12-18 删除 `.github/workflows/ci.yml` 的 `guard` job；`.git/info/exclude:29-32`；`.bootstrap.json` 的 `"gitignore": "ignore"`
- seen：2026-12-18

## 观察段

## 已固化

- OBS-001 硬防护兜底误伤 git 仓库根目录 → `skills/lesson-capture/scripts/guard_target.py` 兜底命中时放行工作树根 · [机械] `tests/test_mistake_review.py`

## 已休眠
