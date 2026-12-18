# 项目级 skill 规则

## 根目录

- DSH 扫描的项目级 skill 根是 `.dsh/skills` 与 `.agents/skills`。
- 不是 `.skill`，也不是 `.dsh/skill`；放错目录不会被加载，也不会报错。

## 目录形状

```
.dsh/skills/<skill-name>/
└── SKILL.md          # 唯一入口，YAML front matter 含 name / description
```

- 一个 skill 一个目录，目录名与 `name` 一致（kebab-case）。
- `README.md`、`_schema.md` 不要直接放在 `.dsh/skills/` 根下，会被当成 skill 目录扫描。

## 内容要求

- `description` 写“什么时候用”，不写“是什么”。
- 触发词、参数、步骤、失败语义写进正文，不要靠隐式约定。
- skill 引用的脚本与模板放在 skill 目录内，不依赖仓库其他路径。

## 维护

- 项目级 skill 随仓库走，改动需 review。
- 与 `AGENTS.md` 冲突时以 `AGENTS.md` 为准，并修正 skill。

## 附录：变更记录

- {{DATE}}：初始化（init-project {{SKILL_VERSION}}）
