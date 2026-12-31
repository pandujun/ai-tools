# Setup Project Skills — eval-2-legacy-custom (with_skill)

## 结论
按 `skills/setup-project-skills/SKILL.md` 完成仓库配置：旧路径 `.agents/prototype-preferences.md` 已迁至 `docs/design/prototype-preferences.md`（内容原样保留，git 识别为 100% rename），并在 `AGENTS.md` 中写入指向新路径的 `## Agent skills` 块。

## 探索结论
- 无 git remote（本地仓库），无 `docs/agents`、`GLOSSARY.md`、`docs/adr/`、无 `## Agent skills` 块 → 首次运行。
- 唯一既有产物是 `.agents/prototype-preferences.md`（185 字节）→ 该节按"已有偏好迁移"处理。
- 单一 bounded context。

## 创建 / 变更的文件
- `docs/design/prototype-preferences.md`：由 `.agents/prototype-preferences.md` 经 `git mv` 迁移，字节级未改动（暖色纸感 / 单栏居中 / 口语化 / Vue 3 + Vite / 冷色霓虹，无 TBD）。
- `AGENTS.md`：保留原有 `# Legacy Demo` 与 `## Coding notes`，追加 `## Agent skills` 四小节（Issue tracker / Triage labels / Domain docs / Prototype preferences），指向 `docs/design/prototype-preferences.md`。
- `docs/agents/issue-tracker.md`：本地 markdown 模板，issues 目录 `.scratch/`。
- `docs/agents/triage-labels.md`：默认五角色标签（`needs-triage`/`needs-info`/`ready-for-agent`/`ready-for-human`/`wontfix`），并补充一行说明本地 tracker 用 `Status:` 行记录。
- `docs/agents/domain.md`：单 context 规则（根 `GLOSSARY.md` + `docs/adr/`）。

## 决策
- Issue tracker 选本地 markdown（无 remote，按用户默认 `.scratch`），未创建 `.scratch/` 目录（按需由技能创建）。
- Triage 标签全用默认值，无覆盖。
- Domain docs 为 single-context，未创建 GLOSSARY.md / docs/adr（由 domain-modeling 技能按需懒创建）。
- 未改 `prototype-preferences.md` 任何字段，未用模板重新生成。

## 备注
- 执行了 `git mv`（重命名已在 index 中，处于 staged 状态），未执行任何 commit/push。
- 空目录 `.agents/` 因沙箱权限未能 `rmdir`，仍残留但已为空且不被 git 跟踪。
