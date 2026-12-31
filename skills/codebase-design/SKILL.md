---
name: codebase-design
description: Shared vocabulary for designing deep modules. Use when the user wants to design or improve a module's interface, find deepening opportunities, decide where a seam goes, make code more testable or AI-navigable, or when another skill needs the deep-module vocabulary.
metadata:
  version: 1.0.0
---

# Codebase Design

Design **deep modules**: a lot of behaviour behind a small interface, placed at a clean seam, testable through that interface. Use this language and these principles wherever code is being designed or restructured. The aim is leverage for callers, locality for maintainers, and testability for everyone.

## Glossary

Use these terms exactly when discussing module design: don't substitute "component," "service," "API," or "boundary." Consistent language is the whole point.

These terms measure the depth of a module's interface, not the names of framework layers. Spring's `@Service`, `@Component`, and `@Repository` are framework-layer names, not a synonym for shallow module and not an antonym of deep module; deep-module vocabulary does not forbid framework-layer naming, it only measures interface depth. A `@Service` class can be deep or shallow: judge it by its interface, not its annotation. The _Avoid_ notes below govern design vocabulary and never ban framework annotations or Java identifiers.

**Module**: anything with an interface and an implementation. Deliberately scale-agnostic: a function, class, package, or tier-spanning slice. _Avoid as a design synonym_: unit, component, service.

**Interface**: everything a caller must know to use the module correctly: the type signature, but also invariants, ordering constraints, error modes, required configuration, and performance characteristics. _Avoid as a design synonym_: API, signature (too narrow, they refer only to the type-level surface).

**Implementation**: what's inside a module, its body of code. Distinct from **Adapter**: a thing can be a small adapter with a large implementation (a Postgres repo) or a large adapter with a small implementation (an in-memory fake). Reach for "adapter" when the seam is the topic; "implementation" otherwise.

**Depth**: leverage at the interface. The amount of behaviour a caller (or test) can exercise per unit of interface they have to learn. A module is **deep** when a large amount of behaviour sits behind a small interface, **shallow** when the interface is nearly as complex as the implementation.

**Seam** _(Michael Feathers)_: a place where you can alter behaviour without editing in that place; the *location* at which a module's interface lives. Where to put the seam is its own design decision, distinct from what goes behind it. _Avoid as a design synonym_: boundary (overloaded with DDD's bounded context).

**Adapter**: a concrete thing that satisfies an interface at a seam. Describes *role* (what slot it fills), not substance (what's inside).

**Leverage**: what callers get from depth. More capability per unit of interface they learn. One implementation pays back across N call sites and M tests.

**Locality**: what maintainers get from depth. Change, bugs, knowledge, and verification concentrate in one place rather than spreading across callers. Fix once, fixed everywhere.

## Deep vs shallow

**Deep module** = small interface + lots of implementation:

```
┌─────────────────────┐
│   Small Interface   │  ← Few methods, simple params
├─────────────────────┤
│                     │
│  Deep Implementation│  ← Complex logic hidden
│                     │
└─────────────────────┘
```

**Shallow module** = large interface + little implementation (avoid):

```
┌─────────────────────────────────┐
│       Large Interface           │  ← Many methods, complex params
├─────────────────────────────────┤
│  Thin Implementation            │  ← Just passes through
└─────────────────────────────────┘
```

When designing an interface, ask:

- Can I reduce the number of methods?
- Can I simplify the parameters?
- Can I hide more complexity inside?

## Principles

- **Depth is a property of the interface, not the implementation.** A deep module can be internally composed of small, mockable, swappable parts; they just aren't part of the interface. A module can have **internal seams** (private to its implementation, used by its own tests) as well as the **external seam** at its interface.
- **The deletion test.** Imagine deleting the module. If complexity vanishes, it was a pass-through. If complexity reappears across N callers, it was earning its keep.
- **The interface is the test surface.** Callers and tests cross the same seam. If you want to test *past* the interface, the module is probably the wrong shape.
- **One adapter means a hypothetical seam. Two adapters means a real one.** Don't introduce a seam unless something actually varies across it.

## Java / Spring notes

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

## Designing for testability

Good interfaces make testing natural:

1. **Accept dependencies, don't create them.**

   ```java
   // Testable
   Receipt processOrder(Order order, PaymentGateway gateway) {
       return gateway.charge(order);
   }

   // Hard to test
   Receipt processOrder(Order order) {
       PaymentGateway gateway = new StripeGateway();
       return gateway.charge(order);
   }
   ```

2. **Return results, don't produce side effects.**

   ```java
   // Testable
   Discount calculateDiscount(Cart cart) {
       return new Discount(cart.total().multiply(0.1));
   }

   // Hard to test
   void applyDiscount(Cart cart) {
       cart.setTotal(cart.total().subtract(calculateDiscount(cart).amount()));
   }
   ```

3. **Small surface area.** Fewer methods = fewer tests needed. Fewer params = simpler test setup.

## Relationships

- A **Module** has exactly one **Interface** (the surface it presents to callers and tests).
- **Depth** is a property of a **Module**, measured against its **Interface**.
- A **Seam** is where a **Module**'s **Interface** lives.
- An **Adapter** sits at a **Seam** and satisfies the **Interface**.
- **Depth** produces **Leverage** for callers and **Locality** for maintainers.

## Rejected framings

- **Depth as ratio of implementation-lines to interface-lines** (Ousterhout): rewards padding the implementation. We use depth-as-leverage instead.
- **"Interface" as the TypeScript `interface` keyword or a class's public methods**: too narrow: interface here includes every fact a caller must know.
- **"Boundary"**: overloaded with DDD's bounded context. Say **seam** or **interface**.

## Going deeper

- **Deepening a cluster given its dependencies**, see [DEEPENING.md](DEEPENING.md): dependency categories, seam discipline, and replace-don't-layer testing.
- **Exploring alternative interfaces**, see [DESIGN-IT-TWICE.md](DESIGN-IT-TWICE.md): run several design passes — parallel sub-agents if the host supports them, sequential passes otherwise — each proposing a radically different interface, then compare on depth, locality, and seam placement.
