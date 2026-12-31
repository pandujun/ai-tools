# setup-project-skills 初始化结果

## 探索结论
- 仓库为本地 git 仓库，无任何 remote（`.git/config` 无 remote 配置），仅有 `README.md`。
- 不存在 `AGENTS.md`、`docs/agents/`、`GLOSSARY*.md`、`CONTEXT*.md`、`docs/adr/`、`.agents/prototype-preferences.md`。
- 单 bounded context（默认 single-context）。
- 本机未安装 `triage` skill（`~/.workbuddy/skills` 与 `~/.dsh/skills` 中均无 `triage`），因此按 SKILL.md 跳过 Section B：不创建 `docs/agents/triage-labels.md`，`AGENTS.md` 中也不写 `### Triage labels` 小节。用户提到的“默认五项 triage 标签”待 `triage` 安装后再补即可。

## 决策
- Issue tracker：本地 markdown，默认目录 `.scratch/`（记录于 `docs/agents/issue-tracker.md`，未改默认目录）。
- Triage 标签：跳过（`triage` skill 未安装）。
- Domain docs：single-context（根 `GLOSSARY.md` + `docs/adr/`）。
- Prototype preferences：按模板生成，所有条目保持 `TBD`（用户确认暂留 TBD）。

## 新建文件（均在 repo 内）
- `AGENTS.md`：新增 `## Agent skills` 块（Issue tracker / Domain docs / Prototype preferences 指针）。
- `docs/agents/issue-tracker.md`：由 `issue-tracker-local.md` 模板生成（本地 markdown，`.scratch/`）。
- `docs/agents/domain.md`：由 `domain.md` 模板生成（单 context 消费规则）。
- `.agents/prototype-preferences.md`：由 `prototype-preferences.md` 模板生成，全部 `TBD`（去掉了面向 setup 流程的 setup note 引用块）。

## 未创建
- `docs/agents/triage-labels.md`（`triage` skill 未安装）。
- `.scratch/` 目录（按需由后续 skill 创建）。

## 备注
- 未执行 git commit/push；改动为未跟踪新文件。
- 后续可直接编辑 `docs/agents/*.md` 与 `.agents/prototype-preferences.md`；`TBD` 项可随了解逐步填写。仅当要切换 issue tracker 或重来时需重跑本 skill。
