# Java / Spring module

Read this when the project is Java (see the Language modules table in SKILL.md).

## Framework-layer notes

- **Interface + implementation is packaging, not depth by itself.** An `IXxxService`/`XxxServiceImpl` pair (or a class implementing an interface directly) is a deep module only when callers cross a small interface and the behaviour lives behind it. Mirroring every implementation method one-to-one in an interface adds ceremony without depth. Depend on the interface at an actual seam; when no variation crosses it, a concrete class is fine.

  ```java
  public interface IPricingService {
      Money quote(Order order);
  }

  @Service
  class PricingServiceImpl implements IPricingService {
      @Override
      public Money quote(Order order) {
          // Discounts, tax, and rounding stay behind the interface.
          return calculatePrice(order);
      }
  }
  ```

- **MyBatis Mapper is a real seam with no implementation class.** MyBatis backs the Mapper interface with a dynamic proxy that dispatches to XML/SQL or annotations. There is no hand-written `XxxMapperImpl`, yet SQL, result mapping, and dialect details are implementation hidden behind the interface. Absence of an `Impl` class does not make it shallow: test at the Mapper interface against a real database (for example, Testcontainers).

  ```java
  @Mapper
  public interface OrderMapper {
      Order selectById(long id); // backed by dynamic proxy + XML/SQL
  }
  ```

- **Spring AOP advice only runs when the call enters through the proxy.** `@Transactional` and other proxy-based advice apply on calls that enter the bean through its Spring proxy. A self-invocation such as `this.saveOrder(...)` never crosses the proxy, so `@Transactional` on that method silently does not start a transaction; private methods behave the same way. Call the proxied bean through its Spring proxy (inject the bean, or its interface where a JDK proxy is used), or move the transaction boundary to the public entry method. The proxy entry is the seam; an internal `this` call is not.

  ```java
  @Service
  class OrderService {
      public void placeOrder(Order order) {
          this.saveOrder(order); // bypasses the proxy: @Transactional is ignored
      }

      @Transactional
      public void saveOrder(Order order) { /* ... */ }
  }
  ```

## Testability idioms (Java)

```java
// Testable: dependency injected through the constructor
Receipt processOrder(Order order, PaymentGateway gateway) {
    return gateway.charge(order);
}

// Hard to test: dependency constructed inside
Receipt processOrder(Order order) {
    PaymentGateway gateway = new StripeGateway();
    return gateway.charge(order);
}
```

```java
// Testable: returns the result
Discount calculateDiscount(Cart cart) {
    return new Discount(cart.total().multiply(0.1));
}

// Hard to test: mutates the caller's state in place
void applyDiscount(Cart cart) {
    cart.setTotal(cart.total().subtract(calculateDiscount(cart).amount()));
}
```
