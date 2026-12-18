# 评测

四个目录各管一件事，不要混放。

| 目录 | 放什么 | 谁维护 |
|---|---|---|
| `cases/` | 评测用例，一个场景一个文件 | 需求方 + owner |
| `graders/` | 判分逻辑（脚本 / 规则 / 模型打分器） | owner |
| `baselines/` | 基线结果，用于对比回归 | owner，**变更需审批** |
| `results/` | 每次运行产物 | 自动生成 |

## 用例契约

`cases/<name>.json`：

```json
{
  "id": "case-0001",
  "spec_ref": "docs/specs/<slug>",
  "prompt_ref": "prompts/<name>.json",
  "input": {},
  "expect": {}
}
```

- `spec_ref`：指向 `docs/specs/` 下同名目录；**最小用例允许为 null**
- `prompt_ref`：可为空；非空时必须能解析到文件
- 样本量：验证单个逻辑分支只构造 1 条触发数据，不做全量堆砌

## 基线规则

- 基线变更 = 重新定义“什么是好”，必须 CODEOWNERS 审批 + `docs/DECISIONS.md` 留记录
- 不许为了让 CI 变绿直接改基线；先说明为什么旧基线不对

## 阈值与失败处理

- 阈值 TODO(owner): 填写（通过率、延迟、成本上限）
- 失败时先判断是模型退化还是用例 / 基线本身过期；后者先修基线并留记录
- 允许 flaky 重试 1 次，连续两次失败按真失败处理

## 结果

- `results/` 不入库大文件；只保留摘要 JSON
- 结果里带：run id、commit、基线版本、通过率
