# Python 取证线索

按仓库语言为 Python 时读本文件（见 SKILL.md 的语言模块表）。适用于 Django / FastAPI / Flask / 库项目的技术选型、分层与事务方案、异步与类型约定。

- `pyproject.toml` / `requirements*.txt` / lock 文件（`uv.lock`、`poetry.lock`）里的依赖与版本、运行环境（uv / poetry / pdm / venv）
- Web 框架与 ORM：Django / FastAPI / Flask，Django ORM / SQLAlchemy / SQLModel，配置在 `settings.py` / `app/core/config.py` 的分层与 profile
- 事务边界：Django `transaction.atomic`（与 `ATOMIC_REQUESTS`）、SQLAlchemy `Session` 的 scope/commit/rollback、跨服务或跨库时的一致性方案
- 异步与并发：`asyncio` 事件循环使用范围、是否有阻塞调用（同步 HTTP/DB 驱动跑在 async 路径）、线程/进程池、任务队列（Celery/RQ/ARQ）
- 分层职责与命名：api/router、service、repository、schema(Pydantic)/model(ORM)、领域对象是否混用同一后缀
- 类型约定：`mypy`/`pyright` 是否启用、`Protocol`/`ABC`、`TypedDict`、是否广泛使用 `Any`
- 包边界与依赖方向：`src/` 布局、monorepo workspace member、内部共享包
- 迁移路径：Alembic / Django migrations、对外 API schema 变更、向后兼容策略
- 测试接缝与现状：pytest 布局与 fixture 约定、是否用 factory_boy/polyfactory、Testcontainers-python 或 docker compose

事实用真实源码与配置说话，不凭框架经验替用户拍板。
