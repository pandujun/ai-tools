# 契约

每个对外工具 / 接口一份 JSON Schema，放在本目录，文件名 = 工具名。

## 要求

- 版本：schema 内写 `version`；破坏性变更升主版本
- 权限：写清调用方需要什么权限，谁能调
- 错误语义：列出可能的错误码与触发条件，不允许只写“失败”
- 测试：每个契约至少一条用例，放在 `evals/cases/` 或单测里

## 示例

结构见本目录的 `*.schema.json`；传 `--with-contracts` 时 init-project 会生成一份 `example.schema.json` 作示例。

## 与 agent-card 的一致性

`scripts/check_contracts.py` 在 `cards/agent-card.yaml` 存在时，会校验 card 里声明的工具都能在本目录找到对应契约。
