# Python 关注点清单

按仓库语言为 Python 时读本文件（见 SKILL.md 的语言模块表），把这些关注点带进决策树：

- **包边界与依赖方向**：单包 / `src/` 布局 / monorepo workspace member 的拆分、共享内部包、导入方向（避免循环导入与 `utils.py` 万能模块）
- **ORM 会话与事务边界**：Django `transaction.atomic` / `ATOMIC_REQUESTS`，SQLAlchemy `Session` scope、commit/rollback、unit-of-work，session 在异步或后台任务中的生命周期
- **异步与并发**：用 `asyncio` 还是同步、事件循环里是否有阻塞调用（同步 HTTP/DB 驱动）、线程/进程池、后台任务队列（Celery/RQ/ARQ）及幂等
- **幂等与一致性**：唯一约束、幂等键、乐观锁/版本列、消息重复消费、跨服务最终一致
- **接口兼容与迁移路径**：对外 API schema（Pydantic/OpenAPI）变更、Alembic / Django migrations、向后兼容字段、旧接口下线条件
- **类型与接口约定**：`mypy`/`pyright` 严格度、`Protocol`/ABC/`TypedDict` 的取舍、`Any` 的使用边界、Pydantic schema 与领域对象的边界
- **可测试性与接缝位置**：测试在哪个 seam 上做、pytest fixture 与 fake/工厂的边界、是否用真实数据库（Testcontainers-python / docker compose）还是替身

按项目 `docs/agents/domain.md` 或 `AGENTS.md` 约定的路径落盘术语表与 ADR；没有约定再用默认路径。
