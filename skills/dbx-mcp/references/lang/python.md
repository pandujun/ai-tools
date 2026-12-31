# Python / Django ORM / SQLAlchemy 业务核对

按仓库语言为 Python 时读本文件（见 SKILL.md 的「业务核对」表）。下列机制都会让 DBX 裸表结果与业务接口不一致：

- **软删除**：Django 的 `objects = SoftDeleteManager()` / `deleted_at` 过滤，或 SQLAlchemy 自定义 query/event 会让默认查询排除已删除行；裸表会看到全部行，条数或存在性不同不一定是接口漏查/多查。
- **租户/多租户过滤**：django-tenants、`tenant_id` 过滤 manager、SQLAlchemy `with_loader_criteria` 或多数据库路由（`DATABASE_ROUTERS`）；先确认当前租户与连接，别把裸表里的其他租户记录当作隔离失效。
- **分页**：DRF `PageNumberPagination` / FastAPI `limit/offset`、`count()` 与 join/`DISTINCT` 的组合可能与裸表 `COUNT(*)` 不一致；核对实际执行的 count 查询与过滤条件。
- **自动字段**：Django `auto_now`/`auto_now_add`、`TimeStampedModel`、SQLAlchemy `default`/`onupdate` 与数据库默认值只在约定写入路径生效；裸表缺值或默认值不同，先确认写入链路。
- **乐观锁**：Django `select_for_update()`、`F()` 表达式更新、SQLAlchemy `version_id_col` 只在 ORM 路径生效；裸表更新绕过版本校验，手工核对时也会漏看版本值。
- **事务与读取副本**：`ATOMIC_REQUESTS`、`transaction.atomic`、SQLAlchemy `Session` scope、读写分离/只读副本路由，可能让业务读到另一个连接的数据；先确认业务实际路由到的库。
- **迁移未执行/不一致**：先查 `django_migrations` / `alembic_version`，裸表结构与 ORM 模型不一致可能只是迁移没跑。
