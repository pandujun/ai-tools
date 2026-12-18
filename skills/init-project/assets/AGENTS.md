# AGENTS.md

本文件是 agent 在本仓库工作的锚点：改哪里、怎么改、范围边界。细节不重复，指向权威文档。

## 项目

- 名称：{{PROJECT_NAME}}
- 类型：{{PROJECT_TYPE_LABEL}}
- 骨架：v{{SKELETON_VERSION}}
- owner：{{OWNER}}

## 先做什么

1. 读 `docs/verification.md`：启动 / 测试 / 验收命令的唯一真源，CI 跑的命令必须能在这里找到原文。
{{SPEC_RULE}}
{{ARCH_RULE}}

## 命令

- 门禁：`python scripts/validate_assets.py && python scripts/check_ledger_schema.py`
- 安装 / 启动 / 测试 / 验收：见 `docs/verification.md`，不要在这里重复。

## 代码规范

- 只改与任务直接相关的文件，不顺手重构、不调无关格式。
- 删除 / 移动 / 重命名前先查引用与调用方；不确定先问。
- 不新增依赖；需要时先说明理由并征得同意。
- 异常必须处理或包装，不吞异常；注释只写“为什么”。

## 禁止事项

- 不读、不改、不打印 `.env` / 凭据 / 私钥。
- 不擅自 commit / push；改动留在工作区由人 review。
- 不把硬规则、精确契约、评测基线、已机械化教训写进语义记忆{{MEMORY_MAP_REF}}。

## 资产地图

<!-- ASSET_MAP:BEGIN 由 init-project 渲染，勿手改；新增文档请补一行 -->
{{ASSET_MAP}}
<!-- ASSET_MAP:END -->

## 已提升的硬规则

{{PROMOTED_RULES}}

提升门槛：同一模式出现 ≥3 次且无法机械化，才提升为这里的硬规则；每条带 `since` 与 `source`。

## 记忆纪律

- 会话**不要**每次读取 `lessons/`：它是台账，不是常读文档，按需检索。
{{MEMORY_OWNER_LINE}}

## 平台

- platform：{{PLATFORM}}　CI：{{CI_TYPE}}
- CODEOWNERS：{{CODEOWNERS_STATE}}
{{PLATFORM_LIMITS_LINE}}

## 附录：变更记录

- {{DATE}}：初始化 v0.1 骨架（init-project {{SKILL_VERSION}}，mode={{MODE}}）
