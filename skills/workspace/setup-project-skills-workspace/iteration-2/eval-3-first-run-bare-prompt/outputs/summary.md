# setup-project-skills 初始化总结

## 探测结论（首次运行 / first run）

- 仓库几乎为空：仅 `README.md`（"Demo Repo — A small local project."）和一次初始提交 `3729e63 init`，分支 `main`，工作区干净。
- **无 git remote**（`git remote -v` 为空，`.git/config` 中没有任何 remote 段）。
- 没有任何既有配置：无 `AGENTS.md`（也无 `.claude` 等 Claude Code 指令文件）、无 `docs/agents/`、无 `GLOSSARY.md` / `GLOSSARY-MAP.md` / `CONTEXT.md` / `CONTEXT-MAP.md`、无 `docs/adr/`、无 `.scratch/`、无 `.agents/prototype-preferences.md`、无 `docs/agents/prototype-preferences.md`。
- 同级 `skills/` 目录下**没有**安装 `triage` skill（但 `to-spec` / `to-tickets` 存在，仍需要 triage 标签文件）。
- 只有单一 bounded context（一个很小的本地项目），无多上下文迹象。
- 结论：**首次运行**，需要从零创建全部配置。

## 创建的文件（均在目标仓库内，未执行 git commit/push）

| 文件 | 来源 | 说明 |
| --- | --- | --- |
| `AGENTS.md` | 新建 | 写入 `## Agent skills` 块（Issue tracker / Triage labels / Domain docs / Prototype preferences 四个子节及指针） |
| `docs/agents/issue-tracker.md` | `skills/setup-project-skills/issue-tracker-local.md` | 本地 Markdown issue tracker 约定 |
| `docs/agents/triage-labels.md` | `skills/setup-project-skills/triage-labels.md` | 五角色默认标签映射表 |
| `docs/agents/domain.md` | `skills/setup-project-skills/domain.md` | 单上下文域文档消费规则 |
| `docs/agents/prototype-preferences.md` | `skills/setup-project-skills/prototype-preferences.md` | prototype 偏好模板，各节保持 `TBD`（无任何已确认内容） |

未创建：`GLOSSARY.md`、`docs/adr/`（按 `domain.md` 约定由 `domain-modeling` skill 懒创建）；未创建 `.scratch/` 目录（本地 tracker 首次发布 issue 时自动创建）。

## 各节选择与理由

- **A. Issue tracker → 本地 Markdown（`.scratch/`）**：仓库没有 remote、没有任何既有 tracker 约定，GitHub/GitLab 均无对应宿主可连；按 skill 默认姿态，无 remote 的仓库推荐本地 Markdown，issues 目录用默认 `.scratch/`，无需额外记录非默认目录。
- **B. Triage 标签 → 保持默认五个标签**：`needs-triage` / `needs-info` / `ready-for-agent` / `ready-for-human` / `wontfix`，label 字符串与角色名一致。按用户"都按推荐的来"授权，直接取推荐值 "yes"；本地 tracker 不需要创建标签，状态以 issue 文件内 `Status:` 行记录。
- **C. Domain docs → 单上下文（single-context）**：仓库只有一个很小的项目、单一 bounded context，按默认写为根级 `GLOSSARY.md` + `docs/adr/`，无需向用户确认。
- **D. Prototype preferences → 路径 `docs/agents/prototype-preferences.md`**：`AGENTS.md` 尚不存在、仓库无自定义位置约定，采用默认路径；首次运行按模板原样写入，未作任何猜测，各节（Visual style / Layout and interaction / Content tone / Tech stack / Anti-examples / Metadata）保留 `TBD`，待后续按需填写。已在 `AGENTS.md` 中记录指向该文件的指针。
- **AGENTS.md 语言与格式**：`AGENTS.md` 需新建；仓库 `README.md` 为英文，故 `## Agent skills` 块使用英文和模板的原始标题风格。

## 后续

可直接编辑 `docs/agents/*.md` 与 `docs/agents/prototype-preferences.md`（其 `TBD` 项可逐步补充）；再次运行 `setup-project-skills` 会保留现有选择并补齐缺口。
