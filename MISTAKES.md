# 错题本

每次任务首尾自查发现的问题记这里。seen 按天计，不按次数计。
规则字段必须可判定（附命令或路径），写不出判定方式的先进「观察段」。
固化后的教训写进 AGENTS.md，本文件只留一行索引。

## 未消退

### M-004 改运行约定只改 README，脚本 docstring 与 --help 里的旧示例留着
- 规则：改用法示例或解释器/环境约定后，`grep -rn "python3 tools/pys" README.md tools/pys | grep -v "/usr/bin/python3"` 必须无输出；新增脚本时同一命令也要为空，即示例统一写 `/usr/bin/python3`
- 原因：README 要求用 `/usr/bin/python3`，但 `skills.py` 的 docstring 示例、`--help` 都还是裸 `python3`，用户按 docstring 跑就再撞 CA 证书错误；用户第二次指出「这个你不同步修改吗」
- 证据：2026-12-22 `skills.py:5-9` 与 README:26 不一致
- seen：2026-12-22

### M-003 README 的 CLI 示例没写执行目录，用户按相对路径在子目录跑直接 ENOENT
- 规则：`README.md` 每条示例命令所在小节必须显式写明执行目录（仓库根或脚本所在目录），或命令本身不依赖 cwd；判定 `grep -n 'python3 tools/pys/' README.md` 命中的每个代码块，其小节内要有「仓库根执行」或「任意目录执行」之一
- 原因：`dsh_sync.py` 一节只给了 `tools/pys/dsh_sync.py` 这种仓库根相对路径，用户在 `tools/pys/` 里执行，路径被拼成 `tools/pys/tools/pys/dsh_sync.py`
- 证据：2026-12-22 用户执行报 `can't open file '.../tools/pys/tools/pys/dsh_sync.py'`
- seen：2026-12-22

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
