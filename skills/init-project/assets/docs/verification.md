# 验证与命令（唯一真源）

本文件是启动 / 测试 / 验收命令的唯一真源。CI 里出现的命令必须能在这里找到原文；改命令先改这里，再改 CI。

## 前置

- Python 3.10+；仓库脚本只依赖标准库，不要为跑通脚本新增依赖。
- 其他前置：TODO(owner): 填写（运行时版本、外部服务、模型 key 等）

## 安装

```bash
TODO(owner): 填写依赖安装命令；无依赖的项目写“无”
```

## 启动

```bash
TODO(owner): 填写启动命令与默认端口
```

## 测试

```bash
TODO(owner): 填写测试命令
```

## 门禁（必须全绿）

```bash
python scripts/validate_assets.py
python scripts/check_ledger_schema.py{{VERIFY_EXTRA_GATES}}
```

## 验收

- 门禁全绿。
- 行为改动附证据：命令、输入、实际输出、结论。
- 未验证项在交付说明里显式写出，不写成“应该没问题”。

## secret scan（本地建议）

平台 CI 的 secret scan 见平台配置；Gitee 无 CI 级扫描，建议本地 pre-commit 执行：

```bash
docker run --rm -v "$PWD:/repo" zricethezav/gitleaks:latest detect --source=/repo --no-git --redact
```

## 附录：变更记录

- {{DATE}}：初始化命令真源（init-project {{SKILL_VERSION}}）
