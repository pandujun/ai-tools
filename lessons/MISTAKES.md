# 错题本

每次任务首尾自查发现的问题记这里（待观察池）。seen 按天计，不按次数计。
规则字段必须可判定（附命令或路径），写不出判定方式的先进「观察段」暂存。
拍板升格后的教训见同目录 lessons/L-<NNNN>.md（字段契约见 lessons/README.md）。

## 未消退

（未消退段内条目按时间倒序排列：最新记的在段首，向下递减。）

### M-001 CI 工作流引用了不进版本库的骨架文件
- 规则：CI 工作流里每条 `python scripts/<x>.py` 引用的脚本，`git ls-files scripts/<x>.py` 必须有输出、且 `git check-ignore -q scripts/<x>.py` 退出码非 0；任一不满足即 runner 上无此文件，`guard` job 必红（exit 2）
- 原因：init-project 的 `--gitignore ignore` 模式把骨架生成物逐条写进 `.git/info/exclude`（本仓库第 29–32 行排除了 4 个门禁脚本），但同一模式下生成的 CI 仍引用这些脚本；`self_check()` 只查脚本在磁盘上存在，不查是否被排除，`audit_ignored()` 的关键文件清单也不含 `scripts/*.py`
- 证据：2026-12-18 删除 `.github/workflows/ci.yml` 的 `guard` job；`.git/info/exclude:29-32`；`.bootstrap.json` 的 `"gitignore": "ignore"`
- seen：2026-12-18

## 观察段
（写不出判定方式的疑因，OBS-XXX，暂存；成熟后按「问题归属分流」定层级）

### OBS-001 硬防护兜底规则把「项目根目录名恰好是 skills」当成宿主 skill 加载目录
- 现象：`python3 skills/lesson-capture/scripts/guard_target.py lessons/MISTAKES.md --json` 返回 `safe: false`，reason 为「`$HOME` 下的 skill 目录段」，退出码 1，按 skill 流程本应停止创建错题本
- 待定：兜底规则以「路径以 `$HOME` 开头且任一路径段是 `skills` / `skills.custom`」判定（`skills/lesson-capture/scripts/guard_target.py` 的 `SKILL_DIRS`），其注释假设「项目内的 `skills/` 源码目录在 `$HOME` 之外」；本仓库项目根 `/Users/edy/IdeaProjects/pandj/skills` 位于 `$HOME` 之下且目录名合法，假设不成立。尚需确认判定方式：应在「目标是 git 仓库的项目根（`git rev-parse --show-toplevel` 命中且与目标同目录）」时放行兜底规则，但这条本身要等误伤被复现 ≥2 次、并与宿主 skill 目录族的边界核对清楚后才敢写成硬规则
- 首记：2026-12-18

## 已消退
（≥30 天未复现的条目移到这里，保留不删）
