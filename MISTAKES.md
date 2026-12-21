# 错题本

每次任务首尾自查发现的问题记这里。seen 按天计，不按次数计。
规则字段必须可判定（附命令或路径），写不出判定方式的先进「观察段」。
固化后的教训写进 AGENTS.md，本文件只留一行索引。

## 未消退

### M-002 跑门禁前先确认解释器是 python 还是 python3
- 规则：执行前 `command -v python >/dev/null && PY=python || PY=python3`，再用 `$PY scripts/<x>.py` 跑门禁；直接照抄文档里的 `python` 在无该别名的机器上会 `command not found`（exit 127）
- 原因：按 `AGENTS.md` 门禁行原样执行 `python scripts/validate_assets.py`，本机只有 `python3`，三个脚本全 127 空跑
- 证据：2026-12-21 本轮改造收尾，`bash: python: command not found` ×3
- seen：2026-12-21

### M-001 CI 工作流引用了不进版本库的骨架文件
- 规则：CI 工作流里每条 `python scripts/<x>.py` 引用的脚本，`git ls-files scripts/<x>.py` 必须有输出、且 `git check-ignore -q scripts/<x>.py` 退出码非 0；任一不满足即 runner 上无此文件，`guard` job 必红（exit 2）
- 原因：init-project 的 `--gitignore ignore` 模式把骨架生成物逐条写进 `.git/info/exclude`（本仓库第 29–32 行排除了 4 个门禁脚本），但同一模式下生成的 CI 仍引用这些脚本；`self_check()` 只查脚本在磁盘上存在，不查是否被排除，`audit_ignored()` 的关键文件清单也不含 `scripts/*.py`
- 证据：2026-12-18 删除 `.github/workflows/ci.yml` 的 `guard` job；`.git/info/exclude:29-32`；`.bootstrap.json` 的 `"gitignore": "ignore"`
- seen：2026-12-18

## 观察段

## 已固化

- OBS-001 硬防护兜底误伤 git 仓库根目录 → `skills/lesson-capture/scripts/guard_target.py` 兜底命中时放行工作树根 · [机械] `tests/test_mistake_review.py`

## 已休眠
