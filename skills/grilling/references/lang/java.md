# Java 取证线索

按仓库语言为 Java 时读本文件（见 SKILL.md 的语言模块表）。适用于 Spring Boot 项目的技术选型、分层/事务方案、MyBatis-Plus 用法取舍。

- `pom.xml` / `build.gradle(.kts)` 里的依赖与版本、Wrapper（`mvnw`/`gradlew`）
- Spring Boot、MyBatis-Plus / Spring Data JPA 版本与配置（`application.yml` / `application-*.yml` 的分层配置、profile）
- `@Transactional` 传播与隔离级别、事务边界在哪个层、是否跨服务/跨库
- 分层职责边界（Controller / Service / Mapper / Repository）与实体/字段命名，DO/VO/DTO/PO 后缀是否混用
- 模块边界与依赖方向（多 module Maven/Gradle 的 module 依赖、`common`/`api` 共享模块）
- 接口兼容性与迁移路径（对外 API/DTO 变更、数据库 migration 工具如 Flyway/Liquibase）
- 测试接缝与现状（JUnit 5、切片测试、Testcontainers 是否已用）

事实用真实源码与配置说话，不凭框架经验替用户拍板。
