# Java testing module

Read this when the project is Java (see the Language modules table in SKILL.md). It follows the same red → green rules; only the stack details change. Examples use JUnit 5, AssertJ, and Mockito; domain names and SQL schemas are illustrative. Choose versions and dependencies from the project under test.

Use the project's existing versions and dependencies as the source of truth. A common stack is JUnit 5 with AssertJ assertions and Mockito at external boundaries. Spring Boot Test provides `@WebMvcTest` for web slices, `@SpringBootTest` for cross-layer integration, and `@MybatisTest`/a MyBatis test slice when the corresponding starter and version provide one. Use Testcontainers or a real database for Mapper/XML SQL and persistence contracts, not H2 as a MySQL substitute.

## Verification path: MCP first, commands as fallback

When running the red/green loop in a Java project, prefer IDE MCP over shell commands. In DSH the tools are exposed as `mcp__magpie__idea__*` (or routed through `mcp__magpie__idea__execute_tool`):

- Compile with `build_project` (`--rebuild true` for a full build, `--filesToRebuild` for changed files); check single files with `get_file_problems` / `lint_files`.
- Run a test or an app through `get_run_configurations` → `execute_run_configuration --configurationName <name>`; when the test's `filePath` + `line` is known, call `execute_run_configuration` with those directly. Start services with an existing run configuration instead of `bootRun` / `spring-boot:run`.
- Debug runtime state through `ij-debugger` (`xdebug_*`, logpoint first).

Fall back to `./mvnw` / `mvn` or `./gradlew` only when MCP tools are not exposed, the call fails, or the task needs a CLI-only capability (CI build, clean, specific profile/flags). Say which path was used and why it fell back.

## Good and Bad Tests

## Good Tests

**Integration-style**: Test through real interfaces, not mocks of internal parts.

```java
// GOOD: Tests observable behavior
@Test
void userCanCheckoutWithValidCart() {
  Cart cart = new Cart();
  cart.add(new Product("book", new BigDecimal("15.00")));

  CheckoutResult result = checkout.checkout(cart, PaymentMethod.CARD);

  assertThat(result.status()).isEqualTo(CheckoutStatus.CONFIRMED);
}
```

Characteristics:

- Tests behavior users/callers care about
- Uses public API only
- Survives internal refactors
- Describes WHAT, not HOW
- One logical assertion per test

## Bad Tests

**Implementation-detail tests**: Coupled to internal structure.

```java
// BAD: Tests implementation details
@Test
void checkoutCallsPricingServiceCalculate() {
  PricingService pricing = mock(PricingService.class);
  when(pricing.calculate(any())).thenReturn(new BigDecimal("15.00"));
  CheckoutService checkout = new CheckoutService(pricing);

  checkout.checkout(cart, PaymentMethod.CARD);

  verify(pricing).calculate(cart);
}
```

Red flags:

- Mocking internal collaborators
- Testing private methods
- Asserting on call counts/order
- Test breaks when refactoring without behavior change
- Test name describes HOW not WHAT
- Verifying Service behavior with a database query instead of the public result

```java
// BAD: Service behavior is inferred from database state
@Test
void createUserSavesToDatabase() {
  userService.create("Alice");

  Integer count = jdbcTemplate.queryForObject(
      "SELECT COUNT(*) FROM users WHERE name = ?", Integer.class, "Alice");

  assertThat(count).isEqualTo(1);
}

// GOOD: Verifies the Service's observable behavior through its interface
@Test
void createUserMakesUserRetrievable() {
  User created = userService.create("Alice");

  User retrieved = userService.get(created.id());

  assertThat(retrieved.name()).isEqualTo("Alice");
}
```

**Persistence contracts are the exception.** Service behavior tests assert through the Service interface. For Mapper/XML SQL and rules that only the database can prove—logical deletion, tenant isolation, optimistic locking, and unique constraints—assert database state on Testcontainers or a real MySQL database. Keep the production SQL dialect and schema under test.

```java
// GOOD: A Mapper contract verifies the persisted row on a real database
@Test
void deleteByIdMarksRowDeleted() {
  jdbcTemplate.update(
      "INSERT INTO orders (id, deleted, tenant_id, version) VALUES (?, 0, ?, 0)",
      1L, "tenant-a");

  orderMapper.deleteById(1L);

  Integer deleted = jdbcTemplate.queryForObject(
      "SELECT deleted FROM orders WHERE id = ? AND tenant_id = ?",
      Integer.class, 1L, "tenant-a");
  assertThat(deleted).isEqualTo(1);
}
```

**Tautological tests**: Expected value restates the implementation, so the test passes by construction.

```java
// BAD: Expected value is recomputed with the same BigDecimal reduction
BigDecimal expected = items.stream()
    .map(LineItem::price)
    .reduce(BigDecimal.ZERO, BigDecimal::add);
assertThat(calculateTotal(items)).isEqualByComparingTo(expected);

// GOOD: Expected value is an independent, known literal
List<LineItem> items = List.of(
    new LineItem(new BigDecimal("10.00")),
    new LineItem(new BigDecimal("5.00")));
assertThat(calculateTotal(items)).isEqualByComparingTo("15.00");
```

## Java 测试栈与模拟

- **JUnit 5 + AssertJ + Mockito**：JUnit 5 组织测试生命周期，AssertJ 表达可读断言，Mockito 只用于隔离外部系统边界；不要用 Mockito mock 自己的内部协作者或 Mapper 来代替 SQL 测试。
- **Spring Boot Test**：`@WebMvcTest` 用于 controller/web 层切片，通常配合 MockMvc；`@SpringBootTest` 用于需要跨层协作的集成测试；`@MybatisTest` 或其他 MyBatis 测试切片取决于所用 starter 与版本，不提供时用 `@SpringBootTest` 配测试配置。优先用最小切片，只有确实需要时才启动完整上下文。
- **Testcontainers / 真实数据库**：Mapper/XML SQL、逻辑删除、租户隔离、乐观锁、唯一约束及其他持久层契约，优先使用与生产一致的 MySQL 容器或真实数据库。H2 的 MySQL 兼容模式不等同于 MySQL，不能证明方言相关 SQL、锁行为、约束错误或排序/函数行为一致。

### 验证路径：MCP 优先，命令兜底

在 DSH 中运行测试或构建时，优先用 IDE MCP（`mcp__magpie__idea__*`，或经 `mcp__magpie__idea__execute_tool` 路由）：编译用 `build_project`，单文件检查用 `get_file_problems` / `lint_files`，跑测试/服务用 `get_run_configurations` 找到现有 Run Configuration 后调 `execute_run_configuration --configurationName <name>`（已知测试 `filePath` + `line` 时直接传，不必先查配置），调试用 `ij-debugger` 的 `xdebug_*`。

只有 MCP 工具未暴露、调用失败或任务需要命令行专属能力时，才用下面的命令兜底，并在回复里说明降级原因。命令按项目选择 Maven 或 Gradle、wrapper 和实际模块：

```bash
# Maven（模块目录内执行，或用 -pl <module>；有 wrapper 时用 ./mvnw）
mvn test -Dtest=CheckoutTest

# Gradle（使用仓库 wrapper 时用 ./gradlew；任务名按模块调整）
./gradlew :<module>:test --tests "com.example.CheckoutTest"
```

### Java 示例要点

**`BigDecimal`**：金额和精确小数用 `new BigDecimal("0.10")` 这样的字符串构造，不用 `double` 构造。`BigDecimal.equals` 会比较 scale，断言数值通常用 AssertJ 的 `isEqualByComparingTo`；舍入模式和业务 scale 要显式定义。

**注入 `Clock`**：业务代码不要直接调用 `LocalDateTime.now()`。通过构造器注入 `Clock`，生产环境显式提供所需时区的系统时钟，测试用固定时钟：

```java
final class OrderService {
  private final Clock clock;

  OrderService(Clock clock) {
    this.clock = clock;
  }

  LocalDateTime orderTime() {
    return LocalDateTime.now(clock);
  }
}

Clock fixed = Clock.fixed(
    Instant.parse("2026-01-01T00:00:00Z"), ZoneOffset.UTC);
OrderService service = new OrderService(fixed);
assertThat(service.orderTime()).isEqualTo(LocalDateTime.of(2026, 1, 1, 0, 0));
```

**`@Transactional` 测试回滚**：Spring 管理的测试方法或测试类标注 `@Transactional` 后，默认在测试结束时回滚事务，适合需要数据库且不依赖提交结果的测试。`RANDOM_PORT` 的真实 HTTP 请求、异步线程、显式提交的事务以及 Testcontainers 外部写入不在测试事务控制内，应使用唯一测试数据并显式清理；它不能替代容器生命周期管理。

**H2 与 MySQL 方言差异**：两者在类型、函数、upsert/insert-ignore、JSON、排序规则、锁与隔离级别、DDL 和约束报错上可能不同。H2 可用于与 MySQL 语义无关的快速测试；涉及生产方言或持久层契约时改用 Testcontainers/真实 MySQL。

**Spring context 缓存**：Spring 按测试上下文配置缓存 `ApplicationContext`，相同切片、配置、profile 和上下文定制器可以复用。不同的 `@MockBean`/`@MockitoBean`（按 Spring Boot 版本选择）、测试属性、profile 或定制器组合会创建新上下文并重复启动；优先复用最小切片和稳定配置，避免为每个测试随意改上下文键。

### Mock 与时间

Mockito 只用于隔离外部系统边界（支付网关、邮件、第三方 HTTP），不要 mock 自己的内部协作者或 Mapper 来代替 SQL 测试。Spring 测试切片里用 `@MockitoBean`（或按 Spring Boot 版本用 `@MockBean`）替换 service 依赖只用于隔离 web 层，验证的是 controller 到接口的映射，不是 Service 行为。

时间相关代码注入 `Clock` 并用 `Clock.fixed(...)`，不要 mock `LocalDateTime.now()`；持久化断言用真实数据库，不要 mock 掉 SQL。
