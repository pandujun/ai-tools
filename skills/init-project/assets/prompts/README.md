# 提示词

一个提示词一个文件，命名 `<用途>.json`（或 `.md`，但同目录只用一种）。

## 契约

```json
{
  "id": "example",
  "version": "0.1",
  "spec_ref": null,
  "system": "TODO(owner): 系统提示词",
  "template": "TODO(owner): 用 [变量] 表示待填内容",
  "vars": ["变量"]
}
```

- 用 `[变量]` 占位，不要用双花括号（会与骨架渲染冲突）
- 改动提示词 = 改动行为，必须同步 `evals/cases/` 与基线
- `spec_ref` 指向对应 `docs/specs/<slug>`，无对应用例时写 null

## 版本

- 破坏性改动升主版本；措辞微调升次版本
- 旧版本留在 git 历史里，不在此目录并存多份
