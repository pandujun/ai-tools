# setup-project-skills：初始化结果摘要

探测结论：**首次运行（first run）**。仓库仅有 `README.md` 与 `.git`，无 remote（`git remote -v` 为空）、无既有 `AGENTS.md`、无 `docs/agents/`、无 `GLOSSARY*.md`/`docs/adr/`、无 `.agents/prototype-preferences.md`，仅一个 bounded context；仓库内未安装 `triage` skill（标签表仍照写，`to-spec`/`to-tickets` 需要 `ready-for-agent`）。按用户预授权，全部采用推荐项，未提问。

## 创建的文件（均在 repo 内，未提交）

| 文件 | 内容要点 |
| --- | --- |
| `AGENTS.md` | 新建；含 `## Agent skills` 及 Issue tracker / Triage labels / Domain docs / Prototype preferences 四个子节，指针指向 `docs/agents/*.md` |
| `docs/agents/issue-tracker.md` | 本地 markdown tracker，issues 目录为默认 `.scratch/`；含 `.scratch/<feature>/spec.md`、`issues/NN-<slug>.md`、`Status:` 行、`## Comments`、wayfinding 约定 |
| `docs/agents/triage-labels.md` | 默认五项映射：`needs-triage` / `needs-info` / `ready-for-agent` / `ready-for-human` / `wontfix` 各自同名 |
| `docs/agents/domain.md` | 明确写明 **single-context**：根目录一个 `GLOSSARY.md` + 一个 `docs/adr/`；保留消费规则（读取时机、静默缺失、术语一致、ADR 冲突显式标注） |
| `docs/agents/prototype-preferences.md` | 纯模板内容；Visual style / Layout and interaction / Content tone / Tech stack / Anti-examples 及 Metadata 全部 `TBD`，无落盘/复制指令 |

## 决策记录

- **A 问题跟踪**：本地 markdown（个人本地仓库、无远程），目录采用默认 `.scratch/`，未写入额外目录配置。
- **B Triage 标签**：保留默认五项，不做重映射；本地 tracker 下角色以 issue 文件顶部 `Status:` 行记录（已在标签表与 tracker 文档中互相说明）。
- **C 域文档**：单 context，直接按默认写出，未询问。
- **D 原型偏好**：路径为默认 `docs/agents/prototype-preferences.md`，已在 `AGENTS.md` 记录指针；内容全 `TBD`，后续可随时补填。
- **未做**：未创建 `.agents/prototype-preferences.md`；未执行 `git commit` / `git push`（工作区改动仅为新增 `AGENTS.md` 与 `docs/agents/`）。

## 后续

可直接编辑 `docs/agents/*.md` 及 `docs/agents/prototype-preferences.md`；重新运行本 skill 会保留既有选择、只补缺口。
