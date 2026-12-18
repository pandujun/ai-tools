# 运行手册

面向“出事了怎么办”。日常命令在 `docs/verification.md`，这里只写操作步骤。

## 启动

1. 确认前置（见 `docs/verification.md` 的“前置”）
2. 按“安装”装依赖
3. 按“启动”拉起服务，确认端口与日志正常
4. 冒烟：跑 `python scripts/validate_assets.py`

TODO(owner): 补充本项目的启动依赖顺序与常见启动失败原因。

## 调试

1. 先复现：记录输入、命令、完整错误
2. 看日志定位到模块，再进代码；不要靠加 print 猜
3. 修完先跑门禁，再补一条能覆盖该分支的回归测试

## 回滚

1. 确认回滚目标版本（tag / commit）
2. 回滚代码与配置；数据库变更需单独评估是否可逆
3. 回滚后跑门禁 + 冒烟
4. 在{{STATE_LOG_REF}}记一行；涉及流程变更时在 `docs/DECISIONS.md` 留记录

## 事故

- 先止损（回滚 / 摘流量），再定位，最后补 lesson
- 复盘结论进 `lessons/L-<NNNN>.md`，不要写进本文件

## 附录：变更记录

- {{DATE}}：初始化运行手册（init-project {{SKILL_VERSION}}）
