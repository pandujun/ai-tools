# When to Mock

Mock at **system boundaries** only, and prefer a real object, fake, or test database when that gives a tighter and more trustworthy test:

- External APIs (payment, email, etc.)
- Databases (sometimes — prefer Testcontainers/real database for SQL and persistence contracts)
- Time/randomness (prefer injecting `Clock` or a seeded random source over mocking static calls)
- File system (sometimes)

Don't mock:

- Internal collaborators or private methods in your own classes/modules
- Mapper/XML SQL when the test is meant to verify the database contract
- Mapper/Service collaborator call counts or order when the observable result is what matters

Use JUnit 5 and AssertJ for behavior and results, and Mockito for external boundary doubles. A Spring test slice such as `@WebMvcTest` may replace its service dependency with `@MockitoBean` (or `@MockBean`, depending on the Spring Boot version) to isolate the web layer; that slice verifies controller-to-interface mapping, not Service behavior. Prefer the real Service in a behavior test when it is cheap to construct.

## Designing for Mockability

At system boundaries, design interfaces that are easy to mock:

**1. Use dependency injection** (Java constructor injection example)

Pass external dependencies in rather than creating them internally:

```java
// Easy to replace at the external boundary
final class PaymentProcessor {
  private final PaymentClient paymentClient;

  PaymentProcessor(PaymentClient paymentClient) {
    this.paymentClient = paymentClient;
  }

  Receipt processPayment(Order order) {
    return paymentClient.charge(order.total());
  }
}

// Hard to isolate: the external client is hidden inside the method
final class PaymentProcessor {
  Receipt processPayment(Order order) {
    StripeClient client = new StripeClient(System.getenv("STRIPE_KEY"));
    return client.charge(order.total());
  }
}
```

**2. Prefer SDK-style interfaces over generic fetchers** (Java example)

Create specific functions for each external operation instead of one generic function with conditional logic:

```java
// GOOD: Each function is independently mockable
interface UserApi {
  User getUser(long id);
  List<Order> getOrders(long userId);
  Order createOrder(NewOrder request);
}

// BAD: A generic request/response shape pushes endpoint branching into every mock
interface ApiClient {
  Response execute(Request request);
}
```

The boundary-specific interface can hide a generic HTTP client in its implementation. This means:
- Each mock returns one specific shape
- No conditional logic in test setup
- Easier to see which endpoints a test exercises
- Type safety per endpoint

For time-dependent Java code, inject `Clock` and use `Clock.fixed(...)` in tests instead of mocking `LocalDateTime.now()`. For persistence, run Mapper/XML SQL against Testcontainers or real MySQL and assert the persisted state; do not mock away the SQL you are trying to verify. Keep mock responses aligned with the external contract (docs, recorded responses, or contract tests) to avoid mock drift.
