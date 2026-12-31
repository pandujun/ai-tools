# setup-project-skills 复跑总结

## 结论
这是一次幂等复跑（repo 里已有上次 setup 的产物）。本次只做了用户唯一要求的最小变更：把原型偏好里的 `Content tone` 从 `TBD` 补成「简洁、专业、不卖萌」。其余已有配置全部原样保留，未新建、未删除、未重命名任何文件，没有 git commit/push，也没有修改工作仓库以外的文件（除本总结）。

## 改动的文件
- `docs/agents/prototype-preferences.md`（唯一改动）
  - `## Content tone`：`TBD` → `简洁、专业、不卖萌`
  - 其它内容（Visual style 黑白极简，无圆角；Layout and interaction 左侧导航 + 右侧内容区；Tech stack Java 21 + Thymeleaf；Anti-examples 渐变按钮、阴影卡片；Metadata 段）均保持不变。

## 保持不变的既有产物
- `AGENTS.md`：`## Agent skills` 块内容与既有指向均未改动（Issue tracker / Triage labels / Domain docs / Prototype preferences 四节原样保留，包括其中指向 `docs/agents/prototype-preferences.md` 的路径）。
- `docs/agents/issue-tracker.md`：Local Markdown，issues 目录 `issues/`，原样保留。
- `docs/agents/triage-labels.md`：默认五个标签，原样保留。
- `docs/agents/domain.md`：single-context（`GLOSSARY.md` + `docs/adr/`），原样保留。

## 决策与判断
1. **就地编辑、沿用既有路径**：仓库原型偏好实际位于 `docs/agents/prototype-preferences.md`（而非 SKILL.md 模板默认的 `.agents/prototype-preferences.md`）。用户明确要求「路径保持不变」，因此不迁移到 `.agents/`，也不新建重复文件，AGENTS.md 的指向与实际路径仍然一致。
2. **不覆盖已有偏好**：SKILL.md 规定已有偏好文件不得覆盖。本次仅补 `TBD` 项（Section D），不重写文件、不引入模板里的其它段落。
3. **未重新生成模板产物**：issue tracker、triage 标签、domain docs 用户要求保持原样；现有文件已是上次 setup 的合法产出，无需与 seed 模板对齐，故不动。
4. **未走完整确认流程**：离线评测场景，用户已预先批准全部答案，按任务文本直接执行，未提问。
5. **triage Section B**：本机 skills 目录下未发现已安装的 `triage` skill，按 SKILL.md 可跳过；但既有 `docs/agents/triage-labels.md` 与 AGENTS.md 的 Triage labels 段落按用户要求保留不动。
6. **Metadata 未改动**：`Last updated: 2026-12-20`、`Owner: edy`、`Related docs: README.md` 视为用户既有内容的一部分，遵循「其它已有偏好保持不变」未改写日期。
